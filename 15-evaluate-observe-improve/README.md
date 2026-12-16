# Evaluate, observe and improve

This pillar provides four notebook implementations and facilitator run sheets. **Live run pending (T24).** Catalog `built` status records generated notebooks and offline acceptance; it does not establish a successful service run. The [evidence ledger](../docs/probes/evaluate-observe-improve.md) retains partial live results, failures and cost uncertainty. Release v0.2.0 remains gated on T24's sequential live validation.

| | |
| --- | --- |
| SDK | `azure-ai-projects, microsoft-opentelemetry, azure-monitor-opentelemetry, opentelemetry-instrumentation-anthropic, azure-ai-evaluation` |
| Runs where | Your machine and Foundry evaluation services; telemetry and judge usage charges |
| Concept background | [13-evaluate-observe-improve.md](../docs/13-evaluate-observe-improve.md) |

## Scenario

S20/S01/S19: Model-risk evidence, complaints and suitability review. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Prepare synthetic held-out cases, App Insights, a Claude 5.5-or-later target and a supported GPT-5.5-or-later judge. Notebook 55 requires a fresh Linux or WSL Python 3.13 kernel for isolated PyRIT storage; the release gate uses the separate governance environment.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

The catalog's `requires_extras` names each module's dependencies. Notebook 53 needs an existing project-connected Application Insights resource and read-only query permission, plus a verified GPT-5.5-or-later judge. Reuse the connection without changing it; if absent, the facilitator provisions a dedicated `fsiws-appi` and additive connection and records them in the cleanup inventory. Notebook 54 reuses that judge by workshop policy. Notebook 56 separately selects GPT-5.5 or a later service-supported model within the documented GPT generation-5 optimizer range; a deployment suitable for Insights is not automatically suitable for optimization.

ASSERT and ACS are installed through the separate [governance project](../governance/README.md), not these root extras. ACS execution requires Linux x86_64; use its Python 3.13 environment for the runtime-policy or release-gate exercises.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Exercises

Use the generated notebook links below. Catalog durations remain estimates until live validation is recorded.

| Notebook | Intended outcome | Delivery |
| --- | --- | --- |
| `53-claude-tracing-insights.ipynb` | An end-to-end trace and external-agent registration with a qualified Insights result. | Core |
| `54-cloud-fsi-evaluations.ipynb` | Local SDK coherence, FSI policy-adherence and aggregated turn scores from a separate GPT judge; the cloud rubric/conversation extension remains unverified. | Core |
| `55-red-team-claude.ipynb` | A local-callback red-team assessment over synthetic cases; the cloud-target extension remains unverified. | Core |
| `56-release-gate.ipynb` | An optimizer candidate comparison and held-out ASSERT/ACS gate; explicit local mode tests an authored proposal and retains a provenance hold. | Extension |

Legacy module 19 is split between tracing here in module 41 (notebook 53) and cost in module 48 (notebook 60). Its retained ID does not add another notebook.

## Evidence, cost and safe stops

The validation tenant currently blocks project-storage access: T9's
[cloud evaluation](../docs/probes/2026-12-15-eval-targets.md) and
[cloud red-team](../docs/probes/2026-12-15-cloud-red-team.md) runs failed with
storage HTTP 403 before a target was called. Local evaluation/callback paths
remain separately testable. For cloud execution, Foundry needs reachable project
storage through trusted-service public access or a correctly network-secured
project with private endpoints; role assignments alone do not open the network.
Notebook 56's local mode tests a labelled authored proposal and retains a hold
for missing optimizer provenance. It does not establish optimizer support.

Notebook 53 configures the Microsoft OpenTelemetry distribution with an explicit
Entra-authenticated Azure Monitor span processor. With tracing enabled and distro-managed
Azure Monitor export disabled, version 1.6.0 also enables console trace output;
the notebook selects it explicitly. Console and Azure export contain the same
selectively redacted synthetic spans. Automatic content capture, logging, metrics
and SDK statistics remain disabled. An isolated check of the real pinned SDKs passed
with zero network or credential calls. Live ingestion and Insights remain pending (T24).

The intended notebook 53 sequence traces a real synthetic D05 policy answer, queries that exact trace,
and only then requests Insights. Notebook 54 sends original Claude conversation
outputs to local CoherenceEvaluator and TaskAdherenceEvaluator. The latter checks
aggregate FSI policy adherence; it does not return separate cloud rubric dimensions.
Conversation coherence aggregates turn scores, not cloud conversation-level results.
Notebook 55 measures local callback attacks only and prints the unverified cloud
target status. Notebook 56 separates D05 training and held-out cases, replays
retained results through ASSERT/ACS and defaults to a hold without an evidence-bound
human decision. Its authored proposal remains on hold even with a human attestation.
None promotes a cloud deployment.

The local estimated limits are $0.10 (53), $0.05 (54), $0.11 across the callback
and negative-probe guards (55), and $0.20 across local Claude/GPT requests (56).
Separate service planning allowances are $1 for 53-55 and up to $1 for the optional
optimizer path in 56; these are not billing caps. Notebook 54 makes five SDK
evaluator invocations, corresponding to six judge requests before SDK-controlled
retries. Attack generation, judges, optimization and telemetry may not return
complete usage. Missing charges remain explicitly unmetered. Stop before cloud
submission when a hard combined dollar ceiling is required.

Raw receipts and identifiers stay in gitignored `.artifacts/`. Retain operation
IDs after timeouts and reconcile the same operation before retrying. Automatic
trace content capture stays off; only bounded synthetic, redacted fields are
exported. [Responsible-AI guidance](../docs/governance/responsible-ai.md) applies.

Facilitators use the [53 tracing](../docs/facilitator/run-sheets/53-claude-tracing-insights.md),
[54 evaluation](../docs/facilitator/run-sheets/54-cloud-fsi-evaluations.md),
[55 red-team](../docs/facilitator/run-sheets/55-red-team-claude.md) and
[56 release-gate](../docs/facilitator/run-sheets/56-release-gate.md) run sheets.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Trace Claude end to end and inspect Agent Insights** - 1 notebook, 45 min. Example scenario: S20: Agent-estate observability and model-risk evidence - concept: [13-evaluate-observe-improve.md](../docs/13-evaluate-observe-improve.md)

| Notebook | What it covers |
| --- | --- |
| [`53-claude-tracing-insights.ipynb`](53-claude-tracing-insights.ipynb) | Trace Claude and inspect Agent Insights |

**Cloud evaluations with an FSI safety rubric** - 1 notebook, 60 min. Example scenario: S01/S19: Complaint handling and suitability review - concept: [13-evaluate-observe-improve.md](../docs/13-evaluate-observe-improve.md)

| Notebook | What it covers |
| --- | --- |
| [`54-cloud-fsi-evaluations.ipynb`](54-cloud-fsi-evaluations.ipynb) | Evaluate Claude responses with a GPT judge |

**Red-team a Claude agent** - 1 notebook, 60 min. Example scenario: S20: Adversarial assurance of the agent estate - concept: [13-evaluate-observe-improve.md](../docs/13-evaluate-observe-improve.md)

| Notebook | What it covers |
| --- | --- |
| [`55-red-team-claude.ipynb`](55-red-team-claude.ipynb) | Red-team a Claude complaint agent |

**Release gate with held-out evidence and human approval** - 1 notebook, 60 min. Example scenario: S06/S20: AML release approval and model-risk evidence - concept: [13-evaluate-observe-improve.md](../docs/13-evaluate-observe-improve.md)

| Notebook | What it covers |
| --- | --- |
| [`56-release-gate.ipynb`](56-release-gate.ipynb) | Release gate: optimizer candidates and a held-out set |

**4 notebooks, about 3.8 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
