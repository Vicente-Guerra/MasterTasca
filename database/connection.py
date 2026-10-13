"""
Módulo de conexión y gestión del esquema SQLite.
"""
import sqlite3
from typing import Optional
from config import DATABASE_PATH

class Database:
    _instance: Optional["Database"] = None

    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.init_schema()

    @classmethod
    def get_instance(cls, db_path=DATABASE_PATH) -> "Database":
        if cls._instance is None:
            cls._instance = Database(db_path)
        return cls._instance

    def init_schema(self):
        """Crea las tablas necesarias en caso de que no existan."""
        with self.conn:
            # Tabla de productos
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    price REAL NOT NULL,
                    stock INTEGER NOT NULL
                )
            """)
            
            # Tabla de ventas persistentes
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS ventas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_code TEXT NOT NULL UNIQUE,
                    date_str TEXT NOT NULL,
                    time_str TEXT NOT NULL,
                    items_summary TEXT NOT NULL,
                    payment_method TEXT NOT NULL,
                    subtotal REAL NOT NULL,
                    tax REAL NOT NULL,
                    total REAL NOT NULL,
                    items_count INTEGER NOT NULL,
                    reference TEXT DEFAULT '',
                    closed INTEGER DEFAULT 0,
                    closed_at TEXT DEFAULT ''
                )
            """)

            # Migración: Verificar si las columnas reference, closed y closed_at existen en ventas
            cursor = self.conn.execute("PRAGMA table_info(ventas)")
            columnas = [col["name"] for col in cursor.fetchall()]
            if "reference" not in columnas:
                self.conn.execute("ALTER TABLE ventas ADD COLUMN reference TEXT DEFAULT ''")
            if "closed" not in columnas:
                self.conn.execute("ALTER TABLE ventas ADD COLUMN closed INTEGER DEFAULT 0")
            if "closed_at" not in columnas:
                self.conn.execute("ALTER TABLE ventas ADD COLUMN closed_at TEXT DEFAULT ''")

            # Tabla de detalle de ventas
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS venta_detalles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sale_id INTEGER NOT NULL,
                    product_id INTEGER,
                    product_name TEXT NOT NULL,
                    unit_price REAL NOT NULL,
                    quantity INTEGER NOT NULL,
                    subtotal REAL NOT NULL,
                    FOREIGN KEY (sale_id) REFERENCES ventas(id) ON DELETE CASCADE
                )
            """)

            # Tabla de configuraciones globales del sistema (moneda, tasa BCV, etc.)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS configuraciones (
                    clave TEXT PRIMARY KEY,
                    valor TEXT NOT NULL
                )
            """)

    def execute(self, query: str, params: tuple = ()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor

    def get_setting(self, clave: str, default: str = "") -> str:
        """Obtiene un valor de configuración persistente por su clave."""
        try:
            cursor = self.execute("SELECT valor FROM configuraciones WHERE clave = ?", (clave,))
            row = cursor.fetchone()
            return row["valor"] if row else default
        except Exception:
            return default

    def set_setting(self, clave: str, valor: str):
        """Guarda o actualiza un valor de configuración persistente."""
        with self.conn:
            self.execute("""
                INSERT INTO configuraciones (clave, valor) VALUES (?, ?)
                ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor
            """, (clave, valor))

    def commit(self):
        self.conn.commit()

    def close(self):
        if self.conn:
            self.conn.close()
