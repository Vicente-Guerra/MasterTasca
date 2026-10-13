"""
Servicio centralizado para la gestión de Configuraciones del Sistema (Impuestos y Categorías).
Persiste en SQLite (tabla 'configuraciones') y notifica cambios a la UI en tiempo real.
"""
import json
from typing import Callable, List, Optional
from database.connection import Database

DEFAULT_TAX_RATE = 0.10  # 10%
DEFAULT_CATEGORIES = ["Alcohol", "Snacks"]


class SettingsService:
    _instance: Optional["SettingsService"] = None

    def __init__(self, db: Optional[Database] = None):
        self.db = db or Database.get_instance()
        self._listeners: List[Callable[[], None]] = []

        # Cargar tasa de impuesto persistente
        raw_tax = self.db.get_setting("tax_rate", str(DEFAULT_TAX_RATE))
        try:
            self._tax_rate = float(raw_tax)
            if self._tax_rate < 0:
                self._tax_rate = DEFAULT_TAX_RATE
        except ValueError:
            self._tax_rate = DEFAULT_TAX_RATE

        # Cargar categorías persistentes
        raw_cats = self.db.get_setting("categorias", "")
        if raw_cats:
            try:
                parsed = json.loads(raw_cats)
                if isinstance(parsed, list) and parsed:
                    self._categories = [str(c).strip() for c in parsed if str(c).strip() and str(c).strip().lower() != "todos"]
                else:
                    self._categories = list(DEFAULT_CATEGORIES)
            except Exception:
                self._categories = list(DEFAULT_CATEGORIES)
        else:
            self._categories = list(DEFAULT_CATEGORIES)
            self._save_categories()

    @classmethod
    def get_instance(cls) -> "SettingsService":
        if cls._instance is None:
            cls._instance = SettingsService()
        return cls._instance

    def subscribe(self, callback: Callable[[], None]):
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[], None]):
        if callback in self._listeners:
            self._listeners.remove(callback)

    def _notify(self):
        for listener in list(self._listeners):
            try:
                listener()
            except Exception:
                pass

    @property
    def tax_rate(self) -> float:
        """Tasa en formato decimal (ej: 0.10 para 10%)."""
        return self._tax_rate

    @property
    def tax_percent(self) -> float:
        """Tasa en formato porcentaje (ej: 10.0 para 10%)."""
        return round(self._tax_rate * 100.0, 2)

    def set_tax_percent(self, percent: float):
        """Establece la tasa en porcentaje (ej: 16.0 para 16%) y persiste."""
        if percent < 0:
            raise ValueError("El porcentaje de impuesto no puede ser negativo.")
        self._tax_rate = round(percent / 100.0, 4)
        self.db.set_setting("tax_rate", str(self._tax_rate))
        self._notify()

    def get_categories(self, include_todos: bool = False) -> List[str]:
        """Retorna lista de categorías. Si include_todos es True, incluye 'Todos' al inicio."""
        cats = [c for c in self._categories if c.lower() != "todos"]
        if include_todos:
            return ["Todos"] + cats
        return list(cats)

    def add_category(self, name: str) -> bool:
        """Añade una nueva categoría si no existe ya."""
        clean_name = name.strip()
        if not clean_name or clean_name.lower() == "todos":
            return False
        for existing in self._categories:
            if existing.lower() == clean_name.lower():
                return False
        self._categories.append(clean_name)
        self._save_categories()
        self._notify()
        return True

    def delete_category(self, name: str) -> bool:
        """Elimina una categoría si existe."""
        clean_name = name.strip().lower()
        nueva_lista = [c for c in self._categories if c.lower() != clean_name]
        if len(nueva_lista) != len(self._categories):
            self._categories = nueva_lista
            self._save_categories()
            self._notify()
            return True
        return False

    def reset_defaults(self):
        """Restaura los valores por defecto de fábrica."""
        self._tax_rate = DEFAULT_TAX_RATE
        self.db.set_setting("tax_rate", str(DEFAULT_TAX_RATE))
        self._categories = list(DEFAULT_CATEGORIES)
        self._save_categories()
        self._notify()

    def _save_categories(self):
        self.db.set_setting("categorias", json.dumps(self._categories, ensure_ascii=False))
