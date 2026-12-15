# Hosted and voice agents

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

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

The catalog's `requires_extras` names the declared dependency groups for each planned module. Resource prerequisites and service-specific packages will be verified by its implementation task; the skeleton does not claim they have been provisioned or tested.

The `hosting` extra supplies the hosted-agent runtime packages. The voice extension also needs Voice Live service access; its final client package and execution path will be verified during implementation.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Planned exercises

These filenames are reservations, not download links. Catalog durations are estimates until the notebook has been run live.

| Reserved notebook | Planned outcome | Delivery |
| --- | --- | --- |
| `49-hardened-hosted-claude.ipynb` | A hosted Claude runtime with egress controls and a code-enforced four-eyes policy gate. | Core |
| `50-routines-human-approval.ipynb` | An 08:00 D07 payment-exception routine that prepares work for an approver. | Core |
| `51-resilient-case-agent.ipynb` | A recoverable case investigation with a durable case file and separately qualified memory. | Extension |
| `52-cascaded-claude-voice.ipynb` | A synthetic voice interaction with step-up authentication and an escalation transcript. | Extension |

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
