import pytest

from poxbot.shared.utils.embed import EmbedFactory


def test_embed_factory_uses_configured_hex_color():
    embed = EmbedFactory.create('#112233', title='Test')

    assert embed.color is not None
    assert embed.color.value == 0x112233
    assert embed.title == 'Test'


def test_embed_factory_rejects_explicit_color():
    with pytest.raises(ValueError, match='controls the embed color'):
        EmbedFactory.create('#112233', color=0xFFFFFF)
