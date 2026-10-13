"""
Configuración visual y temas de ttkbootstrap.
"""
import ttkbootstrap as tb
from ttkbootstrap.style import ThemeDefinition
from config import COLORS

def aplicar_tema_personalizado(ventana=None):
    """
    Configura y registra el tema corporativo oscuro Tasca Dark sin advertencias.
    """
    estilo = tb.Style()

    # Registrar definición del tema corporativo oscuro
    estilo.register_theme(
        ThemeDefinition(
            name="mi_corporativo_oscuro",
            mode="dark",
            colors=COLORS
        )
    )

    estilo.theme_use("mi_corporativo_oscuro")

    # Estilos específicos para la aplicación
    estilo.configure("TButton", font=("Inter", 10, "bold"))
    estilo.configure("TLabel", background=COLORS["bg"], foreground=COLORS["fg"])
    estilo.configure("Dark.TLabel", background=COLORS["dark"], foreground=COLORS["fg"])
    estilo.configure("InputBg.TLabel", background=COLORS["inputbg"], foreground=COLORS["fg"])

    # Estilos de Frames para evitar bootstyle='bg'
    estilo.configure("AppBackground.TFrame", background=COLORS["bg"])
    estilo.configure("DarkCard.TFrame", background=COLORS["inputbg"])
    estilo.configure("Sidebar.TFrame", background=COLORS["dark"])

    # Estilo de Treeview para listas e inventario
    estilo.configure(
        "Treeview",
        background=COLORS["inputbg"],
        fieldbackground=COLORS["inputbg"],
        foreground=COLORS["light"],
        rowheight=32,
        font=("Inter", 9)
    )
    estilo.configure(
        "Treeview.Heading",
        background=COLORS["dark"],
        foreground=COLORS["light"],
        font=("Inter", 9, "bold")
    )
    estilo.map("Treeview", background=[("selected", COLORS["primary"])])

    return estilo
