from dataclasses import dataclass

from poxbot.application import PoxBot

from ..service import GlobalChatService


@dataclass(slots=True)
class GlobalChatCommandContext:
    def __init__(self, bot: PoxBot, service: GlobalChatService) -> None:
        self.bot = bot
        self.service = service
