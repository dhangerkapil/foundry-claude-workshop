# 15 - Operate and cost

**Read first:** [Models and hosting](01-models-and-hosting.md) and
[Model behaviour](06-model-behaviour.md). **Labs:**
[Operate and cost](../17-operate-and-cost/README.md) and
[Capstone](../18-capstone/README.md).

**Reviewers accepted notebooks 60 and 61 on 17 December 2026.** The runs
covered D08 cost grouping, direct Haiku 5.5 calls and stop-reason reporting.
The injected failures were simulations. A successful Messages Auto route
remains unverified. See the [validation report](../WORKSHOP-VALIDATION-REPORT.md#what-to-expect-in-the-room).
The separate 2026-12-15 21:41 UTC router preflight found no free quota in four
checked regions and stopped before creating resources or sending model requests;
see the [dated evidence](probes/operate-and-cost.md).

Meridian's FinOps analyst needs a defensible cost per reviewed case, while its
contact-centre service owner needs a bounded response to capacity pressure.
Notebook 60 separates token estimates, observed usage and case outcomes.
Notebook 61 separates request, input-token and output-token limits, rehearses
429 handling locally, and calls one approved fallback. Each lab is 45 minutes.

## Measure routes that are actually eligible

Messages `model="auto"` is a preview resource-level route. Auto needs no
named router deployment, but Claude must be deployed in the same resource with
a supported model/version and Global Standard SKU. For the workshop's Haiku,
Sonnet and Opus 5.5 roles that means Anthropic-hosted version `1`, not the
Azure-hosted version `2`. The helper's three-model list is a workshop allowlist,
not the entire supported router pool. Auto always uses Global Standard; a Data
Zone router does not route to Claude.

The [dated router probe](probes/2026-12-15-api-versions-router.md) records an
Auto HTTP 400 for instant-inference quota and a separate named-router HTTP 400
for missing eligible Anthropic models. Neither is a 429 to retry. Positive
routing remains unavailable in the reference environment, so the cost exercise
uses real token usage from a direct Claude deployment. Notebook 60 sends no new Auto request: it asserts
a local missing-pool rejection and labels the earlier T9 response as recorded
evidence. No deployment or organization attestation is created by these notebooks.

For a positive route in another approved environment, establish the complete
eligible pool from fresh trusted inventory before sending, and ensure every
possible model has a price covered by the reservation. The helper requires
that explicit complete-pool assertion and matching price coverage; the notebook
does not supply it. Looking up the response model afterward reveals what happened; it
does not prevent an unpriced model from being selected. Record actual selected
model and usage, and keep unknown costs unknown. Changing API versions cannot
create eligibility, quota or a permitted residency boundary.

## Cost per case is a denominator and a set of assumptions

D08 contains Public synthetic estate, token counts, case counts and model-price
assumptions. Divide total token cost by the same case count across models.
State fixed infrastructure costs separately, preserve unknown costs, and do not
claim that a generation is a resolved customer case. D08 history is synthetic;
it is not today's invoice or an evaluation score.

Claude's `input_tokens`, cache-write tokens and cache-read tokens are disjoint.
Apply their separate configured rates, along with output pricing. A cache write
can cost more than ordinary input; a cache hit is not free. Long-context tiers
and a Data Zone premium may change applicable prices. The shared cost helper
handles configured modifiers; price assumptions need review before delivery.

| Mechanism | Claude behavior | Boundary |
| --- | --- | --- |
| Foundry Cost Control preview | Claude and DeepSeek are excluded. | GPT/o-series coverage does not transfer to Claude. Router coverage is incomplete; tool and hosted-compute charges are excluded. |
| GPT spending versus token budgets | New GPT pricing may take about a week to appear; tokens can be counted immediately. | A configured control is not proof of observed enforcement. Changes can take up to 15 minutes, and a control-check timeout fails open. |
| Azure Cost Management | Reports Claude CCU charges; USD 0.01 per CCU is an accounting unit. | Reporting/budget alerts do not themselves block inference or set token prices. |
| Application attempt reservation | The labs reserve estimated spend before each transmission, including ambiguous failures. | In-process state resets with the kernel; a service needs durable concurrent admission control. |
| AI Gateway `llm-token-limit` | Anthropic Messages is supported in eligible API Management v2 tiers. | Token rate limits return 429, period quotas 403; prompt/completion tokens are not a dollar invoice cap. |

Gateway counting can use estimates. With prompt estimation disabled, a request
can reach the backend before its response reveals the exceeded limit; later
requests are blocked. Streaming uses estimates. Project-level Chat Completions
cost accounting can count without blocking; the appropriate resource control
is needed to block those requests. Notebook 60 teaches these distinctions, not
a live GPT cost-control or gateway enforcement claim. See the
[gateway extension](../16-secure-and-govern/README.md) and the
[source audit](probes/operate-cost-source-audit.md).

## Capacity and fallback preserve separate boundaries

Plan RPM, uncached input TPM and output TPM separately. ITPM includes input plus
cache-creation tokens; cache reads and output do not count toward ITPM. A
throughput hypothesis is the minimum permitted by the three dimensions with
headroom for other consumers. An unknown limit stays unknown, not approved.
Monthly averages do not establish burst capacity or remaining quota.

Global Standard Claude deployments of the same model and version share one
subscription-wide quota pool across resources and regions. Data Zone deployments
share that model/version pool within a zone. A region-only change does not
create a fresh Global Standard pool. Defaults vary by subscription type; verify
the configured values instead of presenting a PAYG default as universal.

Notebook 61 injects 429s locally and examines bounded attempt/wait decisions.
Respect the full server retry hint; stop if it exceeds the allowed wait instead
of clipping it and retrying early. Authentication, policy and invalid-parameter
errors are terminal. Only an approved same-boundary model can become a fallback
when transient attempts are exhausted. A fictional US-zone test proves that a
Global Auto route is rejected; it does not claim a zonal deployment exists.
The subsequent fallback inference is real and labelled separately.

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**4 tracked capabilities in this area.**

On Hosted on Azure: 2 native, 2 missing.

2 of these behave differently depending on hosting type: `claude-data-zone-us`, `foundry-model-router-messages`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `claude-data-zone-us` | Native | Missing | core<br>(taught in the main path) | **Azure:** US Data Zone option, with a 10% premium; verify model and regional availability. **Anthropic:** Data Zone is not available for this hosting option. |
| `foundry-cost-controls` | Missing | Missing | core<br>(taught in the main path) | Foundry cost controls preview explicitly excludes Claude and DeepSeek. Use CCU monitoring plus application budgets or eligible AI Gateway token limits. |
| `foundry-cost-management` | Native | Native | core<br>(taught in the main path) | Cost Management tracks Claude CCU at $0.01/CCU; Foundry Monitor and resource tags support attribution, not a hard per-case budget. |
| `foundry-model-router-messages` | Missing | Preview | core<br>(taught in the main path) | **Azure:** Claude routing does not target v2 or Data Zone deployments; with only Azure-hosted Claude deployments the router returns 400 under both API versions (probed). **Anthropic:** Messages preview with model=auto; v1 Global Standard deployments in the same Foundry resource only. Responses GA does not imply Claude support. Not probed live; a v1 deployment needs provider attestation data. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Claude model router and cost per case** - 45 min, 1 notebook(s). Example scenario: S20: Agent-estate FinOps and model selection.

| Notebook | What it covers |
| --- | --- |
| [`60-claude-router-cost-per-case.ipynb`](../17-operate-and-cost/60-claude-router-cost-per-case.ipynb) | Claude model router and cost per case |

**Quota, resilience and client-side fallback** - 45 min, 1 notebook(s). Example scenario: S08: Peak-load contact-centre resilience.

| Notebook | What it covers |
| --- | --- |
| [`61-quota-resilience-fallback.ipynb`](../17-operate-and-cost/61-quota-resilience-fallback.ipynb) | Quota, resilience and fallback for Claude |

**Capstone: front door to examiner** - 90 min, 1 notebook(s). Example scenario: S01-S20: Tidewater Provisions onboarding through the examiner evidence pack.

| Notebook | What it covers |
| --- | --- |
| [`62-front-door-to-examiner.ipynb`](../18-capstone/62-front-door-to-examiner.ipynb) | Capstone: from front door to examiner |

Also mapped to this area but not built: module 20, 21.

**Total: 3 notebook(s), about 180 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

The [folder guide](../17-operate-and-cost/README.md) describes the two specs and
their stop points. The [capstone](../18-capstone/README.md) (notebook 62) then
combines this evidence with the rest of Meridian's workflow for one anchor
customer: it reuses the lab 60 D08 cost-per-case table and the lab 60 request
helper, reports which earlier labs left traces, evaluations and release-gate
evidence, and writes an examiner pack with a SHA-256 digest per section plus a
workshop board import whose statuses stay Not Reviewed. Reviewers accepted
both drafts on 17 December 2026. The hold cited CP-8 and CP-9, and the SAR
passed grounding with all eight transaction IDs. A later offline change
removed a reviewer aside from the exported note.

## Running this in practice

### Prerequisites and cost ceiling

Use the locked workshop notebook environment, Entra ID and current model-price
configuration. Notebook 60 uses the approved `small` deployment for direct
inference. Notebook 61 requires distinct approved `sonnet` and `small`
Global Standard roles and verified hosting/SKU metadata. No extra gateway,
Data Zone deployment or resource provisioning is required.

Each notebook sets **USD 0.10 per learner per run, at most four attempted
requests**, 4,000 prompt bytes and 128 output tokens per request. SDK retries
are disabled. Actual token cost is reported separately from conservative
reservations. The 17 December estimates were USD 0.0000857 for notebook 60
and USD 0.0000747 for 61. Treat these as examples at configured prices.
Your invoice can differ.

### Data classification

All data is synthetic and Public, generated by the shared Meridian data helper.
Only aggregate token and case figures enter prompts; owner contact details stay
local. The model drafts an explanation for an accountable analyst or service
owner. It neither approves capacity nor resolves a customer case. Follow the
[responsible-AI guidance](governance/responsible-ai.md), preserve authorization
when switching models, and keep real environment identifiers out of reports.

### Minimum live path and safe stop point

Notebook 60's minimum path is steps 1-3: a D08 estimate, coverage comparison and
one direct Claude answer. Stop after step 3 with a coherent result. The later
Auto check stops locally before transmission. Its reused T9 failure evidence is
labelled separately and does not erase the new direct-call evidence.

Notebook 61's minimum path is steps 1-4: demand arithmetic, injected retry trace,
approved-boundary selection and one real fallback answer. Stop after step 4.
Inspect its stop reason: `end_turn` is labelled complete, while `max_tokens`
means the retained answer is truncated. Keep that distinction in the receipt.
Without inference access, stop after step 3 and label it offline rehearsal.
Both labs add a real unsupported-temperature HTTP 400 probe; no retry or
fallback is appropriate for that invalid request.

Notebook 62's minimum path is steps 1-5: the onboarding screen, the CP-8 credit
hold, the payment replay and a grounded SAR draft with two human decisions.
Without inference access, set `MODEL_ACCESS = False` and run every cell; the pack
then records the drafts as not made and the board export is still written. A draft
that fails during a live run is recorded the same way and is not rerun. Its cost ceiling is USD 0.06 and three requests per learner.

### Evidence and cleanup

Use the per-notebook [60 run sheet](facilitator/run-sheets/60-claude-router-cost-per-case.md)
and [61 run sheet](facilitator/run-sheets/61-quota-resilience-fallback.md),
and the [62 run sheet](facilitator/run-sheets/62-front-door-to-examiner.md).
Notebook 62 writes `.artifacts/62-capstone/examiner-pack.json` and
`board-import.json`; its [final cleanup inventory](delivery/cleanup.md#capstone-and-final-cleanup-62)
closes the workshop.
Notebook 60 writes `.artifacts/60-cost-per-case/receipt.json`; notebook 61 writes
`.artifacts/61-resilience/receipt.json`. Receipts remain gitignored. The
[cleanup inventory](delivery/cleanup.md) records local evidence; neither lab
creates Azure resources or includes deletion code.

### Knowledge check

Why does a GPT budget fail to cap Claude? Which input fields count toward ITPM?
Why can spare input capacity coexist with an output bottleneck? Why must a
US-zone workload stop when only Global Auto is available?

### Stretch challenge

Add an explicit fixed infrastructure assumption to D08 without changing case
denominators. Then raise planned output length and recompute the bottleneck.
Use fictional fallback metadata to test another zone without cloud calls.

### Accessibility notes

Label every numeric result with model, tokens, time window or USD units. The
notebooks provide text-equivalent architecture descriptions and textual JSON
traces, so no result relies on colour, chart tooltips or animation.

## Sources

The [source audit](probes/operate-cost-source-audit.md) records access dates,
quoted claims and sample provenance. Primary sources include
[model router APIs](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-apis),
[cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls),
[Claude quotas](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-quotas-limits)
and [gateway token limits](https://learn.microsoft.com/azure/api-management/llm-token-limit-policy).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)
