# Primary sources

This workshop cites primary sources only. Any claim made in a lab README, in the compatibility matrix, or in governance documentation must trace to one of the sources listed here, or to a dated reproducible probe (see `CONTRIBUTING.md` for the evidence standard).

If a link has moved, that is a signal to re-verify the claim it supported - not just to fix the URL. A moved page often means the content has changed.

---

## Claude platform

| Topic | Source | URL | Why it matters |
|-------|--------|-----|----------------|
| Intro to Claude | Anthropic platform docs | https://platform.claude.com/docs/en/intro | Entry point for Claude API concepts and capabilities |
| Claude Cookbook | Anthropic platform docs | https://platform.claude.com/cookbook | Worked examples for common Claude patterns |
| Pricing | Anthropic platform docs | https://platform.claude.com/docs/en/about-claude/pricing | Token costs per model - used to calculate per-lab cost ceilings |
| Models overview | Anthropic platform docs | https://platform.claude.com/docs/en/about-claude/models/overview | Canonical model names, context windows, and feature support |
| Prompt caching | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/prompt-caching | Cache breakpoints, TTL, and pricing implications |
| Tool use | Anthropic platform docs | https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview | Tool schema, invocation, and result formats |
| Extended thinking | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/extended-thinking | Budget tokens, streaming, and when to use it |
| Structured outputs | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/structured-outputs | JSON mode and schema enforcement |
| Citations | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/citations | Source grounding for RAG use cases |
| Token counting | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/token-counting | Client-side token counting before sending a request |
| Compaction | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/compaction | Server-side compaction beta, trigger minimum and billed iterations (notebook 37) |
| Task budgets | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/task-budgets | Advisory task budget, minimum total and how it differs from max_tokens (notebook 37) |
| Message threads | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/message-threads | Server-held threads, retention and the compaction forms a thread accepts (notebook 37) |
| Effort | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/effort | Effort levels and per-message effort (notebooks 18 and 37) |
| Mid-conversation system messages and tool changes | Anthropic platform docs | https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages | Operator instructions after a user turn; Foundry availability measured in notebook 37 |

---

## Claude Agent SDK and Claude Code

| Topic | Source | URL | Why it matters |
|-------|--------|-----|----------------|
| Agent SDK overview | Claude Code docs | https://code.claude.com/docs/en/agent-sdk/overview | Architecture and concepts for the Claude Agent SDK |
| Python SDK repository | GitHub - anthropics | https://github.com/anthropics/claude-agent-sdk-python | Source, changelog, and issue tracker for the Python SDK |
| Claude Code docs | Claude Code docs | https://code.claude.com/docs | Top-level documentation for Claude Code and the Agent SDK |

---

## Microsoft Foundry

| Topic | Source | URL | Why it matters |
|-------|--------|-----|----------------|
| Foundry documentation | Microsoft Learn | https://learn.microsoft.com/azure/ai-foundry/ | Platform documentation for Microsoft Foundry - endpoints, deployment types, quotas |
| foundry-samples hosted agents | GitHub - microsoft-foundry | https://github.com/microsoft-foundry/foundry-samples/tree/main/samples/python/hosted-agents | Reference samples for hosted agents on Foundry |
| azure-ai-projects Python samples | GitHub - Azure SDK | https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/ai/azure-ai-projects/samples | SDK samples for `azure-ai-projects`, the Python client for Foundry |

---

## Microsoft Agent Framework

| Topic | Source | URL | Why it matters |
|-------|--------|-----|----------------|
| Agent Framework Python samples | GitHub - microsoft | https://github.com/microsoft/agent-framework/tree/main/python/samples | Reference implementations using the Microsoft Agent Framework |
| Agent Framework case samples | GitHub - microsoft | https://github.com/microsoft/Agent-Framework-Samples/tree/main/09.Cases | Industry-specific case samples including FSI patterns |
| Agent Framework Python, tag python-1.27.0: Anthropic provider | GitHub - microsoft | https://github.com/microsoft/agent-framework/tree/5aac71c017b46647006afc475825accb54694523/python/packages/anthropic | Pinned source of `AnthropicFoundryClient` used in notebook 45 |
| Agent Framework Python, tag python-1.27.0: middleware samples | GitHub - microsoft | https://github.com/microsoft/agent-framework/tree/5aac71c017b46647006afc475825accb54694523/python/samples/02-agents/middleware | Pinned agent, chat and function middleware patterns (notebook 45) |
| Agent Framework Python, tag python-1.27.0: workflow samples | GitHub - microsoft | https://github.com/microsoft/agent-framework/tree/5aac71c017b46647006afc475825accb54694523/python/samples/03-workflows | Pinned human-in-the-loop and checkpoint workflow patterns (notebook 46) |
| Agent Framework Python, tag python-1.27.0: harness package | GitHub - microsoft | https://github.com/microsoft/agent-framework/tree/5aac71c017b46647006afc475825accb54694523/python/packages/core/agent_framework/_harness | Pinned source of `create_harness_agent` (notebook 47) |
| Agent Framework harness sample `build_your_own_claw` (commit b9385bb) | GitHub - microsoft | https://github.com/microsoft/agent-framework/tree/b9385bb774ec1d3a19d736606c38618cc4c75f21/python/samples/02-agents/harness/build_your_own_claw | Harness-with-skills pattern adapted in notebook 47 |
| Agent Framework workflows overview | Microsoft Learn | https://learn.microsoft.com/agent-framework/user-guide/workflows/overview | Executors, edges, requests and checkpoints (notebook 46) |
| Agent Skills specification | Agent Skills | https://agentskills.io/ | `SKILL.md` format used by the notebook 47 skills |
| Agent2Agent (A2A) protocol | A2A project | https://a2a-protocol.org/ | Agent cards, JSON-RPC tasks and task states (notebook 48) |
| Host an agent-to-agent server | Microsoft Learn | https://learn.microsoft.com/azure/foundry/agents/how-to/host-agent-to-agent-server | Foundry route for hosting an A2A server (notebook 48 stretch) |
| Agent-to-agent tool | Microsoft Learn | https://learn.microsoft.com/azure/foundry/agents/how-to/tools/agent-to-agent | Foundry A2A tool for calling remote agents (notebook 48) |
| FinCEN guidance (SAR narratives) | FinCEN | https://www.fincen.gov/resources/statutes-regulations/guidance | Primary guidance on SAR narrative content (notebook 46) |

---

## Azure identity

| Topic | Source | URL | Why it matters |
|-------|--------|-----|----------------|
| azure-identity Python docs | Microsoft Learn | https://learn.microsoft.com/python/api/overview/azure/identity-readme | Credential types, DefaultAzureCredential chain, and managed identity - the authentication layer this workshop depends on |

---

## Tools, MCP and skills

| Topic | Primary source | Why it matters |
| --- | --- | --- |
| Versioned Toolbox | https://learn.microsoft.com/azure/foundry/agents/concepts/toolbox-overview | Stable/default versus immutable version endpoints |
| Foundry Skills | https://learn.microsoft.com/azure/foundry/agents/how-to/tools/skills | Project procedures and MCP resource delivery; distinct from Anthropic Skills |
| FastMCP teaching pattern | https://github.com/microsoft/LAB730-ignite-2026-healthcare-agents/tree/25b096fc08c520e60e65233dd54bc5dd30126aef/chapters/chapter2-foundation-models/answer-key/mcp | Typed stdio tool structure; MIT source, adapted independently for banking |
| Banking investigation boundary | https://medius.microsoft.com/video/asset/CAPTION/THRSP1102 | 08:39-10:48 scenario inspiration: investigation tools and gateway traceability; no transcript copied |

Pinned sample paths, revisions and licenses are in [NOTICE](../NOTICE.md) and the
[source audit](probes/tools-mcp-source-audit.md). Source inspection does not replace
the notebook's dated live evidence.

## Knowledge and IQ

Checked on 2026-12-15. These service contracts do not replace the dated live
receipts in the Knowledge and IQ concept document.

| Topic | Source | URL | Why it matters |
| --- | --- | --- | --- |
| Agentic retrieval | Microsoft Learn | https://learn.microsoft.com/azure/search/agentic-retrieval-overview | Minimal extractive retrieval and the GPT planner boundary |
| Knowledge bases | Microsoft Learn | https://learn.microsoft.com/azure/search/agentic-retrieval-how-to-create-knowledge-base | Source and knowledge-base setup |
| Document permissions | Microsoft Learn | https://learn.microsoft.com/azure/search/search-document-level-access-overview | Native permission enforcement versus application security trimming |
| CU models and deployments | Microsoft Learn | https://learn.microsoft.com/azure/ai-services/content-understanding/concepts/models-deployments | Supported GPT and embedding mappings, usage accounting |
| CU service limits | Microsoft Learn | https://learn.microsoft.com/azure/ai-services/content-understanding/service-limits | Text input support and page metering |
| CU regions | Microsoft Learn | https://learn.microsoft.com/azure/ai-services/content-understanding/language-region-support | Resource region prerequisites |
| Web IQ overview | Microsoft Learn | https://learn.microsoft.com/web-iq/overview | Separate paid service and application identity |
| Web IQ Scopes | Microsoft Learn | https://learn.microsoft.com/web-iq/guides/create-scopes | Include/exclude source controls and strict scope failure behavior |
| Web IQ identity | Microsoft Learn | https://learn.microsoft.com/web-iq/reference/authorized-resources | App-only customer access and application profiles |
| Web IQ prices | Microsoft Learn | https://learn.microsoft.com/web-iq/resources/pricing | Separate query charges |

## Verification cadence

Links are checked by CI on a scheduled basis. A link returning 404 is flagged as a failing check and must be resolved before the next release.

The compatibility matrix (`config/compatibility.yaml`) is re-verified on a cadence documented in the matrix itself. Because Foundry capabilities change, a claim that was accurate at release may not be accurate six months later. The matrix entry includes the last-verified date for exactly this reason.

When a link moves, open an issue, fix the URL, and re-read the page to confirm the claim the link was supporting is still accurate. Do not close the issue until both the URL and the claim have been verified.

## Hosted, routine, memory and voice sources

The 2026-12-15 source audits below distinguish documented interfaces from a
successful live exercise. Exact MIT adaptation paths and SHAs are in
[NOTICE](../NOTICE.md).

| Topic | Primary source |
| --- | --- |
| Hosted agents | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents |
| Hosted guardrails | https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails |
| Routines | https://learn.microsoft.com/azure/foundry/agents/concepts/routines |
| Memory | https://learn.microsoft.com/azure/foundry/agents/concepts/what-is-memory |
| Cascaded voice | https://learn.microsoft.com/azure/foundry/agents/how-to/configure-voice-agent |
| Claude models | https://learn.microsoft.com/azure/foundry/foundry-models/how-to/use-foundry-models-claude |
| Pinned memory API sample | https://github.com/Azure/azure-sdk-for-python/blob/e5345c9da5382ac718401360bd48bda350e3e3c3/sdk/ai/azure-ai-projects/samples/memories/sample_memory_basic.py |
| Pinned durable case sample | https://github.com/BethanyJep/Foundry-Agents/blob/bed7bf4caccd89464efe53e3d97358ee4fdd4ccb/demo3-run-hosted/src/caldova-ops-runtime/runtime.py |
| Pinned voice samples | https://github.com/Azure/azure-sdk-for-python/tree/e5345c9da5382ac718401360bd48bda350e3e3c3/sdk/ai/azure-ai-projects/samples/agents/voice |

See the [memory source audit](probes/memory-source-audit.md) and
[voice source audit](probes/voice-source-audit.md) for the precise claims and limits.

The [hosted source audit](probes/hosted-source-audit.md) pins the MIT manifest,
egress payload and identity samples. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
tracks notebook execution separately from these source audits.

## Operate and cost primary sources

Accessed 2026-12-15 for notebooks 60-61; quoted claims appear in the [source audit](probes/operate-cost-source-audit.md).

- [Model router APIs](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-apis)
- [Model router supported models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)
- [Foundry Cost Control](https://learn.microsoft.com/azure/foundry/concepts/cost-controls)
- [Claude quotas and limits](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-quotas-limits)
- [Claude billing](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-billing)
- [AI Gateway llm-token-limit policy](https://learn.microsoft.com/azure/api-management/llm-token-limit-policy)

## Evaluation, observability and release gates

These primary sources are cited by notebooks 53-56. Exact adapted MIT sample
paths and revisions appear in [NOTICE](../NOTICE.md); the
[evidence ledger](probes/evaluate-observe-improve.md) separates source inspection
from successful live execution and records the cloud-storage prerequisite.

| Topic | Primary source | Why it matters |
| --- | --- | --- |
| External-agent registration | https://learn.microsoft.com/azure/foundry/agents/how-to/register-external-agent | Metadata registration and OpenTelemetry identity; registration is not hosting or evidence of ingestion |
| Agent Insights | https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights | Separate GPT-5.5-or-later judge and on-demand trace analysis |
| Azure Monitor log query API | https://learn.microsoft.com/azure/azure-monitor/logs/api/overview | Read-only verification that the exact emitted trace was ingested |
| Cloud evaluation | https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation | Cloud evaluator and target contracts; local SDK results do not establish this service path |
| Agent optimizer overview | https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview | Optimizer prerequisites and the maturity claims retained in the compatibility matrix |
| Claude in Microsoft Foundry | https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models | Claude hosting and feature boundaries for the evaluated target |
| Pinned optimizer and promotion sample | https://github.com/microsoft/ignite26-LAB663/tree/f5b60e97fe37af255c82d6bb057747f48a6a76b3 | Candidate/evidence state and per-case comparison patterns |
| Pinned ASSERT/ACS sample | https://github.com/microsoft/ignite26-LAB661/tree/d0dddf1f52204c080f101b34573298ae54fb4ce4 | Callable target policy enforcement in the separate governance environment |
| Pinned ASSERT ACS integration | https://github.com/responsibleai/ASSERT/tree/45da4c56768436dd255cd0a0fe8bb7cf7d7e466c | Actual guard runtime and explicit blocked-result handling |
