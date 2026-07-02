import asyncio
import json
import sys
import time

import ditto_studio
from ditto_studio.bridge.commands import Pong
from ditto_studio.bridge.envelop import JsonRpcError, JsonRpcSuccess
from ditto_studio.utils.config import DittoConfig


def cmd_ping(config: DittoConfig):
    """Ping the Ditto Studio core service."""
    try:
        asyncio.run(_ping_core_service(config))
    except (ConnectionRefusedError, OSError):
        print(
            "Error: Could not connect to Ditto Studio core service "
            f"at {config.host}:{config.port}. Is it running?"
        )
        sys.exit(1)


async def _ping_core_service(config: DittoConfig):
    t0 = time.monotonic()

    reader, writer = await asyncio.open_connection(config.host, config.port)

    req = {
        "jsonrpc": "2.0",
        "id": "cli_ping",
        "method": "core.ping",
        "params": {
            "client": f"cli/{ditto_studio.__version__}",
        },
    }
    writer.write((json.dumps(req) + "\n").encode())
    await writer.drain()

    line = await asyncio.wait_for(reader.readline(), timeout=5)
    latency_ms = int((time.monotonic() - t0) * 1000)

    writer.close()
    await writer.wait_closed()

    raw = json.loads(line)
    if "error" in raw:
        err = JsonRpcError.model_validate(raw)
        print(f"Error from core service: {err.error.code} - {err.error.message}")
        sys.exit(1)
    response = JsonRpcSuccess.model_validate(raw)
    result = Pong.model_validate(response.result)
    print("Ditto Studio core service is alive! ")
    print(f"Server version: {result.server_version}")
    print(f"Uptime: {result.uptime_ms} ms")
    print(f"Received at: {result.received_at}")
    print(f"Latency: {latency_ms} ms")
