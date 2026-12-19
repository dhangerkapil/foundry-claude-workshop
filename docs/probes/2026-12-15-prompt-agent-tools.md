# Claude prompt agents with toolbox, A2A, browser and memory-search tools (T9 probe 5)

- **Date:** 2026-12-15 (UTC 08:00 to 08:11; one Sonnet 5.5 memory run and the
  request-cap check at 10:07 to 10:12)
- **Result:**

  | Tool | Result |
  | --- | --- |
  | Toolbox over MCP | **pass** (tool discovery and a tool call complete; a zero-match search ends the run, see [probe 8](2026-12-15-toolbox-zero-match.md)) |
  | A2A (`a2a`, protocol 1.0) | **pass** (Claude caller to Claude target) |
  | Memory search (`memory_search_preview`) | **fail** on Claude Haiku 5.5 (two runs) and Claude Sonnet 5.5 (one run); the GPT control with the identical tool recalls the memory. Opus 5.5 not probed |
  | Browser automation | **not probed**: needs an Azure Playwright workspace connection, and the `Microsoft.LoadTestService` resource provider is not registered in the validation subscription |

- **Script:** [`scripts/probes/p05_prompt_agent_tools.py`](../../scripts/probes/p05_prompt_agent_tools.py)
  (`toolbox`, `a2a` and `memory` sub-commands; `memory --role sonnet` for the Sonnet run)
- **SDK:** `azure-ai-projects` 2.12.0 with preview opt-in; agents invoked through the
  agent-bound streamed Responses endpoint
- **Claude deployments:** Haiku 5.5 (Hosted on Azure) for the toolbox, A2A and two
  memory runs; Sonnet 5.5 for one memory run. GPT control: the new
  `fsiws-gpt-judge` deployment (gpt-5.5 `2026-04-24`).
- **Request budget:** the 08:00 to 08:11 runs sent no request cap (cap added after
  the run, see [Request budgets](#request-budgets)); the 10:12 Sonnet run sent
  `max_output_tokens` 256 and `max_tool_calls` 4.
- **Raw receipts:** `.artifacts/t9/p05-*/` (gitignored)

All agents, connections and the memory store are new `fsiws-t9-*` resources with
`purpose=fsi-workshop` metadata; see [cleanup.md](../delivery/cleanup.md).

## Toolbox

A new project connection `fsiws-t9-toolbox-mcp` (category `RemoteTool`, auth
`UserEntraToken`, audience `https://ai.azure.com`) targets the existing workshop
toolbox `fsiws-t7-tool-search` (a code-interpreter tool behind the toolbox
`tool_search` meta-tool). The Claude agent `fsiws-t9-toolbox-agent` stores an
`mcp` tool with that connection; no token is persisted.

| Agent | Prompt | Outcome |
| --- | --- | --- |
| Claude Haiku 5.5 | search "arithmetic", then add 1250 + 3475 + 820 | `completed`: `mcp_list_tools`, `tool_search` (matched `synthetic_arithmetic`), `call_tool` ran `print(1250 + 3475 + 820)`, answer **5545** |
| GPT control | same | `completed`, same steps, answer **5545** |
| Claude Haiku 5.5 | find a tool that books airline flights | `tool_search` with no match, then the service ends the stream: `tool_user_error`, "A user error occurred while executing a tool call." |
| GPT control | same | same `tool_user_error` |

The hinted arithmetic prompt ran twice with the same steps and answer. Token
usage from the raw receipts (input / output / total):

| Run (receipt under `.artifacts/t9/`) | Claude Haiku 5.5 | GPT control |
| --- | --- | --- |
| Diagnostic run, 08:03 (`p05-toolbox-positive/20261215T080327Z.json`) | 2,362 / 214 / 2,576 | 1,246 / 74 / 1,320 |
| Committed script, 08:11 (`p05-toolbox/20261215T081105Z.json`) | 2,360 / 214 / 2,574 | 1,245 / 77 / 1,322 |

An earlier unhinted arithmetic prompt also ended with `tool_user_error`; the
non-streamed call did not show which search query Claude sent.

## A2A

The target `fsiws-t9-a2a-target` (Claude Haiku 5.5, answers with a fixed
synthetic marker) has incoming A2A enabled with an agent card
(`agents.update_details`, responses plus A2A protocols). Its v1.0 agent card
returned HTTP 200 over Entra. A `RemoteA2A` connection `fsiws-t9-a2a`
(`UserEntraToken`, audience `https://ai.azure.com`) points at the target's A2A
base path, and the caller `fsiws-t9-a2a-caller` (Claude Haiku 5.5) stores the GA
`A2ATool(a2a_version="1.0")`.

One invocation completed: `a2a_preview_call`, `a2a_preview_call_output`
("SANCTIONS_STUB_OK"), then a message quoting the marker. The caller used 1,342
input and 156 output tokens. The output item type is still named
`a2a_preview_call` although the GA `a2a` tool type was sent.

## Memory search

A new memory store `fsiws-t9-memory` uses `fsiws-gpt-judge` as its chat model and
the existing `text-embedding-3-large` deployment for embeddings (the service
requires Azure OpenAI deployments for both). One synthetic preference ("prefers
case drafts as three bullet points") was extracted as a `user_profile` memory,
and a direct `search_memories` call returned it.

| Agent with `MemorySearchPreviewTool` (same store and scope) | Output items | Answer |
| --- | --- | --- |
| Claude Haiku 5.5 (two runs, 08:07 and 08:09) | `message` only; no `memory_search_call` | first run: "I can't search stored preferences with the tools I have, which only let me save or delete memories..."; second run: "I can't search stored memory with the tools I have..." |
| Claude Sonnet 5.5 (one run, 10:12, agent `fsiws-t9-memory-agent-sonnet`) | `message` only; no `memory_search_call`; 670 / 160 / 830 tokens | "I can't tell, because I have no way to search memory..." |
| GPT control (`fsiws-gpt-judge`, 08:09) | `memory_search_call`, `message` | "The analyst prefers case drafts formatted as three bullet points." |

The memory exists and the platform tool works for a GPT agent. In these three
runs on 2026-12-15 (Haiku 5.5 twice, Sonnet 5.5 once, one project), the Claude
prompt agent never called the search tool. Opus 5.5 was not probed, so this
evidence does not cover every Claude model. Learn states that memory requires
Azure OpenAI chat and embedding models; these runs suggest the gap also covers
the agent model on the reference account.

Pointer for the next probe: the first Haiku answer says its tools "only let me
save or delete memories", so Claude seems to receive some memory tool surface,
perhaps described as write-only. Capture the tool definitions the service
sends to the model before concluding that no search tool reaches it.

In the Sonnet run, the direct `search_memories` call returned no memories: the
item from 08:07 had passed its one-hour TTL, and the item that run's update
created was not yet returned. The model emitted no `memory_search_call`, so the
store contents did not affect that observation.

## Browser automation

`BrowserAutomationTool` requires `project_connection_id` for an Azure Playwright
resource. The subscription has no Playwright workspace, and the
`Microsoft.LoadTestService` provider that hosts `playwrightWorkspaces` is
`NotRegistered`. Registering a provider changes subscription configuration, so it
was not done. Claude support for this tool remains undocumented and unprobed.

## Request budgets

Cap added after the run. The toolbox, A2A and Haiku memory runs (08:00 to 08:11)
called the agent with only `input` and `stream`; the toolbox diagnostic receipts
show `response.created` echoing `max_output_tokens` and `max_tool_calls` as null.
Their observed usage stayed small
(at most 214 output tokens and two tool calls per run), but nothing bounded a rerun.

The shared helper `invoke_agent` in
[`scripts/probes/_common.py`](../../scripts/probes/_common.py) now sends
`max_output_tokens` (default 256) and `max_tool_calls` (default 4) on every
prompt-agent call, records the requested and echoed limits in the receipt, and
marks a response that ends `incomplete` as `limit_reached`. A check at 10:07 on
`fsiws-t9-eval-target` (Claude Haiku 5.5 prompt agent) with `max_output_tokens`
16 and `max_tool_calls` 1 showed the agent-bound endpoint accepts both
parameters, echoes them in `response.created`, and enforces the output cap:
status `incomplete`, reason `max_output_tokens`, 16 output tokens (all
reasoning). The Sonnet memory run at
10:12 ran with the 256 and 4 caps, which the service echoed. The earlier runs were
not repeated with the caps; their recorded usage is within both limits.
