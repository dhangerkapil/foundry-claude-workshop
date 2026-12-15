# Knowledge and IQ

This pillar is **designed**. Its notebook names are reserved in the [lab catalog](../config/lab-catalog.yaml); implementations and live validation are still pending. There are no runnable notebooks in this folder yet.

| | |
| --- | --- |
| SDK | `anthropic, azure-search-documents, azure-ai-projects, azure-ai-contentunderstanding` |
| Runs where | Your machine, AI Search and Content Understanding; optional facilitator IQ services |
| Concept background | [12-knowledge-and-iq.md](../docs/12-knowledge-and-iq.md) |

## Scenario

S09/S03/S02/S10: Permission-aware policy retrieval, loan intake and regulatory change. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Prepare D04 loan packets and D05 policy corpus, AI Search and an embedding deployment. Content Understanding needs its own resource and supported GPT deployments; ACL validation needs two test users.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

The catalog's `requires_extras` names the declared dependency groups for each planned module. Resource prerequisites and service-specific packages will be verified by its implementation task; the skeleton does not claim they have been provisioned or tested.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Planned exercises

These filenames are reservations, not download links. Catalog durations are estimates until the notebook has been run live.

| Reserved notebook | Planned outcome | Delivery |
| --- | --- | --- |
| `41-foundry-iq-claude-citations.ipynb` | Policy answers grounded in D05 retrieval with verifiable search_result citations. | Core |
| `42-document-level-acls.ipynb` | A two-user retrieval comparison demonstrating document-level access boundaries. | Core |
| `43-loan-kyc-content-understanding.ipynb` | A confidence-gated packet extraction and Claude review routed to an underwriter. | Core |
| `44-web-iq-adverse-media.ipynb` | A scoped adverse-media research draft with provenance and a human review queue. | Extension |

Legacy module 11 is retained as a mapping to module 29 (notebook 41), not a separate future notebook.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**0 notebooks, about 0 minutes.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
