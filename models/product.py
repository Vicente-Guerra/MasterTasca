from dataclasses import dataclass
from typing import Optional

@dataclass
class Product:
    id: Optional[int]
    name: str
    category: str
    price: float
    stock: int

    @property
    def formatted_code(self) -> str:
        return f"#PROD-{self.id:03d}" if self.id is not None else "#PROD-NEW"

    @property
    def status_label(self) -> str:
        if self.stock > 10:
            return "Disponible"
        elif self.stock > 0:
            return "Stock Bajo"
        return "Agotado"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "stock": self.stock,
            "status": self.status_label
        }
