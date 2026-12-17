from sqlalchemy import select

from ...persistence.database.economy import EconomyDatabase
from ...persistence.models.economy_orm import (
    EconomyInventory,
    EconomyItem,
    EconomyTransaction,
    EconomyUser,
)
from .exceptions import (
    InsufficientBalanceError,
    InsufficientInventoryError,
    InvalidAmountError,
    ItemNotFoundError,
    ItemUnavailableError,
)
from .models import PurchaseResult


class EconomyService:
    def __init__(self, database: EconomyDatabase):
        self.database = database

    async def purchase(
        self,
        user_id: int,
        item_id: str,
        quantity: int = 1,
    ) -> PurchaseResult:
        if quantity <= 0:
            raise InvalidAmountError(quantity)

        async with self.database.async_session() as session, session.begin():
            item = await session.get(EconomyItem, item_id)

            if item is None:
                raise ItemNotFoundError(item_id)

            if item.price is None or item.price <= 0:
                raise ItemUnavailableError(item_id)

            total_price = item.price * quantity

            statement = (
                select(EconomyUser)
                .where(EconomyUser.user_id == user_id)
                .with_for_update()
            )

            user = await session.scalar(statement)

            if user is None or user.wallet < total_price:
                raise InsufficientBalanceError(user_id)

            user.wallet -= total_price

            inventory = await session.get(
                EconomyInventory,
                (user_id, item_id),
            )

            if inventory is None:
                session.add(
                    EconomyInventory(
                        user_id=user_id,
                        item_id=item_id,
                        quantity=quantity,
                    ),
                )
            else:
                inventory.quantity += quantity

            session.add(
                EconomyTransaction(
                    user_id=user_id,
                    tx_type='purchase',
                    amount=-total_price,
                    description=f'Bought {quantity}x {item.name}',
                ),
            )

            result = PurchaseResult(
                user_id=user_id,
                item_id=item_id,
                item_name=item.name,
                quantity=quantity,
                total_price=total_price,
                remaining_balance=user.wallet,
            )

        self.database.invalidate_user(user_id)

        return result

    async def sell(self, user_id: int, item_id: str) -> str:
        async with self.database.async_session() as session, session.begin():
            item = await session.get(EconomyItem, item_id)
            if item is None:
                raise ItemNotFoundError(item_id)
            if item.price is None or item.price <= 0:
                raise ItemUnavailableError(item_id)

            user = await session.scalar(
                select(EconomyUser)
                .where(EconomyUser.user_id == user_id)
                .with_for_update()
            )
            inventory = await session.scalar(
                select(EconomyInventory)
                .where(
                    EconomyInventory.user_id == user_id,
                    EconomyInventory.item_id == item_id,
                )
                .with_for_update()
            )
            if user is None or inventory is None or inventory.quantity <= 0:
                raise InsufficientInventoryError(item_id)

            inventory.quantity -= 1
            if inventory.quantity == 0:
                await session.delete(inventory)

            user.wallet += item.price
            session.add(
                EconomyTransaction(
                    user_id=user_id,
                    tx_type='sale',
                    amount=item.price,
                    description=f'Sold {item.name}',
                )
            )
            item_name = item.name

        self.database.invalidate_user(user_id)
        return item_name
