"""Pestañas del dashboard operativo de Estancia San Francisco."""

from src.tabs.analisis_canastas import render as render_canastas
from src.tabs.analisis_horarios import render as render_horarios
from src.tabs.analisis_picadas import render as render_picadas
from src.tabs.analisis_productos import render as render_productos
from src.tabs.fiestas_diciembre import render as render_fiestas
from src.tabs.predicciones import render as render_predicciones
from src.tabs.resumen_general import render as render_resumen

__all__ = [
    "render_resumen",
    "render_horarios",
    "render_productos",
    "render_canastas",
    "render_picadas",
    "render_fiestas",
    "render_predicciones",
]
