# Provider 与 Model Group

Provider 模块不实现 Model Group。

这是一个有意保持的边界：Provider 负责调用某个具体模型，Model Group / Model Router 负责选择要调用哪个模型。

## Provider 的职责

Provider 负责：

- 调用一个具体 provider profile。
- 调用一个具体模型。
- 标准化请求和响应。
- 标准化 usage、tool calls、stream events 和错误。
- 暴露能力信息。

可以把 Provider 理解为：

```text
call one model once
```

## Model Group 的职责

Model Group / Model Router 应负责：

- Agent 到 model group 的绑定。
- 从 group 中选择具体 model profile。
- priority fallback。
- weighted routing。
- local-first 策略。
- 失败后的 cooldown。
- circuit breaker。
- 成本、延迟、隐私策略。

可以把 Model Router 理解为：

```text
choose which model to call
```

## 推荐调用关系

```text
Runtime Flow
  -> Model Router / Model Group Executor
    -> Provider Registry
      -> Provider Adapter
```

这样做的好处是：

- Provider 保持简单稳定。
- fallback 和路由策略不会污染供应商适配逻辑。
- 不同 Agent 可以绑定不同 model group。
- 本地优先、隐私边界和成本策略可以在 Runtime 层统一控制。
