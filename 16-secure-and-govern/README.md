# Secure and govern

This pillar provides three notebooks, generated from the specs in [`notebooks_src/16-secure-and-govern/`](../notebooks_src/16-secure-and-govern/), with facilitator run sheets in [docs/facilitator/run-sheets](../docs/facilitator/run-sheets/). **Live run pending (T24).** Catalog `built` status records generated notebooks and offline acceptance; it does not establish a successful run of every cell against the workshop project. Evidence recorded so far (2026-12-15): ACS 0.3.1b1 verdicts in WSL matched the reference evaluator on all reference and malformed cases (notebook 57), one live Claude tool-loop call on claude-haiku-5-5 (notebook 57, before the F89 fix), and the Audit-only approved-models assignment at the dedicated `fsiws-gov-rg` (notebook 58). Notebook 59 is a facilitator demo: no APIM v2 or AI Gateway was provisioned, so its gateway policies are checked locally only. Release v0.2.0 remains gated on T24's sequential live validation.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects, claude-agent-sdk; separate governance environment` |
| Runs where | Your machine, a dedicated Audit-policy scope and optional AI Gateway |
| Concept background | [14-secure-and-govern.md](../docs/14-secure-and-govern.md) |

## Scenario

S16/S20: Payment maker-checker and governed agent estate. The exercises continue Meridian Financial Group's synthetic front-door-to-examiner story. They prepare evidence and drafts for accountable human decisions.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and synthetic data only. Prepare the separate Linux x86_64 governance environment for ACS, distinct maker and checker identities and rights for Audit policy in a dedicated workshop scope. Notebook 59 runs locally; only its optional policy-import exercise needs an existing APIM v2 tier or AI Gateway.

Use the complete workshop environment from the repository root so dependencies remain available across pillars:

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

The catalog's `requires_extras` names each module's dependencies. Notebook 57 needs the separate governance environment for the ACS cells; without Linux x86_64 it falls back to the Python reference evaluator and says so. Notebook 58 needs Reader on the Foundry resource and, for its optional apply step, Resource Policy Contributor on `fsiws-gov-rg` (Audit effect only; the helper refuses Deny and shared scopes). Notebook 59 creates no Azure resources.

ASSERT and ACS are installed through the separate [governance project](../governance/README.md), not these root extras. ACS execution requires Linux x86_64; use its Python 3.13 environment for the runtime-policy or release-gate exercises.

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting and maturity constraints and the [cleanup inventory](../docs/delivery/cleanup.md) before any later provisioning. New resource names, ownership and cleanup steps must be recorded there; notebooks must not contain deletion code.

## Exercises

Use the generated notebook links below. Catalog durations remain estimates until live validation is recorded.

| Notebook | Intended outcome | Delivery |
| --- | --- | --- |
| `57-runtime-policy-acs-hooks.ipynb` | A policy manifest and hook enforcement receipt for synthetic payment operations. | Core |
| `58-agent-identity-approved-models.ipynb` | An agent-identity evidence pack and an Audit-only approved-model policy result. | Core |
| `59-ai-gateway-claude.ipynb` | APIM policies for Claude token limits, metrics and MCP governance, checked locally. | Extension (facilitator demo) |

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Runtime policy with ACS and Claude hooks** - 1 notebook, 45 min. Example scenario: S16: Payment maker-checker controls - concept: [14-secure-and-govern.md](../docs/14-secure-and-govern.md)

| Notebook | What it covers |
| --- | --- |
| [`57-runtime-policy-acs-hooks.ipynb`](57-runtime-policy-acs-hooks.ipynb) | Runtime policy as code around Claude: Agent Control Specification and hooks |

**Agent identity and approved-model governance** - 1 notebook, 40 min. Example scenario: S20: Identity and approved-model controls for the agent estate - concept: [14-secure-and-govern.md](../docs/14-secure-and-govern.md)

| Notebook | What it covers |
| --- | --- |
| [`58-agent-identity-approved-models.ipynb`](58-agent-identity-approved-models.ipynb) | Agent identity and approved-model governance for Claude |

**AI Gateway in front of Claude** - 1 notebook, 45 min. Example scenario: S20: Governed model and MCP access - concept: [14-secure-and-govern.md](../docs/14-secure-and-govern.md)

| Notebook | What it covers |
| --- | --- |
| [`59-ai-gateway-claude.ipynb`](59-ai-gateway-claude.ipynb) | AI Gateway in front of Claude: token limits, metrics and MCP governance |

**3 notebooks, about 2.2 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
