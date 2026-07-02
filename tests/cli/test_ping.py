"""Tests for the `ditto ping` command implementation."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Any

import pytest

from ditto_studio.bridge.envelop import make_error
from ditto_studio.cli.commands.ping import _ping_core_service
from ditto_studio.utils.config import DittoConfig


@dataclass
class CapturedRequest:
    payload: dict[str, Any] | None = None


async def _run_fake_core(
    response: dict[str, Any],
) -> tuple[asyncio.AbstractServer, int, CapturedRequest]:
    captured = CapturedRequest()

    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        line = await reader.readline()
        captured.payload = json.loads(line)
        writer.write((json.dumps(response) + "\n").encode())
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    return server, port, captured


async def test_ping_core_service_prints_success(capsys: pytest.CaptureFixture[str]) -> None:
    server, port, captured = await _run_fake_core(
        {
            "jsonrpc": "2.0",
            "id": "cli_ping",
            "result": {
                "server_version": "0.1.0",
                "uptime_ms": 12,
                "received_at": "2026-07-02T00:00:00Z",
            },
        }
    )

    try:
        await _ping_core_service(DittoConfig(host="127.0.0.1", port=port))
    finally:
        server.close()
        await server.wait_closed()

    output = capsys.readouterr().out
    assert captured.payload is not None
    assert captured.payload["method"] == "core.ping"
    assert captured.payload["params"]["client"].startswith("cli/")
    assert "Ditto Studio core service is alive!" in output
    assert "Server version: 0.1.0" in output


async def test_ping_core_service_exits_on_json_rpc_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    server, port, _captured = await _run_fake_core(
        make_error("cli_ping", -32601, "Method not found").model_dump()
    )

    try:
        with pytest.raises(SystemExit) as exc_info:
            await _ping_core_service(DittoConfig(host="127.0.0.1", port=port))
    finally:
        server.close()
        await server.wait_closed()

    assert exc_info.value.code == 1
    assert "Error from core service: -32601 - Method not found" in capsys.readouterr().out
