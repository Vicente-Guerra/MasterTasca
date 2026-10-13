"""
Componente Sidebar de navegación con Google Material Icons.
"""
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, BOTTOM, X, Y, W
from config import APP_NAME, COLORS
from ui.icons import get_icon_image
from ui.utils import abrir_modal_tasa_bcv
from services.currency_service import CurrencyService

class Sidebar(tb.Frame):
    def __init__(self, parent, on_navigate_callback, **kwargs):
        super().__init__(parent, bootstyle="dark", width=260, **kwargs)
        self.pack_propagate(False)
        self.on_navigate_callback = on_navigate_callback
        self.currency_service = CurrencyService.get_instance()

        # Cargar referencias persistentes de iconos
        self.ico_logo = get_icon_image("logo_bar", size=24, color="#0dcaf0")
        self.ico_pos = get_icon_image("pos", size=18, color="#ffffff")
        self.ico_inv = get_icon_image("inventory", size=18, color="#ffffff")
        self.ico_sales = get_icon_image("sales", size=18, color="#ffffff")
        self.ico_settings = get_icon_image("settings", size=18, color="#ffffff")
        self.ico_cash = get_icon_image("cash_register", size=14, color=COLORS["success"])
        self.ico_bcv = get_icon_image("exchange", size=14, color="#adb5bd")

        self._crear_encabezado()
        self._crear_menu()
        self._crear_pie()

    def _crear_encabezado(self):
        brand_frame = tb.Frame(self, bootstyle="dark")
        brand_frame.pack(fill=X, padx=15, pady=20)

        lbl_logo = tb.Label(brand_frame, image=self.ico_logo, bootstyle="inverse-dark")
        lbl_logo.pack(side=LEFT, padx=(0, 10))

        title_box = tb.Frame(brand_frame, bootstyle="dark")
        title_box.pack(side=LEFT)
        tb.Label(title_box, text=APP_NAME, font=("Inter", 12, "bold"), bootstyle="inverse-dark").pack(anchor=W)
        tb.Label(title_box, text="● Sistema", font=("Inter", 9), foreground=COLORS["success"]).pack(anchor=W)

        tb.Separator(self, bootstyle="secondary").pack(fill=X, padx=15, pady=5)

    def _crear_menu(self):
        nav_frame = tb.Frame(self, bootstyle="dark")
        nav_frame.pack(fill=X, padx=15, pady=10)

        tb.Label(
            nav_frame,
            text="MÓDULOS PRINCIPALES",
            font=("Inter", 8, "bold"),
            foreground="#adb5bd",
            bootstyle="inverse-dark"
        ).pack(anchor=W, pady=(0, 10))

        self.btn_pos = tb.Button(
            nav_frame,
            text=" Punto de Venta",
            image=self.ico_pos,
            compound=LEFT,
            bootstyle="primary",
            command=lambda: self.on_navigate_callback("pos")
        )
        self.btn_pos.pack(fill=X, pady=5, ipady=6)

        self.btn_inv = tb.Button(
            nav_frame,
            text=" Inventario",
            image=self.ico_inv,
            compound=LEFT,
            bootstyle="secondary",
            command=lambda: self.on_navigate_callback("inventory")
        )
        self.btn_inv.pack(fill=X, pady=5, ipady=6)

        self.btn_sales = tb.Button(
            nav_frame,
            text=" Control de Ventas",
            image=self.ico_sales,
            compound=LEFT,
            bootstyle="secondary",
            command=lambda: self.on_navigate_callback("sales")
        )
        self.btn_sales.pack(fill=X, pady=5, ipady=6)

        self.btn_settings = tb.Button(
            nav_frame,
            text=" Configuración",
            image=self.ico_settings,
            compound=LEFT,
            bootstyle="secondary",
            command=lambda: self.on_navigate_callback("settings")
        )
        self.btn_settings.pack(fill=X, pady=5, ipady=6)

    def _crear_pie(self):
        footer_frame = tb.Frame(self, bootstyle="dark")
        footer_frame.pack(side=BOTTOM, fill=X, padx=15, pady=20)
        tb.Separator(footer_frame, bootstyle="secondary").pack(fill=X, pady=(0, 10))

        f1 = tb.Frame(footer_frame, bootstyle="dark")
        f1.pack(fill=X, pady=3)
        tb.Label(f1, image=self.ico_cash, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 4))
        tb.Label(f1, text="Caja Activa:", font=("Inter", 9), foreground="#adb5bd", bootstyle="inverse-dark").pack(side=LEFT)
        tb.Label(f1, text="Abierta", font=("Inter", 9, "bold"), foreground=COLORS["success"], bootstyle="inverse-dark").pack(side=RIGHT)

        f2 = tb.Frame(footer_frame, bootstyle="dark", cursor="hand2")
        f2.pack(fill=X, pady=3)
        tb.Label(f2, image=self.ico_bcv, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 4))
        tb.Label(f2, text="Tasa BCV:", font=("Inter", 9), foreground="#adb5bd", bootstyle="inverse-dark").pack(side=LEFT)
        self.lbl_bcv_val = tb.Label(
            f2,
            text=f"{self.currency_service.bcv_rate:.2f} VES/$",
            font=("Inter", 9, "bold"),
            foreground="#f8f9fa",
            bootstyle="inverse-dark"
        )
        self.lbl_bcv_val.pack(side=RIGHT)

        # Hacer clic en la tasa para abrir el modal de edición
        for w in (f2, self.lbl_bcv_val):
            w.bind("<Button-1>", lambda event: abrir_modal_tasa_bcv(self))

        self.currency_service.subscribe(self._actualizar_bcv_ui)

    def _actualizar_bcv_ui(self):
        if hasattr(self, "lbl_bcv_val"):
            self.lbl_bcv_val.configure(text=f"{self.currency_service.bcv_rate:.2f} VES/$")

    def set_active(self, view_name: str):
        self.btn_pos.configure(bootstyle="secondary")
        self.btn_inv.configure(bootstyle="secondary")
        self.btn_sales.configure(bootstyle="secondary")
        self.btn_settings.configure(bootstyle="secondary")

        if view_name == "pos":
            self.btn_pos.configure(bootstyle="primary")
        elif view_name == "inventory":
            self.btn_inv.configure(bootstyle="primary")
        elif view_name == "sales":
            self.btn_sales.configure(bootstyle="primary")
        elif view_name == "settings":
            self.btn_settings.configure(bootstyle="primary")
