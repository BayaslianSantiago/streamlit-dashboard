"""Constantes y configuración global del dashboard."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL_DATA_PATH = BASE_DIR / "datos.csv"
LOCAL_PRODUCTS_PATH = BASE_DIR / "Productos.csv"

DATA_URL = (
    "https://raw.githubusercontent.com/BayaslianSantiago/"
    "streamlit-dashboard/refs/heads/main/datos.csv"
)
PRODUCTS_URL = (
    "https://raw.githubusercontent.com/BayaslianSantiago/"
    "streamlit-dashboard/refs/heads/main/Productos.csv"
)

MESES_ESPANOL = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}

DIAS_ESPANOL = {
    "Monday": "Lunes",
    "Tuesday": "Martes",
    "Wednesday": "Miércoles",
    "Thursday": "Jueves",
    "Friday": "Viernes",
    "Saturday": "Sábado",
    "Sunday": "Domingo",
}

DIAS_ORDEN = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

PRODUCTOS_EXCLUIR_CANASTAS = ["BAGUETTES CHICOS"]

PRODUCTOS_PICADAS = [
    "TABLA SAN FRANCISCO CHICA",
    "TABLA SAN FRANCISCO MEDIANA",
    "TABLA SAN FRANCISCO GRANDE",
    "TABLA CRIOLLA CHICA",
    "TABLA CRIOLLA MEDIANA",
    "TABLA CRIOLLA GRANDE",
    "TABLA ITALIANA CHICA",
    "TABLA ITALIANA MEDIANA",
    "TABLA ITALIANA GRANDE",
    "TABLA PAMPEANA CHICA",
    "TABLA PAMPEANA MEDIANA",
    "TABLA PAMPEANA GRANDE",
    "TABLA IBERICA CHICA",
    "TABLA IBERICA MEDIANA",
    "TABLA IBERICA GRANDE",
    "TABLA DE QUESOS CHICA",
    "TABLA DE QUESOS MEDIANA",
    "TABLA DE QUESOS GRANDE",
    "TABLA CHACARERA CHICA",
    "TABLA CHACARERA MEDIANA",
    "TABLA CHACARERA GRANDE",
    "TABLA TRADICIONAL CHICA",
    "TABLA TRADICIONAL MEDIANA",
    "TABLA TRADICIONAL GRANDE",
]

ORDEN_TAMANO_PICADAS = {"CHICA": 1, "MEDIANA": 2, "GRANDE": 3}

BCG_COLORES = {
    "⭐ Estrella": "#7D1628",
    "🐄 Vaca Lechera": "#2E7D32",
    "❓ Interrogante": "#D4A017",
    "🐕 Perro": "#8D99AE",
}
