from collections.abc import AsyncIterator
from unittest.mock import MagicMock

import pytest
from sqlalchemy import Integer, MetaData, Table, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from poxbot.features.economy.exceptions import (
    InsufficientInventoryError,
    ItemNotFoundError,
    ItemUnavailableError,
)
from poxbot.features.economy.service import EconomyService
from poxbot.persistence.database import EconomyDatabase
from poxbot.persistence.models.economy_orm import (
    EconomyInventory,
    EconomyItem,
    EconomyTransaction,
    EconomyUser,
)


@pytest.fixture
async def database() -> AsyncIterator[MagicMock]:
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    metadata = MetaData()
    for model in (EconomyUser, EconomyItem, EconomyInventory, EconomyTransaction):
        table = model.__table__
        assert isinstance(table, Table)
        table.to_metadata(metadata)
    # SQLite autoincrement requires an INTEGER primary key.
    metadata.tables['economy_transactions'].c.id.type = Integer()
    try:
        async with engine.begin() as connection:
            await connection.run_sync(metadata.create_all)
        database = MagicMock(spec=EconomyDatabase)
        database.async_session = async_sessionmaker(engine, expire_on_commit=False)
        async with database.async_session() as session, session.begin():
            session.add_all(
                [
                    EconomyUser(user_id=42, wallet=20, bank=100),
                    EconomyItem(id='item', name='Item', description='', price=50),
                ]
            )
        yield database
    finally:
        await engine.dispose()


@pytest.mark.parametrize('quantity', [1, 2])
async def test_sale_updates_inventory_wallet_and_history(
    database: MagicMock, quantity: int
) -> None:
    async with database.async_session() as session, session.begin():
        session.add(EconomyInventory(user_id=42, item_id='item', quantity=quantity))

    assert await EconomyService(database).sell(42, 'item') == 'Item'

    async with database.async_session() as session:
        user = await session.get(EconomyUser, 42)
        inventory = await session.get(EconomyInventory, (42, 'item'))
        transaction = await session.scalar(select(EconomyTransaction))
        assert user is not None
        assert user.wallet == 70
        assert user.bank == 100
        if quantity == 1:
            assert inventory is None
        else:
            assert inventory is not None
            assert inventory.quantity == 1
        assert transaction is not None
        assert (transaction.tx_type, transaction.amount) == ('sale', 50)
    database.invalidate_user.assert_called_once_with(42)


@pytest.mark.parametrize('quantity', [None, 0, -1])
async def test_sale_without_owned_stock_does_not_pay(
    database: MagicMock, quantity: int | None
) -> None:
    if quantity is not None:
        async with database.async_session() as session, session.begin():
            session.add(EconomyInventory(user_id=42, item_id='item', quantity=quantity))

    with pytest.raises(InsufficientInventoryError):
        await EconomyService(database).sell(42, 'item')

    async with database.async_session() as session:
        user = await session.get(EconomyUser, 42)
        assert user is not None
        assert user.wallet == 20
        assert await session.scalar(select(EconomyTransaction)) is None
    database.invalidate_user.assert_not_called()


@pytest.mark.parametrize('price', [None, 0, -10])
async def test_sale_rejects_unavailable_prices(
    database: MagicMock, price: int | None
) -> None:
    async with database.async_session() as session, session.begin():
        await session.execute(
            text('UPDATE economy_items SET price = :price WHERE id = :item_id'),
            {'price': price, 'item_id': 'item'},
        )

    with pytest.raises(ItemUnavailableError):
        await EconomyService(database).sell(42, 'item')


async def test_sale_rejects_unknown_item(database: MagicMock) -> None:
    with pytest.raises(ItemNotFoundError):
        await EconomyService(database).sell(42, 'missing')


async def test_sale_rolls_back_when_transaction_logging_fails(
    database: MagicMock,
) -> None:
    async with database.async_session() as session, session.begin():
        session.add(EconomyInventory(user_id=42, item_id='item', quantity=1))
        await session.execute(
            text(
                'CREATE TRIGGER reject_transaction BEFORE INSERT '
                'ON economy_transactions BEGIN '
                "SELECT RAISE(ABORT, 'logging failed'); END"
            )
        )

    with pytest.raises(IntegrityError, match='logging failed'):
        await EconomyService(database).sell(42, 'item')

    async with database.async_session() as session:
        user = await session.get(EconomyUser, 42)
        inventory = await session.get(EconomyInventory, (42, 'item'))
        assert user is not None
        assert user.wallet == 20
        assert inventory is not None
        assert inventory.quantity == 1
    database.invalidate_user.assert_not_called()
