# Architecture reference

This document is for someone designing a real system, not a workshop attendee. It assumes you have completed or read the workshop labs and are deciding how to build something you intend to use.

Claims are dated against the reference resource (the reference Foundry resource, East US 2). Model, quota and capability facts were refreshed for the Claude 5.5 line-up on 2026-12-15; anything else is dated 2026-08-30 unless stated. Foundry capabilities change. The compatibility matrix at `docs/compatibility.md` is the living record.

---

## The three development paths

Three paths exist for building with Claude on Microsoft Foundry. Choose based on what you actually care about.

| Criterion | Direct Anthropic SDK on Foundry | Microsoft Agent Framework | Claude Agent SDK on Foundry |
|-----------|-------------------------------|--------------------------|----------------------------|
| Control over request shape | Full - same SDK as direct Claude API, Foundry base URL | Partial - framework mediates requests | Full - same SDK, agent layer on top |
| Portability away from Foundry | High - swap base URL to move to direct API | Low - tightly coupled to Microsoft infrastructure | Medium - SDK works against direct API too |
| Time to first working call | Minutes - one parameter change to an existing Anthropic SDK integration | Hours to days - framework setup and configuration | Minutes for single-turn; hours for agent loop |
| Operational surface | Low - you own all orchestration | High - framework manages orchestration, adds its own logs and state | Medium - you own orchestration but the SDK manages the loop |
| Prerelease risk | Low - Anthropic SDK is stable | High - the Agent Framework core is GA, but its Claude clients are still beta (2026-12-15) | Medium - Claude Agent SDK is newer than the Messages SDK |
| Capability surface on Hosted on Azure | Full within the hosting-type limits (see capability delta below) | Subject to framework's own capability wrapper | Subject to Agent SDK's wrapper; some capabilities unavailable |
| Best fit | Porting existing Claude code to Azure; API-first enterprise integration | Microsoft-centric multi-agent orchestration; deep Foundry integration | Semi-autonomous regulated workflows with bounded working directory and tool approval |

REJECTED: building the PoC on the Microsoft Agent Framework, because its Claude provider is prerelease-only and it adds operational complexity that obscures the Claude-specific concepts the workshop teaches. No notebook in the 01-36 sequence uses it; catalog modules 09 and 10 remain `designed`. The reasoning is written up in [11 - Microsoft Agent Framework](11-agent-framework.md). The Claude Agent SDK used in notebooks 30-33 is a different, generally available package.

REJECTED: using a custom HTTP client instead of the Anthropic SDK, because the SDK handles token refresh, retry logic, and request shaping correctly. A custom client would need to replicate all of that, with higher maintenance cost and more failure modes.

REJECTED: maintaining parallel implementations against both `api.anthropic.com` and the Foundry endpoint, because the capability delta means the two paths diverge in ways that require different code paths anyway. Pick one target per environment.

REJECTED: assuming the Foundry Responses API (`POST /openai/v1/responses`) is equivalent to the Messages API for all use cases, because the response schema differs and some Claude-specific fields are absent. Use the Messages API (`POST /anthropic/v1/messages`) unless you have a specific reason to use the Responses API (for example, existing OpenAI SDK tooling).

---

## Hosting types and how to prove which one you are on

Two hosting types exist for Claude on Foundry:

- **Hosted on Azure**: inference runs on Microsoft infrastructure. Azure quota pools carry the `.Azure` suffix.
- **Hosted on Anthropic**: inference is routed to Anthropic infrastructure. Azure quota pools do not carry the `.Azure` suffix.

The portal label is not authoritative for distinguishing these. The reliable method is to inspect quota consumption via the CLI:

```bash
az cognitiveservices usage list \
  --location eastus2 \
  --query "[?contains(name.value, 'claude')]" \
  -o table
```

Look at the `name.value` field:

- `AIServices.GlobalStandard.claude-opus-5-5.Azure` - Hosted on Azure
- `AIServices.GlobalStandard.claude-opus-5-5` (no `.Azure` suffix) - Hosted on Anthropic

The deployment's model `version` corroborates it: for the 5.5 models, `1` is Hosted on Anthropic and `2` is Hosted on Azure. Version numbering is per model, so quota consumption stays the primary evidence.

The probe helper `src/fsi_workshop/architecture_probe.py` automates this check and notebook 01 runs it; preflight reports the same result and also checks the model version for every role.

Reference environment result (2026-12-14, [probe record](probes/claude-foundry-2026-12-14.md)), Global Standard rows:

- `claude-opus-5-5.Azure`: 157 of 157 allocated.
- `claude-sonnet-5-5.Azure`: 500 of 500 allocated.
- `claude-haiku-5-5.Azure`: 0 of 315 allocated before the workshop's Haiku 5.5 deployment (capacity 50) was added.

The Opus 5.5 and Sonnet 5.5 pools are fully allocated to existing deployments, so there is no headroom for new ones without a quota increase request. Quota is subscription-wide per model and version, so each of the three models, and each hosting version, is a separate pool.

---

## Capability delta: Hosted on Azure vs Hosted on Anthropic

The following capabilities are absent or degraded on Hosted on Azure relative to what the direct Claude API (or Hosted on Anthropic) provides. Status is as of 2026-12-15 for the Claude 5.5 models.

| Capability | Status on Hosted on Azure | Implication |
|-----------|--------------------------|-------------|
| Code execution tool | Not available | Tool-use labs that depend on code execution must use a different tool pattern |
| Files API | Not available | Documents must be passed as base64 inline or as URL references (no `file_id`) |
| Agent Skills API | Not available | Multi-agent skill composition is not available on this hosting type |
| Programmatic tool calling | Not available | Tools must be defined inline per-request; no server-side tool registry |
| Message Batches API | Not available | Asynchronous batch jobs are not supported, and there is no batch discount; use sequential calls with client-side queuing |
| Cache diagnostics | Not available | Diagnose cache misses from the `usage` fields (`cache_creation_input_tokens`, `cache_read_input_tokens`) alone |
| Web fetch tool | Partial | The Learn Claude page contradicts itself. Probed 2026-12-15 on Haiku and Sonnet 5.5: `web_fetch_20250910` works, `web_fetch_20260318` returns 400. See [probe 4](probes/2026-12-15-web-fetch.md) |
| Server-side fallbacks | Not available | No automatic fallback to a different model if the primary is unavailable |
| `inference_geo` parameter | Not available | Cannot specify inference geography within the API call |
| Fast mode | Not available | No request-level fast-mode switch on this endpoint. `claude-opus-5-5-fast` is a separate deployment that Foundry retires on 2027-01-15 |
| Admin API | Not available | N/A for application code |
| Compliance API | Not available | N/A for application code |
| Models API | Not available | Model discovery is done via Azure resource management, not the Anthropic API |
| Claude model-deployment content filtering | Not available | Microsoft documents that Foundry does not provide built-in content filtering for Claude models at deployment time. Direct model calls require application-layer controls. |
| Foundry hosted-agent guardrails | Preview | A hosted agent can reference an RAI policy that screens agent input and output. This is separate from model-deployment filtering and must be configured on the hosted agent. |
| `anthropic-ratelimit-*` response headers | Not present | Rate-limit introspection via response headers is unavailable; use preflight capacity check |
| `temperature`, `top_p`, `top_k` | Removed from the SDK and rejected by the platform | `anthropic` 2.x has no argument for them and raises `TypeError` client-side before any network call. Raw HTTPS returns HTTP 400 under both `anthropic-version` values: `` `temperature` is deprecated for this model. `` under `2023-06-01`, a schema error ("Extra inputs are not permitted") under `2026-10-21`. Use the prompt, examples and `output_config.effort` |
| `thinking.type = "enabled"` | HTTP 400 | Use `thinking.type = "adaptive"` and `output_config.effort`. Turning thinking off is per model: `disabled` on Haiku 5.5, `between_tools` on Sonnet 5.5, no off value on Opus 5.5 ([probe 3](probes/2026-12-15-thinking-modes.md)) |
| `citations` on user text | HTTP 400 under `2026-10-21` | Citations are returned by Claude, not sent. Do not echo a previous answer's citations into a user `text` or `search_result` block |
| Long streams | 5-minute idle timeout | A stream with no event for about 5 minutes is closed; `anthropic` 2.x raises `APIConnectionError`. Bound `max_tokens` and handle the error |
| Vision / PDF | Partial | Base64 and URL images work. Files API for document upload does not. |
| Web search | Partial | Only `web_search_20250305` tool variant is supported |
| Claude embeddings | N/A | Anthropic ships no embedding model. Use `text-embedding-3-large` on Foundry for retrieval. |

### Adaptive thinking behaviour - a non-obvious hazard

Adaptive thinking is on by default on the 5.5 models. On `claude-sonnet-5` (observed 2026-08-30, on the earlier line-up), a request with a small `max_tokens` value returned HTTP 200 with `stop_reason="max_tokens"` and an empty text content block, because the thinking block consumed the full token budget before any visible output was produced. The same hazard applies to any model where adaptive thinking is on.

Code that tests `if not response_text: retry` will loop incorrectly - there is nothing wrong with the call; the budget was simply too small. The correct check is:

```python
if response.stop_reason == "max_tokens":
    # budget was exhausted, not a transient failure
    raise BudgetExhausted(f"max_tokens={max_tokens} was too small for this prompt")
```

Set `max_tokens` to at least 1024 for any prompt where the thinking block may be non-trivial.

---

## Identity and network design

### Token flow

1. Application calls `DefaultAzureCredential.get_token("https://ai.azure.com/.default")`. The `/anthropic` endpoint also accepts the older `https://cognitiveservices.azure.com/.default` audience ([probe 2](probes/2026-12-15-token-scope.md)), which the workshop keeps as a documented fallback. The token must be minted in the resource's tenant, so pass `AZURE_TENANT_ID` to the credential.
2. Entra ID returns a short-lived bearer token.
3. The Anthropic SDK sends the token in the `Authorization: Bearer <token>` header to the Foundry endpoint.
4. The Foundry endpoint validates the token against Entra ID and checks the caller's RBAC role on the resource.
5. If valid, the request is forwarded to the model. If not, HTTP 401.

There is no API key in this flow. `disableLocalAuth: true` on the resource means the platform rejects any request that uses an API key, even if a key somehow existed. This is enforced at the platform layer, not merely by the application.

### RBAC roles

| Role | What it permits | What it does not permit |
|------|----------------|------------------------|
| `Cognitive Services User` | Call model endpoints (inference) | Manage deployments, read resource configuration |
| `Azure AI Developer` | Call model endpoints plus some management operations | Full resource management |
| `Cognitive Services Contributor` | Full resource management including inference | N/A |

For a PoC, `Cognitive Services User` is the minimum role needed to run the labs.

### Role assignment propagation

Entra role assignments typically propagate within 5 minutes but can take longer in large tenants. If a learner or a service principal receives an assignment and immediately tries to call the endpoint, they may get HTTP 401. The fix is to wait and retry, not to grant a higher role. The preflight checks for this and warns when a fresh assignment is detected.

---

## Embeddings

Anthropic ships no embedding model. Claude models do not produce embeddings. This is not a gap on the Foundry side; it is a product decision by Anthropic.

For retrieval-augmented generation on this stack, use `text-embedding-3-large` deployed on the same Foundry resource. Embed documents with the embedding model; query with the embedding model; pass retrieved chunks to Claude via the Messages API.

Do not imply to customers that Claude does embeddings. It does not.

---

## Capacity as a first-class architectural constraint

The published pay-as-you-go default for the 5.x models is 40 RPM, 40,000 input tokens per
minute (ITPM) and 8,000 output tokens per minute (OTPM), per model and version, shared across the
subscription. An individual deployment can report a different allocation; preflight reads each
deployment's own `rateLimits`. In the reference environment (queried 2026-12-14, East US 2):

- `claude-opus-5-5`: 157 RPM and 157,000 configured input tokens per minute.
- `claude-sonnet-5-5`: 500 RPM and 500,000 configured input tokens per minute.
- Haiku 5.5 (the `small` role): 50 RPM and 50,000 configured input tokens per minute.

OTPM is a separate limit that the deployment's `rateLimits` pair does not report.
For the workshop's large-input profile, ITPM binds before RPM. At an average of
2,500 uncached input tokens per request:

- At the 40,000 ITPM default, a model saturates at 16 concurrent requests (40,000 / 2,500 = 16).
- The reference Haiku 5.5 deployment saturates at 20 (50,000 / 2,500 = 20).

For a system that will carry real customer traffic, capacity planning must happen before architecture is finalised. Key questions:

- What peak RPM does the use case require?
- What is the average uncached input token count (use `count_tokens` to measure, not estimate)?
- What is the expected output-token count, and does it fit the separate OTPM limit?
- Is the required throughput achievable within all three ceilings, or does it require a quota increase request?
- How does the system behave when it hits the ceiling? Client-side queuing with exponential back-off is required; there is no server-side queue.

Note: `count_tokens` and `messages` report identical `input_tokens` counts on the same payload (verified: 297 tokens on a test payload, 2026-08-30, on the earlier Sonnet 5 line-up). Do not promise a delta in either direction. `count_tokens` is for sizing prompts, not predicting a bill.
