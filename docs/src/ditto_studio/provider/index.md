# Provider

Provider 模块是 Ditto Studio 的 LLM 供应商适配层，用来把不同模型服务统一成一套内部调用方式。

它解决的问题是：Runtime 不需要关心 OpenAI、Anthropic、本地模型服务或第三方 OpenAI-compatible 网关之间的协议差异，只需要构造统一的请求，然后拿到统一的响应、流式事件、usage 和错误信息。

## 模块定位

Provider 只负责“调用一个具体模型一次”。

它负责：

- 连接具体供应商或模型服务。
- 把 Ditto Studio 的统一请求转换为供应商 API 请求。
- 把供应商响应转换为统一响应。
- 标准化普通响应、流式事件、工具调用、token usage 和错误。
- 暴露 provider/model 的能力信息。

它不负责：

- Model Group。
- fallback。
- 模型路由。
- 健康状态、熔断、冷却。
- Agent 编排。
- 工具执行。
- 上下文裁剪。

这些能力应该由 Runtime / Model Router / Tools / Context 等上层模块实现。

## 当前支持的 Provider

| Provider 类型 | 说明 |
| --- | --- |
| `openai` | 官方 OpenAI API |
| `anthropic` | Anthropic Messages API |
| `openai_compatible` | 兼容 OpenAI Chat Completions 协议的服务 |

`openai_compatible` 是最通用的 adapter，适合本地模型服务、模型网关或第三方兼容接口，例如 Ollama、LM Studio、vLLM、LiteLLM、OpenRouter 以及其他兼容 OpenAI API 的服务。

## 基本用法

推荐通过 `ProviderRegistry` 根据显式配置创建 provider。

```python
from ditto_studio.provider import (
    ChatMessage,
    ChatRequest,
    ProviderProfile,
    create_default_registry,
)

registry = create_default_registry()

provider = registry.create(
    ProviderProfile(
        name="openai-main",
        type="openai",
        api_key="your-api-key",
    )
)

response = await provider.chat(
    ChatRequest(
        model="gpt-4.1-mini",
        messages=[
            ChatMessage(role="user", content="Hello"),
        ],
    )
)

print(response.content)
```

## 使用 OpenAI-compatible 服务

本地模型或第三方网关通常可以通过 `openai_compatible` 接入。

```python
from ditto_studio.provider import ChatMessage, ChatRequest, ProviderProfile
from ditto_studio.provider.openai_compatible import OpenAICompatibleProvider

provider = OpenAICompatibleProvider(
    ProviderProfile(
        name="local-ollama",
        type="openai_compatible",
        base_url="http://localhost:11434/v1",
        api_key="ollama",
        is_local=True,
    )
)

response = await provider.chat(
    ChatRequest(
        model="qwen3",
        messages=[
            ChatMessage(role="user", content="你好"),
        ],
    )
)
```

## 使用流式响应

```python
async for event in provider.chat_stream(request):
    if event.type == "content_delta":
        print(event.delta, end="")
    elif event.type == "usage":
        print(event.usage)
```

Provider 会把不同供应商的流式协议转换成统一的 `StreamEvent`。Runtime 可以基于这些事件更新 UI、收集 usage，或聚合成完整回复。

## 错误处理

Provider 会把供应商异常转换为统一的 `ProviderError`。

```python
from ditto_studio.provider import ProviderError

try:
    response = await provider.chat(request)
except ProviderError as error:
    if error.is_rate_limit:
        print("rate limited", error.retry_after_seconds)
    elif error.is_auth_error:
        print("provider credential is invalid")
```

ProviderError 只描述错误性质。是否重试、切换模型、进入冷却或触发 Model Group fallback，应由上层 Runtime / Model Router 决定。

## 配置环境变量

常规 provider key 可以放在 `.env` 中：

```env
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
```

真实 API smoke test 使用下面这些变量：

```env
CHAT_TEST_KEY=
CHAT_TEST_MODEL=
CHAT_TEST_OPENAI_URL=
CHAT_TEST_ANTHROPIC_URL=
DITTO_RUN_PROVIDER_SMOKE=0
```

`DITTO_RUN_PROVIDER_SMOKE` 默认为 `0`，避免普通测试误调用真实 API。

## 验证方式

运行普通测试：

```bash
uv run pytest tests/provider
```

运行真实 API smoke test：

```bash
DITTO_RUN_PROVIDER_SMOKE=1 uv run pytest tests/provider/test_provider_smoke.py
```

该测试会在配置存在时分别验证：

- `OpenAICompatibleProvider`
- `OpenAIProvider`
- `AnthropicProvider`

运行 lint：

```bash
uv run ruff check src/ditto_studio/provider tests/provider
```

## 更多信息

- API 对象和接口细节见 [Provider API](api.md)。
- Provider 与 Model Group 的边界见 [Provider 与 Model Group](model-group-boundary.md)。
