"""Motor predictivo estacional (Pure Python/NumPy) con backtest y desglose por rubro."""

from datetime import date
from typing import Tuple

import numpy as np
import pandas as pd

from src.config import DIAS_ESPANOL

DIAS_VISPERAS_NAVIDAD = {22, 23, 24}
DIAS_VISPERAS_FIN = {29, 30, 31}


def construir_serie_diaria(df_temp: pd.DataFrame) -> pd.DataFrame:
    """Agrega la serie histórica diaria de facturación y tickets."""
    diario = (
        df_temp.groupby("fecha")
        .agg(
            importe=("importe", "sum"),
            tickets=("transaccion_id", "nunique"),
            cantidad=("cantidad", "sum"),
        )
        .reset_index()
    )
    diario["ds"] = pd.to_datetime(diario["fecha"])
    diario = diario.sort_values("ds").reset_index(drop=True)
    diario["dow"] = diario["ds"].dt.day_of_week
    diario["dia_semana"] = diario["ds"].dt.day_name()
    diario["mes_num"] = diario["ds"].dt.month
    diario["dia_mes"] = diario["ds"].dt.day
    return diario


def _calcular_factores(diario_train: pd.DataFrame) -> dict:
    """Calcula nivel reciente por día de semana, índice mensual y factor festivo."""
    reciente = diario_train.tail(56)
    base_global_imp = float(reciente["importe"].mean()) or 1.0
    base_global_tick = float(reciente["tickets"].mean()) or 1.0

    dow_imp = reciente.groupby("dow")["importe"].mean().to_dict()
    dow_tick = reciente.groupby("dow")["tickets"].mean().to_dict()

    # Índice mensual suavizado (sobre todo el historial disponible)
    hist_global_imp = float(diario_train["importe"].mean()) or 1.0
    hist_global_tick = float(diario_train["tickets"].mean()) or 1.0

    # Índice mensual calculado sobre tickets (libre de inflación nominal)
    sin_visp = diario_train[
        ~(
            (diario_train["mes_num"] == 12)
            & (diario_train["dia_mes"].isin(DIAS_VISPERAS_NAVIDAD | DIAS_VISPERAS_FIN))
        )
    ]
    mes_tick = (sin_visp.groupby("mes_num")["tickets"].mean() / hist_global_tick).clip(
        0.80, 1.35
    ).to_dict()
    mes_imp = mes_tick

    # Factor festivo empírico en diciembre (vísperas vs diciembre normal)
    dic_norm = sin_visp[sin_visp["mes_num"] == 12]
    dic_base_imp = float(dic_norm["importe"].mean()) if not dic_norm.empty else hist_global_imp
    dic_base_tick = float(dic_norm["tickets"].mean()) if not dic_norm.empty else hist_global_tick

    def _ratio_vispera(dias_set: set[int]) -> Tuple[float, float]:
        sub = diario_train[
            (diario_train["mes_num"] == 12) & (diario_train["dia_mes"].isin(dias_set))
        ]
        if sub.empty or dic_base_imp <= 0 or dic_base_tick <= 0:
            return 1.35, 1.30
        r_i = float(np.clip(sub["importe"].mean() / dic_base_imp, 1.0, 2.8))
        r_t = float(np.clip(sub["tickets"].mean() / dic_base_tick, 1.0, 2.8))
        return r_i, r_t

    nav_imp, nav_tick = _ratio_vispera(DIAS_VISPERAS_NAVIDAD)
    fin_imp, fin_tick = _ratio_vispera(DIAS_VISPERAS_FIN)

    return {
        "base_imp": base_global_imp,
        "base_tick": base_global_tick,
        "dow_imp": dow_imp,
        "dow_tick": dow_tick,
        "mes_imp": mes_imp,
        "mes_tick": mes_tick,
        "nav_imp": nav_imp,
        "nav_tick": nav_tick,
        "fin_imp": fin_imp,
        "fin_tick": fin_tick,
    }


def _predecir_fila(ds: pd.Timestamp, factores: dict) -> Tuple[float, float]:
    """Predice (importe, tickets) para una fecha puntual."""
    dow = ds.day_of_week
    mes = ds.month
    dia = ds.day

    imp = factores["dow_imp"].get(dow, factores["base_imp"]) * factores["mes_imp"].get(
        mes, 1.0
    )
    tick = factores["dow_tick"].get(dow, factores["base_tick"]) * factores["mes_tick"].get(
        mes, 1.0
    )

    if mes == 12 and dia in DIAS_VISPERAS_NAVIDAD:
        imp *= factores["nav_imp"]
        tick *= factores["nav_tick"]
    elif mes == 12 and dia in DIAS_VISPERAS_FIN:
        imp *= factores["fin_imp"]
        tick *= factores["fin_tick"]

    return float(imp), float(tick)


def evaluar_backtest(diario: pd.DataFrame, dias_eval: int = 14) -> Tuple[float, float]:
    """Evalúa el modelo sobre los últimos N días y devuelve (precisión_%, band_pct)."""
    if len(diario) <= dias_eval + 28:
        return 80.0, 0.20

    train = diario.iloc[:-dias_eval]
    test = diario.iloc[-dias_eval:]
    factores = _calcular_factores(train)

    preds = np.array([_predecir_fila(ds, factores)[0] for ds in test["ds"]])
    reales = np.maximum(test["importe"].values, 1.0)
    errores_rel = np.abs(reales - preds) / reales
    medape = float(np.median(errores_rel))
    precision = max(0.0, (1.0 - medape) * 100.0)
    banda = float(np.clip(np.percentile(errores_rel, 75), 0.12, 0.35))
    return round(precision, 1), banda


def predecir_periodo(
    df_temp: pd.DataFrame, fecha_inicio: date, fecha_fin: date
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, float]:
    """Genera predicción diaria, por rubro y top productos para el rango elegido."""
    diario = construir_serie_diaria(df_temp)
    precision_pct, banda = evaluar_backtest(diario, dias_eval=14)
    factores = _calcular_factores(diario)

    fechas = pd.date_range(pd.to_datetime(fecha_inicio), pd.to_datetime(fecha_fin))
    filas = []
    for ds in fechas:
        imp, tick = _predecir_fila(ds, factores)
        filas.append(
            {
                "Fecha": ds.date(),
                "Día": DIAS_ESPANOL[ds.day_name()],
                "Facturación Estimada": round(imp, 0),
                "Mínimo": round(imp * (1.0 - banda), 0),
                "Máximo": round(imp * (1.0 + banda), 0),
                "Tickets Estimados": int(round(tick)),
            }
        )
    df_pred = pd.DataFrame(filas)
    total_fact_est = float(df_pred["Facturación Estimada"].sum())

    # Desglose por Rubro y Top Productos usando las últimas 8 semanas reales
    fecha_corte = df_temp["fecha_hora"].max() - pd.Timedelta(days=56)
    df_rec = df_temp[df_temp["fecha_hora"] >= fecha_corte]
    if df_rec.empty:
        df_rec = df_temp

    rubro_mix = df_rec.groupby("rubro")["importe"].sum().reset_index()
    rubro_mix["pct"] = rubro_mix["importe"] / max(rubro_mix["importe"].sum(), 1.0)
    rubro_mix["Facturación Estimada"] = (rubro_mix["pct"] * total_fact_est).round(0)
    rubro_mix["Participación (%)"] = (rubro_mix["pct"] * 100).round(1)
    df_rubros = (
        rubro_mix[["rubro", "Facturación Estimada", "Participación (%)"]]
        .rename(columns={"rubro": "Rubro"})
        .sort_values("Facturación Estimada", ascending=False)
    )

    prod_mix = (
        df_rec.groupby("producto")
        .agg(rubro=("rubro", "first"), importe=("importe", "sum"), cantidad=("cantidad", "sum"))
        .reset_index()
    )
    total_rec_imp = max(prod_mix["importe"].sum(), 1.0)
    prod_mix["Facturación Estimada"] = (
        (prod_mix["importe"] / total_rec_imp) * total_fact_est
    ).round(0)
    prod_mix["Cantidad Estimada"] = (
        (prod_mix["cantidad"] / max(df_rec["fecha"].nunique(), 1)) * len(fechas)
    ).round(1)
    df_productos = (
        prod_mix.sort_values("Facturación Estimada", ascending=False)
        .head(15)[["producto", "rubro", "Facturación Estimada", "Cantidad Estimada"]]
        .rename(columns={"producto": "Producto", "rubro": "Rubro"})
    )

    return df_pred, df_rubros, df_productos, precision_pct
