# Ditto Studio 开发指令

## 简介

Ditto Studio 是本地部署的 Agent 运行平台，负责导入、运行、调试、管理Agent Package。

## 项目核心原则

1. 本地优先：用户数据尽量留在本地，减少隐私和合规风险。
2. Package 非可执行：Agent Package 默认只是配置、知识、规则和工作流，不包含任意可执行代码。
3. Runtime Flow 与 Package 分离：Agent 的运行能力由 Ditto Studio 提供，Package 只声明需要什么能力。
4. infra可配置：当某些agent需要特定功能的时候，提供可配置infra能力，由用户自行配置。
5. 模型可替换：Agent 不绑定具体模型，用户可选择 OpenAI、Anthropic、Gemini、DeepSeek、Qwen 等，但package可推荐模型。

## 功能模块

1. Package 管理：导入package、解析agent配置
2. LLM Provider管理：适配openAI 和 Anthropic的接口形式
3. Context 管理：管理agent的上下文信息，包括知识库、规则、工作流等，提供统一接口供agent调用
4. Runtime Flow 管理：提供agent运行时的执行编排能力
5. Tools 管理：提供agent调用的工具管理
6. Tracing：提供agent运行过程的追踪和日志记录能力
7. Bridge：提供Agent与外部系统交互的桥接模块，支持WebSocket、HTTP等多种交互方式
8. Core：提供本地常驻服务进程，负责注册平台内部能力并通过 Bridge 对 CLI 或外部客户端暴露稳定命令
9. CLI：提供本地开发和运维入口，通过 Bridge 与 Core 通信，不直接承载复杂业务逻辑

## 当前通信设计

1. Core 服务通过 `ditto-core` 启动，默认读取 `~/.ditto/config.toml` 和 `DITTO_*` 环境变量配置。
2. CLI 通过 `ditto` 启动，当前提供 `--version` 和 `ping` 命令。
3. CLI 与 Core 之间使用本地 TCP socket，默认地址为 `127.0.0.1:8666`。
4. socket transport 使用一行一个 JSON 对象的 JSON-RPC 2.0 协议，便于调试、记录和后续扩展到 HTTP/WebSocket。
5. Bridge 只做 envelope 校验、错误响应和命令分发；命令能力必须由 Core 显式注册 handler。
6. 当前内置命令为 `core.ping`，用于检查 Core 存活状态并返回版本、运行时长和接收时间。
7. 后续新增命令时，需要同时补充 Pydantic 命令模型、Core handler、CLI 或调用入口、tests 对应模块测试、docs 对应功能文档。

## 交付规范
1. 每次开发完成一个功能模块后，需要编写相应的单元测试存放到tests目录下存放在对应的模块文件夹中，功能要进行详细测试，保证功能模块能正常使用
2. 功能发生变更时，需要更新相应的文档，文档存放在docs目录下（基于MkDocs方案）
3. 按照开发sdk的规范编写代码，每个功能模块完成后需要给出快速使用方法，我会进行使用测试，当我确认功能模块能正常使用后，你需要用git提交，并更新docs中的文档描述

## 文档规范
1. 文档存放在docs目录下，基于MkDocs方案，可以直接生成对应的页面
2. 文档按照src中代码的相对路径组织，每个功能都有一个专门的doc文档
3. 功能变更时，文档需要及时更新，但是更新的内容依然专注于功能api本身的介绍

## 项目结构
对应的文件和代码按照如下格式进行存放
- ditto-studio/
  -src/ditto_studio/
    - package/   # Agent Package管理模块
    - provider/  # LLM Provider适配层
    - context/   # 上下文管理模块
    - runtime/   # Runtime Flow管理模块
    - tools/     # Tools管理模块
    - tracing/   # 追踪模块
    - bridge/    # 用于Agent与外部系统交互的桥接模块
    - core/      # 本地Core服务进程，注册并编排平台内部能力
    - utils/     # 工具函数
    - cli/       # cli工具
    - main.py    # 项目入口
  - tests/       # 测试代码
  - docs/        # 项目文档
  - examples/    # 示例Agent Package
  - .env.example    # 环境变量示例文件
  - README.md

## 技术栈
- 开发语言：Python
- Web框架：FastAPI
- 虚拟环境：uv
- trace工具：opentelemetry
- 环境变量管理：python-dotenv
- 本地数据库：SQLite
- 文档系统：MkDocs + Mkdocstrings
- 测试框架：pytest
