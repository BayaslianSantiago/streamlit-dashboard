"""Tab 6: Predicción de Ventas para cualquier período (día, semana, mes o fiestas)."""

from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.data_loader import RUBRO_COLORES
from src.forecasting import predecir_periodo
from src.theme import (
    PALETA_ESTANCIA,
    PLOTLY_CONFIG,
    estilizar_figura,
    formato_moneda,
    render_insight,
    render_kpi_row,
)


def render(df_temp: pd.DataFrame) -> None:
    ultima_fecha = df_temp["fecha"].max()
    hoy_ref = max(date.today(), ultima_fecha + timedelta(days=1))

    col_p, col_d1, col_d2 = st.columns([1.4, 1, 1])
    with col_p:
        preset = st.selectbox(
            "Horizonte rápido",
            [
                "Próxima semana (7 días)",
                "Un día (Mañana)",
                "Próximas 2 semanas (14 días)",
                "Próximo mes (30 días)",
                "Vísperas Navidad (22–24 Dic)",
                "Vísperas Fin de Año (29–31 Dic)",
                "Rango personalizado",
            ],
            key="pred_preset",
        )

    if preset == "Un día (Mañana)":
        f_def_ini, f_def_fin = hoy_ref, hoy_ref
    elif preset == "Próxima semana (7 días)":
        f_def_ini, f_def_fin = hoy_ref, hoy_ref + timedelta(days=6)
    elif preset == "Próximas 2 semanas (14 días)":
        f_def_ini, f_def_fin = hoy_ref, hoy_ref + timedelta(days=13)
    elif preset == "Próximo mes (30 días)":
        f_def_ini, f_def_fin = hoy_ref, hoy_ref + timedelta(days=29)
    elif preset == "Vísperas Navidad (22–24 Dic)":
        anio = hoy_ref.year if hoy_ref <= date(hoy_ref.year, 12, 24) else hoy_ref.year + 1
        f_def_ini, f_def_fin = date(anio, 12, 22), date(anio, 12, 24)
    elif preset == "Vísperas Fin de Año (29–31 Dic)":
        anio = hoy_ref.year if hoy_ref <= date(hoy_ref.year, 12, 31) else hoy_ref.year + 1
        f_def_ini, f_def_fin = date(anio, 12, 29), date(anio, 12, 31)
    else:
        f_def_ini, f_def_fin = hoy_ref, hoy_ref + timedelta(days=6)

    with col_d1:
        f_ini = st.date_input("Desde", value=f_def_ini, key=f"pred_ini_{preset}")
    with col_d2:
        f_fin = st.date_input(
            "Hasta", value=max(f_def_fin, f_ini), min_value=f_ini, key=f"pred_fin_{preset}"
        )

    df_pred, df_rubros, df_productos, precision_pct = predecir_periodo(
        df_temp, f_ini, f_fin
    )

    total_fact = float(df_pred["Facturación Estimada"].sum())
    total_min = float(df_pred["Mínimo"].sum())
    total_max = float(df_pred["Máximo"].sum())
    total_tickets = int(df_pred["Tickets Estimados"].sum())
    tp_est = total_fact / max(total_tickets, 1)
    n_dias = len(df_pred)

    render_kpi_row(
        [
            {
                "label": f"Facturación Estimada ({n_dias}d)",
                "value": formato_moneda(total_fact),
                "sub": f"Rango: {formato_moneda(total_min)} – {formato_moneda(total_max)}",
            },
            {
                "label": "Tickets Esperados",
                "value": f"{total_tickets:,}",
                "sub": f"~{total_tickets / max(n_dias, 1):.0f} clientes / día",
                "tone": "gold",
            },
            {
                "label": "Ticket Promedio Est.",
                "value": formato_moneda(tp_est),
                "sub": "Basado en últimas 8 semanas",
                "tone": "green",
            },
            {
                "label": "Precisión del Modelo",
                "value": f"{precision_pct:.1f}%",
                "sub": "Validado sobre últimos 14 días",
                "tone": "slate",
            },
        ]
    )

    dia_pico = df_pred.loc[df_pred["Facturación Estimada"].idxmax()]
    render_insight(
        f"<strong>Día más fuerte del período:</strong> <strong>{dia_pico['Día']} "
        f"({dia_pico['Fecha'].strftime('%d/%m')})</strong> con {formato_moneda(dia_pico['Facturación Estimada'])} "
        f"y ~{int(dia_pico['Tickets Estimados'])} tickets estimados."
    )

    # Gráfico y tabla diaria
    col_g, col_t = st.columns([1.25, 1])
    with col_g:
        etiquetas_x = [
            f"{row['Día'][:3]} {row['Fecha'].strftime('%d/%m')}"
            for _, row in df_pred.iterrows()
        ]
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=etiquetas_x,
                y=df_pred["Facturación Estimada"],
                marker_color=PALETA_ESTANCIA["bordo"],
                name="Estimado",
                text=[formato_moneda(v) for v in df_pred["Facturación Estimada"]],
                textposition="outside" if n_dias <= 14 else "none",
            )
        )
        estilizar_figura(fig, height=340, titulo="Proyección Diaria de Facturación")
        fig.update_layout(
            yaxis_range=[0, max(df_pred["Facturación Estimada"].max() * 1.18, 1)],
            showlegend=False,
        )
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)

    with col_t:
        st.markdown("**Detalle por día**")
        st.dataframe(
            df_pred[["Fecha", "Día", "Facturación Estimada", "Tickets Estimados"]],
            width="stretch",
            hide_index=True,
            height=305,
            column_config={
                "Facturación Estimada": st.column_config.NumberColumn(
                    "Facturación Est.", format="$%,.0f"
                ),
                "Tickets Estimados": st.column_config.NumberColumn(
                    "Tickets", format="%d"
                ),
            },
        )

    # Desglose para compras: Rubro + Top Productos
    col_r, col_prod = st.columns([1, 1.35])
    with col_r:
        fig_r = go.Figure(
            data=[
                go.Bar(
                    y=df_rubros["Rubro"][::-1],
                    x=df_rubros["Facturación Estimada"][::-1],
                    orientation="h",
                    marker_color=[
                        RUBRO_COLORES.get(r, "#667085") for r in df_rubros["Rubro"][::-1]
                    ],
                    text=[
                        f"{p:.0f}%" for p in df_rubros["Participación (%)"][::-1]
                    ],
                    textposition="auto",
                )
            ]
        )
        estilizar_figura(fig_r, height=340, titulo="Estimación por Rubro (Compras)")
        fig_r.update_layout(showlegend=False)
        st.plotly_chart(fig_r, width="stretch", config=PLOTLY_CONFIG)

    with col_prod:
        st.markdown("**Top 15 Productos Esperados (para planificar stock)**")
        st.dataframe(
            df_productos,
            width="stretch",
            hide_index=True,
            height=305,
            column_config={
                "Facturación Estimada": st.column_config.NumberColumn(
                    "Facturación Est.", format="$%,.0f"
                ),
                "Cantidad Estimada": st.column_config.NumberColumn(
                    "Cant. Est. (kg/u.)", format="%.1f"
                ),
            },
        )
