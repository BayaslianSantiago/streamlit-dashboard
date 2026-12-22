"""Tab 1: Resumen General — estado del negocio en 10 segundos."""

from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics import obtener_periodo_anterior
from src.config import DIAS_ESPANOL, DIAS_ORDEN
from src.data_loader import RUBRO_COLORES
from src.theme import (
    PALETA_ESTANCIA,
    PLOTLY_CONFIG,
    estilizar_figura,
    formato_moneda,
    render_insight,
    render_kpi_row,
)


def _agrupar(df: pd.DataFrame, col: str, metrica_modo: str) -> pd.Series:
    if metrica_modo == "Facturación ($)":
        return df.groupby(col)["importe"].sum()
    if metrica_modo == "Tickets (Clientes)":
        return df.groupby(col)["transaccion_id"].nunique()
    return df.groupby(col)["cantidad"].sum()


def _delta(actual: float, anterior: float) -> tuple[str, str]:
    if anterior <= 0:
        return "Sin período previo", ""
    cambio = ((actual - anterior) / anterior) * 100
    return f"{cambio:+.1f}% vs período ant.", ("pos" if cambio >= 0 else "neg")


def render(
    df_analisis: pd.DataFrame,
    df_temp: pd.DataFrame,
    mes_num_sel: Optional[int],
    anio_sel: Optional[int],
    titulo_periodo: str,
    metrica_modo: str,
) -> None:
    df_prev, _ = obtener_periodo_anterior(
        df_temp, df_analisis, mes_num_sel, anio_sel, titulo_periodo
    )

    fact = df_analisis["importe"].sum()
    tickets = df_analisis["transaccion_id"].nunique()
    tp = fact / tickets if tickets > 0 else 0.0
    items_t = len(df_analisis) / tickets if tickets > 0 else 0.0

    fact_p = df_prev["importe"].sum() if not df_prev.empty else 0.0
    tickets_p = df_prev["transaccion_id"].nunique() if not df_prev.empty else 0
    tp_p = fact_p / tickets_p if tickets_p > 0 else 0.0

    d_f, c_f = _delta(fact, fact_p)
    d_t, c_t = _delta(tickets, tickets_p)
    d_tp, c_tp = _delta(tp, tp_p)

    render_kpi_row(
        [
            {"label": "Facturación", "value": formato_moneda(fact), "sub": d_f, "sub_class": c_f},
            {"label": "Tickets", "value": f"{tickets:,}", "sub": d_t, "sub_class": c_t, "tone": "gold"},
            {"label": "Ticket Promedio", "value": formato_moneda(tp), "sub": d_tp, "sub_class": c_tp, "tone": "green"},
            {"label": "Ítems / Ticket", "value": f"{items_t:.1f}", "sub": f"{df_analisis['fecha'].nunique()} días activos", "tone": "slate"},
        ]
    )

    dia_top = df_analisis.groupby("dia_semana")["transaccion_id"].nunique().idxmax()
    hora_top = int(df_analisis.groupby("hora_num")["transaccion_id"].nunique().idxmax())
    rubro_top = df_analisis.groupby("rubro")["importe"].sum().idxmax()
    pct_rubro = df_analisis.groupby("rubro")["importe"].sum().max() / max(fact, 1) * 100

    render_insight(
        f"<strong>Qué mirar:</strong> Mayor movimiento los <strong>{DIAS_ESPANOL[dia_top]}</strong> "
        f"a las <strong>{hora_top}:00 hs</strong> · Rubro principal: <strong>{rubro_top}</strong> ({pct_rubro:.0f}% de los ingresos)."
    )

    col1, col2 = st.columns([1, 1.3])
    with col1:
        mix = (
            df_analisis.groupby("rubro")["importe"]
            .sum()
            .reset_index()
            .sort_values("importe", ascending=True)
        )
        mix["pct"] = mix["importe"] / max(mix["importe"].sum(), 1) * 100
        fig_r = go.Figure(
            data=[
                go.Bar(
                    y=mix["rubro"],
                    x=mix["pct"],
                    orientation="h",
                    marker_color=[RUBRO_COLORES.get(r, "#667085") for r in mix["rubro"]],
                    text=[f"{p:.0f}%" for p in mix["pct"]],
                    textposition="outside",
                )
            ]
        )
        estilizar_figura(fig_r, height=320, titulo="Facturación por Rubro (%)")
        fig_r.update_layout(xaxis_range=[0, max(mix["pct"].max() * 1.18, 10)], showlegend=False)
        st.plotly_chart(fig_r, width="stretch", config=PLOTLY_CONFIG)

    with col2:
        serie_dia = _agrupar(df_analisis, "dia_semana", metrica_modo).reindex(DIAS_ORDEN).fillna(0)
        textos = (
            [formato_moneda(v) for v in serie_dia.values]
            if metrica_modo == "Facturación ($)"
            else [f"{int(v):,}" for v in serie_dia.values]
        )
        fig_d = go.Figure(
            data=[
                go.Bar(
                    x=[DIAS_ESPANOL[d][:3] for d in serie_dia.index],
                    y=serie_dia.values,
                    marker_color=PALETA_ESTANCIA["bordo"],
                    text=textos,
                    textposition="outside",
                )
            ]
        )
        estilizar_figura(fig_d, height=320, titulo=f"{metrica_modo} por Día")
        fig_d.update_layout(yaxis_range=[0, max(serie_dia.max() * 1.15, 1)], showlegend=False)
        st.plotly_chart(fig_d, width="stretch", config=PLOTLY_CONFIG)

    serie_fecha = _agrupar(df_analisis, "fecha", metrica_modo).reset_index()
    serie_fecha.columns = ["fecha", "valor"]
    fig_e = go.Figure(
        data=[
            go.Scatter(
                x=serie_fecha["fecha"],
                y=serie_fecha["valor"],
                mode="lines",
                line=dict(color=PALETA_ESTANCIA["bordo"], width=2),
                fill="tozeroy",
                fillcolor=PALETA_ESTANCIA["bordo_suave"],
            )
        ]
    )
    prom = serie_fecha["valor"].mean()
    fig_e.add_hline(
        y=prom,
        line_dash="dash",
        line_color=PALETA_ESTANCIA["verde"],
        annotation_text=f"Prom: {formato_moneda(prom) if metrica_modo == 'Facturación ($)' else f'{prom:,.0f}'}",
        annotation_position="top right",
    )
    estilizar_figura(fig_e, height=250, titulo=f"Tendencia Diaria · {metrica_modo}")
    fig_e.update_layout(showlegend=False)
    st.plotly_chart(fig_e, width="stretch", config=PLOTLY_CONFIG)
