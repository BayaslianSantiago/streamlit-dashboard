"""Cálculos analíticos compartidos: ABC/Pareto, BCG y métricas de período."""

from typing import Optional, Tuple

import pandas as pd

from src.config import MESES_ESPANOL


def obtener_periodo_anterior(
    df_temp: pd.DataFrame,
    df_analisis: pd.DataFrame,
    mes_num_sel: Optional[int],
    anio_sel: Optional[int],
    titulo_periodo: str,
) -> Tuple[pd.DataFrame, str]:
    """Devuelve el DataFrame del período previo comparable y su etiqueta."""
    if mes_num_sel is None or anio_sel is None:
        fecha_min = df_analisis["fecha_hora"].min()
        fecha_mitad = fecha_min + (df_analisis["fecha_hora"].max() - fecha_min) / 2
        return (
            df_analisis[df_analisis["fecha_hora"] < fecha_mitad],
            "Primera mitad vs Segunda mitad",
        )

    if mes_num_sel == 1:
        mes_anterior, anio_anterior = 12, anio_sel - 1
    else:
        mes_anterior, anio_anterior = mes_num_sel - 1, anio_sel

    df_prev = df_temp[
        (df_temp["mes_num"] == mes_anterior) & (df_temp["año"] == anio_anterior)
    ]
    etiqueta = f"{MESES_ESPANOL[mes_anterior]} {anio_anterior} vs {titulo_periodo}"
    return df_prev, etiqueta


def calcular_datos_productos(
    df_analisis: pd.DataFrame,
    df_temp: pd.DataFrame,
    mes_num_sel: Optional[int],
    anio_sel: Optional[int],
    titulo_periodo: str,
) -> Tuple[pd.DataFrame, str, float, float]:
    """Calcula Facturación, Tickets, Rubro, ABC (Pareto) y BCG por producto."""
    productos = (
        df_analisis.groupby("producto")
        .agg(
            rubro=("rubro", "first"),
            cantidad=("cantidad", "sum"),
            importe=("importe", "sum"),
            tickets=("transaccion_id", "nunique"),
            precio=("precio", "max"),
        )
        .reset_index()
    )

    total_importe = productos["importe"].sum()
    base_part = total_importe if total_importe > 0 else productos["cantidad"].sum()
    col_part = "importe" if total_importe > 0 else "cantidad"

    productos["participacion"] = (
        (productos[col_part] / base_part) * 100 if base_part > 0 else 0.0
    )

    productos = productos.sort_values(col_part, ascending=False).reset_index(drop=True)
    productos["participacion_acum"] = productos["participacion"].cumsum()

    def _clasificar_abc(acum: float) -> str:
        if acum <= 80.0:
            return "A (80% facturación)"
        if acum <= 95.0:
            return "B (15% facturación)"
        return "C (5% restante)"

    productos["clase_abc"] = productos["participacion_acum"].apply(_clasificar_abc)

    df_prev, periodo_comparacion = obtener_periodo_anterior(
        df_temp, df_analisis, mes_num_sel, anio_sel, titulo_periodo
    )
    if mes_num_sel is None:
        fecha_min = df_analisis["fecha_hora"].min()
        fecha_mitad = fecha_min + (df_analisis["fecha_hora"].max() - fecha_min) / 2
        df_p2 = df_analisis[df_analisis["fecha_hora"] >= fecha_mitad]
    else:
        df_p2 = df_analisis

    ventas_p1 = df_prev.groupby("producto")[col_part].sum()
    ventas_p2 = df_p2.groupby("producto")[col_part].sum()

    crecimiento = pd.DataFrame(
        {
            "producto": ventas_p2.index,
            "v1": ventas_p2.index.map(lambda x: ventas_p1.get(x, 0.0)),
            "v2": ventas_p2.values,
        }
    )
    crecimiento["tasa_crecimiento"] = crecimiento.apply(
        lambda r: ((r["v2"] - r["v1"]) / r["v1"] * 100) if r["v1"] > 0 else 100.0,
        axis=1,
    )

    bcg_data = productos.merge(
        crecimiento[["producto", "tasa_crecimiento"]], on="producto", how="left"
    )
    bcg_data["tasa_crecimiento"] = bcg_data["tasa_crecimiento"].fillna(0.0)

    participacion_media = float(bcg_data["participacion"].median())
    crecimiento_medio = float(bcg_data["tasa_crecimiento"].median())

    def _clasificar_bcg(row: pd.Series) -> str:
        alta_part = row["participacion"] >= participacion_media
        alto_crec = row["tasa_crecimiento"] >= crecimiento_medio
        if alta_part and alto_crec:
            return "⭐ Estrella"
        if alta_part:
            return "🐄 Vaca Lechera"
        if alto_crec:
            return "❓ Interrogante"
        return "🐕 Perro"

    bcg_data["categoria"] = bcg_data.apply(_clasificar_bcg, axis=1)
    return bcg_data, periodo_comparacion, participacion_media, crecimiento_medio
