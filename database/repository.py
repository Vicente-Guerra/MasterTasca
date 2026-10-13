"""
Repositorios para operaciones CRUD de productos y ventas.
"""
from typing import List, Optional
from datetime import datetime
from models.product import Product
from models.sale import Sale, SaleItem
from .connection import Database

class ProductRepository:
    def __init__(self, db: Optional[Database] = None):
        self.db = db or Database.get_instance()

    def get_all(self) -> List[Product]:
        """Obtiene la lista completa de productos ordenados por ID."""
        cursor = self.db.execute("SELECT id, name, category, price, stock FROM productos ORDER BY id ASC")
        rows = cursor.fetchall()
        return [
            Product(
                id=r["id"],
                name=r["name"],
                category=r["category"],
                price=float(r["price"]),
                stock=int(r["stock"])
            )
            for r in rows
        ]

    def get_by_id(self, product_id: int) -> Optional[Product]:
        cursor = self.db.execute("SELECT id, name, category, price, stock FROM productos WHERE id = ?", (product_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return Product(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            price=float(row["price"]),
            stock=int(row["stock"])
        )

    def create(self, name: str, category: str, price: float, stock: int) -> Product:
        with self.db.conn:
            cursor = self.db.execute(
                "INSERT INTO productos (name, category, price, stock) VALUES (?, ?, ?, ?)",
                (name, category, price, stock)
            )
            new_id = cursor.lastrowid
        return Product(id=new_id, name=name, category=category, price=price, stock=stock)

    def update_stock(self, product_id: int, quantity_to_deduct: int):
        with self.db.conn:
            self.db.execute(
                "UPDATE productos SET stock = stock - ? WHERE id = ?",
                (quantity_to_deduct, product_id)
            )

    def set_stock(self, product_id: int, new_stock: int) -> bool:
        """Establece la cantidad absoluta de stock para un producto."""
        with self.db.conn:
            cursor = self.db.execute(
                "UPDATE productos SET stock = ? WHERE id = ?",
                (new_stock, product_id)
            )
            return cursor.rowcount > 0

    def add_stock(self, product_id: int, additional_units: int) -> bool:
        """Suma unidades al stock existente de un producto (reposición)."""
        with self.db.conn:
            cursor = self.db.execute(
                "UPDATE productos SET stock = stock + ? WHERE id = ?",
                (additional_units, product_id)
            )
            return cursor.rowcount > 0

    def update_product(self, product_id: int, name: str, category: str, price: float, stock: int) -> bool:
        """Actualiza los datos y stock de un producto existente."""
        with self.db.conn:
            cursor = self.db.execute(
                "UPDATE productos SET name = ?, category = ?, price = ?, stock = ? WHERE id = ?",
                (name, category, price, stock, product_id)
            )
            return cursor.rowcount > 0

    def delete(self, product_id: int) -> bool:
        """Elimina un producto por su ID."""
        with self.db.conn:
            cursor = self.db.execute("DELETE FROM productos WHERE id = ?", (product_id,))
            return cursor.rowcount > 0


class SalesRepository:
    def __init__(self, db: Optional[Database] = None):
        self.db = db or Database.get_instance()

    def get_next_ticket_code(self) -> str:
        cursor = self.db.execute("SELECT COUNT(*) AS total FROM ventas")
        total = cursor.fetchone()["total"]
        return f"TICK-{1001 + total}"

    def record_sale(self, sale: Sale) -> int:
        """Registra la venta y sus ítems de forma atómica en SQLite."""
        with self.db.conn:
            cursor = self.db.execute("""
                INSERT INTO ventas (ticket_code, date_str, time_str, items_summary, payment_method, subtotal, tax, total, items_count, reference)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                sale.ticket_code,
                sale.date_str,
                sale.time_str,
                sale.items_summary,
                sale.payment_method,
                sale.subtotal,
                sale.tax,
                sale.total,
                sale.items_count,
                sale.reference
            ))
            sale_id = cursor.lastrowid

            for item in sale.items:
                self.db.execute("""
                    INSERT INTO venta_detalles (sale_id, product_id, product_name, unit_price, quantity, subtotal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    sale_id,
                    item.product_id,
                    item.name,
                    item.price,
                    item.quantity,
                    item.total
                ))
            return sale_id

    def get_sales_for_today(self) -> List[Sale]:
        cursor = self.db.execute("""
            SELECT id, ticket_code, date_str, time_str, items_summary, payment_method, subtotal, tax, total, items_count, reference
            FROM ventas
            WHERE closed = 0
            ORDER BY id DESC
        """)
        rows = cursor.fetchall()

        sales = []
        for r in rows:
            sales.append(Sale(
                id=r["id"],
                ticket_code=r["ticket_code"],
                date_str=r["date_str"],
                time_str=r["time_str"],
                items_summary=r["items_summary"],
                payment_method=r["payment_method"],
                subtotal=float(r["subtotal"]),
                tax=float(r["tax"]),
                total=float(r["total"]),
                items_count=int(r["items_count"]),
                reference=r["reference"] if "reference" in r.keys() and r["reference"] else ""
            ))
        return sales

    def get_today_metrics(self) -> dict:
        cursor = self.db.execute("""
            SELECT 
                COALESCE(SUM(total), 0) AS total_sales,
                COALESCE(SUM(items_count), 0) AS total_items,
                COUNT(*) AS total_transactions
            FROM ventas
            WHERE closed = 0
        """)
        row = cursor.fetchone()

        total_sales = float(row["total_sales"])
        total_items = int(row["total_items"])
        total_trans = int(row["total_transactions"])
        avg_ticket = (total_sales / total_trans) if total_trans > 0 else 0.0

        return {
            "total_sales": total_sales,
            "total_items": total_items,
            "total_transactions": total_trans,
            "avg_ticket": avg_ticket
        }

    def get_products_sold_today(self) -> List[dict]:
        """Obtiene la lista de cada producto vendido hoy con su cantidad de unidades y subtotal."""
        cursor = self.db.execute("""
            SELECT 
                vd.product_name,
                SUM(vd.quantity) AS total_qty,
                SUM(vd.subtotal) AS total_amount
            FROM venta_detalles vd
            JOIN ventas v ON vd.sale_id = v.id
            WHERE v.closed = 0
            GROUP BY vd.product_name
            ORDER BY total_qty DESC, total_amount DESC
        """)
        rows = cursor.fetchall()
        return [
            {
                "product_name": r["product_name"],
                "total_qty": int(r["total_qty"]),
                "total_amount": float(r["total_amount"])
            }
            for r in rows
        ]

    def get_top_product_today(self) -> Optional[dict]:
        """Obtiene el producto con mayor cantidad de unidades vendidas hoy."""
        prods = self.get_products_sold_today()
        return prods[0] if prods else None

    def close_current_sales(self) -> int:
        """
        Marca todas las ventas abiertas actuales como cerradas (closed = 1)
        reseteando el control de ventas para un nuevo día.
        Retorna la cantidad de ventas cerradas.
        """
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.db.conn:
            cursor = self.db.execute("""
                UPDATE ventas
                SET closed = 1, closed_at = ?
                WHERE closed = 0
            """, (now_str,))
            return cursor.rowcount

