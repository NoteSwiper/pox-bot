from __future__ import annotations

import copy
import logging
from asyncio import AbstractEventLoop
from logging.handlers import QueueHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING, Any

import logging_loki
from rich.console import Console
from rich.logging import RichHandler

from ...config.schema import BotSettings
from .context import extension_var, request_id_var
from .filters import ExcludeConsoleFilter, SkipEmptyMessageFilter
from .formatters import JSONFormatter, RichFormatter

if TYPE_CHECKING:
    from textual.widgets import RichLog

console = Console()


class ContextQueueHandler(QueueHandler):
    """Queue log records without formatting them on the calling thread."""

    def prepare(self, record: logging.LogRecord) -> logging.LogRecord:
        # Avoids modifying the original record -_-
        prepared = copy.copy(record)

        if not hasattr(prepared, 'request_id'):
            prepared.request_id = request_id_var.get()

        if not hasattr(prepared, 'extension'):
            prepared.extension = extension_var.get()

        return prepared


class TextualRichHandler(RichHandler):
    """Render logs on the listener thread and update Textual on its event loop."""

    def __init__(
        self,
        log_widget: RichLog,
        console: Console,
        loop: AbstractEventLoop,
        **kwargs: Any,
    ) -> None:
        super().__init__(console=console, **kwargs)
        self.log_widget = log_widget
        self.loop = loop

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            message_renderable = self.render_message(record, message)

            renderables = self.render(
                record=record,
                traceback=None,
                message_renderable=message_renderable,
            )
            self.log_widget.write(renderables)
        except Exception:
            self.handleError(record)
            return

        try:
            self.loop.call_soon_threadsafe(
                self._write_renderables,
                record,
                renderables,
            )
        except RuntimeError:
            return

    def _write_renderables(
        self,
        record: logging.LogRecord,
        renderables: Any,
    ) -> None:
        try:
            self.log_widget.write(renderables)
        except Exception:
            self.handleError(record)


def create_console_handler(
    level: int,
    settings: BotSettings,
    *,
    log_widget: RichLog | None = None,
    loop: AbstractEventLoop | None = None,
) -> logging.Handler:
    target_console = (
        Console(
            force_terminal=True,
            color_system='truecolor',
        )
        if log_widget is not None
        else console
    )

    handler_kwargs = {
        'show_time': True,
        'rich_tracebacks': settings.logger.console_logging.rich_tracebacks,
        'markup': settings.logger.console_logging.markup,
        'level': level,
    }

    if log_widget is not None:
        if loop is None:
            raise RuntimeError('An asyncio event loop is required for Textual logging.')

        handler: logging.Handler = TextualRichHandler(
            log_widget=log_widget,
            console=target_console,
            loop=loop,
            **handler_kwargs,
        )
        handler.setFormatter(RichFormatter('%(name)s: %(message)s'))
    else:
        if settings.logger.console_logging.format == 'json':
            handler = logging.StreamHandler()
            handler.setFormatter(JSONFormatter())
        else:
            handler = RichHandler(
                console=target_console,
                **handler_kwargs,
            )
            handler.setFormatter(RichFormatter('%(name)s: %(message)s'))

    handler.addFilter(ExcludeConsoleFilter())
    handler.addFilter(SkipEmptyMessageFilter())

    return handler


def create_file_handler(
    level: int,
    settings: BotSettings,
) -> TimedRotatingFileHandler | None:
    if not settings.logger.file_logging.enabled:
        return None

    log_dir = Path(settings.logger.file_logging.directory)
    log_dir.mkdir(parents=True, exist_ok=True)

    handler = TimedRotatingFileHandler(
        str(log_dir / 'main.log'),
        when='midnight',
        interval=1,
        backupCount=30,
        encoding=settings.logger.file_logging.encoding,
        delay=True,
        utc=True,
    )

    handler.setLevel(level)
    handler.setFormatter(JSONFormatter())

    return handler


def create_loki_handler(
    level: int,
    settings: BotSettings,
) -> logging.Handler | None:
    trace_cfg = getattr(settings, 'trace_config', None)

    if not trace_cfg or not trace_cfg.enabled or not trace_cfg.loki_url:
        return None

    handler = logging_loki.LokiHandler(
        url=trace_cfg.loki_url,
        tags={
            'application': 'bot',
            'environment': getattr(settings, 'environment', 'production'),
        },
        version='1',
    )
    handler.setLevel(level)
    handler.setFormatter(JSONFormatter())

    return handler
