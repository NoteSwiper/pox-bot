from unittest.mock import AsyncMock, MagicMock

from poxbot.platforms.discord.extensions.scary_mode import ScaryModeCog
from poxbot.services.task import TaskManager


async def test_scary_mode_reset_uses_managed_task() -> None:
    bot = MagicMock()
    bot.tasks = TaskManager()
    bot.user.mention = '<@42>'
    message = MagicMock()
    message.author.bot = False
    message.mentions = [bot.user]
    message.content = "aren't you died"
    message.delete = AsyncMock()
    cog = ScaryModeCog(bot)
    cog._cooldown = MagicMock()
    cog._cooldown.get_bucket.return_value.update_rate_limit.return_value = None
    cog.scary_duration = 0

    await cog.on_message(message)

    (task,) = bot.tasks.tasks
    assert task.get_name() == 'scary-mode-reset'
    assert bot.constants.scary_mode is True
    await task
    assert bot.constants.scary_mode is False
    assert not bot.tasks.tasks
