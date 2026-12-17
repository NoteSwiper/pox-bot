from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PurchaseResult:
    user_id: int
    item_id: str
    item_name: str
    quantity: int
    total_price: int
    remaining_balance: int
