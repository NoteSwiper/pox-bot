import asyncio
from unittest.mock import AsyncMock, Mock, create_autospec

import discord
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from poxbot.application import PoxBot
from poxbot.core.cache import Cache
from poxbot.persistence.database.metrics import MetricsDatabase, MetricsORM
from poxbot.services.counter import CounterManager
from poxbot.shared.enums import ObjectType


def test_cache_edges():
    with Cache() as cache:
        cache.set(0, 0, ttl=0)
        cache.set(1, 1)
        cache.set(2, 2, priority=5)
        cache.set(3, 3, ttl=0)
        rear = cache.get_rear()
        front = cache.get_front()
        assert rear is not None
        assert rear['priority'] == 5
        assert front is not None
        assert front['value'] == 1
        assert cache.get_count() == 2
        cache.get(1)
        front = cache.get_front()
        assert front is not None
        assert front['value'] == 2
        cache.clear()
        assert cache.get_rear() is None


async def test_batch():
    db = object.__new__(MetricsDatabase)
    db.engine = create_async_engine('sqlite+aiosqlite://')
    db.async_session = async_sessionmaker(db.engine)
    try:
        async with db.engine.begin() as conn:
            table = MetricsORM.metadata.tables[MetricsORM.__tablename__]
            await conn.run_sync(table.create)
        bot = create_autospec(PoxBot, instance=True)
        bot.database = Mock(metrics=db)
        manager = CounterManager(bot)
        guild = Mock(spec=discord.Guild, id=12)
        dm = Mock(spec=discord.DMChannel, id=13)
        manager.increment_guild(guild, 2)
        manager.increment_interaction(guild, 3)
        manager.increment_interaction(dm, 4)
        manager.increment_channel_message(dm, 5)
        manager.increment_interaction(14, 6)
        await manager.sync_to_database()
        await db.increment_message(guild, 7)
        await db.increment_interaction(guild, 8)
        async with db.get_session() as session:
            rows = await session.scalars(select(MetricsORM))
            assert {
                (r.object_type, r.target_id): (r.message_count, r.interaction_count)
                for r in rows
            } == {
                (ObjectType.GUILD, '12'): (9, 11),
                (ObjectType.DM, '13'): (5, 4),
                (ObjectType.UNKNOWN, '14'): (0, 6),
            }
    finally:
        await db.engine.dispose()


async def test_pending_events():
    db = AsyncMock()
    bot = create_autospec(PoxBot, instance=True)
    bot.database = Mock(metrics=db)
    manager = CounterManager(bot)
    manager.increment_interaction(9, 2)
    db.increment_many.side_effect = RuntimeError('offline')
    with pytest.raises(RuntimeError, match='offline'):
        await manager.sync_to_database()
    assert manager.get_interaction_count(9) == 2

    def write(counts):
        assert counts == {(ObjectType.UNKNOWN, '9'): (0, 2)}
        manager.increment_interaction(9)

    db.increment_many.side_effect = write
    await manager.sync_to_database()
    assert manager.get_interaction_count(9) == 1
    db.increment_many.reset_mock(side_effect=True)
    await asyncio.gather(manager.sync_to_database(), manager.sync_to_database())
    db.increment_many.assert_awaited_once()
