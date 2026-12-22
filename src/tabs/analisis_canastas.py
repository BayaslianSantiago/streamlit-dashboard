"""Combos y Cross-Selling — qué sugerir y exhibir junto en mostrador."""

from collections import Counter
from itertools import combinations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import PRODUCTOS_EXCLUIR_CANASTAS
from src.theme import PALETA_ESTANCIA, PLOTLY_CONFIG, estilizar_figura, render_insight


def _calcular_pares(canastas: pd.DataFrame, canastas_mult: pd.DataFrame) -> pd.DataFrame:
    total_tickets = max(len(canastas), 1)
    freq_ind: Counter[str] = Counter()
    for prods in canastas["producto"]:
        for p in set(prods):
            freq_ind[p] += 1

    pares = [
        combo
        for productos in canastas_mult["producto"]
        if len(productos) >= 2
        for combo in combinations(sorted(set(productos)), 2)
    ]
    if not pares:
        return pd.DataFrame()

    filas = []
    for (p1, p2), freq in Counter(pares).most_common(60):
        p_a = freq_ind[p1] / total_tickets
        p_b = freq_ind[p2] / total_tickets
        lift = (freq / total_tickets) / (p_a * p_b) if (p_a * p_b) > 0 else 0.0
        filas.append(
            {
                "Producto 1": p1,
                "Producto 2": p2,
                "Tickets juntos": freq,
                "Afinidad (Lift)": round(lift, 2),
            }
        )
    return pd.DataFrame(filas)


def render(df_analisis: pd.DataFrame) -> None:
    productos_unicos = sorted(df_analisis["producto"].unique())
    defaults = [p for p in PRODUCTOS_EXCLUIR_CANASTAS if p in productos_unicos]

    col_a, col_b = st.columns([2, 1])
    with col_a:
        excluir = st.multiselect(
            "Excluir básicos/masivos:",
            options=productos_unicos,
            default=defaults,
            key="canastas_excluir",
        )
    with col_b:
        orden = st.radio(
            "Priorizar por:",
            ["Afinidad real (Lift)", "Frecuencia"],
            horizontal=True,
            key="canastas_orden",
        )

    df_f = df_analisis[~df_analisis["producto"].isin(excluir)]
    canastas = df_f.groupby("transaccion_id")["producto"].apply(list).reset_index()
    canastas_mult = canastas[canastas["producto"].apply(len) > 1]

    if canastas_mult.empty:
        st.info("No hay tickets con múltiples productos en el período.")
        return

    df_pares = _calcular_pares(canastas, canastas_mult)
    if df_pares.empty:
        st.info("No se encontraron combinaciones frecuentes.")
        return

    if orden == "Afinidad real (Lift)":
        df_ord = df_pares[df_pares["Tickets juntos"] >= 5].sort_values(
            "Afinidad (Lift)", ascending=False
        )
        if df_ord.empty:
            df_ord = df_pares.sort_values("Afinidad (Lift)", ascending=False)
    else:
        df_ord = df_pares.sort_values("Tickets juntos", ascending=False)

    top1 = df_ord.iloc[0]
    render_insight(
        f"<strong>Oportunidad de combo:</strong> <strong>{top1['Producto 1']}</strong> + "
        f"<strong>{top1['Producto 2']}</strong> ({int(top1['Tickets juntos'])} tickets juntos · "
        f"afinidad {top1['Afinidad (Lift)']}x)."
    )

    col_g, col_t = st.columns([1, 1.15])
    with col_g:
        top10 = df_ord.head(10).copy()
        top10["Combo"] = top10.apply(
            lambda r: f"{r['Producto 1'][:18]} + {r['Producto 2'][:18]}", axis=1
        )
        col_x = "Afinidad (Lift)" if orden == "Afinidad real (Lift)" else "Tickets juntos"
        fig = go.Figure(
            data=[
                go.Bar(
                    y=top10["Combo"][::-1],
                    x=top10[col_x][::-1],
                    orientation="h",
                    marker_color=PALETA_ESTANCIA["bordo"],
                    text=top10[col_x][::-1],
                    textposition="auto",
                )
            ]
        )
        estilizar_figura(fig, height=360, titulo=f"Top 10 Combos · {orden}")
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)

    with col_t:
        st.dataframe(df_ord.head(15), width="stretch", hide_index=True, height=360)

    with st.expander("¿Qué sugerir cuando un cliente pide un producto puntual?", expanded=False):
        prod_sel = st.selectbox(
            "Producto elegido",
            sorted(df_f["producto"].unique()),
            key="canasta_lookup",
        )
        pares_p = [
            otro
            for prods in canastas_mult["producto"]
            if prod_sel in prods and len(prods) >= 2
            for otro in set(prods)
            if otro != prod_sel
        ]
        if pares_p:
            total_con = sum(1 for p in canastas_mult["producto"] if prod_sel in p)
            df_c = pd.DataFrame(
                Counter(pares_p).most_common(8), columns=["Sugerir", "Tickets"]
            )
            df_c["% de veces"] = (df_c["Tickets"] / max(total_con, 1) * 100).round(1)
            st.dataframe(df_c, width="stretch", hide_index=True)
        else:
            st.info("Sin combinaciones suficientes para ese producto.")
