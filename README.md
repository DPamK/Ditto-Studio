# Ditto Studio

Ditto Studio 是一个本地部署的 Agent 运行平台，用于导入、运行、调试和管理 Agent Package。项目强调本地优先、Package 非可执行、Runtime Flow 与 Package 分离，以及可替换的模型与可配置的基础设施能力。

## 快速开始

安装开发依赖：

```bash
uv sync --all-extras --dev
```

启动本地服务：

```bash
uv run uvicorn src.main:app --reload
```

确认服务可用：

```bash
curl http://127.0.0.1:8666/health
```

运行测试：

```bash
uv run pytest
```
