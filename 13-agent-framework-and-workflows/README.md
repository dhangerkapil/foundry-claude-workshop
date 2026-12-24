# Agent Framework and workflows

This pillar teaches Microsoft Agent Framework on Claude in Microsoft Foundry: an agent
with tools, sessions and middleware (45), a checkpointed AML-to-SAR workflow where the
analyst decides (46), a skills harness with an advisor approval gate (47) and, as an
extension, A2A delegation between a KYC orchestrator and two specialist A2A agents (48).
The A2A transport runs in memory. The [17 December 2026 validation](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
records the earlier runs of 45 to 48, not the outcome of the later rehearsal.

| | |
| --- | --- |
| SDK | `agent-framework-anthropic, agent-framework-core, agent-framework-a2a` |
| Runs where | Your machine, against the Foundry inference endpoint; A2A servers run in memory, no port is opened |
| Concept background | [11-agent-framework.md](../docs/11-agent-framework.md) |

## Scenario

S09/S06/S13/S02: loan-policy assistant, AML investigation, research and KYC orchestration. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete Claude tools and approval gates; install the exact Agent Framework package pins and use the D03 AML cases, KYC onboarding files and look-alike watch list. Notebook 48 needs no A2A endpoint: it serves its specialists with Agent Framework `A2AExecutor` on the `a2a-sdk` server and calls them with `A2AAgent` (`agent-framework-a2a`, pinned in the extra), carrying the HTTP requests in memory, so no port is opened. Serving them on a network port is a stretch step.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

All four notebooks need only the `agent-framework` extra and a Claude deployment for the `small` role. None of them creates an Azure resource.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Exercises

Catalog durations include teaching time.

| Notebook | Outcome | Delivery |
| --- | --- | --- |
| `45-agent-framework-claude.ipynb` | An AnthropicFoundryClient agent with tools, sessions and middleware. | Core |
| `46-aml-sar-workflow.ipynb` | A deterministic D03 investigation workflow with checkpoints and investigator approval. | Core |
| `47-harness-research-assistant.ipynb` | A bounded research harness with file skills, deterministic tools and an advisor approval gate over synthetic portfolio data. | Core |
| `48-a2a-kyc-orchestration.ipynb` | A KYC orchestrator that delegates sanctions and adverse-media checks to A2A agents through Agent Framework `A2AAgent`, with the A2A servers running in memory. | Extension |

**48 was incomplete in the [24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md)**
(one authorized attempt on `c2a4ae6`). Both specialists responded before the
simulated failure. The final parameter probe hit HTTP 429 (rate limiting),
not the expected HTTP 400. That leaves the parameter check unverified.

Compare the specialist `outcomes` and source IDs. If a specialist fails or is
missing, mark screening incomplete. Hand the evidence and any unresolved checks
to a human analyst without an onboarding decision or automatic replay. See the
[48 run sheet](../docs/facilitator/run-sheets/48-a2a-kyc-orchestration.md).

Legacy modules 09 and 10 map to modules 33 and 34 (notebooks 45 and 46); they do not add duplicate notebook deliverables.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Agent Framework with Claude on Foundry** - 1 notebook, 60 min. Example scenario: S09: Loan-policy assistant - concept: [11-agent-framework.md](../docs/11-agent-framework.md)

| Notebook | What it covers |
| --- | --- |
| [`45-agent-framework-claude.ipynb`](45-agent-framework-claude.ipynb) | Microsoft Agent Framework with Claude on Foundry |

**AML alert to SAR draft with human approval** - 1 notebook, 75 min. Example scenario: S06: AML investigation and SAR drafting - concept: [11-agent-framework.md](../docs/11-agent-framework.md)

| Notebook | What it covers |
| --- | --- |
| [`46-aml-sar-workflow.ipynb`](46-aml-sar-workflow.ipynb) | AML alert to SAR draft: a workflow with a human decision and checkpoints |

**Harness research and portfolio-risk assistant** - 1 notebook, 60 min. Example scenario: S13: Research and portfolio-risk review - concept: [11-agent-framework.md](../docs/11-agent-framework.md)

| Notebook | What it covers |
| --- | --- |
| [`47-harness-research-assistant.ipynb`](47-harness-research-assistant.ipynb) | A harness agent with skills: research and portfolio-risk assistant |

**A2A KYC orchestration** - 1 notebook, 60 min. Example scenario: S02/S15: KYC specialist coordination and mandate-bound negotiation - concept: [11-agent-framework.md](../docs/11-agent-framework.md)

| Notebook | What it covers |
| --- | --- |
| [`48-a2a-kyc-orchestration.ipynb`](48-a2a-kyc-orchestration.ipynb) | 48 (extension) - A2A: a KYC orchestrator with sanctions and adverse-media agents |

**4 notebooks, about 4.2 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
