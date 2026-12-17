import json
from logging import LogRecord

from poxbot.infrastructure.logger.formatters import JSONFormatter


def test_json_formatter_wraps_single_line_message_in_array():
    record = LogRecord(
        name='poxbot.test',
        level=20,
        pathname=__file__,
        lineno=1,
        msg='one line',
        args=(),
        exc_info=None,
    )

    payload = json.loads(JSONFormatter().format(record))

    assert payload['message'] == ['one line']


def test_json_formatter_splits_multiline_message_into_array():
    record = LogRecord(
        name='poxbot.test',
        level=20,
        pathname=__file__,
        lineno=1,
        msg='first line\r\nsecond line\nthird line',
        args=(),
        exc_info=None,
    )

    payload = json.loads(JSONFormatter().format(record))

    assert payload['message'] == ['first line', 'second line', 'third line']
