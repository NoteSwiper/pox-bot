from typing import Any

from discord import DMChannel, GroupChannel, Guild
from discord.abc import GuildChannel
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from ...shared.abc.base_database import BaseDatabase
from ...shared.bases.base_orm_model import Base
from ...shared.enums.types import ObjectType, PlatformType
from ..models.orm.metrics import MetricsORM


class MetricsDatabase(BaseDatabase):
    async def on_load(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.logger.debug('Initialized tables')

    @staticmethod
    def _resolve_target(target: Any) -> tuple[ObjectType, str]:
        if isinstance(target, Guild):
            return ObjectType.GUILD, str(target.id)
        if isinstance(target, DMChannel):
            return ObjectType.DM, str(target.id)
        if isinstance(target, GroupChannel):
            return ObjectType.GROUP, str(target.id)
        if isinstance(target, GuildChannel) or (
            hasattr(target, 'guild') and target.guild
        ):
            return ObjectType.GUILD, str(target.guild.id)
        if isinstance(target, (int, str)):
            return ObjectType.UNKNOWN, str(target)

        target_id = getattr(target, 'id', 'unknown')
        return ObjectType.UNKNOWN, str(target_id)

    async def increment_interaction(self, target: Any, amount: int = 1) -> None:
        await self.increment_many({self._resolve_target(target): (0, amount)})

    async def increment_message(self, guild: Guild, amount: int = 1) -> None:
        await self.increment_message_by_id(guild.id, amount)

    async def increment_message_by_id(
        self, guild_id: str | int, amount: int = 1
    ) -> None:
        await self.increment_many({(ObjectType.GUILD, str(guild_id)): (amount, 0)})

    async def increment_many(
        self, counts: dict[tuple[ObjectType, str], tuple[int, int]]
    ) -> None:
        """Apply (messages, interactions) per target in a single transaction."""
        if not counts:
            return
        dialect = self.engine.dialect.name
        rows = [
            {
                'platform': PlatformType.DISCORD,
                'object_type': kind,
                'target_id': target,
                'message_count': messages,
                'interaction_count': interactions,
            }
            for (kind, target), (messages, interactions) in sorted(
                counts.items(), key=lambda item: (item[0][0].name, item[0][1])
            )
        ]
        table = MetricsORM.metadata.tables[MetricsORM.__tablename__]
        if dialect == 'mysql':
            insert = mysql_insert(table)
            statement = insert.on_duplicate_key_update(
                message_count=MetricsORM.message_count + insert.inserted.message_count,
                interaction_count=MetricsORM.interaction_count
                + insert.inserted.interaction_count,
            )
        else:
            factory = {'postgresql': pg_insert, 'sqlite': sqlite_insert}[dialect]
            upsert = factory(table)
            statement = upsert.on_conflict_do_update(
                index_elements=['platform', 'object_type', 'target_id'],
                set_={
                    'message_count': MetricsORM.message_count
                    + upsert.excluded.message_count,
                    'interaction_count': MetricsORM.interaction_count
                    + upsert.excluded.interaction_count,
                },
            )
        async with self.get_session() as session, session.begin():
            await session.execute(statement, rows)
