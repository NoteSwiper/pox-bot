from poxbot.application import PoxBot

from ..global_chat.cog import GlobalChatCog
from ..global_chat.service import GlobalChatService
from ..global_chat.utils import (
    CENSORED_SERVER_NAME,
    CENSORED_USER_NAME,
    EmojiSpamTracker,
    _censor_display_name,
    _censor_server_name,
    _find_emojis,
    _is_emoji_spam,
    escape_broadcast_mentions,
)

__all__ = [
    'CENSORED_SERVER_NAME',
    'CENSORED_USER_NAME',
    'EmojiSpamTracker',
    'GlobalChatCog',
    '_censor_display_name',
    '_censor_server_name',
    '_find_emojis',
    '_is_emoji_spam',
    'escape_broadcast_mentions',
    'setup',
]


async def setup(bot: PoxBot) -> None:
    service = GlobalChatService(bot)
    await service.load()

    await bot.add_cog(GlobalChatCog(bot, service))
