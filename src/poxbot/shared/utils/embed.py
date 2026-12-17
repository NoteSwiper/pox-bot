from typing import Any

from discord import Embed


class EmbedFactory:
    @staticmethod
    def create(embed_color: str, **kwargs: Any) -> Embed:
        if 'color' in kwargs:
            raise ValueError('EmbedFactory controls the embed color.')

        color = int(embed_color.removeprefix('#'), 16)
        return Embed(color=color, **kwargs)
