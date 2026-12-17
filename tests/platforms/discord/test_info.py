from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from poxbot.core.cache import Cache, CacheManager
from poxbot.platforms.discord.extensions.info import DynamicInfoView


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
            data = await DynamicInfoView.get_stats_data(view, MagicMock())

    assert data['stats']['fields']['cached_values']['value'] == '3'
