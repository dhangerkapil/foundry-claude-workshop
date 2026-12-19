# Does AnthropicFoundryClient emit gen_ai.agent.id? (T9 probe 13)

- **Date:** 2026-12-15 (UTC 08:17)
- **Result:** pass, with a qualification. `gen_ai.agent.id` appears on the Agent
  Framework `invoke_agent` span when an `Agent` with an explicit `id` wraps
  `AnthropicFoundryClient`. The client's own `chat` span does not carry it.
- **Script:** [`scripts/probes/p13_otel_agent_id.py`](../../scripts/probes/p13_otel_agent_id.py)
- **Packages:** `agent-framework-core` 1.27.0, `agent-framework-anthropic` 1.0.0b261112,
  `anthropic` 2.18.0, `opentelemetry-sdk` 1.45.3
- **Setup:** `AnthropicFoundryClient(anthropic_client=<workshop AsyncAnthropicFoundry, Entra only>, model=<Haiku 5.5 deployment>)`
  wrapped in `Agent(..., id="fsiws-t9-otel-probe", name="fsiws-t9-otel-probe")`;
  `enable_instrumentation(enable_sensitive_data=False)`; spans kept in an in-memory
  exporter, nothing sent off the machine; one request, `max_tokens` 16
- **Raw receipt:** `.artifacts/t9/p13-otel-agent-id/` (gitignored)

| Span | `gen_ai.provider.name` | `gen_ai.agent.id` | Other identity attributes |
| --- | --- | --- | --- |
| `invoke_agent fsiws-t9-otel-probe` | `microsoft.agent_framework` | `fsiws-t9-otel-probe` | `gen_ai.agent.name`, `gen_ai.agent.description`, request model, usage 26 in / 4 out |
| `chat <haiku-deployment>` (AnthropicFoundryClient) | `azure.ai.foundry` | absent | request model (deployment name), `gen_ai.response.model` `claude-haiku-5-5`, usage |
| `anthropic.messages.create` (Anthropic instrumentation present in the environment) | `anthropic` | absent | request and response model, usage |

## What this means

- To register a Claude application as a Foundry external agent, put the Claude
  client inside an Agent Framework `Agent` and set its `id` to the identity used
  in `ExternalAgentDefinition`. The `invoke_agent` span carries that id.
- A query that filters `chat` spans by `gen_ai.agent.id` finds nothing; join on
  the parent `invoke_agent` span instead.
- The chat span reports the deployment name as `gen_ai.request.model` and the
  model as `gen_ai.response.model`; cost attribution should read the response
  model.
- Content capture stayed off (`enable_sensitive_data=False`); no prompt or
  completion text appears in the recorded attributes.

This probe checks attribute emission locally. Ingestion into Application
Insights and Foundry's external-agent views is part of notebook 53 and is not
covered here.
