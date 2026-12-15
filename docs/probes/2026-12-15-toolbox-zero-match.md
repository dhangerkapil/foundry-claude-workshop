# Toolbox tool search with zero matches (T9 probe 8)

- **Date:** 2026-12-15. Direct MCP evidence reused from T7; agent-level evidence
  recorded by T9 probe 5 at 08:11 UTC.
- **Result:** fail: a zero-match `tool_search` still ends the whole agent run,
  for a Claude prompt agent and a GPT prompt agent alike. The August known issue
  `toolbox-tool-search-ends-run` reproduces with a new error shape.
- **Evidence:** [`foundry-sdk-2-12.md`](foundry-sdk-2-12.md) (T7, direct MCP) and
  [`2026-12-15-prompt-agent-tools.md`](2026-12-15-prompt-agent-tools.md) (T9, agent loop)

| Layer | Request | Observed |
| --- | --- | --- |
| Direct MCP to the toolbox endpoint (T7) | `tools/call` `tool_search` with a deliberately unmatched query | HTTP 200, `result.isError=true`, "No tools matched query ... Try a broader query." |
| Claude Haiku 5.5 prompt agent with the toolbox as an `mcp` tool (T9) | "find a tool that books airline flights" | `mcp_list_tools` completed; `tool_search` `{"query": "book airline flights", "limit": 5}` sent; the service then ended the stream with `tool_user_error`: "A user error occurred while executing a tool call." No answer |
| GPT control agent, identical binding (T9) | same | same `tool_user_error` |
| Same Claude agent, matching query (T9) | search "arithmetic", then compute | `completed`, answer 5545 |

So the MCP server reports a semantic tool error, and the Foundry agent runtime
turns that tool error into a run-ending HTTP 400 instead of returning it to the
model. The model never gets the chance to say "no such tool". Earlier wording said
the zero-match search itself returned a 400; the 400 comes from the agent runtime.

Workaround for the labs: list tools explicitly in small toolboxes, or call the
toolbox from a client runtime (Agent Framework `FoundryToolbox`, as notebook 38
does) that can surface the MCP error to Claude itself.
