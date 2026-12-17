import re
from dataclasses import dataclass, field
from typing import Any, Literal, cast

import orjson

BotInfoFormat = Literal['components', 'embed', 'code_block']

_BOT_INFO_FORMATS = {'components', 'embed', 'code_block'}
_HEX_COLOR_PATTERN = re.compile(r'#?[0-9A-Fa-f]{6}')


@dataclass
class SettingsData:
    _locale: str = field(default='en', repr=False)
    embed_color: str = '#aaaa00'
    bot_info_format: BotInfoFormat = 'components'

    def __post_init__(self):
        self.locale = self._locale
        self.embed_color = self.normalize_embed_color(self.embed_color)

        if self.bot_info_format not in _BOT_INFO_FORMATS:
            self.bot_info_format = 'components'

    @property
    def locale(self) -> str:
        return self._locale

    @locale.setter
    def locale(self, value):
        if isinstance(value, list):
            value = value[0] if value else 'en'
        elif not isinstance(value, str):
            value = 'en'

        self._locale = value

    def to_dict(self) -> dict[str, Any]:
        return {
            'locale': str(self.locale),
            'embed_color': self.embed_color,
            'bot_info_format': self.bot_info_format,
        }

    @staticmethod
    def normalize_embed_color(value: str) -> str:
        if not isinstance(value, str) or not _HEX_COLOR_PATTERN.fullmatch(value):
            return '#aaaa00'

        return f'#{value.removeprefix("#").lower()}'

    @staticmethod
    def is_valid_embed_color(value: str) -> bool:
        return isinstance(value, str) and bool(_HEX_COLOR_PATTERN.fullmatch(value))

    @classmethod
    def from_dict(cls, data: dict[str, Any] | str | bytes):
        if isinstance(data, (str, bytes)):
            parsed_data: dict[str, Any] = orjson.loads(data)
        else:
            parsed_data = cast(dict[str, Any], data)

        if 'locale' in parsed_data:
            parsed_data['_locale'] = parsed_data.pop('locale')

        filtered = {
            k: parsed_data[k] for k in cls.__dataclass_fields__ if k in parsed_data
        }

        return cls(**filtered)
