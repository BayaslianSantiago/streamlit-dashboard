"""Pre-armado y Plan de Producción de Picadas (promedios diarios reales)."""

from collections import Counter

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import (
    DIAS_ESPANOL,
    DIAS_ORDEN,
    ORDEN_TAMANO_PICADAS,
    PRODUCTOS_PICADAS,
)
from src.theme import (
    PALETA_ESTANCIA,
    PLOTLY_CONFIG,
    estilizar_figura,
    render_insight,
    render_kpi_row,
)


def _extraer_tipo_y_tamano(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out["tipo_picada"] = df_out["producto"].str.extract(
        r"TABLA (.+?) (CHICA|MEDIANA|GRANDE)"
    )[0]
    df_out["tamaño"] = df_out["producto"].str.extract(r"(CHICA|MEDIANA|GRANDE)")[0]
    return df_out


def render(df_temp: pd.DataFrame) -> None:
    df_pic = df_temp[df_temp["producto"].isin(PRODUCTOS_PICADAS)].copy()
    if df_pic.empty:
        st.info("No se encontraron datos de picadas en el historial.")
        return

    df_pic = _extraer_tipo_y_tamano(df_pic)
    dias_unicos = max(df_pic["fecha"].nunique(), 1)
    prom_dia_total = df_pic["cantidad"].sum() / dias_unicos
    dia_top = DIAS_ESPANOL[df_pic.groupby("dia_semana")["cantidad"].sum().idxmax()]
    hora_top = int(df_pic.groupby("hora_num")["cantidad"].sum().idxmax())
    tamano_top = df_pic.groupby("tamaño")["cantidad"].sum().idxmax()

    render_kpi_row(
        [
            {"label": "Promedio Diario", "value": f"{prom_dia_total:.1f} / día", "sub": f"{int(df_pic['cantidad'].sum()):,} históricas"},
            {"label": "Día Pico", "value": dia_top, "sub": "Reforzar pre-armado", "tone": "gold"},
            {"label": "Hora Pico", "value": f"{hora_top}:00 hs", "sub": f"Tener listas antes de las {hora_top - 1}:30", "tone": "green"},
            {"label": "Tamaño Líder", "value": tamano_top, "sub": "Priorizar en heladera", "tone": "slate"},
        ]
    )

    top3 = df_pic.groupby("producto")["cantidad"].sum().nlargest(3)
    top3_txt = " · ".join(f"{p.replace('TABLA ', '')} ({c / dias_unicos:.1f}/día)" for p, c in top3.items())
    render_insight(f"<strong>Nunca faltar (Top 3):</strong> {top3_txt}")

    col1, col2 = st.columns(2)
    with col1:
        prom_dia = (
            df_pic.groupby("dia_semana")["cantidad"].sum()
            / df_pic.groupby("dia_semana")["fecha"].nunique()
        ).reindex(DIAS_ORDEN).fillna(0)

        fig_d = go.Figure(
            data=[
                go.Bar(
                    x=[DIAS_ESPANOL[d][:3] for d in prom_dia.index],
                    y=prom_dia.values.round(1),
                    marker_color=PALETA_ESTANCIA["bordo"],
                    text=prom_dia.values.round(1),
                    textposition="outside",
                )
            ]
        )
        estilizar_figura(fig_d, height=320, titulo="Picadas Promedio por Día")
        fig_d.update_layout(yaxis_range=[0, max(prom_dia.max() * 1.18, 1)], showlegend=False)
        st.plotly_chart(fig_d, width="stretch", config=PLOTLY_CONFIG)

    with col2:
        vh = df_pic.groupby("hora_num")["cantidad"].sum().reset_index()
        vh["prom"] = vh["cantidad"] / dias_unicos
        fig_h = go.Figure(
            data=[
                go.Scatter(
                    x=vh["hora_num"],
                    y=vh["prom"],
                    mode="lines+markers",
                    line=dict(color=PALETA_ESTANCIA["dorado"], width=2.5),
                    marker=dict(size=7, color=PALETA_ESTANCIA["bordo"]),
                    fill="tozeroy",
                    fillcolor=PALETA_ESTANCIA["dorado_suave"],
                )
            ]
        )
        estilizar_figura(fig_h, height=320, titulo="Demanda Promedio por Hora")
        fig_h.update_layout(xaxis=dict(dtick=1), showlegend=False)
        st.plotly_chart(fig_h, width="stretch", config=PLOTLY_CONFIG)

    # Estimador rápido para un rango de fechas
    with st.expander("Calcular producción para un rango de fechas", expanded=False):
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            f_ini = st.date_input(
                "Desde", value=df_pic["fecha"].max() + pd.Timedelta(days=1), key="pic_ini"
            )
        with c2:
            f_fin = st.date_input(
                "Hasta",
                value=df_pic["fecha"].max() + pd.Timedelta(days=7),
                min_value=f_ini,
                key="pic_fin",
            )
        with c3:
            st.write("")
            calcular = st.button("Calcular lista", type="primary", key="pic_calc")

        if calcular:
            dias_rango = pd.date_range(pd.to_datetime(f_ini), pd.to_datetime(f_fin))
            cont_dias = Counter(d.day_name() for d in dias_rango)
            v_dp = df_pic.groupby(["dia_semana", "producto"])["cantidad"].sum().reset_index()
            d_sem = df_pic.groupby("dia_semana")["fecha"].nunique()

            filas = []
            for prod in PRODUCTOS_PICADAS:
                est = 0.0
                for dia, n_dias in cont_dias.items():
                    sub = v_dp[(v_dp["dia_semana"] == dia) & (v_dp["producto"] == prod)]
                    if not sub.empty and dia in d_sem.index:
                        est += (sub["cantidad"].values[0] / d_sem[dia]) * n_dias
                if round(est) > 0:
                    filas.append({"Picada": prod.replace("TABLA ", ""), "Estimadas": int(round(est))})

            if filas:
                df_est = pd.DataFrame(filas).sort_values("Estimadas", ascending=False)
                st.dataframe(df_est, width="stretch", hide_index=True)
            else:
                st.info("Sin datos suficientes para ese rango.")
