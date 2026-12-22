"""Tab 4: Buscador Detallado de producto individual."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import DIAS_ESPANOL, DIAS_ORDEN
from src.theme import PALETA_ESTANCIA, estilizar_figura, formato_moneda


def render(df_analisis: pd.DataFrame, bcg_data: pd.DataFrame) -> None:
    """Renderiza el buscador individual de productos con facturación y demanda."""
    st.markdown("### Buscador de Productos")
    st.caption("Analiza el comportamiento individual de cualquier producto")

    productos_disponibles = sorted(df_analisis["producto"].unique())
    producto_seleccionado = st.selectbox(
        "Selecciona un producto:",
        productos_disponibles,
        help="Elige un producto para ver su análisis completo",
    )

    if not producto_seleccionado:
        return

    df_producto = df_analisis[df_analisis["producto"] == producto_seleccionado].copy()
    info_bcg = bcg_data[bcg_data["producto"] == producto_seleccionado].iloc[0]

    st.markdown(f"#### {producto_seleccionado}")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Clase ABC", info_bcg["clase_abc"].split(" ")[0])
    with col2:
        st.metric("Facturación", formato_moneda(info_bcg["importe"]))
    with col3:
        st.metric("Tickets", f"{int(info_bcg['tickets']):,}")
    with col4:
        st.metric("Cantidad", f"{info_bcg['cantidad']:,.1f}")
    with col5:
        ranking = bcg_data["importe"].rank(ascending=False)[
            bcg_data["producto"] == producto_seleccionado
        ].values[0]
        st.metric("Ranking ($)", f"#{int(ranking)}")

    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Tickets por Día de la Semana")
        ventas_dia = (
            df_producto.groupby("dia_semana")["transaccion_id"].nunique().reset_index()
        )
        ventas_dia["dia_semana"] = ventas_dia["dia_semana"].map(DIAS_ESPANOL)
        dias_presentes = [
            DIAS_ESPANOL[d] for d in DIAS_ORDEN if d in df_producto["dia_semana"].unique()
        ]
        ventas_dia = ventas_dia.set_index("dia_semana").reindex(dias_presentes).fillna(0)

        fig_dias = go.Figure(
            data=[
                go.Bar(
                    x=ventas_dia.index,
                    y=ventas_dia["transaccion_id"].values,
                    marker_color=PALETA_ESTANCIA["bordo"],
                    text=ventas_dia["transaccion_id"].values.astype(int),
                    textposition="auto",
                )
            ]
        )
        estilizar_figura(fig_dias, height=340)
        fig_dias.update_layout(xaxis_title="Día", yaxis_title="Tickets", showlegend=False)
        st.plotly_chart(fig_dias, width="stretch")

    with col2:
        st.markdown("#### Tickets por Hora del Día")
        ventas_hora = (
            df_producto.groupby("hora_num")["transaccion_id"].nunique().reset_index()
        )

        fig_horas = go.Figure(
            data=[
                go.Scatter(
                    x=ventas_hora["hora_num"],
                    y=ventas_hora["transaccion_id"],
                    mode="lines+markers",
                    line=dict(color=PALETA_ESTANCIA["verde"], width=2.5),
                    marker=dict(size=7, color=PALETA_ESTANCIA["bordo"]),
                    fill="tozeroy",
                    fillcolor=PALETA_ESTANCIA["verde_suave"],
                )
            ]
        )
        estilizar_figura(fig_horas, height=340)
        fig_horas.update_layout(
            xaxis_title="Hora", yaxis_title="Tickets", showlegend=False, xaxis=dict(dtick=2)
        )
        st.plotly_chart(fig_horas, width="stretch")

    with st.expander("Ver Tendencia Diaria en el Tiempo", expanded=True):
        ventas_tiempo = df_producto.groupby("fecha")["importe"].sum().reset_index()
        fig_tendencia = go.Figure(
            data=[
                go.Scatter(
                    x=ventas_tiempo["fecha"],
                    y=ventas_tiempo["importe"],
                    mode="lines+markers",
                    line=dict(color=PALETA_ESTANCIA["dorado"], width=2),
                    marker=dict(size=5, color=PALETA_ESTANCIA["bordo"]),
                    fill="tozeroy",
                    fillcolor=PALETA_ESTANCIA["dorado_suave"],
                )
            ]
        )
        estilizar_figura(fig_tendencia, height=290)
        fig_tendencia.update_layout(
            xaxis_title="Fecha", yaxis_title="Facturación ($)", showlegend=False
        )
        st.plotly_chart(fig_tendencia, width="stretch")
