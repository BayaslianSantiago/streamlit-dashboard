"""Punto de entrada del Dashboard Operativo - Estancia San Francisco."""

import streamlit as st

from src.analytics import calcular_datos_productos
from src.data_loader import (
    cargar_datos,
    filtrar_por_periodo,
    obtener_opciones_periodo,
    preparar_datos_temporales,
)
from src.tabs import (
    render_canastas,
    render_fiestas,
    render_horarios,
    render_picadas,
    render_predicciones,
    render_productos,
    render_resumen,
)
from src.theme import aplicar_estilos_globales, render_header, render_sidebar_brand

st.set_page_config(
    page_title="Estancia San Francisco · Tablero Operativo",
    page_icon="🧀",
    layout="wide",
    initial_sidebar_state="expanded",
)
aplicar_estilos_globales()


def main() -> None:
    """Orquesta la carga de datos, filtros en sidebar y 5 vistas de decisión."""
    try:
        df_limpio = cargar_datos()
    except Exception as e:
        st.error(f"Error al cargar los datos: {e}")
        return

    df_temp = preparar_datos_temporales(df_limpio)
    meses_opciones = obtener_opciones_periodo(df_temp)

    with st.sidebar:
        render_sidebar_brand()
        periodo_seleccionado = st.selectbox("Período", meses_opciones)
        metrica_modo = st.radio(
            "Medir por",
            ["Facturación ($)", "Tickets (Clientes)", "Cantidad (kg / u.)"],
            index=0,
        )
        st.divider()
        f_min = df_limpio["fecha_hora"].min().strftime("%d/%m/%Y")
        f_max = df_limpio["fecha_hora"].max().strftime("%d/%m/%Y")
        st.caption(f"Datos: {f_min} al {f_max}")

    df_analisis, titulo_periodo, mes_num_sel, anio_sel = filtrar_por_periodo(
        df_temp, periodo_seleccionado
    )
    n_tickets = df_analisis["transaccion_id"].nunique() if not df_analisis.empty else 0
    render_header(titulo_periodo, n_tickets)

    if df_analisis.empty:
        st.warning("No hay datos disponibles para el período seleccionado.")
        return

    bcg_data, _, _, _ = calcular_datos_productos(
        df_analisis, df_temp, mes_num_sel, anio_sel, titulo_periodo
    )

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "Resumen",
            "Turnos y Mostrador",
            "Surtido y Compras",
            "Combos y Picadas",
            "Fiestas Diciembre",
            "Predicción",
        ]
    )

    with tab1:
        render_resumen(
            df_analisis, df_temp, mes_num_sel, anio_sel, titulo_periodo, metrica_modo
        )
    with tab2:
        render_horarios(df_analisis, mes_num_sel, metrica_modo)
    with tab3:
        render_productos(df_analisis, bcg_data)
    with tab4:
        sub1, sub2 = st.tabs(["Combos (Cross-Selling)", "Pre-armado de Picadas"])
        with sub1:
            render_canastas(df_analisis)
        with sub2:
            render_picadas(df_temp)
    with tab5:
        render_fiestas(df_temp)
    with tab6:
        render_predicciones(df_temp)


main()
