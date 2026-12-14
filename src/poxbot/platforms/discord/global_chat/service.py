from discord import Color, Embed, Forbidden, Message, NotFound

from poxbot.application import PoxBot
from poxbot.infrastructure.logger import get_logger
from poxbot.services.spam import AntiSpamManager

from .delivery import GlobalChatDelivery
from .moderation import GlobalChatModeration
from .utils import EmojiSpamTracker


class GlobalChatService:
    def __init__(self, bot: PoxBot):
        self.bot = bot

        self.logger = get_logger(
            __name__,
            prefix='GlobalChat',
            extension='global_chat',
            display_name='GlobalChatCog',
        )

        self.antispam_managers: dict[int, AntiSpamManager] = {}
        self.emoji_spam_tracker = EmojiSpamTracker()

        self.moderation = GlobalChatModeration(
            bot,
            self.logger,
        )
        self.delivery = GlobalChatDelivery(self)

    async def load(self) -> None:
        threat_data = await self.bot.resources.load_with_orjson_async(
            'global_chat_threats.json',
        )

        if not isinstance(threat_data, dict):
            raise ValueError(
                'Expected global_chat_threats.json to contain a JSON object',
            )

        self.moderation.load_catalog(threat_data)

    def record_counter(
        self,
        name: str,
        description: str,
        labels: dict[str, str],
    ) -> None:
        if self.bot.metrics:
            self.bot.metrics.increment_counter(
                name=name,
                description=description,
                amount=1,
                labels=labels,
            )

    async def handle_spam(self, message: Message) -> None:
        try:
            await message.delete()
        except Forbidden:
            self.bot.logger.warning(
                'Missing permissions to delete message'
                'in guild {message.guild.id if message.guild else "Unknown"}',
            )
        except NotFound:
            pass

        embed = Embed(
            description=f"⚠️ {message.author.mention}, don't spam!",
            color=Color.red(),
        )
        await message.channel.send(embed=embed, delete_after=5.0)
