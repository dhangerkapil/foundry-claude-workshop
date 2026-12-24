# Hosted and voice agents

In the [24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md)
on `c2a4ae6`, 49–51 did not run. In 52 the call required step-up and only
a local callback opened the review queue. Claude usage for both voice
responses remains unverified. Keep the usage hold separate from measured
charges and reconcile those responses against service logs without replay.

**Historical evidence.** The [18 December 2026 validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
records acceptance for 49 to 52. Service logs supplied Claude usage for 50's
manual dispatch and 52's voice responses in those runs only. The dispatch
reached its 800-token limit; its body was unreadable. In 52 the client saw
only speech meters and that run's usage check failed.

| | |
| --- | --- |
| SDK | `azure-ai-projects, anthropic, claude-agent-sdk, agent-framework-foundry-hosting` |
| Runs where | Inside Foundry and Voice Live; persistent agents and active-session compute charges |
| Concept background | [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md) |

## Scenario

S05/S14/S16/S06/S08/S07: Fraud, surveillance, payment sweeps and contact-centre escalation. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Complete Foundry Agent Service, prepare a facilitator-managed hosted runtime and account-scope data-plane roles. D07 supports routines; memory and voice extensions need the documented GPT control and Voice Live resources.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

The catalog's `requires_extras` names each module's dependency groups. The complete locked environment also supplies the Projects SDK voice transport. Recheck the resource prerequisites before delivery.

The `hosting` extra supplies the hosted-agent runtime packages. The voice extension needs Voice Live service access and the Projects SDK synchronous WebSocket transport. Memory needs a verified GPT-5.5-or-later control deployment and text-embedding-3-large.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Exercises

Durations are teaching estimates.

| Notebook | Outcome | Delivery |
| --- | --- | --- |
| [49-hardened-hosted-claude.ipynb](49-hardened-hosted-claude.ipynb) | A hosted Claude runtime with egress controls and a code-enforced four-eyes policy gate. | Core |
| [50-routines-human-approval.ipynb](50-routines-human-approval.ipynb) | An 08:00 D07 payment-exception routine that prepares work for an approver. | Core |
| [51-resilient-case-agent.ipynb](51-resilient-case-agent.ipynb) | A recoverable case investigation with a durable case file and separately qualified memory. | Extension |
| [52-cascaded-claude-voice.ipynb](52-cascaded-claude-voice.ipynb) | A synthetic voice interaction with step-up authentication and an escalation transcript. | Extension |

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Hardened hosted Claude agent** - 1 notebook, 60 min. Example scenario: S05/S14: Fraud triage and trade surveillance - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`49-hardened-hosted-claude.ipynb`](49-hardened-hosted-claude.ipynb) | Harden a hosted Claude payment reviewer |

**Routines with human approval** - 1 notebook, 45 min. Example scenario: S16: Scheduled payment-exception sweep - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`50-routines-human-approval.ipynb`](50-routines-human-approval.ipynb) | Schedule a payment-exception sweep for human review |

**Resilient case agent with a durable file and memory** - 1 notebook, 60 min. Example scenario: S06: Long-running AML case investigation - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`51-resilient-case-agent.ipynb`](51-resilient-case-agent.ipynb) | Resume a durable AML case with qualified memory |

**Cascaded Claude voice agent** - 1 notebook, 60 min. Example scenario: S08/S07: Lost-card hotline and sanctions-wire escalation - concept: [10-foundry-agent-service.md](../docs/10-foundry-agent-service.md)

| Notebook | What it covers |
| --- | --- |
| [`52-cascaded-claude-voice.ipynb`](52-cascaded-claude-voice.ipynb) | Cascaded Claude voice with host-enforced step-up |

**4 notebooks, about 3.8 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).

## Implementation and evidence boundaries

The hosted runtime keeps its synthetic write receipt behind deterministic code,
a USD 10,000 maximum and two distinct host-held people. A fixed toolbox call must
produce independently checked output. Audit, Enforced and dangling guardrail
tests use new isolated variants and require existing-agent regression evidence.

The routine uses **08:00 UTC**. Its manual test temporarily uses a future timer,
then restores the disabled cron. A separate Claude draft stays pending; the local
checker fixture is explicitly synthetic and never releases money. The memory
extension tests local disk recovery across processes, with GPT-controlled memory
and Claude review. The voice extension requires a denial observed during the
actual D06 audio exchange before a separate local step-up fixture is demonstrated.

Each notebook shares a USD 0.50 Claude guard across at most four requests. Hosted
compute, toolbox, GPT memory and speech are separate meters. A full dollar
ceiling remains unavailable without their service evidence.

See the [implementation plan](../docs/t18-hosted-voice-plan.md),
[hosted source audit](../docs/probes/hosted-source-audit.md),
[memory source audit](../docs/probes/memory-source-audit.md) and
[voice source audit](../docs/probes/voice-source-audit.md). The facilitator run
sheets for [49](../docs/facilitator/run-sheets/49-hardened-hosted-claude.md),
[50](../docs/facilitator/run-sheets/50-routines-human-approval.md),
[51](../docs/facilitator/run-sheets/51-resilient-case-agent.md) and
[52](../docs/facilitator/run-sheets/52-cascaded-claude-voice.md) distinguish required
live observations from source audits and local fixtures.
