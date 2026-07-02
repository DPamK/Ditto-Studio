import time
import datetime
import asyncio
import signal
import ditto_studio
from ditto_studio.utils.config import get_config, DittoConfig
from ditto_studio.utils.logging import configure_logging
from ditto_studio.bridge.transport.server import SocketServer
from ditto_studio.bridge.commands import PingCommand, Pong
from typing import Any

class CoreApp:
    def __init__(self):
        self._start_time = time.monotonic()
        self.config: DittoConfig = get_config()
        self.logger = configure_logging(self.config)
        self.logger.info("Ditto Studio core service initialized {} ms.".format(
            int((time.monotonic() - self._start_time) * 1000)
            ))

    async def _handle_ping(self, params: dict[str, Any]) -> Pong:
        """Handle the 'core.ping' command."""
        cmd = PingCommand.model_validate(params)
        self.logger.debug("Ping received from client: %s", cmd.client)
        return Pong(
            server_version=ditto_studio.__version__,
            uptime_ms=int((time.monotonic() - self._start_time) * 1000),
            received_at=datetime.datetime.now(datetime.UTC).isoformat()
        )
            

    async def start(self):
        self._start_time = time.monotonic()
        server = SocketServer(self.config.host, self.config.port)
        server.register("core.ping", self._handle_ping)

        addr = await server.start()
        self.logger.info("Ditto Studio listening on {}".format(addr))

        shutdown_event = asyncio.Event()
        loop = asyncio.get_running_loop()
        loop.add_signal_handler(signal.SIGINT, shutdown_event.set)
        loop.add_signal_handler(signal.SIGTERM, shutdown_event.set)

        await shutdown_event.wait()
        self.logger.info("Ditto Studio shutting down...")
        await server.stop()

def main():
    app = CoreApp()
    asyncio.run(app.start())