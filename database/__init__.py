"""
Módulo de acceso a base de datos.
"""
from .connection import Database
from .repository import ProductRepository, SalesRepository

__all__ = ["Database", "ProductRepository", "SalesRepository"]
