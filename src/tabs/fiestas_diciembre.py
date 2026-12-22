"""Tab 5: Fiestas de Diciembre (Vísperas de Navidad y Fin de Año)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.theme import (
    PALETA_ESTANCIA,
    PLOTLY_CONFIG,
    estilizar_figura,
    formato_moneda,
    render_insight,
    render_kpi_row,
)

DIAS_NAVIDAD = [22, 23, 24]
DIAS_FIN_ANIO = [29, 30, 31]


def _clasificar_dia(dia: int) -> str:
    if dia in DIAS_NAVIDAD:
        return "Vísperas Navidad (22-24)"
    if dia in DIAS_FIN_ANIO:
        return "Vísperas Fin de Año (29-31)"
    return "Diciembre Normal"


def render(df_temp: pd.DataFrame) -> None:
    df_dic = df_temp[df_temp["mes_num"] == 12].copy()
    if df_dic.empty:
        st.info("No hay datos registrados del mes de diciembre en el historial.")
        return

    anios_dic = sorted(df_dic["año"].unique(), reverse=True)
    if len(anios_dic) > 1:
        anio_sel = st.selectbox("Año", anios_dic, key="fiestas_anio")
        df_dic = df_dic[df_dic["año"] == anio_sel].copy()
    else:
        anio_sel = int(anios_dic[0])

    df_dic["bloque"] = df_dic["dia_mes"].apply(_clasificar_dia)
    df_nav = df_dic[df_dic["dia_mes"].isin(DIAS_NAVIDAD)]
    df_fin = df_dic[df_dic["dia_mes"].isin(DIAS_FIN_ANIO)]
    df_resto = df_temp[df_temp["mes_num"] != 12]

    fact_dic_dia = df_dic["importe"].sum() / max(df_dic["fecha"].nunique(), 1)
    fact_resto_dia = (
        df_resto["importe"].sum() / max(df_resto["fecha"].nunique(), 1)
        if not df_resto.empty
        else 0.0
    )
    delta_txt = (
        f"{((fact_dic_dia - fact_resto_dia) / fact_resto_dia * 100):+.0f}% vs resto del año"
        if fact_resto_dia > 0
        else ""
    )

    f_nav = df_nav["importe"].sum() / max(df_nav["fecha"].nunique(), 1) if not df_nav.empty else 0.0
    t_nav = df_nav["transaccion_id"].nunique() / max(df_nav["fecha"].nunique(), 1) if not df_nav.empty else 0.0
    f_fin = df_fin["importe"].sum() / max(df_fin["fecha"].nunique(), 1) if not df_fin.empty else 0.0
    t_fin = df_fin["transaccion_id"].nunique() / max(df_fin["fecha"].nunique(), 1) if not df_fin.empty else 0.0
    tp_dic = df_dic["importe"].sum() / max(df_dic["transaccion_id"].nunique(), 1)

    render_kpi_row(
        [
            {"label": f"Dic {anio_sel} / día", "value": formato_moneda(fact_dic_dia), "sub": delta_txt, "sub_class": "pos"},
            {"label": "Navidad (22-24)", "value": formato_moneda(f_nav) + "/día", "sub": f"{t_nav:.0f} tickets/día", "tone": "gold"},
            {"label": "Fin de Año (29-31)", "value": formato_moneda(f_fin) + "/día", "sub": f"{t_fin:.0f} tickets/día", "tone": "green"},
            {"label": "Ticket Promedio Dic", "value": formato_moneda(tp_dic), "sub": f"{df_dic['transaccion_id'].nunique():,} tickets en el mes", "tone": "slate"},
        ]
    )

    df_visp = df_dic[df_dic["dia_mes"].isin(DIAS_NAVIDAD + DIAS_FIN_ANIO)]
    if not df_visp.empty:
        h_pico = int(df_visp.groupby("hora_num")["transaccion_id"].nunique().idxmax())
        p_top = df_visp.groupby("producto")["importe"].sum().idxmax()
        render_insight(
            f"<strong>Preparación Fiestas:</strong> En vísperas el pico de mostrador es a las "
            f"<strong>{h_pico}:00 hs</strong>. Producto líder en facturación festiva: <strong>{p_top}</strong>."
        )

    color_map = {
        "Vísperas Navidad (22-24)": PALETA_ESTANCIA["bordo"],
        "Vísperas Fin de Año (29-31)": PALETA_ESTANCIA["dorado"],
        "Diciembre Normal": "#C8C2B8",
    }
    diario = (
        df_dic.groupby(["dia_mes", "bloque"])["importe"]
        .sum()
        .reset_index()
        .sort_values("dia_mes")
    )
    fig_dic = go.Figure(
        data=[
            go.Bar(
                x=diario["dia_mes"].astype(str) + " Dic",
                y=diario["importe"],
                marker_color=[color_map[b] for b in diario["bloque"]],
                hovertemplate="<b>%{x}</b><br>$%{y:,.0f}<extra></extra>",
            )
        ]
    )
    estilizar_figura(
        fig_dic,
        height=310,
        titulo=f"Facturación Diaria Diciembre {anio_sel} (Bordó: Navidad · Dorado: Fin de Año)",
    )
    fig_dic.update_layout(showlegend=False)
    st.plotly_chart(fig_dic, width="stretch", config=PLOTLY_CONFIG)

    col_izq, col_der = st.columns(2)
    with col_izq:
        horas_b = (
            df_dic.groupby(["bloque", "hora_num"])
            .agg(tickets=("transaccion_id", "nunique"), dias=("fecha", "nunique"))
            .reset_index()
        )
        horas_b["t_dia"] = horas_b["tickets"] / horas_b["dias"]
        fig_h = go.Figure()
        for bloque, color in color_map.items():
            sub = horas_b[horas_b["bloque"] == bloque].sort_values("hora_num")
            if not sub.empty:
                fig_h.add_trace(
                    go.Scatter(
                        x=sub["hora_num"],
                        y=sub["t_dia"],
                        mode="lines+markers",
                        name=bloque,
                        line=dict(color=color, width=2.5),
                    )
                )
        estilizar_figura(fig_h, height=330, titulo="Tickets promedio/hora en Vísperas vs Normal")
        fig_h.update_layout(
            xaxis=dict(dtick=1),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_h, width="stretch", config=PLOTLY_CONFIG)

    with col_der:
        if not df_visp.empty:
            top_v = (
                df_visp.groupby("producto")
                .agg(Facturación=("importe", "sum"), Tickets=("transaccion_id", "nunique"))
                .reset_index()
                .sort_values("Facturación", ascending=False)
                .head(12)
                .rename(columns={"producto": "Producto"})
            )
            st.markdown("**Top 12 Productos en Vísperas (22–24 y 29–31 Dic)**")
            st.dataframe(
                top_v,
                width="stretch",
                hide_index=True,
                height=300,
                column_config={
                    "Facturación": st.column_config.NumberColumn("Facturación", format="$%,.0f"),
                    "Tickets": st.column_config.NumberColumn("Tickets", format="%d"),
                },
            )
