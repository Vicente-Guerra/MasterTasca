"""
Gestor de Google Material Icons para la aplicación.
Carga y renderiza iconos vectoriales desde MaterialIcons-Regular.ttf.
"""
import ctypes
from pathlib import Path
from typing import Dict, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageTk
from config import FONTS_DIR

FONT_PATH = FONTS_DIR / "MaterialIcons-Regular.ttf"

# Mapeo de nombres legibles a códigos Unicode de Material Icons
ICONS: Dict[str, str] = {
    # Navegación y Marca
    "logo_bar": "\ue540",           # local_bar
    "pos": "\ue8cc",                # shopping_cart
    "inventory": "\ue179",          # inventory
    "sales": "\ue8e5",              # trending_up / analytics
    "cash_register": "\ue86c",      # check_circle / caja
    "exchange": "\ue227",           # attach_money / divisa
    
    # Header y Utilidades
    "calendar": "\ue878",           # event / calendar
    "user": "\ue853",               # account_circle
    "search": "\ue8b6",             # search
    
    # Acciones y Botones
    "add": "\ue145",                # add
    "delete": "\ue872",             # delete
    "clear": "\ue16c",              # delete_sweep
    "close": "\ue5cd",              # close
    "refresh": "\ue5d5",            # refresh
    "edit": "\ue3c9",               # edit / lápiz
    
    # Métodos de Pago
    "cash": "\ue227",               # attach_money / payments
    "card": "\ue870",               # credit_card
    "mobile_pay": "\ue32c",         # smartphone
    
    # Documentos y Métricas
    "receipt": "\ue8b0",            # receipt
    "bag": "\ue8cc",                # shopping_bag
    "chart": "\ue8e5",              # trending_up
    "excel": "\ue2c4",              # file_download
    "download": "\ue2c4",           # file_download
    "settings": "\ue8b8",           # settings / configuración
    "tune": "\ue429",               # tune / ajustes
    "percent": "\ueb58",            # percent / impuestos
    "label": "\ue892",              # label / categorías
    "star": "\ue838",               # star / estrella / más vendido
}

# Caché en memoria para reutilizar PhotoImages sin recrearlos
_image_cache: Dict[Tuple[str, int, str], ImageTk.PhotoImage] = {}

def registrar_fuente_sistema():
    """Registra la fuente TTF en Windows y Linux para que Tkinter y Pillow la reconozcan nativamente."""
    if not FONT_PATH.exists():
        return
    import sys
    if sys.platform.startswith("win"):
        try:
            # En Windows: Registrar con GDI AddFontResourceExW (0x10 = FR_PRIVATE)
            ctypes.windll.gdi32.AddFontResourceExW(str(FONT_PATH), 0x10, 0)
        except Exception:
            pass
    else:
        try:
            libfc = ctypes.CDLL("libfontconfig.so.1")
            libfc.FcConfigAppFontAddFile(None, str(FONT_PATH).encode("utf-8"))
        except Exception:
            pass

# Registrar fuente al importar el módulo
registrar_fuente_sistema()

def get_icon_image(icon_name: str, size: int = 18, color: str = "#ffffff") -> ImageTk.PhotoImage:
    """
    Genera un ImageTk.PhotoImage nítido y transparente para usar con compound='left'
    en botones o labels de Tkinter / ttkbootstrap.
    """
    cache_key = (icon_name, size, color)
    if cache_key in _image_cache:
        return _image_cache[cache_key]

    char = ICONS.get(icon_name, "\ue8cc")
    canvas_size = size + 4

    try:
        font = ImageFont.truetype(str(FONT_PATH), size)
        img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        bbox = font.getbbox(char)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        x = (canvas_size - w) // 2 - bbox[0]
        y = (canvas_size - h) // 2 - bbox[1]

        draw.text((x, y), char, font=font, fill=color)
        photo = ImageTk.PhotoImage(img)
        _image_cache[cache_key] = photo
        return photo
    except Exception:
        # Fallback si ocurre algún problema con Pillow
        img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
        photo = ImageTk.PhotoImage(img)
        _image_cache[cache_key] = photo
        return photo

def get_icon_char(icon_name: str) -> str:
    """Devuelve el carácter unicode correspondiente al icono."""
    return ICONS.get(icon_name, "")
