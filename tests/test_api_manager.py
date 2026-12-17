from unittest.mock import patch

from poxbot.infrastructure.web.api_manager import FastAPIManager


async def test_start_server_preserves_bot_logging():
    manager = FastAPIManager()
    with (
        patch('logging.config.dictConfig') as configure,
        patch('uvicorn.Server.serve') as serve,
    ):
        await manager.start_server()

    serve.assert_awaited_once()
    configure.assert_not_called()
