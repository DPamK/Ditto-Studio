# Provider API

本文档记录 Provider 模块当前暴露的核心 API。

## 公开对象

`ditto_studio.provider` 当前导出：

- `ProviderProfile`
- `ModelProfile`
- `ProviderCapabilities`
- `ModelCapabilities`
- `ChatMessage`
- `MessagePart`
- `ChatRequest`
- `ChatResponse`
- `StreamEvent`
- `ToolCall`
- `Usage`
- `ProviderError`
- `LLMProvider`
- `ProviderRegistry`
- `create_default_registry`
- `OpenAIProvider`
- `AnthropicProvider`
- `OpenAICompatibleProvider`

## ProviderProfile

Provider Profile 表示一个供应商连接配置。

常用字段：

- `name`：用户定义的 provider 名称。
- `type`：provider 类型，支持 `openai`、`anthropic`、`openai_compatible`。
- `api_key`：供应商 API key。
- `base_url`：自定义 API 地址，常用于 OpenAI-compatible 服务。
- `headers`：额外 HTTP headers。
- `timeout`：请求超时时间。
- `extra`：供应商扩展参数。
- `is_local`：是否是本地服务。

## ChatRequest

`ChatRequest` 是统一的模型请求对象。

常用字段：

- `model`：供应商侧模型 ID。
- `messages`：消息列表。
- `tools`：工具 schema。
- `tool_choice`：工具选择策略。
- `temperature`：采样温度。
- `max_tokens`：最大输出 token 数。
- `stream`：是否流式。
- `response_format`：结构化输出配置。
- `reasoning`：推理相关配置。
- `metadata`：调用侧调试信息。

## ChatResponse

`ChatResponse` 是统一的非流式响应对象。

常用字段：

- `id`：供应商响应 ID。
- `model`：实际响应模型。
- `content`：文本内容。
- `tool_calls`：模型请求调用的工具。
- `finish_reason`：结束原因。
- `usage`：token 用量。
- `reasoning_content`：推理内容，如果供应商提供。
- `raw_metadata`：供应商原始响应信息。

## StreamEvent

`chat_stream()` 返回统一的流式事件。

当前事件类型：

- `message_start`
- `content_delta`
- `reasoning_delta`
- `tool_call_start`
- `tool_call_delta`
- `tool_call_end`
- `message_end`
- `usage`
- `error`

## ToolCall

`ToolCall` 表示模型请求执行的工具调用。

字段：

- `id`
- `name`
- `arguments`
- `raw_arguments`
- `metadata`

当工具参数不是合法 JSON 时，`arguments` 会是 `None`，原始字符串保存在 `raw_arguments` 中。

## Usage

`Usage` 表示 token 用量。

字段：

- `input_tokens`
- `output_tokens`
- `total_tokens`
- `metadata`

供应商提供的额外 usage 字段会放在 `metadata` 中。

## ProviderError

Provider 会把供应商异常转换为 `ProviderError`。

常用字段：

- `message`
- `provider`
- `model`
- `status_code`
- `error_type`
- `error_code`
- `retry_after_seconds`
- `is_retryable`
- `is_auth_error`
- `is_rate_limit`
- `is_context_length_error`

当前错误类型：

- `authentication_error`
- `permission_error`
- `rate_limit_error`
- `quota_error`
- `timeout_error`
- `network_error`
- `server_error`
- `context_length_error`
- `invalid_request_error`
- `safety_error`
- `unknown_error`

## LLMProvider

所有 provider adapter 都实现 `LLMProvider`。

核心方法：

- `chat(request)`：执行非流式调用。
- `chat_stream(request)`：执行流式调用。
- `get_capabilities()`：返回 provider 能力。
- `validate_config()`：校验 provider 配置。
- `normalize_error(error)`：转换供应商异常。

## ProviderRegistry

`ProviderRegistry` 负责根据 `ProviderProfile.type` 创建 adapter。

```python
from ditto_studio.provider import ProviderProfile, create_default_registry

registry = create_default_registry()
provider = registry.create(
    ProviderProfile(
        name="chat-test",
        type="openai_compatible",
        api_key="test",
        base_url="http://localhost:11434/v1",
    )
)
```

默认 registry 已注册：

- `openai`
- `anthropic`
- `openai_compatible`
