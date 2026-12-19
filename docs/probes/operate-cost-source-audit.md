# Operate and cost: source audit

Verified on **2026-12-15** by reading the primary documentation below (HTTP 200)
and the two named sample revisions. This is a documentation/source audit, not a
positive live router or gateway result. See the separate
[router probe](2026-12-15-api-versions-router.md) for the observed environment
failures. No deployment, provider attestation, gateway policy or cost control was
created by this audit.

## Router requirements and limits

| Primary source | Verified claim |
| --- | --- |
| [Model router APIs](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-apis) | "Set `model` to `auto` to use Auto (model router without a deployment, preview), or set it to the name of your model router deployment." Auto does not require a separate named router deployment. |
| [Model router APIs](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-apis) | "The Messages API has no project endpoint." Use the resource endpoint `/anthropic/v1/messages`, Entra authentication, and the required `max_tokens`. The SDK base URL ends with `/anthropic`. |
| [Supported model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models) | The Claude deployment must be in the same Foundry resource, use Global Standard, and match the table's version. "Model router doesn't use other versions, such as the Azure-hosted version `2` that the Foundry portal selects by default." Claude Haiku, Sonnet and Opus 5.5 require version `1`. |
| [Supported model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models) | "Auto ... always processes data as Global Standard." A Data Zone Standard router does not route to Claude. |
| [Model router APIs](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-apis) | "Log the `model` field with every request." It identifies the selected model, but does not establish whether owned or router-managed capacity served it. Routing metadata requires the preview feature header. |

The service's documented pool is broader than the workshop's three Claude 5.5
roles. The helper is a workshop allowlist, not an exhaustive router eligibility
test. Workshop generation uses Claude 5.5 or later only. Recheck documented
availability, model version and retirement before adding any newer model to
the allowlist.

Messages routing is preview. The API supports client tools, image input, system
prompts, streaming and prompt caching. The APIs table marks JSON-schema
structured outputs and built-in tools as **Not documented** for Messages. A
direct Claude capability must not automatically be presented as router support.
The default router can drop unsupported optional parameters. Use a direct
deployment when demonstrating that a model rejects a sampling parameter.

The existing dated live probe distinguishes two failures: Auto returned HTTP 400
`DeploymentError` with `Insufficient quota available for instant inference.`;
the named router returned HTTP 400 `invalid_request_error` with
`The Messages API requires a model router deployment that includes Anthropic models.`
An isolated provisioning attempt also found required provider data
(`industry`, `organizationName`, `countryCode`) and exhausted regional Model
Router quota. These are observed prerequisites, not successful router execution.
The approved validation path retains this evidence and uses existing direct
Claude deployments for measured cost per case; it does not invent attestations.

## Cost controls and accounting

| Primary source | Verified claim and teaching consequence |
| --- | --- |
| [Foundry cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls) | "Models from other providers, such as Claude and DeepSeek, aren't supported in this preview." A configured Foundry budget does not cap Claude usage. |
| [Foundry cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls) | GPT and OpenAI o-series are supported. A new GPT model's spending may be uncounted until pricing is available, usually about a week; token budgets count it immediately. Model router is not fully supported, and tool charges and hosted compute are excluded. |
| [Foundry cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls) | "Changes take up to 15 minutes to take effect" and "If Foundry can't check a request against its cost controls in time, the request runs." Do not describe the preview control as an exact spend guarantee. |
| [Foundry cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls) | Project Chat Completions can be counted without blocking. Resource-level cost controls are required to block those requests. Azure Cost Management budgets alert; they do not themselves block inference. |
| [API Management llm-token-limit](https://learn.microsoft.com/azure/api-management/llm-token-limit-policy) | Anthropic Messages is "currently supported in API Management v2 tiers". A token rate limit returns `429`; a period token quota returns `403`. The counter covers prompt and completion tokens, not dollars. |
| [API Management llm-token-limit](https://learn.microsoft.com/azure/api-management/llm-token-limit-policy) | With `estimate-prompt-tokens="false"`, prompts can reach the backend before the response reveals the exceeded limit; subsequent requests are blocked. Streaming uses estimates. Token limits are useful enforcement with estimation and concurrency limitations. |

For a direct Claude request, calculate cost from the actual uncached input,
cache creation, cache read and output usage fields with their separate prices.
Anthropic's input fields are disjoint: do not subtract cache reads from
`input_tokens` as if it were OpenAI's inclusive prompt-token total. Unknown
model prices or incomplete usage must produce an explicit unknown cost, not
zero. Token-derived cost is an estimate, not a reconciled bill; router overhead,
tool calls, compute and infrastructure are separate where applicable.

## Quota and fallback

The dedicated [Claude quotas and rate limits](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-quotas-limits)
page, last updated 2026-11-24 and accessed 2026-12-15, states:

- "All Global Standard deployments of the same model and version in a
  subscription draw from one shared quota pool across all regions."
- Data Zone Standard deployments of the same model and version share a pool
  within each data zone. Moving to another resource or region does not establish
  fresh Global Standard capacity.
- ITPM includes uncached input and cache creation tokens. Cache reads and output
  tokens do not count toward ITPM. RPM and OTPM remain independent constraints.
- The pay-as-you-go defaults for the three 5.5 roles are 40 RPM, 40,000 ITPM and
  8,000 OTPM. Enterprise defaults differ; read the configured subscription quota.
- HTTP 429 requires exponential backoff, reduced frequency/token usage or an
  approved quota increase. Do not discover capacity by load-testing a classroom
  resource.

A planning ceiling in requests per minute is the minimum of RPM,
ITPM divided by uncached-plus-cache-write input per request, and OTPM divided by
output per request, with headroom for other consumers. A zero-usage dimension
does not constrain that calculation. This is planning arithmetic, not a live
remaining-quota measurement.

Client fallback should preserve the approved hosting provider and data zone,
bound total attempts and time, and retry only eligible transient failures.
Authentication, policy and invalid-request errors should remain visible rather
than trigger model switching. Missing rate-limit headers do not prove that quota
is available. An injected 429 can teach retry behavior without consuming real
quota, but must be labelled as injected in the receipt.

## Sample provenance and adaptation boundaries

| Repository and revision | Exact source path | License | Useful pattern |
| --- | --- | --- | --- |
| [microsoft/ignite26-LAB663](https://github.com/microsoft/ignite26-LAB663/tree/f5b60e97fe37af255c82d6bb057747f48a6a76b3), `f5b60e97fe37af255c82d6bb057747f48a6a76b3` | `src/lab.py`, `agent_usage` (around lines 236-278), `quality_failures` and `cost_of` (438-491) | MIT code, copyright Microsoft Corporation; checked `LICENSE`. Its prose has a separate CC BY-SA 4.0 `LICENSE-DOCS`. | Reject incomplete usage attribution, keep unknown prices unknown, compare identical case sets, and protect quality before claiming savings. Rewrite prose; do not copy its documentation. |
| [julianamarialop/Agent-Cost-Math](https://github.com/julianamarialop/Agent-Cost-Math/tree/272838defc8f45d8264e2c564b1d1fd127dbe7db), `272838defc8f45d8264e2c564b1d1fd127dbe7db` | `agent_cost.py`, `context_inflation`, `cascade`, `_input_cost` and `price_component` | MIT, copyright 2026 Juliana Maria Lopes; checked `LICENSE`. | Declare workload volume and iteration bounds; account for cache writes; separate estimated architecture cost from measured quality. |

The cascade model is `tasks * cheap_cost + tasks * (1 - success_rate) * fallback_cost`.
Its break-even condition is `success_rate > cheap_cost / fallback_cost`, assuming
the cheap result can be checked deterministically. It does not establish a
quality score. Full-history context growth is
`iterations * base + delta * iterations * (iterations - 1) / 2`.

This audit itself copies no sample implementation. Any implementation adapted
from these patterns must name its destination and these exact source paths and
SHAs in [NOTICE.md](../../NOTICE.md). The lab retains its shared cost helpers
instead of importing the examples' independent pricing tables or credentials.
