from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from discord import NotFound, app_commands

from poxbot.application.bot import PoxBot
from poxbot.platforms.discord.extensions.metrics import OpenTelemetryMetrics
from poxbot.platforms.discord.extensions.roblox_api import RobloxAPICog


async def test_unknown_interaction_skips_reply():
    bot = MagicMock()
    interaction = MagicMock()
    error = NotFound(
        MagicMock(status=404), {'code': 10062, 'message': 'Unknown interaction'}
    )
    await PoxBot._on_tree_error(
        bot, interaction, app_commands.CommandInvokeError(interaction.command, error)
    )
    bot.get_locale.assert_not_called()
    bot.try_return_error.assert_not_called()
    bot.logger.warning.assert_called_once()


async def test_short_roblox_queries_skip_search():
    cog = MagicMock()
    cog._client.search_users = AsyncMock(return_value=[])
    for query in ('', 'a', ' ab ', ' abc '):
        await RobloxAPICog.roblox_username_autocomplete(cog, MagicMock(), query)
    cog._client.search_users.assert_awaited_once_with('abc', limit=25)


@pytest.mark.parametrize(('delay', 'level'), [(0.7, 'warning'), (3.5, 'error')])
async def test_lag_logging_preserves_peak(delay, level):
    bot = MagicMock()
    bot.is_closed.side_effect = [False, True]
    cog = OpenTelemetryMetrics(bot)
    with (
        patch(
            'poxbot.platforms.discord.extensions.metrics.perf_counter',
            side_effect=[0, delay],
        ),
        patch('asyncio.sleep', new_callable=AsyncMock),
    ):
        await cog._loop_lag_monitor()
    getattr(bot.logger, level).assert_called_once()
    assert cog._max_lag == pytest.approx(delay - 0.1)


async def test_slow_ban_check_respects_expiration():
    bot = MagicMock()
    entries = [
        MagicMock(value='42', expires_at=1),
        MagicMock(value='43', expires_at=None),
    ]
    bot.database.guild.get_moderation_entries = AsyncMock(return_value=entries)
    with patch('poxbot.application.bot.perf_counter', side_effect=[0, 0.3, 1, 1.01]):
        assert not await PoxBot.is_bot_banned(bot, 42)
        assert await PoxBot.is_bot_banned(bot, 43)
    bot.logger.warning.assert_called_once()
