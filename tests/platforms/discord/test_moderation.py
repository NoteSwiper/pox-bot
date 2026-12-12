import pytest

from poxbot.platforms.discord.extensions.moderation import ModerationCog


@pytest.mark.parametrize(
    ('user_id', 'expected'),
    [
        ('1565163247819292674', 1565163247819292674),
        ('<@1565163247819292674>', 1565163247819292674),
        ('<@!1565163247819292674>', 1565163247819292674),
        (' 1565163247819292674 ', 1565163247819292674),
    ],
)
def test_parse_user_target_accepts_discord_ids_and_mentions(
    user_id: str,
    expected: int,
):
    assert ModerationCog._parse_user_target(None, user_id) == expected


@pytest.mark.parametrize(
    'user_id',
    [
        '',
        'not-a-user-id',
        '1234567890123456',
        '123456789012345678901',
        '<@1234567890123456>',
        '-1565163247819292674',
    ],
)
def test_parse_user_target_rejects_invalid_ids(user_id: str):
    assert ModerationCog._parse_user_target(None, user_id) is None


def test_parse_user_target_requires_exactly_one_target():
    assert ModerationCog._parse_user_target(None, None) is None
