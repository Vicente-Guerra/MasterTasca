from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime

@dataclass
class SaleItem:
    product_id: int
    name: str
    price: float
    quantity: int

    @property
    def total(self) -> float:
        return self.price * self.quantity

@dataclass
class Sale:
    id: Optional[int]
    ticket_code: str
    date_str: str
    time_str: str
    items_summary: str
    payment_method: str
    subtotal: float
    tax: float
    total: float
    items_count: int
    reference: str = ""
    items: List[SaleItem] = field(default_factory=list)

    @classmethod
    def create(cls, ticket_code: str, payment_method: str, items: List[SaleItem], tax_rate: float = 0.10, reference: str = "") -> "Sale":
        now = datetime.now()
        subtotal = sum(item.total for item in items)
        tax = subtotal * tax_rate
        total = subtotal + tax
        items_count = sum(item.quantity for item in items)
        items_summary = ", ".join([f"{item.quantity}x {item.name}" for item in items])

        return cls(
            id=None,
            ticket_code=ticket_code,
            date_str=now.strftime("%Y-%m-%d"),
            time_str=now.strftime("%H:%M:%S"),
            items_summary=items_summary,
            payment_method=payment_method,
            subtotal=subtotal,
            tax=tax,
            total=total,
            items_count=items_count,
            reference=reference,
            items=items
        )
