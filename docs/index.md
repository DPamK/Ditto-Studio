# Ditto Studio

Ditto Studio 是一个本地部署的 Agent 运行平台，负责导入、运行、调试和管理 Agent Package。它将 Agent Package 中的配置、知识、规则、工作流，与真正执行能力所在的 Runtime Flow 分离，让 Agent 更容易复用、审计和迁移。

## 项目目标

Ditto Studio 的目标是提供一个本地优先的 Agent 运行环境：

- 用户数据尽量留在本地，降低隐私和合规风险。
- Agent Package 默认不携带任意可执行代码。
- Package 只声明需要什么能力，运行能力由平台统一提供。
- 模型 Provider、工具、Bridge、Tracing 等能力可替换、可配置。
- 同一个 Agent Package 可以在不同模型和不同基础设施配置下运行。

## 核心模块

### Package 管理

负责导入 Agent Package、读取配置文件、校验 package 结构，并解析 Agent 所声明的知识、规则、工作流、工具和基础设施需求。

### Provider 管理

提供 LLM Provider 适配层，统一封装 OpenAI、Anthropic 等模型服务的调用方式。Agent 不直接绑定模型，用户可以在运行时选择合适 Provider。

### Context 管理

管理 Agent 的上下文信息，包括知识库、规则、工作流状态、运行参数和会话数据，并向 Runtime Flow 提供统一的上下文访问接口。

### Runtime Flow 管理

提供 Agent 运行时的执行编排能力，负责把 Package 声明、用户输入、上下文、工具调用和模型响应组织成可追踪的运行流程。

### Tools 管理

提供工具注册、配置、权限控制和调用入口。Package 可以声明需要的工具能力，但具体实现和启用方式由 Ditto Studio 管理。

### Tracing

记录 Agent 运行过程中的关键事件、模型调用、工具调用、错误信息和耗时指标，用于调试、审计和优化。

### Bridge

提供 Agent 与外部系统交互的桥接能力，支持 WebSocket、HTTP 等接入方式，便于把 Agent 嵌入本地应用或外部服务。

## 推荐目录结构

```text
ditto-studio/
  src/
    package/
    provider/
    context/
    runtime/
    tools/
    tracing/
    bridge/
    utils/
    main.py
  tests/
  docs/
  examples/
  .env.example
  README.md
  pyproject.toml
```

## 本地开发

安装依赖：

```powershell
uv sync --all-extras --dev
```

启动 FastAPI 开发服务：

```powershell
uv run uvicorn src.main:app --reload
```

运行测试：

```powershell
uv run pytest
```

启动文档站点：

```powershell
uv run mkdocs serve
```

## 文档维护约定

- 每个功能模块完成后，应在 `docs/` 下补充对应说明。
- 对外可用的类、函数和配置项应尽量补充 docstring，方便 MkDocstrings 生成 API 文档。
- 功能变更需要同步更新快速使用方法、配置说明和测试说明。
