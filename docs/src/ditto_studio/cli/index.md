# CLI

`ditto_studio.cli` 模块用于承载 Ditto Studio 的命令行入口。

CLI 会面向本地开发和运维场景，逐步提供 Agent Package 导入、运行、调试、
Provider 配置检查、Runtime 状态查看等能力。当前阶段先保留模块边界，后续功能实现时
需要同步补充对应的单元测试与快速使用示例。

## 设计边界

- CLI 只负责解析命令行参数、展示结果和调用平台内部 API。
- Agent Package 仍保持非可执行原则，CLI 不直接执行 Package 中的任意代码。
- 与 Runtime、Provider、Package 等模块的集成应通过稳定接口完成，避免在 CLI 中堆叠业务逻辑。

## 快速使用

CLI 具体命令会在功能实现后补充。开发期可先通过 FastAPI 入口启动服务：

```bash
uv run uvicorn ditto_studio.main:app --reload
```
