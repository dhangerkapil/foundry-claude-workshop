# Secure and govern

The [historical validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts)
records the 17 December 2026 runs of 57 to 59. Notebook 58 uses Audit policy.
Notebook 59 checks gateway policies locally, not on a provisioned gateway.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects, claude-agent-sdk; separate governance environment` |
| Runs where | Your machine, a dedicated Audit-policy scope and optional AI Gateway |
| Concept background | [14-secure-and-govern.md](../docs/14-secure-and-govern.md) |

## Scenario

**Before Lab 57**, predict the decision on Tidewater's synthetic $10,000 wire.
A human requests release with zero checkers. Assume screening, funds and
duplicate checks have passed. **Allow or deny?** Write down why, then try the
[payment release challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/)
or run `python -m fsi_workshop.challenge` in the workshop environment.

After the prediction, compare USD 9,999 with USD 10,000, then change only
the checker count at USD 10,000. At USD 10,000 or more, the maker needs an
eligible independent human checker. An agent may prepare a request but never
approve or release it. Keep the JSON handoff for **TLS-002**.

The challenge simulates release. In [Lab 57](57-runtime-policy-acs-hooks.ipynb),
check that the forced approval request is denied **before** the tool runs.
Step 6 writes `.artifacts/57-runtime-policy/receipt.json`. Check whether ACS
ran or only the Python reference evaluator did. Compare that evidence with
[Lab 62's payment replay](../18-capstone/62-front-door-to-examiner.ipynb).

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

Use the generated notebook links below. Durations include teaching time.

| Notebook | Intended outcome | Delivery |
| --- | --- | --- |
| `57-runtime-policy-acs-hooks.ipynb` | A policy manifest and hook enforcement receipt for synthetic payment operations. | Core |
| `58-agent-identity-approved-models.ipynb` | An agent-identity evidence pack and an Audit-only approved-model policy result. | Core |
| `59-ai-gateway-claude.ipynb` | APIM policies for Claude token limits, metrics and MCP governance, checked locally. | Extension (facilitator demo) |

**58: check authority before sharing the committee note.** In the
[24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md) (one
authorized attempt on `c2a4ae6`), the draft left approval rights uncertain.
Step 1 confirmed `AGT-016` had **no approval rights** (`can_check=False`,
limit USD 0). Compare the step 5 draft with that row and correct the omission
before human review. A publisher policy set to `Audit` does not block a model
or grant payment authority. See the [58 run sheet](../docs/facilitator/run-sheets/58-agent-identity-approved-models.md).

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
