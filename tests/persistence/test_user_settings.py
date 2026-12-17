from poxbot.persistence.models.user_settings import SettingsData


def test_settings_data_normalizes_embed_color_and_bot_info_format():
    settings = SettingsData.from_dict(
        {
            'embed_color': 'A1B2C3',
            'bot_info_format': 'invalid',
        },
    )

    assert settings.embed_color == '#a1b2c3'
    assert settings.bot_info_format == 'components'
    assert settings.to_dict() == {
        'locale': 'en',
        'embed_color': '#a1b2c3',
        'bot_info_format': 'components',
    }


def test_settings_data_preserves_supported_bot_info_format():
    settings = SettingsData.from_dict({'bot_info_format': 'code_block'})

    assert settings.bot_info_format == 'code_block'
