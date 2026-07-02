# CLI

`ditto_studio.cli` 模块用于承载 Ditto Studio 的命令行入口。

CLI 面向本地开发和运维场景，逐步提供 Agent Package 导入、运行、调试、Provider
配置检查、Runtime 状态查看等能力。当前阶段已经提供版本查询和 Core 连通性检查。

## 设计边界

- CLI 只负责解析命令行参数、展示结果和调用平台内部 API。
- Agent Package 仍保持非可执行原则，CLI 不直接执行 Package 中的任意代码。
- 与 Runtime、Provider、Package 等模块的集成应通过稳定接口完成，避免在 CLI 中堆叠业务逻辑。
- CLI 与 Core 的本地通信通过 Bridge 模块提供的 JSON-RPC socket 协议完成。

## 快速使用

查看 CLI 帮助：

```bash
uv run ditto
```

查看版本：

```bash
uv run ditto --version
```

启动 Core 服务：

```bash
uv run ditto-core
```

检查 Core 服务是否可连接：

```bash
uv run ditto ping
```

`ditto ping` 会向 `core.ping` 发送 JSON-RPC 请求，并输出服务版本、服务已运行时间、
Core 接收请求时间和本次请求延迟。

## 配置

CLI 会复用 `ditto_studio.utils.get_config()` 的配置加载规则。常用环境变量：

```bash
DITTO_CORE_HOST=127.0.0.1
DITTO_CORE_PORT=8666
```
