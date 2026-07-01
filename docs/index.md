# Ditto Studio

<div class="grid cards" markdown>

-   :material-shield-lock-outline: **本地优先**

    用户数据尽量留在本地，在可控边界内运行、调试和管理 Agent。

-   :material-package-variant-closed-check: **声明式 Package**

    Package 只承载配置、知识、规则与工作流，不默认执行任意代码。

-   :material-swap-horizontal: **模型可替换**

    在不改动 Agent Package 的前提下，选择适合任务的模型 Provider。

</div>

Ditto Studio 是一个本地部署的 Agent 运行平台。它将 Agent 的**声明**与平台的**运行能力**分离：Package 描述需要什么，Runtime Flow 决定如何安全、可追踪地执行。

> 适合希望以可审计、可迁移方式构建 Agent 的团队与个人开发者。

## 从这里开始

<div class="grid cards" markdown>

-   :material-rocket-launch-outline: **启动本地服务**

    ```bash
    uv run uvicorn ditto_studio.main:app --reload
    ```

-   :material-file-document-outline: **启动文档站点**

    ```bash
    uv run mkdocs serve
    ```

-   :material-test-tube: **运行测试**

    ```bash
    uv run pytest
    ```

</div>

!!! tip "首次设置"
    先执行 `uv sync --all-extras --dev`，安装开发、测试和文档所需依赖。

## 平台构成

<div class="grid cards" markdown>

-   **[Package](src/ditto_studio/package/index.md)**

    导入、解析和校验 Agent Package；Package 仅描述配置与能力需求。

-   **[Provider](src/ditto_studio/provider/index.md)**

    以统一接口连接 OpenAI、Anthropic 等 LLM Provider。

-   **[Context](src/ditto_studio/context/index.md)**

    管理知识、规则、会话与运行时上下文。

-   **[Runtime](src/ditto_studio/runtime/index.md)**

    编排 Package、用户输入、模型响应与工具调用。

-   **[Tools](src/ditto_studio/tools/index.md)**

    统一管理工具注册、权限、配置与调用。

-   **[Tracing](src/ditto_studio/tracing/index.md)**

    记录运行过程，支撑调试、审计与优化。

-   **[Bridge](src/ditto_studio/bridge/index.md)**

    通过 HTTP、WebSocket 等方式连接外部系统。

-   **[Utilities](src/ditto_studio/utils/index.md)**

    提供各模块共享的轻量工具函数。

</div>

## 设计原则

1. **本地优先**：尽量降低数据外流以及隐私、合规风险。
2. **Package 非可执行**：默认不在 Package 中携带任意可执行代码。
3. **运行时分离**：Runtime Flow 是平台能力，不与 Package 耦合。
4. **基础设施可配置**：需要特定能力时，由用户自行配置相应 Infra。
5. **模型保持选择权**：Agent 不绑定单一模型，Package 可以给出推荐。
