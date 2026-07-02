# Bridge

`ditto_studio.bridge` 模块提供 Ditto Studio Core 与本地客户端、外部系统之间的通信边界。
当前阶段实现的是本地 TCP socket 上的行分隔 JSON-RPC 2.0 协议，后续 HTTP/WebSocket
桥接可以在同一命令语义上扩展。

## 设计边界

- Bridge 只负责传输协议、请求封装、错误响应和命令分发。
- Agent Package 不通过 Bridge 注入可执行代码，Package 仍只声明配置、知识、规则和工作流。
- Core 内部能力通过显式注册的 command handler 暴露，不从客户端动态导入或执行函数。
- 当前 socket transport 面向本机进程间通信，默认监听 `127.0.0.1:8666`。

## JSON-RPC Envelope

请求使用一行一个 JSON 对象：

```json
{"jsonrpc":"2.0","id":"cli_ping","method":"core.ping","params":{"client":"cli/0.1.0"}}
```

成功响应：

```json
{"jsonrpc":"2.0","id":"cli_ping","result":{"server_version":"0.1.0","uptime_ms":10,"received_at":"2026-07-02T00:00:00+00:00"}}
```

错误响应使用 `JsonRpcError`：

```json
{"jsonrpc":"2.0","id":"cli_ping","error":{"code":-32601,"message":"Method not found: core.unknown","data":null}}
```

当前定义的错误码：

- `-32700`：JSON 解析错误。
- `-32600`：请求格式或命令参数不合法。
- `-32601`：方法不存在。
- `-32602`：参数错误，预留给更细粒度的参数校验。
- `-32603`：服务端内部错误。

## SocketServer

`SocketServer` 负责监听 socket、读取行分隔 JSON、校验 JSON-RPC envelope，并把
`params` 分发给注册的异步 handler。Handler 需要返回 Pydantic model，服务器会用
`model_dump()` 序列化到 `result`。

```python
from typing import Any

from ditto_studio.bridge.commands import PingCommand, Pong
from ditto_studio.bridge.transport.server import SocketServer


async def handle_ping(params: dict[str, Any]) -> Pong:
    command = PingCommand.model_validate(params)
    return Pong(server_version="0.1.0", uptime_ms=10, received_at="2026-07-02T00:00:00+00:00")


server = SocketServer("127.0.0.1", 8666)
server.register("core.ping", handle_ping)
await server.start()
```

## 内置命令

### `core.ping`

`core.ping` 用于检查 Core 服务是否可连接，并返回服务版本、启动时长和接收时间。

请求参数：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `client` | `str` | 调用方标识，例如 `cli/0.1.0` |

响应结果：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `server_version` | `str` | Core 服务版本 |
| `uptime_ms` | `float` | Core 服务已运行毫秒数 |
| `received_at` | `str` | Core 接收请求的 UTC ISO 时间 |
