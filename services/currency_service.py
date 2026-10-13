"""
Servicio centralizado para gestión de monedas (USD / Bolívares VES) y tasa de cambio BCV.
"""
import threading
from typing import Callable, List, Optional
try:
    from config import BCV_RATE
except ImportError:
    BCV_RATE = 36.50
from database.connection import Database


class CurrencyService:
    _instance: Optional["CurrencyService"] = None

    def __init__(self, db: Optional[Database] = None):
        self.db = db or Database.get_instance()
        self._listeners: List[Callable[[], None]] = []

        # Cargar valores iniciales desde la base de datos o defaults
        guardada_moneda = self.db.get_setting("moneda_activa", "USD")
        self._currency = guardada_moneda.upper() if guardada_moneda in ["USD", "VES"] else "USD"

        guardada_tasa = self.db.get_setting("tasa_bcv", str(BCV_RATE))
        try:
            self._bcv_rate = float(guardada_tasa)
            if self._bcv_rate <= 0:
                self._bcv_rate = BCV_RATE
        except ValueError:
            self._bcv_rate = BCV_RATE

    @classmethod
    def get_instance(cls) -> "CurrencyService":
        if cls._instance is None:
            cls._instance = CurrencyService()
        return cls._instance

    @property
    def currency(self) -> str:
        """Retorna la moneda activa: 'USD' o 'VES'."""
        return self._currency

    @property
    def is_ves(self) -> bool:
        return self._currency == "VES"

    @property
    def is_usd(self) -> bool:
        return self._currency == "USD"

    @property
    def symbol(self) -> str:
        return "Bs." if self._currency == "VES" else "$"

    @property
    def bcv_rate(self) -> float:
        return self._bcv_rate

    def set_currency(self, new_currency: str):
        """Establece la moneda activa ('USD' o 'VES') y notifica a los observadores."""
        curr = new_currency.strip().upper()
        if curr not in ["USD", "VES"]:
            raise ValueError(f"Moneda no soportada: {new_currency}")

        if self._currency != curr:
            self._currency = curr
            self.db.set_setting("moneda_activa", curr)
            self._notify()

    def set_bcv_rate(self, new_rate: float):
        """Actualiza la tasa de cambio BCV (VES/$) y notifica a los observadores."""
        if new_rate <= 0:
            raise ValueError("La tasa de cambio debe ser un número positivo mayor a cero.")

        self._bcv_rate = float(new_rate)
        self.db.set_setting("tasa_bcv", str(round(self._bcv_rate, 4)))
        self._notify()

    def actualizar_desde_api(
        self,
        async_call: bool = True,
        on_complete: Optional[Callable[[bool, Optional[float], str], None]] = None
    ):
        """
        Consulta ve.dolarapi.com para obtener exclusivamente la cotización oficial del BCV.

        Args:
            async_call: Si es True, realiza la petición en un hilo daemon secundario.
            on_complete: Callback opcional que recibe (exito: bool, tasa: float|None, mensaje: str).
        """
        def _tarea():
            from services.dolar_api import obtener_detalles_oficial_bcv
            detalles = obtener_detalles_oficial_bcv()
            if detalles and "promedio" in detalles and detalles["promedio"]:
                try:
                    nueva_tasa = float(detalles["promedio"])
                    if nueva_tasa > 0:
                        msg = f"Tasa Oficial BCV sincronizada: {nueva_tasa:.4f} Bs/$"
                        if on_complete:
                            on_complete(True, nueva_tasa, msg)
                        else:
                            self.set_bcv_rate(nueva_tasa)
                        return
                except Exception as e:
                    msg = f"Error al procesar la cotización oficial: {e}"
            else:
                msg = "No se pudo obtener la tasa oficial del BCV desde DolarApi.com."

            if on_complete:
                on_complete(False, None, msg)

        if async_call:
            threading.Thread(target=_tarea, daemon=True).start()
        else:
            _tarea()

    def format_amount(self, amount_usd: float, force_currency: Optional[str] = None) -> str:
        """
        Formatea un monto dado en dólares según la moneda activa (o una forzada).
        
        Args:
            amount_usd: Monto base en USD.
            force_currency: Si se especifica ('USD' o 'VES'), formatea en esa moneda.
        """
        target = force_currency.upper() if force_currency else self._currency
        if target == "VES":
            ves_amount = amount_usd * self._bcv_rate
            return f"Bs. {ves_amount:,.2f}"
        else:
            return f"${amount_usd:,.2f}"

    def format_reference(self, amount_usd: float) -> str:
        """
        Retorna la referencia en la moneda opuesta a la activa.
        Si la activa es USD, retorna 'Ref: Bs. XX.XX'.
        Si la activa es VES, retorna 'Ref: $XX.XX'.
        """
        if self._currency == "VES":
            return f"Ref: ${amount_usd:,.2f}"
        else:
            ves_val = amount_usd * self._bcv_rate
            return f"Ref: Bs. {ves_val:,.2f}"

    def convert_to_usd(self, amount: float, from_currency: str) -> float:
        """
        Convierte una cantidad dada en 'from_currency' ('USD' o 'VES') a dólares base (USD).
        """
        curr = from_currency.strip().upper()
        if curr == "VES":
            return round(amount / self._bcv_rate, 4)
        return round(amount, 4)

    def convert_from_usd(self, amount_usd: float, to_currency: str) -> float:
        """
        Convierte un monto base en dólares a la moneda destino.
        """
        curr = to_currency.strip().upper()
        if curr == "VES":
            return round(amount_usd * self._bcv_rate, 2)
        return round(amount_usd, 2)

    def subscribe(self, listener: Callable[[], None]):
        """Registra una función a ejecutar cuando la moneda o la tasa cambien."""
        if listener not in self._listeners:
            self._listeners.append(listener)

    def unsubscribe(self, listener: Callable[[], None]):
        """Elimina una función de la lista de observadores."""
        if listener in self._listeners:
            self._listeners.remove(listener)

    def set_dispatcher(self, dispatcher: Callable[[Callable], None]):
        """Permite que la UI registre un despachador para ejecutar notificaciones en el hilo principal de Tkinter."""
        self._dispatcher = dispatcher

    def _notify(self):
        """Notifica a todos los observadores registrados de forma segura."""
        def _ejecutar():
            for listener in list(self._listeners):
                try:
                    listener()
                except Exception as e:
                    print(f"[CurrencyService] Error notificando observador: {e}")

        if hasattr(self, "_dispatcher") and self._dispatcher and threading.current_thread() != threading.main_thread():
            try:
                self._dispatcher(_ejecutar)
                return
            except Exception:
                pass
        _ejecutar()
