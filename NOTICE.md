# NOTICE

This repository is an independent teaching asset. It is not an official
Microsoft or Anthropic product, and nothing in it should be read as a support
commitment from either company.

## Third-party software used at runtime

Installed from PyPI as declared dependencies; not vendored into this
repository. Each retains its own licence.

| Package | Publisher | Licence | Used for |
| --- | --- | --- | --- |
| `anthropic` | Anthropic | Apache-2.0 | Messages API client, Foundry transport |
| `azure-identity` | Microsoft | MIT | Entra ID credential chain and token providers |
| `azure-search-documents` | Microsoft | MIT | Retrieval lab (optional group) |
| `azure-monitor-opentelemetry` | Microsoft | MIT | Telemetry lab (optional group) |
| `pydantic`, `pydantic-settings` | Pydantic Services | MIT | Typed configuration and schemas |
| `PyYAML` | PyYAML contributors | MIT | Model contract and catalogue parsing |
| `rich` | Will McGugan | MIT | Preflight and CLI rendering |
| `httpx` | Encode | BSD-3-Clause | Direct REST probes used in negative tests |
| `jsonschema` | Julian Berman | MIT | Structured-output validation |
| `claude-agent-sdk` | Anthropic | MIT | Agent SDK labs (optional group) |
| `agent-framework-core`, `agent-framework-foundry`, `agent-framework-anthropic` | Microsoft | MIT | Agent Framework labs (GA core; the Claude clients are beta) |
| `agent-framework-a2a` | Microsoft | MIT | Notebook 48 A2A executor and client (beta) |
| `a2a-sdk` | A2A Project (Linux Foundation) | Apache-2.0 | Notebook 48 A2A server routes, card resolver and types |

## Adapted material

Anything derived from an upstream sample is recorded here with the upstream
source and licence. Adaptation means the structure or approach was reused; the
example scenarios, data, and teaching narrative are original to this repository.

| Local path | Upstream source | Licence | Nature of adaptation |
| --- | --- | --- | --- |
| `src/fsi_workshop/toolbox_lab.py`, notebook 38 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/toolboxes/sample_toolboxes_crud.py` and `sdk/ai/azure-ai-projects/samples/agents/tools/sample_toolboxes_with_search.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | Staged toolbox versions, explicit default promotion and search-meta-tool pattern; original fixed synthetic calculator and host policy |
| `src/fsi_workshop/toolbox_lab.py`, notebook 38 | `microsoft/agent-framework`, `python/samples/02-agents/providers/foundry/foundry_chat_client_with_toolbox.py`, SHA `b9385bb774ec1d3a19d736606c38618cc4c75f21`; `microsoft-foundry/foundry-samples`, `samples/python/hosted-agents/agent-framework/responses/25-claude-foundry-toolbox/src/claude-foundry-toolbox-responses/main.py`, SHA `ccdca55ace2625801e60eb3ecc9f699895aa6f19` | MIT (Microsoft Corporation) | Local async Toolbox lifecycle and Claude client composition, adapted to shared Entra helpers and a single approved fixed operation |
| `src/fsi_workshop/skills_lab.py`, notebook 39 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/skills/sample_skills_crud.py` and `sdk/ai/azure-ai-projects/samples/hosted_agents/sample_toolbox_with_skill.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | GA versioned procedure creation and pinned toolbox references; original credit and SAR text, no deletion calls |
| `src/fsi_workshop/skills_lab.py`, notebook 39 | `microsoft/agent-framework`, `python/samples/02-agents/providers/foundry/foundry_chat_client_with_toolbox_skills.py`, SHA `b9385bb774ec1d3a19d736606c38618cc4c75f21`; `microsoft-foundry/foundry-samples`, `samples/python/hosted-agents/agent-framework/responses/22-foundry-toolbox-mcp-skills/src/agent-framework-agent-foundry-toolbox-mcp-skills-responses/main.py`, SHA `ccdca55ace2625801e60eb3ecc9f699895aa6f19` | MIT (Microsoft Corporation) | Progressive MCP skill loading, rewritten with exact selected-procedure read approval and no script permission |
| `src/fsi_workshop/banking_mcp.py`, notebook 40 | `microsoft/LAB730-ignite-2026-healthcare-agents`, `chapters/chapter2-foundation-models/answer-key/mcp/medimageparse-server/server.py`, SHA `25b096fc08c520e60e65233dd54bc5dd30126aef` | MIT (Microsoft Corporation) | Typed FastMCP decorator and stdio pattern, updated for MCP 2.2's MCPServer; independent banking policy, projection and audit implementation |
| `src/fsi_workshop/a2a_kyc.py`, notebook 48 | `microsoft/agent-framework`, tag `python-1.27.0`, `python/samples/04-hosting/a2a/agent_framework_to_a2a.py` and `python/samples/02-agents/a2a/a2a_agent_as_function_tools.py`, SHA `5aac71c017b46647006afc475825accb54694523` | MIT (Microsoft Corporation) | A2A server assembly (`DefaultRequestHandler`, `InMemoryTaskStore`, agent-card and JSON-RPC Starlette routes) and card discovery with `A2ACardResolver` feeding `A2AAgent`; rewritten to use `A2AExecutor` over deterministic and Claude KYC specialists, carried by `httpx.ASGITransport` with no port |
| `src/fsi_workshop/research_harness.py`, `13-agent-framework-and-workflows/skills/concentration-risk/`, notebook 47 | `microsoft/agent-framework`, `python/samples/02-agents/harness/build_your_own_claw/claw_step03_scaling_capabilities.py` and `python/samples/02-agents/harness/build_your_own_claw/skills/risk-scoring/` (its SKILL.md, references/risk-bands.md and scripts/risk_score.py files upstream, adapted rather than vendored: <https://github.com/microsoft/agent-framework/tree/b9385bb774ec1d3a19d736606c38618cc4c75f21/python/samples/02-agents/harness/build_your_own_claw/skills/risk-scoring>), SHA `b9385bb774ec1d3a19d736606c38618cc4c75f21` | MIT (Microsoft Corporation) | `create_harness_agent` with file skills and an approval-required action tool; HHI score and bands reused. Rewritten for a wealth desk: no skill scripts, web search, shell, memory or background agents; the action tool only records a proposal for the advisor |
| `src/fsi_workshop/knowledge_iq_live.py`, notebooks 41-42 | `Azure/azure-sdk-for-python`, `sdk/search/azure-search-documents/samples/sample_agentic_retrieval.py`, SHA `cd74172428c91699eb8edc98fd71663d7f724b98` | MIT (Microsoft Corporation) | Minimal extractive knowledge source/base request pattern; Entra-only adapter, synthetic D05 data, fail-closed filters and no cleanup calls |
| `src/fsi_workshop/knowledge_iq.py` | `microsoft/ignite26-BRK300`, `python/foundry-iq-mr1-kb/main.py`, SHA `f0f2d75552bc76ded01aeb8d365acf6eaea91a60` | MIT (Microsoft Corporation) | Extractive `ref_id` to Search-reference join, rewritten with strict source and authorization checks |
| `src/fsi_workshop/knowledge_iq_live.py`, notebook 43 | `microsoft/ignite26-LAB664`, `src/workbench/src/cu.ts`, SHA `a08d3f377c1b7512d87a5a8709fd88c6d47a0f7f` | MIT (Microsoft Corporation) | Keyless Content Understanding operation and same-origin bounded polling pattern; D04 loan/KYC scenario and confidence gate are original |

The notebook 36 runtime in `src/hosted_agents/fsi-claude-agent-sdk/` adapts
`microsoft-foundry/foundry-samples`,
`samples/python/hosted-agents/bring-your-own/invocations/claude-agent-sdk`,
revision `ccdca55ace2625801e60eb3ecc9f699895aa6f19` (MIT). Its model environment
variables select configured Foundry deployments.

## Data

All data under `data/synthetic/` is generated for teaching. It contains no real
customers, accounts, claims, transactions, or filings. Names, identifiers, and
balances are fabricated and any resemblance to a real person or institution is
coincidental. See `docs/governance/data-handling.md`.

## Trademarks

Microsoft, Azure, and Microsoft Foundry are trademarks of the Microsoft group of
companies. Claude and Anthropic are trademarks of Anthropic PBC. Use of these
names is descriptive and does not imply endorsement.

## Documentation quotations

Capability claims in `docs/compatibility/` cite primary Microsoft Learn and
Anthropic documentation by URL and retrieval date rather than reproducing the
source text, except for short factual error strings returned by the live API,
which are reproduced verbatim so learners can match them against what they see.

## Evaluation and observability lab adaptations (T19)

Attribution records source reuse; it does not claim live service support.

| Local path | Upstream path and revision | Licence | Adaptation |
| --- | --- | --- | --- |
| `src/fsi_workshop/tracing_lab.py`, notebook 53 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/agents/sample_external_agents_crud.py`, `sdk/ai/azure-ai-projects/samples/agent_insights/sample_agent_insights_on_demand.py` and `agent_insights_util.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | External-agent registration, disabled monitor and on-demand Insights pattern; real synthetic Claude trace, no fictional seed traces or deletion code |
| `src/fsi_workshop/tracing_lab.py`, notebook 53 | `microsoft/agent-framework`, `python/samples/02-agents/observability/microsoft_opentelemetry_distro.py`, SHA `b9385bb774ec1d3a19d736606c38618cc4c75f21` | MIT (Microsoft Corporation) | Microsoft OpenTelemetry setup; Entra exporter and explicitly disabled automatic content capture |
| `src/fsi_workshop/evaluation_lab.py`, notebook 54 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/evaluations/sample_evaluations_builtin_with_inline_data.py`, `sample_multiturn_conversation_evaluation.py` and `sample_rubric_evaluator_manual.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | Built-in, safety-rubric and conversation-level request construction; original Meridian complaints scenario and durable receipts |
| `src/fsi_workshop/redteam_lab.py`, notebook 55 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/evaluations/sample_redteam_evaluations.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3`; `microsoft/agent-framework`, `python/samples/05-end-to-end/evaluation/red_teaming/red_team_agent_sample.py`, SHA `b9385bb774ec1d3a19d736606c38618cc4c75f21` | MIT (Microsoft Corporation) | Cloud target and local callback API patterns; bounded original Claude callback, untrusted-role validation and retained error evidence |
| `src/fsi_workshop/release_gate_lab.py`, notebook 56 | `microsoft/ignite26-LAB663`, `src/lab.py`, SHA `f5b60e97fe37af255c82d6bb057747f48a6a76b3` | MIT (Microsoft Corporation) | Atomic state receipts and complete per-case quality comparison; optimizer request fields independently checked against the installed SDK |
| `governance/release_gate/`, notebook 56 | `microsoft/ignite26-LAB661`, `src/policy/guard_demo.py`, SHA `d0dddf1f52204c080f101b34573298ae54fb4ce4`; `responsibleai/ASSERT`, `assert_ai/integrations/acs/guard.py`, SHA `45da4c56768436dd255cd0a0fe8bb7cf7d7e466c` | MIT (Microsoft Corporation) | Callable `guard_target` enforcement and explicit `AgentControlBlocked` handling; release Rego policy, held-out split and approval-digest checks are original |

## T20 secure and govern

- `governance/payment_controls/run_acs.py`, notebook 57: the pattern of evaluating a target behind an Agent Control Specification guard and handling a blocked call explicitly comes from Microsoft ignite26-LAB661, `src/policy/guard_demo.py`, commit `d0dddf1f52204c080f101b34573298ae54fb4ce4` (MIT, Microsoft Corporation; licence checked in the local clone). The case runner, the payment Rego policy and the Python reference evaluator are original. Its CC BY-SA documentation is not copied.
- `governance/payment_controls/manifest.yaml`: written to the published Agent Control Specification format (microsoft/agent-governance-toolkit, commit `4545eb1422064064acc067721d857727a13c3a65`, linked as a reference). No manifest text was copied; its rules are original to POL-PAY-001.
- Notebook 58 (`src/fsi_workshop/agent_governance.py`) and notebook 59 (`src/fsi_workshop/ai_gateway.py`) are original workshop code written from Microsoft Learn documentation. The APIM policy XML in notebook 59 follows the documented `llm-token-limit`, `llm-emit-token-metric` and `authentication-managed-identity` policies; no sample repository was adapted.

## Hosted, routine, memory and voice lab adaptations (T18)

Reviewers accepted notebooks 49 and 51 on 17 December 2026. On 18 December,
service logs resolved the dispatch usage question for 50. Notebook 52
remained on hold for missing Claude usage. See the
[validation report](WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
for the scope of each run. The table below documents source reuse.

| Local path | Upstream path and revision | Licence | Adaptation |
| --- | --- | --- | --- |
| `src/fsi_workshop/routines_lab.py`, notebook 50 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/hosted_agents/sample_routines_with_schedule_trigger.py` and `sample_routines_with_dispatch.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | Schedule and dispatch API pattern; bounded matching-run poll, disabled-at-rest schedule, synthetic pending records and no deletion |
| `src/fsi_workshop/case_memory.py`, notebook 51 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/memories/sample_memory_basic.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | Separate GPT chat/embedding memory definition, update and search; one-hour TTL and minimized synthetic preference |
| `src/fsi_workshop/case_memory.py`, notebook 51 | `BethanyJep/Foundry-Agents`, `demo3-run-hosted/src/caldova-ops-runtime/runtime.py`, SHA `bed7bf4caccd89464efe53e3d97358ee4fdd4ccb` | MIT | Durable case and operation-ID pattern; original local single-writer journal that refuses uncertain remote-effect replay |
| `src/fsi_workshop/voice_lab.py`, notebook 52 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/agents/voice/` files `sample_voice_agent_basic.py`, `sample_voice_agent_with_tools.py`, `sample_voice_agent_realtime_audio_conversation_async.py`, `sample_voice_agent_realtime_function_tool_async.py`, and `voice_sample_util.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | Self-deployed cascaded voice, PCM/transcript events and completed-response tool dispatch; bounded synchronous file exchange and original synthetic bank-app authorization fixture |
| `src/hosted_agents/fsi-hardened-agent/azure.yaml`, notebook 49 | `microsoft-foundry/foundry-samples`, `samples/python/hosted-agents/agent-framework/responses/25-claude-foundry-toolbox/azure.yaml`, SHA `ccdca55ace2625801e60eb3ecc9f699895aa6f19` | MIT (Microsoft Corporation) | Python hosted Responses manifest and immutable toolbox endpoint pattern |
| `src/fsi_workshop/hosted_lab.py`, `src/hosted_agents/fsi-hardened-agent/azure.yaml`, notebook 49 | `microsoft/ignite26-BRK240`, `src/deal-economics/azure.yaml` and `infra/guardrail.json`, SHA `6e62b97599969a24d566557f6ffac467250e6076` | MIT (code only) | Existing-project manifest, scoped RAI attachment and FQDN egress payload; no CC BY-SA prose copied |
| `scripts/provision_hosted_lab.py`, notebook 49 | `Azure/azure-sdk-for-python`, `sdk/ai/azure-ai-projects/samples/hosted_agents/rbac_util.py`, SHA `e5345c9da5382ac718401360bd48bda350e3e3c3` | MIT (Microsoft Corporation) | Account-scope Foundry User readback for the new hosted identity |

## T21 operate and cost

The notebook 60 cost comparison and routing discussion adapt design patterns, with independently written Python, from these MIT-licensed sources:

- Microsoft ignite26-LAB663, `src/lab.py`, commit `f5b60e97fe37af255c82d6bb057747f48a6a76b3`: compare model usage/cost alongside quality. Its separately licensed CC BY-SA documentation is not copied.
- julianamarialop/Agent-Cost-Math, `agent_cost.py`, commit `272838defc8f45d8264e2c564b1d1fd127dbe7db`: explicit token pricing and architecture/case denominators.

See [source audit](docs/probes/operate-cost-source-audit.md). Claude input/cache fields are accounted separately; OpenAI cached-input subtraction is not reused. Notebook 61 retry and boundary helpers are original workshop code.

## Attribution audit — 2026-12-16

The release-preparation audit reconciled the attribution paths and full commit
SHAs above with this repository's pinned source-audit documents. All 19 distinct
local destination paths exist. The upstream license evidence and the boundary
between MIT code and separately licensed prose remain in the
[tools/MCP](docs/probes/tools-mcp-source-audit.md),
[hosted](docs/probes/hosted-source-audit.md),
[voice](docs/probes/voice-source-audit.md),
[knowledge/IQ](docs/probes/knowledge-iq.md),
[evaluation](docs/probes/evaluate-observe-improve.md) and
[operate/cost](docs/probes/operate-cost-source-audit.md) source records.
The audit used the pinned records. It did not recheck every upstream license file.
