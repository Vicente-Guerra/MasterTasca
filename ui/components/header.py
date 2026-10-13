"""
Componente TopHeader con Google Material Icons y Selector de Moneda (USD / Bs.).
"""
from datetime import datetime
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, X, Y
from ui.icons import get_icon_image
from ui.utils import abrir_modal_tasa_bcv
from services.currency_service import CurrencyService


def formatear_fecha_espanol(dt: datetime = None) -> str:
    """Retorna la fecha formateada en español (ej: 'Sábado, 10 de Octubre de 2026')."""
    if dt is None:
        dt = datetime.now()
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    meses = [
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]
    dia_nombre = dias[dt.weekday()]
    mes_nombre = meses[dt.month - 1]
    return f"{dia_nombre}, {dt.day} de {mes_nombre} de {dt.year}"


class TopHeader(tb.Frame):
    def __init__(self, parent, initial_title="Punto de Venta", **kwargs):
        super().__init__(parent, bootstyle="dark", height=70, **kwargs)
        self.pack_propagate(False)

        self.currency_service = CurrencyService.get_instance()

        self.ico_calendar = get_icon_image("calendar", size=16, color="#adb5bd")
        self.ico_user = get_icon_image("user", size=18, color="#f8f9fa")
        self.ico_exchange = get_icon_image("exchange", size=14, color="#0dcaf0")

        # Título de la vista
        self.lbl_view_title = tb.Label(
            self,
            text=initial_title,
            font=("Inter", 14, "bold"),
            bootstyle="inverse-dark"
        )
        self.lbl_view_title.pack(side=LEFT, padx=25)

        # Panel de Usuario y Fecha (a la derecha)
        user_panel = tb.Frame(self, bootstyle="dark")
        user_panel.pack(side=RIGHT, padx=25)

        # Selector de Moneda y Tasa de Cambio (entre título y usuario)
        currency_panel = tb.Frame(self, bootstyle="dark")
        currency_panel.pack(side=RIGHT, padx=(0, 20))

        tb.Label(
            currency_panel,
            text="Moneda:",
            font=("Inter", 9, "bold"),
            foreground="#adb5bd",
            bootstyle="inverse-dark"
        ).pack(side=LEFT, padx=(0, 6))

        # Selector USD / VES
        btn_curr_group = tb.Frame(currency_panel, bootstyle="dark")
        btn_curr_group.pack(side=LEFT, padx=(0, 12))

        self.btn_usd = tb.Button(
            btn_curr_group,
            text="$ USD",
            width=6,
            command=lambda: self._cambiar_moneda("USD")
        )
        self.btn_usd.pack(side=LEFT, padx=1)

        self.btn_ves = tb.Button(
            btn_curr_group,
            text="Bs. VES",
            width=7,
            command=lambda: self._cambiar_moneda("VES")
        )
        self.btn_ves.pack(side=LEFT, padx=1)

        # Botón indicador de Tasa BCV (abre modal para editarla al hacer clic)
        self.btn_tasa = tb.Button(
            currency_panel,
            text=f" Tasa: {self.currency_service.bcv_rate:.2f} Bs/$",
            image=self.ico_exchange,
            compound=LEFT,
            bootstyle="info-outline",
            command=lambda: abrir_modal_tasa_bcv(self)
        )
        self.btn_tasa.pack(side=LEFT, padx=(4, 0))

        fecha_str = formatear_fecha_espanol()
        
        # Fecha con icono Google Material
        date_box = tb.Frame(user_panel, bootstyle="dark")
        date_box.pack(side=LEFT, padx=15)
        tb.Label(date_box, image=self.ico_calendar, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 5))
        self.lbl_fecha = tb.Label(date_box, text=fecha_str, font=("Inter", 9), foreground="#adb5bd", bootstyle="inverse-dark")
        self.lbl_fecha.pack(side=LEFT)

        # Usuario con icono Google Material
        user_box = tb.Frame(user_panel, bootstyle="dark")
        user_box.pack(side=LEFT)
        tb.Label(user_box, image=self.ico_user, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 6))
        tb.Label(user_box, text="Admin Tasca", font=("Inter", 10, "bold"), foreground="#f8f9fa", bootstyle="inverse-dark").pack(side=LEFT)

        # Suscribirse a cambios en moneda o tasa
        self.currency_service.subscribe(self._actualizar_moneda_ui)
        self._actualizar_moneda_ui()

    def _cambiar_moneda(self, moneda: str):
        self.currency_service.set_currency(moneda)

    def _actualizar_moneda_ui(self):
        is_ves = self.currency_service.is_ves
        self.btn_usd.configure(bootstyle="primary" if not is_ves else "secondary-outline")
        self.btn_ves.configure(bootstyle="primary" if is_ves else "secondary-outline")
        self.btn_tasa.configure(text=f" Tasa: {self.currency_service.bcv_rate:.2f} Bs/$")

    def set_title(self, title: str):
        self.lbl_view_title.configure(text=title)
