from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from poxbot.features.economy.exceptions import InsufficientInventoryError
from poxbot.features.economy.service import EconomyService
from poxbot.persistence.database import EconomyDatabase
from poxbot.platforms.discord.extensions.economy import EconomyCog


@pytest.fixture
def bot() -> MagicMock:
    bot = MagicMock()
    bot.database.economy = MagicMock(spec=EconomyDatabase)
    bot.get_locale = AsyncMock(return_value='en')
    bot.get_embed_color = AsyncMock(return_value='#aaaa00')
    bot.internal_translator.T.side_effect = lambda key, *_args: key
    return bot


@pytest.fixture
def cog(bot: MagicMock) -> EconomyCog:
    return EconomyCog(bot)


@pytest.fixture
def interaction() -> MagicMock:
    interaction = MagicMock()
    interaction.user.id = 42
    interaction.created_at = datetime.now(UTC)
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    return interaction


async def invoke_command(
    cog: EconomyCog,
    interaction: MagicMock,
    command_name: str,
    **kwargs: int | str,
) -> None:
    await getattr(EconomyCog, command_name).callback(cog, interaction, **kwargs)


@pytest.mark.parametrize(
    ('command_name', 'kwargs'),
    [
        ('balance', {}),
        ('deposit', {'amount': 10}),
        ('withdraw', {'amount': 10}),
        ('work', {}),
        ('list_items', {}),
        ('buy_items', {'item_id': 'item'}),
        ('sell_items', {'item_id': 'item'}),
        ('inventory', {}),
        ('daily', {}),
        ('history', {'limit': 5}),
    ],
)
async def test_commands_await_unavailable_database_response(
    bot: MagicMock,
    interaction: MagicMock,
    command_name: str,
    kwargs: dict[str, int | str],
) -> None:
    bot.database.economy = None
    cog = EconomyCog(bot)

    await invoke_command(cog, interaction, command_name, **kwargs)

    interaction.followup.send.assert_awaited_once()
    embed = interaction.followup.send.call_args.kwargs['embed']
    assert embed.title == 'error.embeds.database_not_available.title'


async def test_withdraw_moves_bank_funds_to_wallet(
    cog: EconomyCog, bot: MagicMock, interaction: MagicMock
) -> None:
    database = bot.database.economy
    user = SimpleNamespace(user_id=42, wallet=20, bank=100)
    database.get_user.return_value = user

    await invoke_command(cog, interaction, 'withdraw', amount=30)

    assert (user.wallet, user.bank) == (50, 70)
    database.save_user.assert_awaited_once_with(user)
    database.log_tx.assert_awaited_once_with(42, 'withdraw', 30, 'Withdrew from bank')
    bot.internal_translator.T.assert_any_call(
        'command.economy.withdraw.embeds.default.description', 'en', {'amount': 30}
    )


async def test_withdraw_reports_bank_limit(
    cog: EconomyCog, bot: MagicMock, interaction: MagicMock
) -> None:
    database = bot.database.economy
    database.get_user.return_value = SimpleNamespace(user_id=42, wallet=20, bank=100)

    await invoke_command(cog, interaction, 'withdraw', amount=101)

    database.save_user.assert_not_awaited()
    database.log_tx.assert_not_awaited()
    bot.internal_translator.T.assert_any_call(
        'error.embeds.too_high_value.description', 'en', {'max': 100}
    )


async def test_deposit_keeps_transfer_direction_and_formats_amount(
    cog: EconomyCog, bot: MagicMock, interaction: MagicMock
) -> None:
    database = bot.database.economy
    user = SimpleNamespace(user_id=42, wallet=100, bank=20)
    database.get_user.return_value = user

    await invoke_command(cog, interaction, 'deposit', amount=30)

    assert (user.wallet, user.bank) == (70, 50)
    database.save_user.assert_awaited_once_with(user)
    bot.internal_translator.T.assert_any_call(
        'command.economy.deposit.embeds.default.description', 'en', {'amount': 30}
    )


async def test_work_accepts_user_without_previous_work(
    cog: EconomyCog, bot: MagicMock, interaction: MagicMock
) -> None:
    database = bot.database.economy
    user = SimpleNamespace(user_id=42, wallet=0, last_work=None)
    database.get_user.return_value = user

    await invoke_command(cog, interaction, 'work')

    assert 50 <= user.wallet <= 300
    assert user.last_work is not None
    database.save_user.assert_awaited_once_with(user)


async def test_work_rounds_remaining_cooldown_up(
    cog: EconomyCog, bot: MagicMock, interaction: MagicMock
) -> None:
    database = bot.database.economy
    database.get_user.return_value = SimpleNamespace(
        user_id=42, wallet=0, last_work=1.5
    )

    with patch(
        'poxbot.platforms.discord.extensions.economy.time.time', return_value=3600
    ):
        await invoke_command(cog, interaction, 'work')

    database.save_user.assert_not_awaited()
    bot.internal_translator.T.assert_any_call(
        'command.economy.work.embeds.tired.description', 'en', {'rem': 1}
    )


async def test_history_formats_signed_amounts_once(
    cog: EconomyCog, bot: MagicMock, interaction: MagicMock
) -> None:
    bot.database.economy.get_history.return_value = [
        SimpleNamespace(tx_type='purchase', amount=-1000, timestamp=0, description=''),
        SimpleNamespace(tx_type='work', amount=50, timestamp=0, description=''),
    ]

    await invoke_command(cog, interaction, 'history', limit=5)

    embed = interaction.followup.send.call_args.kwargs['embed']
    assert [field.name for field in embed.fields] == [
        '[PURCHASE] -1,000',
        '[WORK] +50',
    ]


@pytest.mark.parametrize('owned', [True, False])
async def test_sell_reports_transaction_result(
    cog: EconomyCog, interaction: MagicMock, owned: bool
) -> None:
    service = MagicMock(spec=EconomyService)
    if owned:
        service.sell.return_value = 'Item'
    else:
        service.sell.side_effect = InsufficientInventoryError('item')
    cog.economy_service = service

    await invoke_command(cog, interaction, 'sell_items', item_id='item')

    service.sell.assert_awaited_once_with(42, 'item')
    embed = interaction.followup.send.call_args.kwargs['embed']
    state = 'sold' if owned else 'unable_to_sell'
    assert embed.title == f'command.economy.sell.embeds.{state}.title'
