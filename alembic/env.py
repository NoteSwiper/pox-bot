import asyncio
import os
from logging.config import fileConfig
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from poxbot.config.manager import ConfigManager
from poxbot.persistence.models import orm

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = orm.Base.metadata


async def load_database_url() -> str:
    load_dotenv()
    config_path = os.environ.get('POXBOT_CONFIG_PATH')

    settings = await ConfigManager.get_settings(
        path=Path(config_path) if config_path else None,
    )
    return settings.database_config.build_url()


def run_migrations_offline() -> None:
    url = asyncio.run(load_database_url())

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={'paramstyle': 'named'},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    url = await load_database_url()
    engine = create_async_engine(
        url,
        poolclass=pool.NullPool,
    )

    try:
        async with engine.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await engine.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
