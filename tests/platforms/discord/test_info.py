from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Literal, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from poxbot.core.cache import Cache, CacheManager
from poxbot.persistence.models import SettingsData
from poxbot.platforms.discord.extensions.info import (
    DynamicInfoView,
    InfoCog,
    TextInfoView,
)


async def test_info_displays_all_cache_tiers(tmp_path: Path) -> None:
    manager = CacheManager()
    view = MagicMock()
    view.bot.database.settings.get_locale = AsyncMock(return_value='en')
    view.bot.statistics.bot_launch_datetime = None
    view.bot.statistics.handled_prefix_commands = 0
    view.bot.latency = 0.1
    with Cache() as memory, Cache(directory=tmp_path, max_memory_entries=1) as disk:
        manager.register(memory)
        manager.register(disk)
        memory.set('key', 'memory')
        disk.set('first', 'disk only')
        disk.set('second', 'memory and disk')

        with (
            patch('poxbot.platforms.discord.extensions.info.cache_manager', manager),
            patch('poxbot.platforms.discord.extensions.info.psutil.cpu_percent'),
            patch('poxbot.platforms.discord.extensions.info.psutil.virtual_memory'),
            patch('poxbot.platforms.discord.extensions.info.psutil.disk_usage'),
        ):
            data = await DynamicInfoView.get_stats_data(
                view.cog,
                view.bot,
                MagicMock(),
            )

    assert data['stats']['fields']['cached_values']['value'] == '3'


@pytest.mark.parametrize(
    ('bot_info_format', 'expected_key'),
    [
        ('embed', 'embed'),
        ('code_block', 'content'),
    ],
)
async def test_bot_info_uses_user_selected_format(
    bot_info_format: Literal['embed', 'code_block'],
    expected_key: str,
) -> None:
    bot = MagicMock()
    bot.get_locale = AsyncMock(return_value='en')
    bot.internal_translator.T.side_effect = lambda key, _locale, _params=None: key
    bot.database.settings.get_settings = AsyncMock(
        return_value=SettingsData(
            embed_color='#112233',
            bot_info_format=bot_info_format,
        ),
    )

    interaction = MagicMock()
    interaction.user.id = 123
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()

    cog = MagicMock()
    cog.bot = bot

    callback = cast(
        Callable[..., Awaitable[None]],
        InfoCog.retrieve_bot_information.callback,
    )
    await callback(cog, interaction)

    await_args = interaction.followup.send.await_args
    assert await_args is not None
    response = await_args.kwargs
    assert expected_key in response

    if bot_info_format == 'embed':
        assert response['embed'].color.value == 0x112233
    else:
        assert response['content'].startswith('```text\n')
        assert isinstance(response['view'], TextInfoView)
        assert len(response['view'].children) == 4
