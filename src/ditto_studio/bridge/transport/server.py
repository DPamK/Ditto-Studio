from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ValidationError

from ditto_studio.bridge.envelop import (
    INTERNAL_ERROR,
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    PARSE_ERROR,
    JsonRpcRequest,
    JsonRpcSuccess,
    make_error,
)
from ditto_studio.utils import get_logger

type CommandHandler = Callable[[dict[str, Any]], Awaitable[Any]]
_MAX_LINE_BYTES = 1 * 1024 * 1024


class SocketServer:
    def __init__(self, host: str, port: int):
        self._host = host
        self._port = port
        self._handlers: dict[str, CommandHandler] = {}
        self.logger = get_logger("SocketServer")

    def register(self, command: str, handler: CommandHandler):
        self._handlers[command] = handler

    async def start(self) -> str:
        try:
            _r, w = await asyncio.open_connection(self._host, self._port)
            w.close()
            await w.wait_closed()
            raise SystemExit(f"Core service is already running on {self._host}:{self._port}")
        except (ConnectionRefusedError, OSError):
            pass  # Port is available, continue to start the server

        self._server = await asyncio.start_server(
            self._client_connected, self._host, self._port, limit=_MAX_LINE_BYTES
        )
        return f"{self._host}:{self._port}"

    async def stop(self):
        if self._server is None:
            return

        self._server.close()
        await asyncio.wait_for(self._server.wait_closed(), timeout=5.0)

    async def _client_connected(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info("peername", "<unknown>")
        self.logger.debug("client connected: %s", peer)
        try:
            await self._read_loop(reader, writer)
        finally:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), timeout=1.0)
            except TimeoutError:
                pass
            self.logger.debug("client disconnected: %s", peer)

    async def _read_loop(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        while True:
            try:
                line = await reader.readline()
            except asyncio.LimitOverrunError:
                await self._send(writer, make_error(None, INVALID_REQUEST, "Request too large"))
                return

            if not line:
                return

            await self._handle_line(line, writer)

    async def _handle_line(self, line: bytes, writer: asyncio.StreamWriter) -> None:
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as e:
            await self._send(writer, make_error(None, PARSE_ERROR, f"Parse error: {e.msg}"))
            return

        try:
            req = JsonRpcRequest.model_validate(raw)
        except ValidationError as e:
            await self._send(
                writer,
                make_error(None, INVALID_REQUEST, f"Invalid request: {str(e)}"),
            )
            return

        handler = self._handlers.get(req.method)
        if handler is None:
            await self._send(
                writer,
                make_error(req.id, METHOD_NOT_FOUND, f"Method not found: {req.method}"),
            )
            return

        try:
            result = await handler(req.params)
        except ValidationError as e:
            await self._send(
                writer,
                make_error(req.id, INVALID_REQUEST, f"Invalid params: {str(e)}"),
            )
            return
        except Exception:
            await self._send(writer, make_error(req.id, INTERNAL_ERROR, "Internal server error"))
            return

        await self._send(writer, JsonRpcSuccess(id=req.id, result=result.model_dump()))

    async def _send(self, writer: asyncio.StreamWriter, msg: BaseModel) -> None:
        writer.write(msg.model_dump_json().encode() + b"\n")
        await writer.drain()
