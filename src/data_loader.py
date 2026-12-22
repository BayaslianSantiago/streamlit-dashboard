"""Carga, cruce de precios, clasificación por rubro y filtrado de datos."""

from typing import Optional, Tuple

import pandas as pd
import streamlit as st

from src.config import (
    DATA_URL,
    LOCAL_DATA_PATH,
    LOCAL_PRODUCTS_PATH,
    MESES_ESPANOL,
    PRODUCTS_URL,
)

OPCION_TODOS = "📊 Todos los datos"

RUBRO_COLORES = {
    "Quesos": "#D4A017",
    "Fiambres": "#7D1628",
    "Promos": "#2E7D32",
    "Picadas": "#A63A50",
    "Panificados": "#C87D32",
    "Almacén / Otros": "#6C757D",
}


def clasificar_rubro(nombre_producto: str) -> str:
    """Clasifica un SKU en su rubro operativo de fiambrería."""
    p = str(nombre_producto).upper()
    if p.startswith("TABLA "):
        return "Picadas"
    if "PROMO" in p:
        return "Promos"
    if any(
        kw in p
        for kw in (
            "QUESO",
            "CREMOSO",
            "MOZZA",
            "PATEGRAS",
            "REGGIANITO",
            "SARDO",
            "MAR DEL PLATA",
            "PORT SALUT",
            "BARRA ",
            "GRUYERE",
            "FONTINA",
            "PARMESANO",
            "PROVOLONE",
            "ROQUEFORT",
            "CHEDDAR",
            "TYBO",
            "HOLANDA",
            "GOUDA",
            "BRIE",
            "CAMEMBERT",
            "DANBO",
            "MAGRO",
            "RICOTTA",
            "MUZZARELLA",
        )
    ):
        return "Quesos"
    if any(
        kw in p
        for kw in (
            "JAMON",
            "JAM.",
            "JAM ",
            "SALAME",
            "SALAMIN",
            "PALETA",
            "MORTADELA",
            "BONDIOLA",
            "PANC",
            "LOMO",
            "CANTIMPALO",
            "LONGANIZA",
            "CHORIZO",
            "LEBER",
            "PAVITA",
            "PASPA",
            "MATAMBRE",
            "FIAMBRE",
            "PEPPERONI",
            "SPianata".upper(),
            "SOPRESATA",
        )
    ):
        return "Fiambres"
    if any(
        kw in p
        for kw in (
            "BAGUETTE",
            "PAN ",
            "FIGACITA",
            "PREPIZZA",
            "TOSTADA",
            "GRISIN",
            "GALLET",
            "CHIP",
            "MEDIALUNA",
            "FACTURA",
        )
    ):
        return "Panificados"
    return "Almacén / Otros"


@st.cache_data(ttl=3600)
def cargar_productos() -> pd.DataFrame:
    """Carga el catálogo de productos y devuelve precios únicos por descripción."""
    fuente = LOCAL_PRODUCTS_PATH if LOCAL_PRODUCTS_PATH.exists() else PRODUCTS_URL
    df_prod = pd.read_csv(fuente, sep=";")
    df_prod["producto_key"] = df_prod["desc"].astype(str).str.strip()
    df_prod["precio"] = pd.to_numeric(df_prod["precio"], errors="coerce").fillna(0.0)
    return (
        df_prod.sort_values("precio", ascending=False)
        .drop_duplicates(subset=["producto_key"])[["producto_key", "precio"]]
        .reset_index(drop=True)
    )


@st.cache_data(ttl=3600)
def cargar_datos() -> pd.DataFrame:
    """Carga ventas desde CSV local (o GitHub fallback), cruza precios y rubros."""
    fuente = LOCAL_DATA_PATH if LOCAL_DATA_PATH.exists() else DATA_URL
    df = pd.read_csv(fuente)
    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"])
    df["producto"] = df["producto"].astype(str).str.strip()
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce").fillna(0.0)

    try:
        df_precios = cargar_productos()
        df = df.merge(
            df_precios,
            left_on="producto",
            right_on="producto_key",
            how="left",
        ).drop(columns=["producto_key"])
        df["precio"] = df["precio"].fillna(0.0)
    except Exception:
        df["precio"] = 0.0

    df["importe"] = df["cantidad"] * df["precio"]
    df["transaccion_id"] = df["fecha_hora"].astype(str)

    # Clasificar rubros sobre productos únicos (muy rápido)
    mapa_rubros = {prod: clasificar_rubro(prod) for prod in df["producto"].unique()}
    df["rubro"] = df["producto"].map(mapa_rubros)

    df = df.sort_values("fecha_hora").reset_index(drop=True)
    return df


def preparar_datos_temporales(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega columnas derivadas de fecha y hora para los análisis del dashboard."""
    df_temp = df.copy()
    df_temp["hora_num"] = df_temp["fecha_hora"].dt.hour
    df_temp["minuto"] = df_temp["fecha_hora"].dt.minute
    df_temp["media_hora"] = (
        df_temp["hora_num"] + (df_temp["minuto"] >= 30).astype(int) * 0.5
    )
    df_temp["dia_semana"] = df_temp["fecha_hora"].dt.day_name()
    df_temp["mes_num"] = df_temp["fecha_hora"].dt.month
    df_temp["año"] = df_temp["fecha_hora"].dt.year
    df_temp["semana_del_mes"] = ((df_temp["fecha_hora"].dt.day - 1) // 7) + 1
    df_temp["fecha"] = df_temp["fecha_hora"].dt.date
    df_temp["dia_mes"] = df_temp["fecha_hora"].dt.day
    return df_temp


def obtener_opciones_periodo(df_temp: pd.DataFrame) -> list[str]:
    """Devuelve la lista de períodos disponibles con ventas registradas."""
    meses_con_datos = df_temp.groupby(["año", "mes_num"])["cantidad"].sum()
    meses_con_datos = meses_con_datos[meses_con_datos > 0].reset_index()

    opciones = [OPCION_TODOS]
    for _, row in meses_con_datos.iterrows():
        mes_nombre = MESES_ESPANOL[int(row["mes_num"])]
        anio = int(row["año"])
        opciones.append(f"{mes_nombre} {anio}")
    return opciones


def filtrar_por_periodo(
    df_temp: pd.DataFrame, periodo_seleccionado: str
) -> Tuple[pd.DataFrame, str, Optional[int], Optional[int]]:
    """Filtra el DataFrame según el período seleccionado y retorna metadatos."""
    if periodo_seleccionado == OPCION_TODOS:
        return df_temp.copy(), "Todo el período", None, None

    mes_nombre, anio_str = periodo_seleccionado.split()
    anio_sel = int(anio_str)
    mes_num_sel = next(k for k, v in MESES_ESPANOL.items() if v == mes_nombre)

    df_filtrado = df_temp[
        (df_temp["mes_num"] == mes_num_sel) & (df_temp["año"] == anio_sel)
    ].copy()
    return df_filtrado, periodo_seleccionado, mes_num_sel, anio_sel
