"""Tests for the line-delimited JSON-RPC socket server."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from ditto_studio.bridge.commands import PingCommand, Pong
from ditto_studio.bridge.envelop import INVALID_REQUEST, METHOD_NOT_FOUND, PARSE_ERROR
from ditto_studio.bridge.transport.server import SocketServer


@pytest.fixture
async def socket_server() -> SocketServer:
    server = SocketServer("127.0.0.1", 0)

    async def handle_ping(params: dict[str, Any]) -> Pong:
        PingCommand.model_validate(params)
        return Pong(server_version="0.1.0", uptime_ms=12, received_at="2026-07-02T00:00:00Z")

    server.register("core.ping", handle_ping)
    await server.start()
    try:
        yield server
    finally:
        await server.stop()


async def _send_line(server: SocketServer, payload: bytes) -> dict[str, Any]:
    port = server._server.sockets[0].getsockname()[1]
    reader, writer = await asyncio.open_connection("127.0.0.1", port)

    writer.write(payload + b"\n")
    await writer.drain()
    line = await asyncio.wait_for(reader.readline(), timeout=1)

    writer.close()
    await writer.wait_closed()

    return json.loads(line)


async def test_socket_server_dispatches_registered_method(socket_server: SocketServer) -> None:
    response = await _send_line(
        socket_server,
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": "req-1",
                "method": "core.ping",
                "params": {"client": "pytest"},
            }
        ).encode(),
    )

    assert response == {
        "jsonrpc": "2.0",
        "id": "req-1",
        "result": {
            "server_version": "0.1.0",
            "uptime_ms": 12.0,
            "received_at": "2026-07-02T00:00:00Z",
        },
    }


async def test_socket_server_returns_parse_error(socket_server: SocketServer) -> None:
    response = await _send_line(socket_server, b"{not-json")

    assert response["id"] is None
    assert response["error"]["code"] == PARSE_ERROR


async def test_socket_server_returns_method_not_found(socket_server: SocketServer) -> None:
    response = await _send_line(
        socket_server,
        json.dumps({"jsonrpc": "2.0", "id": "req-2", "method": "missing.method"}).encode(),
    )

    assert response["id"] == "req-2"
    assert response["error"]["code"] == METHOD_NOT_FOUND


async def test_socket_server_returns_invalid_request_for_bad_params(
    socket_server: SocketServer,
) -> None:
    response = await _send_line(
        socket_server,
        json.dumps({"jsonrpc": "2.0", "id": "req-3", "method": "core.ping"}).encode(),
    )

    assert response["id"] == "req-3"
    assert response["error"]["code"] == INVALID_REQUEST
