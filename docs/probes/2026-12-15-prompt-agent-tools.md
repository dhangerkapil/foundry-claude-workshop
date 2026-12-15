# Claude prompt agents with toolbox, A2A, browser and memory-search tools (T9 probe 5)

- **Date:** 2026-12-15 (UTC 08:00 to 08:11)
- **Result:**

  | Tool | Result |
  | --- | --- |
  | Toolbox over MCP | **pass** (tool discovery and a tool call complete; a zero-match search ends the run, see [probe 8](2026-12-15-toolbox-zero-match.md)) |
  | A2A (`a2a`, protocol 1.0) | **pass** (Claude caller to Claude target) |
  | Memory search (`memory_search_preview`) | **fail** for Claude; the GPT control with the identical tool recalls the memory |
  | Browser automation | **not probed**: needs an Azure Playwright workspace connection, and the `Microsoft.LoadTestService` resource provider is not registered in the validation subscription |

- **Script:** [`scripts/probes/p05_prompt_agent_tools.py`](../../scripts/probes/p05_prompt_agent_tools.py)
  (`toolbox`, `a2a` and `memory` sub-commands)
- **SDK:** `azure-ai-projects` 2.12.0 with preview opt-in; agents invoked through the
  agent-bound streamed Responses endpoint
- **Claude deployment:** Haiku 5.5 (Hosted on Azure). GPT control: the new
  `fsiws-gpt-judge` deployment (gpt-5.5 `2026-04-24`).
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
| Claude Haiku 5.5 | search "arithmetic", then add 1250 + 3475 + 820 | `completed`: `mcp_list_tools`, `tool_search` (matched `synthetic_arithmetic`), `call_tool` ran `print(1250 + 3475 + 820)`, answer **5545**; 2,574 tokens |
| GPT control | same | `completed`, same steps, answer **5545**; 1,322 tokens |
| Claude Haiku 5.5 | find a tool that books airline flights | `tool_search` with no match, then the service ends the stream: `tool_user_error`, "A user error occurred while executing a tool call." |
| GPT control | same | same `tool_user_error` |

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
| Claude Haiku 5.5 (two runs) | `message` only; no `memory_search_call` | "I can't search stored memory with the tools I have..." (first run: tools "only let me save or delete memories") |
| GPT control (`fsiws-gpt-judge`) | `memory_search_call`, `message` | "The analyst prefers case drafts formatted as three bullet points." |

The memory exists and the platform tool works for a GPT agent. A Claude prompt
agent does not receive a usable search tool. Learn states that memory requires
Azure OpenAI chat and embedding models; this run shows the gap also covers the
agent model on the reference account.

## Browser automation

`BrowserAutomationTool` requires `project_connection_id` for an Azure Playwright
resource. The subscription has no Playwright workspace, and the
`Microsoft.LoadTestService` provider that hosts `playwrightWorkspaces` is
`NotRegistered`. Registering a provider changes subscription configuration, so it
was not done. Claude support for this tool remains undocumented and unprobed.
