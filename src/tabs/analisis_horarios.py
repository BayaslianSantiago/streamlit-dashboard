"""Tab 2: Turnos y Mostrador — planificación de personal por demanda real."""

from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import DIAS_ESPANOL, DIAS_ORDEN
from src.theme import HEATMAP_ESTANCIA, PLOTLY_CONFIG, estilizar_figura, render_insight


def render(
    df_analisis: pd.DataFrame, mes_num_sel: Optional[int], metrica_modo: str
) -> None:
    dias_por_semana = df_analisis.groupby("dia_semana")["fecha"].nunique()

    tickets_mh = (
        df_analisis.groupby(["dia_semana", "media_hora"])["transaccion_id"]
        .nunique()
        .reset_index(name="tickets")
    )
    tickets_mh["t_prom"] = tickets_mh.apply(
        lambda r: r["tickets"] / max(dias_por_semana.get(r["dia_semana"], 1), 1),
        axis=1,
    )

    if metrica_modo == "Facturación ($)":
        agg = (
            df_analisis.groupby(["dia_semana", "media_hora"])["importe"]
            .sum()
            .reset_index(name="valor")
        )
        cbar_title = "$ / día"
    elif metrica_modo == "Tickets (Clientes)":
        agg = tickets_mh[["dia_semana", "media_hora", "tickets"]].rename(
            columns={"tickets": "valor"}
        )
        cbar_title = "Tickets / día"
    else:
        agg = (
            df_analisis.groupby(["dia_semana", "media_hora"])["cantidad"]
            .sum()
            .reset_index(name="valor")
        )
        cbar_title = "Cant. / día"

    agg["valor_prom"] = agg.apply(
        lambda r: r["valor"] / max(dias_por_semana.get(r["dia_semana"], 1), 1),
        axis=1,
    )

    if not tickets_mh.empty:
        pico = tickets_mh.loc[tickets_mh["t_prom"].idxmax()]
        valle = tickets_mh[tickets_mh["t_prom"] > 0].loc[
            tickets_mh[tickets_mh["t_prom"] > 0]["t_prom"].idxmin()
        ]
        hp = f"{int(pico['media_hora'])}:{('00' if pico['media_hora'] % 1 == 0 else '30')}"
        hv = f"{int(valle['media_hora'])}:{('00' if valle['media_hora'] % 1 == 0 else '30')}"
        render_insight(
            f"<strong>Decisión de turnos:</strong> Reforzar cortadora los <strong>{DIAS_ESPANOL[pico['dia_semana']]} {hp} hs</strong> "
            f"(~{pico['t_prom']:.0f} tickets/30m) · Aprovechar <strong>{DIAS_ESPANOL[valle['dia_semana']]} {hv} hs</strong> para reposición y limpieza."
        )

    matriz = agg.pivot(
        index="dia_semana", columns="media_hora", values="valor_prom"
    ).fillna(0)
    matriz = matriz.reindex([d for d in DIAS_ORDEN if d in matriz.index])
    matriz.index = [DIAS_ESPANOL[d] for d in matriz.index]

    etiquetas = [f"{int(h)}:{('00' if h % 1 == 0 else '30')}" for h in matriz.columns]
    textos = (
        (matriz.values / 1000).round(0).astype(int)
        if metrica_modo == "Facturación ($)"
        else matriz.values.round(1)
    )
    sufijo = "k" if metrica_modo == "Facturación ($)" else ""

    fig_hm = go.Figure(
        data=go.Heatmap(
            z=matriz.values,
            x=etiquetas,
            y=matriz.index,
            colorscale=HEATMAP_ESTANCIA,
            text=textos,
            texttemplate=f"%{{text}}{sufijo}",
            textfont={"size": 9},
            colorbar=dict(title=cbar_title),
        )
    )
    estilizar_figura(
        fig_hm, height=400, titulo=f"Demanda Promedio por Franja de 30 min · {metrica_modo}"
    )
    fig_hm.update_layout(xaxis=dict(tickangle=-45))
    st.plotly_chart(fig_hm, width="stretch", config=PLOTLY_CONFIG)

    col_p, col_v = st.columns(2)
    with col_p:
        top_f = tickets_mh.nlargest(6, "t_prom").copy()
        top_f["Día"] = top_f["dia_semana"].map(DIAS_ESPANOL)
        top_f["Franja"] = top_f["media_hora"].apply(
            lambda h: f"{int(h)}:{('00' if h % 1 == 0 else '30')}"
        )
        top_f["Tickets / 30m"] = top_f["t_prom"].round(1)
        st.markdown("**Cuándo reforzar mostrador**")
        st.dataframe(
            top_f[["Día", "Franja", "Tickets / 30m"]],
            width="stretch",
            hide_index=True,
        )

    with col_v:
        low_f = tickets_mh[tickets_mh["t_prom"] > 0].nsmallest(6, "t_prom").copy()
        low_f["Día"] = low_f["dia_semana"].map(DIAS_ESPANOL)
        low_f["Franja"] = low_f["media_hora"].apply(
            lambda h: f"{int(h)}:{('00' if h % 1 == 0 else '30')}"
        )
        low_f["Tickets / 30m"] = low_f["t_prom"].round(1)
        st.markdown("**Cuándo reponer / pre-armar**")
        st.dataframe(
            low_f[["Día", "Franja", "Tickets / 30m"]],
            width="stretch",
            hide_index=True,
        )
