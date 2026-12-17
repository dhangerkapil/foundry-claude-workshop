# Agent Framework API surface for lab folder 13 (T17)

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Probed 2026-12-15 against the packages installed from the `agent-framework` extra in `pyproject.toml`:
`agent-framework-core` 1.27.0, `agent-framework-anthropic` 1.0.0b261112, `agent-framework-foundry` 2.0.0,
`agent-framework-orchestrations` 1.4.2, `agent-framework-claude` 1.0.0b261112 (the resolver also brought
`agent-framework-openai` 1.18.2). Source tag for any copied code: `python-1.27.0`
(`5aac71c017b46647006afc475825accb54694523`). Notebook 45 copies no sample code; it is written against the
installed API below.

## Install route used on the validation machine

Install the extra with the workshop's canonical command, `uv sync --locked --python 3.13 --all-extras`, which needs
uv 0.13.13 (the `required-version` in `pyproject.toml`). On the validation machine only an older uv and a corporate
package mirror were available, so the extra's exact pins were installed into the existing `.venv` with that older uv's
pip interface, pointed at the mirror and with project configuration disabled (the project's `required-version` refuses
an older uv even for its pip interface). That route is a one-off for the probe, not a supported install path.
Never install the `agent-framework` meta-package.

## Findings

| Surface | Observed | Used in |
|---|---|---|
| `from agent_framework.foundry import AnthropicFoundryClient` | Lazy re-export from `agent_framework_anthropic` (the 1.x rename moved it out of `agent_framework.anthropic`). Keyword-only `model`, `resource` or `base_url`, `api_key`, `azure_ad_token_provider`, `anthropic_client`, `middleware`, `function_invocation_configuration`. | 45 |
| Token provider type | `Callable[[], str \| Awaitable[str]]`; the workshop's sync `token_provider()` works. | 45 |
| Environment reads | The client loads `ANTHROPIC_FOUNDRY_API_KEY`, `ANTHROPIC_FOUNDRY_RESOURCE`, `ANTHROPIC_FOUNDRY_BASE_URL` and `ANTHROPIC_CHAT_MODEL` through its settings loader. An ambient API key would be passed to `AsyncAnthropicFoundry` next to the token provider, so the helper asserts key variables are absent. An explicit `base_url` wins over the resource variable. | 45 |
| Client it builds | `AsyncAnthropicFoundry(base_url, api_key, azure_ad_token_provider, default_headers={"User-Agent": ...})`: SDK default retries and timeout, no `anthropic-version` pin. Pass `anthropic_client=` to control those. | 45 |
| `max_tokens` | Required by Anthropic; the client fills a default when absent. The lab sets `default_options={"max_tokens": 600}` on the agent. | 45 |
| `Agent(client, instructions, *, name, tools, default_options, middleware, ...)` | `agent.create_session()` returns an `AgentSession`; `await agent.run(text, session=...)` returns `AgentResponse` with `.text` and `.messages`. | 45 |
| `tool(func, approval_mode=...)` | Builds a JSON schema from type hints and `Annotated` descriptions. | 45 |
| Middleware decorators | `agent_middleware` (`AgentContext`: `messages`, `session`, `result`), `chat_middleware` (`ChatContext`: one per model call, `options`, `result.usage_details`), `function_middleware` (`FunctionInvocationContext`: `function`, `arguments`, `result`). Setting `context.result` and not calling `call_next()` short-circuits. | 45 |
| `MiddlewareFailure` | The documented fail-closed signal: never converted into a tool result, cancels the current tool batch and propagates to the caller of `Agent.run`. A plain exception in function middleware becomes a tool error and the loop continues. | 45 |
| `UsageDetails` | `input_token_count`, `output_token_count`, `cache_read_input_token_count`, `cache_creation_input_token_count`. | 45 |
| Workflows | `agent_framework._workflows`: `WorkflowBuilder`, executors, `_request_info_mixin` (human in the loop) and `_checkpoint` (checkpoint storage). | 46 (to probe) |
| Harness | `agent_framework._harness`: tool approval, todo, file memory, background agents. | 47 (to probe) |
| A2A | `agent_framework.a2a` lazy namespace. | 48 (to probe) |

## Live evidence

No live run of notebook 45 against the reference project yet: it is pending (T24), and the run sheet
`docs/facilitator/run-sheets/45-agent-framework-claude.md` says so. When it runs, the date, model, tokens and cost go into
that run sheet; raw receipts with real endpoints stay in the gitignored `.artifacts/t17/` folder.
