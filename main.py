"""
TascaMaster - Sistema de Punto de Venta (POS) e Inventario
Punto de entrada principal de la aplicación.
"""
import logging
import sys
from pathlib import Path

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, BOTH

from config import APP_NAME, APP_VERSION, ASSETS_DIR, WINDOW_SIZE

logger = logging.getLogger(__name__)

ICON_PATH: Path = ASSETS_DIR / "logo.ico"
from database.connection import Database
from ui.style import aplicar_tema_personalizado
from ui.components.sidebar import Sidebar
from ui.components.header import TopHeader
from ui.views.pos_view import PosView
from ui.views.inventory_view import InventoryView
from ui.views.sales_view import SalesView
from ui.views.settings_view import SettingsView

class TascaMasterApp(tb.Window):
    def __init__(self):
        super().__init__(
            title=f"{APP_NAME} - Sistema POS v{APP_VERSION}",
            size=WINDOW_SIZE
        )

        # Icono de la aplicación (ventana y barra de tareas)
        self._aplicar_icono()

        # Aplicar tema corporativo oscuro personalizado
        aplicar_tema_personalizado(self)

        # Inicializar base de datos SQLite
        self.db = Database.get_instance()

        # Configurar despachador de hilos seguro para notificaciones en Tkinter
        from services.currency_service import CurrencyService
        CurrencyService.get_instance().set_dispatcher(lambda func: self.after(0, func))

        # Construcción de la interfaz
        self._construir_layout()

        # Mostrar vista inicial (POS)
        self.mostrar_vista("pos")

        # Sincronizar automáticamente la tasa oficial desde DolarApi.com en segundo plano
        self._sincronizar_tasa_api_al_iniciar()

        # Manejo de cierre de ventana
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _aplicar_icono(self) -> None:
        """Asigna assets/logo.ico como icono de la ventana y de la barra de tareas.

        En Windows se usa iconbitmap (soporte nativo .ico); en Linux/macOS Tk
        no lee .ico, por lo que se convierte a PhotoImage vía Pillow y se
        aplica con iconphoto.
        """
        if not ICON_PATH.is_file():
            logger.warning("No se encontró el icono de la aplicación: %s", ICON_PATH)
            return

        try:
            if sys.platform == "win32":
                self.iconbitmap(str(ICON_PATH))
                return

            from PIL import Image, ImageTk

            with Image.open(ICON_PATH) as imagen:
                self._icono_app = ImageTk.PhotoImage(imagen)
            self.iconphoto(True, self._icono_app)
        except (tk.TclError, OSError) as exc:
            logger.error("No se pudo aplicar el icono %s: %s", ICON_PATH, exc)

    def _sincronizar_tasa_api_al_iniciar(self):
        """Consulta en segundo plano ve.dolarapi.com para actualizar exclusivamente la tasa oficial del BCV."""
        import queue
        import threading
        q = queue.Queue()

        def _hilo():
            from services.dolar_api import obtener_detalles_oficial_bcv
            try:
                detalles = obtener_detalles_oficial_bcv(timeout=8)
                if detalles and "promedio" in detalles and detalles["promedio"]:
                    tasa = float(detalles["promedio"])
                    if tasa > 0:
                        q.put((True, tasa))
            except Exception:
                pass

        threading.Thread(target=_hilo, daemon=True).start()

        def _verificar_inicio():
            try:
                exito, tasa = q.get_nowait()
                if exito and tasa:
                    from services.currency_service import CurrencyService
                    CurrencyService.get_instance().set_bcv_rate(tasa)
            except queue.Empty:
                if self.winfo_exists():
                    self.after(100, _verificar_inicio)

        self.after(100, _verificar_inicio)

    def _construir_layout(self):
        # 1. Barra Lateral (Sidebar)
        self.sidebar = Sidebar(self, on_navigate_callback=self.mostrar_vista)
        self.sidebar.pack(side=LEFT, fill="y")

        # 2. Contenedor Principal Derecho
        self.main_container = tb.Frame(self, style="AppBackground.TFrame")
        self.main_container.pack(side=RIGHT, expand=True, fill=BOTH)

        # 3. Header Superior
        self.header = TopHeader(self.main_container, initial_title="Punto de Venta")
        self.header.pack(fill="x")

        # 4. Área de contenido dinámico para las vistas
        self.content_frame = tb.Frame(self.main_container, style="AppBackground.TFrame", padding=20)
        self.content_frame.pack(expand=True, fill=BOTH)

        # 5. Inicializar Vistas
        self.pos_view = PosView(
            self.content_frame,
            on_sale_completed=self._on_sale_completed
        )
        self.inventory_view = InventoryView(
            self.content_frame,
            on_inventory_changed=self._on_inventory_changed
        )
        self.sales_view = SalesView(self.content_frame)
        self.settings_view = SettingsView(self.content_frame)

        self.vistas = {
            "pos": self.pos_view,
            "inventory": self.inventory_view,
            "sales": self.sales_view,
            "settings": self.settings_view
        }

    def mostrar_vista(self, nombre: str):
        """Alterna dinámicamente entre las vistas de la aplicación."""
        for vista in self.vistas.values():
            vista.pack_forget()

        self.sidebar.set_active(nombre)

        if nombre == "pos":
            self.header.set_title("Punto de Venta")
            self.pos_view.renderizar_grid_productos()
            self.pos_view.pack(expand=True, fill=BOTH)

        elif nombre == "inventory":
            self.header.set_title("Control de Inventario")
            self.inventory_view.actualizar_tabla_inventario()
            self.inventory_view.pack(expand=True, fill=BOTH)

        elif nombre == "sales":
            self.header.set_title("Control y Registro de Ventas")
            self.sales_view.actualizar_tabla_ventas()
            self.sales_view.pack(expand=True, fill=BOTH)

        elif nombre == "settings":
            self.header.set_title("Configuración del Sistema")
            self.settings_view.actualizar_ui()
            self.settings_view.pack(expand=True, fill=BOTH)

    def _on_sale_completed(self):
        """Callback ejecutado tras concretar una venta."""
        self.inventory_view.actualizar_tabla_inventario()
        self.sales_view.actualizar_tabla_ventas()

    def _on_inventory_changed(self):
        """Callback ejecutado tras añadir o modificar productos en inventario."""
        self.pos_view.renderizar_grid_productos()

    def _on_close(self):
        """Cierre seguro de la base de datos y la aplicación."""
        if hasattr(self, 'db') and self.db:
            self.db.close()
        self.destroy()

if __name__ == "__main__":
    app = TascaMasterApp()
    app.mainloop()