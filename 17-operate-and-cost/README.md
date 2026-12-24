# Operate and cost

In the [24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md) on
`c2a4ae6`, 60 measured a direct call, not Auto routing. In 61 the primary 429
was simulated; the fallback answered live. Distinguish this from the actual
rate limit in [48](../13-agent-framework-and-workflows/README.md).

The [historical validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
records the separate 17 December 2026 runs. The T9 HTTP 400 result is historical
evidence, not a fresh check of router availability.
Notebook 60 rejects Auto locally before transmission and makes no new Auto call.
The separate 2026-12-15 21:41 UTC validation attempt found no free router quota
in four checked regions and stopped before provisioning or inference; see the
[dated probe evidence](../docs/probes/operate-and-cost.md).

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects` |
| Runs where | Your machine; bounded Claude inference at a Microsoft Foundry resource |
| Concept background | [15-operate-and-cost.md](../docs/15-operate-and-cost.md) |
| Time and budget | Two 45-minute core labs; USD 0.10 and at most four attempts per learner per lab |

## Scenario

Meridian Financial Group's FinOps analyst compares token cost per case for S20.
The S08 contact-centre service owner then plans request and token capacity and
rehearses an approved fallback. Both use the shared synthetic D08 estate. Model
answers are drafts for accountable human review; a low-cost draft does not prove
that a customer case was resolved.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md) with Entra ID and the locked
notebook environment. Configure verified deployment roles and current nonzero
prices in the gitignored model configuration. Notebook 60 uses the `small`
role for direct inference and `sonnet`/`opus` for routing-price assumptions.
Notebook 61 requires distinct approved `sonnet` and `small` Global Standard
roles; only the selected `small` fallback is called live.

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

Each notebook uses a shared USD 0.10 in-process attempt budget, disables SDK
retries, and limits a request to 4,000 prompt bytes and 128 output tokens. Failed
transmissions retain their reservation. Actual usage is recorded separately;
the two successful requests in the [earlier probe](../docs/probes/operate-and-cost.md)
measured USD 0.0001539 in total at configured prices. Each lab also sent one
expected HTTP 400 probe without returned usage; this is
not a complete invoice. A fresh kernel resets this teaching guard.

Messages `model="auto"` needs no named router deployment, but its eligible
Claude models must be in the same resource, in the supported pool, and use
Anthropic-hosted version 1 Global Standard. Azure-hosted version 2 and Data Zone
Claude do not qualify. The reference lab demonstrates a local missing-pool rejection, reuses the
known T9 Auto failure, and sends no new Auto request. It does not create
deployments or supply provider attestations. Read the
[router probe](../docs/probes/2026-12-15-api-versions-router.md) and
[source audit](../docs/probes/operate-cost-source-audit.md) before enabling a
positive router path in another approved environment. The helper requires a fresh trusted complete eligible-pool assertion and
matching prices before transmission. A response-price lookup alone does not
constrain which model the service can select.

## Exercises and honest stop points

| Notebook specification | Outcome | Safe stop |
| --- | --- | --- |
| `60-claude-router-cost-per-case.py` | Recompute D08 token-only cost per case; measure a direct Claude answer; reject Auto before sending, read the earlier T9 error, and compare GPT/Claude cost-control coverage. | After step 3: a cost table and measured direct answer. |
| `61-quota-resilience-fallback.py` | Calculate RPM/ITPM/OTPM; inject 429 locally; enforce a data-boundary policy and call the approved fallback once. | After step 4: policy trace and real fallback usage. Without inference access, stop after step 3 and label it offline rehearsal. |

Both specifications are under `notebooks_src/17-operate-and-cost/`. Each lab
also sends one deliberately unsupported `temperature` request and expects
HTTP 400. The 429 and Data Zone cases in notebook 61 are local injections, not
observed service incidents or evidence of a deployed zonal fallback. No load
tests, gateway changes or cloud resources are needed.

Global Standard Claude quota for one model and version is shared across
resources and regions within a subscription. Input quota counts uncached input
and cache writes; cache reads and output do not count toward ITPM. Output quota
and RPM can still bind independently. Preserve the approved hosting and data
boundary on fallback, and stop when no suitable route exists.

Foundry Cost Control preview excludes Claude. The GPT comparison is a documented
coverage contrast, not a live enforcement test. Cost Management reports charges;
AI Gateway's eligible v2 Anthropic Messages token limits can enforce rate/quota
limits, with estimation and concurrency qualifications. See the concept guide
for distinctions between token limits, dollar estimates and billing.

## Evidence and cleanup

Run sheets: [60](../docs/facilitator/run-sheets/60-claude-router-cost-per-case.md)
and [61](../docs/facilitator/run-sheets/61-quota-resilience-fallback.md).
Notebook 60 retains `.artifacts/60-cost-per-case/receipt.json`; notebook 61 retains
`.artifacts/61-resilience/receipt.json`. Raw receipts stay gitignored and may
contain local deployment aliases. Never publish environment identifiers or
credentials. See the [cleanup inventory](../docs/delivery/cleanup.md); these
notebooks create local evidence only and contain no deletion code.

Notebook 61 prints and retains `stop_reason` with an answer status. An `end_turn`
stop is labelled `complete`; a `max_tokens` stop is labelled `truncated`.
Nonempty text alone does not establish that an answer finished.

Legacy module 20 maps to module 49 (notebook 61); the cost part of legacy module
19 maps to module 48 (notebook 60). These catalog IDs are not extra notebooks.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Claude model router and cost per case** - 1 notebook, 45 min. Example scenario: S20: Agent-estate FinOps and model selection - concept: [15-operate-and-cost.md](../docs/15-operate-and-cost.md)

| Notebook | What it covers |
| --- | --- |
| [`60-claude-router-cost-per-case.ipynb`](60-claude-router-cost-per-case.ipynb) | Claude model router and cost per case |

**Quota, resilience and client-side fallback** - 1 notebook, 45 min. Example scenario: S08: Peak-load contact-centre resilience - concept: [15-operate-and-cost.md](../docs/15-operate-and-cost.md)

| Notebook | What it covers |
| --- | --- |
| [`61-quota-resilience-fallback.ipynb`](61-quota-resilience-fallback.ipynb) | Quota, resilience and fallback for Claude |

**2 notebooks, about 1.5 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
