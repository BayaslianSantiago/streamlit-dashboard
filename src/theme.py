"""Identidad visual Estancia San Francisco: simple, legible y operativa."""

from typing import Optional

import plotly.graph_objects as go
import streamlit as st

PALETA_ESTANCIA = {
    "bordo": "#7D1628",
    "bordo_oscuro": "#5A0F1D",
    "bordo_suave": "rgba(125, 22, 40, 0.10)",
    "dorado": "#D4A017",
    "dorado_suave": "rgba(212, 160, 23, 0.14)",
    "verde": "#2E7D32",
    "verde_suave": "rgba(46, 125, 50, 0.12)",
    "gris": "#667085",
    "fondo": "#F6F4F0",
    "borde": "#E6E1DA",
    "texto": "#1D2939",
}

HEATMAP_ESTANCIA = [
    [0.0, "#F6F4F0"],
    [0.35, "#F2D17B"],
    [0.7, "#B8432E"],
    [1.0, "#7D1628"],
]

ABC_COLORES = {
    "A (80% facturación)": "#7D1628",
    "B (15% facturación)": "#D4A017",
    "C (5% restante)": "#98A2B3",
}

PLOTLY_CONFIG = {"displayModeBar": False}


def aplicar_estilos_globales() -> None:
    """Inyecta CSS limpio con foco en legibilidad y aire visual."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.25rem;
            padding-bottom: 2.5rem;
            max-width: 1320px;
        }
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E6E1DA;
        }
        .sidebar-brand {
            background: #7D1628;
            border-bottom: 3px solid #D4A017;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-bottom: 1.1rem;
            color: #FFFFFF;
        }
        .sidebar-brand .brand-title {
            font-size: 1rem;
            font-weight: 700;
            margin: 0;
        }
        .sidebar-brand .brand-sub {
            font-size: 0.76rem;
            color: #F5E6C8;
            margin: 0.15rem 0 0 0;
        }

        /* Header compacto */
        .estancia-header {
            background: linear-gradient(90deg, #7D1628 0%, #5A0F1D 100%);
            border-bottom: 3px solid #D4A017;
            border-radius: 10px;
            padding: 0.9rem 1.35rem;
            margin-bottom: 1.1rem;
            color: #FFFFFF;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.5rem;
        }
        .estancia-header h1 {
            margin: 0;
            font-size: 1.3rem;
            font-weight: 700;
            color: #FFFFFF;
        }
        .estancia-badge {
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(212, 160, 23, 0.6);
            border-radius: 6px;
            padding: 0.3rem 0.75rem;
            font-size: 0.82rem;
            font-weight: 600;
        }

        /* Tarjetas KPI */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.9rem;
            margin-bottom: 1rem;
        }
        @media (max-width: 900px) {
            .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E6E1DA;
            border-top: 3px solid #7D1628;
            border-radius: 10px;
            padding: 0.95rem 1.1rem;
        }
        .kpi-card.gold { border-top-color: #D4A017; }
        .kpi-card.green { border-top-color: #2E7D32; }
        .kpi-card.slate { border-top-color: #667085; }
        .kpi-label {
            font-size: 0.73rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #667085;
            font-weight: 700;
            margin-bottom: 0.3rem;
        }
        .kpi-value {
            font-size: 1.55rem;
            font-weight: 700;
            color: #1D2939;
            line-height: 1.15;
        }
        .kpi-sub {
            font-size: 0.78rem;
            margin-top: 0.35rem;
            color: #667085;
        }
        .kpi-sub.pos { color: #2E7D32; font-weight: 600; }
        .kpi-sub.neg { color: #B42318; font-weight: 600; }

        /* Banner de decisión */
        .insight-banner {
            background: #FFFFFF;
            border: 1px solid #E6E1DA;
            border-left: 4px solid #D4A017;
            border-radius: 8px;
            padding: 0.7rem 1rem;
            margin-bottom: 1.1rem;
            font-size: 0.9rem;
            color: #1D2939;
        }
        .insight-banner strong { color: #7D1628; }

        /* Tabs limpias */
        div[data-testid="stTabs"] [role="tablist"] {
            gap: 0.35rem;
            background: #EAE5DD;
            padding: 0.3rem;
            border-radius: 10px;
            margin-bottom: 0.6rem;
        }
        div[data-testid="stTabs"] button[role="tab"] {
            border-radius: 7px;
            padding: 0.45rem 1rem;
            font-weight: 600;
            font-size: 0.88rem;
            color: #475467;
            border: none !important;
        }
        div[data-testid="stTabs"] button[aria-selected="true"] {
            background-color: #7D1628 !important;
            color: #FFFFFF !important;
        }

        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E6E1DA;
            border-left: 3px solid #7D1628;
            border-radius: 8px;
            padding: 0.7rem 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="brand-title">Estancia San Francisco</div>
            <div class="brand-sub">Tablero Operativo</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header(periodo: str, tickets: int) -> None:
    st.markdown(
        f"""
        <div class="estancia-header">
            <h1>Evaluación Operativa · {periodo}</h1>
            <div class="estancia-badge">{tickets:,} tickets analizados</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(cards: list[dict]) -> None:
    items_html = []
    for c in cards:
        tone = c.get("tone", "")
        sub_class = c.get("sub_class", "")
        sub = c.get("sub", "")
        items_html.append(
            f"<div class='kpi-card {tone}'>"
            f"<div class='kpi-label'>{c['label']}</div>"
            f"<div class='kpi-value'>{c['value']}</div>"
            f"<div class='kpi-sub {sub_class}'>{sub}</div>"
            f"</div>"
        )
    st.markdown(f"<div class='kpi-grid'>{''.join(items_html)}</div>", unsafe_allow_html=True)


def render_insight(texto_html: str) -> None:
    st.markdown(
        f"<div class='insight-banner'>{texto_html}</div>",
        unsafe_allow_html=True,
    )


def estilizar_figura(
    fig: go.Figure, height: int = 340, titulo: Optional[str] = None
) -> go.Figure:
    layout_kwargs = dict(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#1D2939", size=12),
        margin=dict(l=20, r=16, t=42 if titulo else 16, b=20),
        xaxis=dict(gridcolor="#F0ECE6", zeroline=False),
        yaxis=dict(gridcolor="#F0ECE6", zeroline=False),
    )
    if titulo:
        layout_kwargs["title"] = dict(
            text=titulo, font=dict(size=14, color="#1D2939"), x=0.01
        )
    fig.update_layout(**layout_kwargs)
    return fig


def formato_moneda(valor: float) -> str:
    return f"${valor:,.0f}".replace(",", ".")
