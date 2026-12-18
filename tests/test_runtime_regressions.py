from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest
from discord import NotFound, app_commands

from poxbot.application.bot import PoxBot
from poxbot.features.roblox.exceptions import RobloxRateLimitError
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
    cog._autocomplete_rate_limited_until = 0.0
    cog._client.search_users = AsyncMock(return_value=[])
    for query in ('', 'a', ' ab ', 'abc!', 'a' * 21, ' abc '):
        await RobloxAPICog.roblox_username_autocomplete(cog, MagicMock(), query)
    cog._client.search_users.assert_awaited_once_with('abc', limit=25)


async def test_roblox_autocomplete_rate_limit_cooldown():
    cog = MagicMock()
    cog._autocomplete_rate_limited_until = 0.0
    cog._client.search_users = AsyncMock(
        side_effect=RobloxRateLimitError(
            429,
            'rate limited',
            retry_after='2',
        ),
    )

    with patch(
        'poxbot.platforms.discord.extensions.roblox_api.monotonic',
        return_value=10.0,
    ):
        await RobloxAPICog.roblox_username_autocomplete(cog, MagicMock(), 'abc')
        await RobloxAPICog.roblox_username_autocomplete(cog, MagicMock(), 'abc')

    cog._client.search_users.assert_awaited_once_with('abc', limit=25)


async def test_roblox_autocomplete_filters_invalid_usernames():
    cog = MagicMock()
    cog._autocomplete_rate_limited_until = 0.0
    cog._client.search_users = AsyncMock(
        return_value=[
            SimpleNamespace(display_name='Valid', username='valid_name'),
            SimpleNamespace(display_name='Invalid', username='invalid-name'),
        ],
    )

    choices = await RobloxAPICog.roblox_username_autocomplete(
        cog,
        MagicMock(),
        'valid',
    )

    assert [choice.value for choice in choices] == ['valid_name']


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
    bot.database.guild.is_user_restricted = AsyncMock(
        side_effect=[False, True],
    )

    with patch(
        'poxbot.application.bot.perf_counter',
        side_effect=[0, 0.3, 1, 1.01],
    ):
        assert not await PoxBot.is_bot_banned(bot, 42)
        assert await PoxBot.is_bot_banned(bot, 43)

    bot.database.guild.is_user_restricted.assert_has_awaits(
        [
            call(42, item_scope=-2),
            call(43, item_scope=-2),
        ],
    )
    bot.logger.warning.assert_called_once()
