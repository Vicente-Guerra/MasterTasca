"""
Modelos de dominio del sistema.
"""
from .product import Product
from .sale import Sale, SaleItem

__all__ = ["Product", "Sale", "SaleItem"]
