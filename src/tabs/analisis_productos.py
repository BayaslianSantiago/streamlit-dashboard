"""Tab 3: Surtido y Compras — qué priorizar en stock, reposición y vidriera."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import DIAS_ESPANOL, DIAS_ORDEN
from src.theme import (
    ABC_COLORES,
    PALETA_ESTANCIA,
    PLOTLY_CONFIG,
    estilizar_figura,
    formato_moneda,
    render_insight,
    render_kpi_row,
)


def render(df_analisis: pd.DataFrame, bcg_data: pd.DataFrame) -> None:
    col_f1, col_f2, col_f3 = st.columns([1.2, 1.2, 1])
    with col_f1:
        rubros = ["Todos los rubros"] + sorted(bcg_data["rubro"].unique().tolist())
        rubro_sel = st.selectbox("Rubro", rubros, key="surtido_rubro")
    with col_f2:
        clases = ["Todas (A, B y C)", "A (80% facturación)", "B (15% facturación)", "C (5% restante)"]
        clase_sel = st.selectbox("Clase ABC", clases, key="surtido_clase")
    with col_f3:
        orden_por = st.selectbox(
            "Ordenar por",
            ["Facturación ($)", "Tickets (Frecuencia)", "Crecimiento (%)"],
            key="surtido_orden",
        )

    df_f = bcg_data.copy()
    if rubro_sel != "Todos los rubros":
        df_f = df_f[df_f["rubro"] == rubro_sel]

    # KPIs ABC sobre el rubro seleccionado
    resumen = df_f.groupby("clase_abc").agg(n=("producto", "count"), imp=("importe", "sum"))
    cards = []
    for clase, label, tone in [
        ("A (80% facturación)", "Clase A · Prioridad Stock", ""),
        ("B (15% facturación)", "Clase B · Rotación Media", "gold"),
        ("C (5% restante)", "Clase C · Cola Larga", "slate"),
    ]:
        n = int(resumen.loc[clase, "n"]) if clase in resumen.index else 0
        imp = float(resumen.loc[clase, "imp"]) if clase in resumen.index else 0.0
        cards.append(
            {
                "label": label,
                "value": f"{n} SKUs",
                "sub": formato_moneda(imp),
                "tone": tone,
            }
        )
    cards.append(
        {
            "label": "Total Facturado (Filtro)",
            "value": formato_moneda(df_f["importe"].sum()),
            "sub": f"{len(df_f)} productos activos",
            "tone": "green",
        }
    )
    render_kpi_row(cards)

    if clase_sel != "Todas (A, B y C)":
        df_f = df_f[df_f["clase_abc"] == clase_sel]

    if df_f.empty:
        st.info("No hay productos con esa combinación de filtros.")
        return

    col_map = {
        "Facturación ($)": "importe",
        "Tickets (Frecuencia)": "tickets",
        "Crecimiento (%)": "tasa_crecimiento",
    }
    df_ord = df_f.sort_values(col_map[orden_por], ascending=False).reset_index(drop=True)

    top_1 = df_ord.iloc[0]
    render_insight(
        f"<strong>Producto #1 ({orden_por}):</strong> <strong>{top_1['producto']}</strong> "
        f"({top_1['rubro']}) — {formato_moneda(top_1['importe'])} en {int(top_1['tickets']):,} tickets "
        f"({top_1['participacion']:.1f}% del total)."
    )

    col_g, col_t = st.columns([1, 1.35])
    with col_g:
        top12 = df_ord.head(12).iloc[::-1]
        col_val = col_map[orden_por]
        fig = go.Figure(
            data=[
                go.Bar(
                    y=top12["producto"].str.slice(0, 26),
                    x=top12[col_val],
                    orientation="h",
                    marker_color=[
                        ABC_COLORES.get(c, PALETA_ESTANCIA["bordo"])
                        for c in top12["clase_abc"]
                    ],
                )
            ]
        )
        estilizar_figura(fig, height=420, titulo=f"Top 12 · {orden_por}")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)

    with col_t:
        tabla = df_ord.head(40)[
            ["producto", "rubro", "importe", "tickets", "participacion", "tasa_crecimiento", "clase_abc"]
        ].copy()
        tabla["clase_abc"] = tabla["clase_abc"].str[0]
        tabla.columns = ["Producto", "Rubro", "Facturación", "Tickets", "Part. %", "Crec. %", "ABC"]
        max_p = max(float(tabla["Part. %"].max()), 1.0)
        st.dataframe(
            tabla,
            width="stretch",
            hide_index=True,
            height=420,
            column_config={
                "Producto": st.column_config.TextColumn("Producto", width="medium"),
                "Rubro": st.column_config.TextColumn("Rubro", width="small"),
                "Facturación": st.column_config.NumberColumn("Facturación", format="$%,.0f"),
                "Tickets": st.column_config.NumberColumn("Tickets", format="%d"),
                "Part. %": st.column_config.ProgressColumn(
                    "Part. %", min_value=0.0, max_value=max_p, format="%.1f%%"
                ),
                "Crec. %": st.column_config.NumberColumn("Crec. %", format="%+.0f%%"),
                "ABC": st.column_config.TextColumn("ABC", width="small"),
            },
        )

    # Detalle puntual sin gastar una pestaña entera
    with st.expander("Consultar un producto puntual", expanded=False):
        prod_sel = st.selectbox(
            "Producto", sorted(df_analisis["producto"].unique()), key="surtido_lookup"
        )
        if prod_sel:
            df_p = df_analisis[df_analisis["producto"] == prod_sel]
            c1, c2 = st.columns(2)
            with c1:
                vd = (
                    df_p.groupby("dia_semana")["transaccion_id"]
                    .nunique()
                    .reindex(DIAS_ORDEN)
                    .fillna(0)
                )
                fig_d = go.Figure(
                    data=[
                        go.Bar(
                            x=[DIAS_ESPANOL[d][:3] for d in vd.index],
                            y=vd.values,
                            marker_color=PALETA_ESTANCIA["bordo"],
                        )
                    ]
                )
                estilizar_figura(fig_d, height=260, titulo="Tickets por Día")
                st.plotly_chart(fig_d, width="stretch", config=PLOTLY_CONFIG)
            with c2:
                vh = df_p.groupby("hora_num")["transaccion_id"].nunique().reset_index()
                fig_h = go.Figure(
                    data=[
                        go.Scatter(
                            x=vh["hora_num"],
                            y=vh["transaccion_id"],
                            mode="lines+markers",
                            line=dict(color=PALETA_ESTANCIA["verde"], width=2.5),
                        )
                    ]
                )
                estilizar_figura(fig_h, height=260, titulo="Tickets por Hora")
                fig_h.update_layout(xaxis=dict(dtick=2))
                st.plotly_chart(fig_h, width="stretch", config=PLOTLY_CONFIG)
