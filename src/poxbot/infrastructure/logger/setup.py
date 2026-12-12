import asyncio
import logging
from contextlib import suppress
from logging import getLogger
from logging.handlers import QueueListener
from queue import Queue

from textual.widgets import RichLog

from ...config.schema import BotSettings
from .adapters import PrefixAdapter
from .handlers import (
    ContextQueueHandler,
    create_console_handler,
    create_file_handler,
    create_loki_handler,
)

_configured = False


_queue_handler: ContextQueueHandler | None = None
_queue_listener: QueueListener | None = None
_sink_handlers: tuple[logging.Handler, ...] = ()


def configure_logging(
    settings: BotSettings,
    *,
    log_widget: RichLog | None = None,
) -> None:
    global _configured  # ruff: ignore[global-statement]
    global _queue_handler, _queue_listener, _sink_handlers  # ruff: ignore[global-statement]

    logging.getLogger('urllib3').setLevel(logging.INFO)
    logging.getLogger('requests').setLevel(logging.INFO)
    logging.getLogger('logging_loki').setLevel(logging.INFO)
    logging.getLogger('discord').setLevel(logging.INFO)
    logging.getLogger('filelock').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)

    if _configured:
        return

    config = settings.logger
    level = getattr(logging, config.level.upper(), logging.INFO)

    root = getLogger()
    root.setLevel(level)

    for existing_handler in tuple(root.handlers):
        root.removeHandler(existing_handler)
        existing_handler.close()

    sinks: list[logging.Handler] = []

    if config.enabled:
        if config.console_logging.enabled:
            loop = (
                asyncio.get_running_loop()
                if log_widget is not None
                else None
            )

            sinks.append(
                create_console_handler(
                    level,
                    settings,
                    log_widget=log_widget,
                    loop=loop,
                ),
            )

        file_handler = create_file_handler(level, settings)
        if file_handler is not None:
            sinks.append(file_handler)

    loki_handler = create_loki_handler(level, settings)
    if loki_handler is not None:
        sinks.append(loki_handler)

    if not sinks:
        _configured = True
        return

    queue: Queue[logging.LogRecord] = Queue()

    queue_handler = ContextQueueHandler(queue)
    queue_handler.setLevel(level)

    listener = QueueListener(
        queue,
        *sinks,
        respect_handler_level=True,
    )

    root.addHandler(queue_handler)

    try:
        listener.start()
    except BaseException:
        root.removeHandler(queue_handler)
        queue_handler.close()

        for handler in sinks:
            handler.close()

        raise

    _queue_handler = queue_handler
    _queue_listener = listener
    _sink_handlers = tuple(sinks)
    _configured = True


def shutdown_logging() -> None:
    """Drain the logging queue and close all logging resources."""
    global _configured  # ruff: ignore[global-statement]
    global _queue_handler, _queue_listener, _sink_handlers  # ruff: ignore[global-statement]

    root = getLogger()

    queue_handler = _queue_handler
    listener = _queue_listener
    sink_handlers = _sink_handlers

    if queue_handler is not None:
        root.removeHandler(queue_handler)

    try:
        if listener is not None:
            listener.stop()
    finally:
        for handler in sink_handlers:
            with suppress(Exception):
                handler.flush()

            with suppress(Exception):
                handler.close()

        if queue_handler is not None:
            queue_handler.close()

        _queue_handler = None
        _queue_listener = None
        _sink_handlers = ()
        _configured = False


def get_logger(
    name: str,
    *,
    prefix: str | None = None,
    extension: str | None = None,
    display_name: str | None = None,
):
    extra = {
        'prefix': prefix,
        'extension': extension,
        'display_name': display_name,
    }
    return PrefixAdapter(getLogger(name), extra)
