import logging
from pathlib import Path

import pytest
from rich.logging import RichHandler

from poxbot.config.schema import BotSettings
from poxbot.infrastructure.logger.formatters import JSONFormatter, RichFormatter
from poxbot.infrastructure.logger.handlers import (
    create_console_handler,
    create_file_handler,
)


@pytest.mark.parametrize(
    ('output_format', 'handler_type', 'formatter_type'),
    [
        ('rich', RichHandler, RichFormatter),
        ('plain', logging.StreamHandler, logging.Formatter),
        ('json', logging.StreamHandler, JSONFormatter),
    ],
)
def test_create_console_handler_formats(
    output_format: str,
    handler_type: type[logging.Handler],
    formatter_type: type[logging.Formatter],
) -> None:
    settings = BotSettings.model_validate(
        {
            'logger': {
                'console_logging': {
                    'POXBOT_LOG_CONSOLE_FORMAT': output_format,
                },
            },
        },
    )

    handler = create_console_handler(logging.INFO, settings)

    assert isinstance(handler, handler_type)
    assert type(handler.formatter) is formatter_type
    assert handler.level == logging.INFO

    handler.close()


@pytest.mark.parametrize(
    ('output_format', 'formatter_type'),
    [
        ('plain', logging.Formatter),
        ('json', JSONFormatter),
    ],
)
def test_create_file_handler_formats(
    tmp_path: Path,
    output_format: str,
    formatter_type: type[logging.Formatter],
) -> None:
    settings = BotSettings.model_validate(
        {
            'logger': {
                'file_logging': {
                    'enabled': True,
                    'directory': str(tmp_path),
                    'POXBOT_LOG_FILE_FORMAT': output_format,
                },
            },
        },
    )

    handler = create_file_handler(logging.INFO, settings)

    assert handler is not None
    assert type(handler.formatter) is formatter_type
    assert handler.level == logging.INFO

    handler.close()


def test_create_console_handler_configures_soft_wrap() -> None:
    settings = BotSettings.model_validate(
        {
            'logger': {
                'console_logging': {
                    'POXBOT_LOG_CONSOLE_FORMAT': 'rich',
                    'POXBOT_LOG_CONSOLE_SOFT_WRAP': True,
                },
            },
        },
    )

    handler = create_console_handler(logging.INFO, settings)

    assert isinstance(handler, RichHandler)
    assert handler.console.soft_wrap is True

    handler.close()
