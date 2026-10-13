"""
Configuraciones globales de la aplicación TascaMaster.
"""
import sys
from pathlib import Path

# Rutas del proyecto compatibles con desarrollo y ejecutables PyInstaller (.exe)
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    # Recursos empaquetados en el bundle (fuentes, temas, iconos)
    BASE_DIR = Path(sys._MEIPASS)
    # Carpeta donde reside el ejecutable .exe (para persistencia de la base de datos)
    APP_DIR = Path(sys.executable).resolve().parent
    DATABASE_PATH = APP_DIR / "tasca.db"
else:
    BASE_DIR = Path(__file__).resolve().parent
    APP_DIR = BASE_DIR
    DATABASE_PATH = BASE_DIR / "tasca.db"

ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"

# Información de la Aplicación
APP_NAME = "TascaMaster"
APP_SUBTITLE = "Sistema POS & Control de Inventario"
APP_VERSION = "2.4.0"
WINDOW_SIZE = (1280, 800)

# Parámetros Financieros y de Negocio
TAX_RATE = 0.10  # Fallback por defecto (gestionado dinámicamente vía SettingsService)
BCV_RATE = 36.50  # Fallback por defecto (gestionado dinámicamente vía CurrencyService)
CURRENCY_SYMBOL = "$"

# Categorías de productos por defecto
CATEGORIES = ["Todos", "Alcohol", "Snacks"]

def get_input_categories():
    """Retorna las categorías disponibles para registro de productos (excluye 'Todos')."""
    try:
        from services.settings_service import SettingsService
        return SettingsService.get_instance().get_categories(include_todos=False)
    except Exception:
        cats = [c for c in CATEGORIES if c.strip().lower() != "todos"]
        return cats if cats else ["General"]

def get_pos_categories():
    """Retorna las categorías para el catálogo del POS (incluye 'Todos')."""
    try:
        from services.settings_service import SettingsService
        return SettingsService.get_instance().get_categories(include_todos=True)
    except Exception:
        return list(CATEGORIES)

DEFAULT_CATEGORIES_FOR_INPUT = get_input_categories()

# Paleta de Colores Corporativos
COLORS = {
    "primary": "#0d6efd",     # Azul principal (Botones de acción / Cobrar)
    "secondary": "#6c757d",   # Gris secundario
    "success": "#198754",     # Verde éxito (Confirmaciones / Ventas)
    "info": "#0dcaf0",        # Celeste información
    "warning": "#ffc107",     # Amarillo advertencia (Alertas de stock bajo)
    "danger": "#dc3545",      # Rojo alerta (Eliminar / Agotado)
    "light": "#f8f9fa",       # Texto claro
    "dark": "#212529",        # Elementos oscuros
    "bg": "#222222",          # Fondo principal de la aplicación (Tasca Dark)
    "fg": "#f8f9fa",          # Color del texto general
    "selectbg": "#0d6efd",    # Fondo al seleccionar texto
    "selectfg": "#ffffff",    # Texto al seleccionar texto
    "border": "#373b3e",      # Bordes de tarjetas y contenedores
    "inputbg": "#2b3035",     # Fondo de la barra lateral, tarjetas e inputs
    "inputfg": "#ffffff",     # Texto dentro de campos de entrada
    "active": "#0d6efd"       # Elementos activos o seleccionados en navegación
}
