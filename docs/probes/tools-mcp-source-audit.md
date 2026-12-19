# Tools, MCP and skills source audit

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Verified 2026-12-15. This is source and installed-package evidence, not a live
capability claim. Notebook execution receipts provide separate runtime evidence.

| Source | Immutable revision | Verified paths | License |
|---|---|---|---|
| [Azure SDK for Python](https://github.com/Azure/azure-sdk-for-python/tree/e5345c9da5382ac718401360bd48bda350e3e3c3/sdk/ai/azure-ai-projects/samples) | `e5345c9da5382ac718401360bd48bda350e3e3c3` | `sdk/ai/azure-ai-projects/samples/toolboxes/sample_toolboxes_crud.py`; `agents/tools/sample_toolboxes_with_search.py`; `skills/sample_skills_crud.py`; `hosted_agents/sample_toolbox_with_skill.py` (last three relative to the same samples directory) | MIT headers |
| [Agent Framework](https://github.com/microsoft/agent-framework/tree/b9385bb774ec1d3a19d736606c38618cc4c75f21/python/samples) | `b9385bb774ec1d3a19d736606c38618cc4c75f21` | `python/samples/02-agents/providers/foundry/foundry_chat_client_with_toolbox.py`; `foundry_chat_client_with_toolbox_skills.py` (same directory); `python/packages/foundry_hosting/agent_framework_foundry_hosting/_toolbox.py` | MIT root license |
| [Foundry samples](https://github.com/microsoft-foundry/foundry-samples/tree/ccdca55ace2625801e60eb3ecc9f699895aa6f19/samples/python/hosted-agents/agent-framework/responses) | `ccdca55ace2625801e60eb3ecc9f699895aa6f19` | `25-claude-foundry-toolbox/src/claude-foundry-toolbox-responses/main.py`; `22-foundry-toolbox-mcp-skills/src/agent-framework-agent-foundry-toolbox-mcp-skills-responses/main.py` (relative to linked directory) | MIT root license |
| [LAB730 healthcare agents](https://github.com/microsoft/LAB730-ignite-2026-healthcare-agents/tree/25b096fc08c520e60e65233dd54bc5dd30126aef) | `25b096fc08c520e60e65233dd54bc5dd30126aef` | `chapters/chapter2-foundation-models/answer-key/mcp/medimageparse-server/server.py` | MIT root license and source header |

The SDK calls are `toolboxes.create_version(...)`,
`toolboxes.update(name, default_version=version)`, `skills.create(name,
inline_content=SkillInlineContent(...))` and `skills.update(name,
default_version=version)`. Skills attach through
`ToolboxSkillReference(name=..., version=...)`. An immutable toolbox endpoint is
`<project-endpoint>/toolboxes/<name>/versions/<version>/mcp?api-version=v1`.
`ToolSearchToolboxTool()` belongs in the persisted toolbox version. It changes
MCP discovery to the `tool_search` and `call_tool` meta-tools. It is not a client
flag. `CodeInterpreterToolboxTool` supports optional name, description and
container; absent container means automatic allocation. No function-toolbox
subclass exists in the inspected SDK 2.12 surface.

The installed packages expose a material source/sample difference:
`agent-framework-foundry==2.0.0` does not implement `FoundryToolbox`. The lazy
`agent_framework.foundry` namespace resolves it from the additional pinned
`agent-framework-foundry-hosting==1.0.0b261208` package; importing it directly from
`agent_framework_foundry_hosting` is also supported. That implementation supports local
`async with FoundryToolbox(credential, url=...)`; the request-context helper
returns an empty context outside hosting. It authenticates every request for
`https://ai.azure.com/.default` and adds `Foundry-Features: Toolboxes=V1Preview`.
After connection, `toolbox.functions` exposes discovered functions and
`await toolbox.call_tool(tool_name, **arguments)` invokes them.

`AnthropicFoundryClient(anthropic_client=<shared AsyncAnthropicFoundry>, model=...)`
is supported by the installed Anthropic provider. This keeps the workshop's
Entra-only client and API-version policy. The caller closes an injected client.
Use `max_tokens`, not the OpenAI `store` option. Function invocation configuration
belongs on the client. Its call-count and duration limits are best-effort after
a batch, so the notebook also enforces one operation in application code.

For skills, `FoundryToolbox(..., load_tools=False).as_skills_provider(...)`
discovers `skill://index.json` and reads skill bodies on demand. The toolbox must
be connected first, either explicitly or via the agent's tools. The
`disable_load_skill_approval` option affects skill loading only; it does not
authorize scripts or banking operations. Upload and readable-version checks must
succeed before claiming a Foundry-hosted skill works.

Approval metadata is client policy, not a server authorization boundary. Missing
metadata defaults to no approval in the inspected wrapper. Read-only hints do not
prove that a remote server is read-only. Notebook 38 therefore requires an
explicit host decision before any network activity and exposes only a fixed-code
calculation over five synthetic D02 amounts. A repeated call is denied. Unknown
search output and failed interpreter results fail explicitly.

The LAB730 adaptation is its typed FastMCP tool structure and stdio transport.
Its server does not supply a banking approval policy. The rewritten banking
scenario follows [THRSP1102](https://medius.microsoft.com/video/asset/CAPTION/THRSP1102)
at 08:39-10:48: investigation-only tools, short-lived delegated OAuth, and
traceability through a gateway. That talk is scenario evidence, not copied code
or proof that a local stdio server implements a remote OAuth gateway.

## MCP 2.3 wire compatibility

Inspection on 2026-12-15 used the locked installed SDK sources.
`mcp_types/_v2026_07_28/__init__.py` requires `cacheScope`, `resultType` and
`ttlMs` on `ListToolsResult`; the corresponding legacy
`mcp_types/_v2025_11_25/__init__.py` envelope does not. The retained direct
Foundry diagnostic failed on these three missing fields before discovery.

Agent Framework's `agent_framework/_mcp.py` documents `mcp_client` as an
already-entered, caller-owned client: wrapper cleanup leaves its lifetime to
the caller, and transport arguments cannot accompany it.
`agent_framework_foundry_hosting/_toolbox.py` supplies the authenticated
Foundry transport. Notebook 38 now composes that transport with
`mcp.Client(mode="legacy")`, followed by the caller-owned framework wrapper.
The default modern-client path is not entered a second time. Focused tests
cover ownership and cleanup: six mocked lifecycle cases and scoped Ruff passed
on 2026-12-15 (AgentBus J332). J388 later observed legacy discovery and the
expected signed interpreter output; its original diagnostic matcher failure
and separate reconciliation are retained in the [validation receipt](tools-mcp-skills.md).
The complete SDK notebook live run remains pending (T24).
