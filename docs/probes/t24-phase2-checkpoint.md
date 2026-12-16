# Release evidence for 0.2.0 on 16 December 2026

**Live validation is pending T101.** The [validation report](../../WORKSHOP-VALIDATION-REPORT.md)
separates the three Python environments, site builds and dependency audits
from the evidence needed for an actual workshop delivery.

## Evidence behind the report

| Check | Receipt | Scope |
| --- | --- | --- |
| Locked Python environments | J684 | Three clean exports. Each used `uv sync --locked --all-extras` and ran the unit and contract suites. Each required execution check failed because the export had no saved notebook outputs. |
| Site | J685 | Clean install, site tests, customer build, facilitator build and lockfile comparison. The install reported 6 moderate advisories. No browser acceptance is implied. |
| Generated report | J686 | Python 3.13 export from J684, with pytest skip reasons. The release summary uses the hashed matrix, site and Python audit logs. |
| Python audits | J641 | Checked-in and regenerated requirements for the workshop and isolated governance environment. The current export hashes match the audited files. |
| [Resource inventory](../delivery/cleanup.md#inventory-on-16-december-2026) | J637 and J683 | Targeted service checks supplement the morning project inventory. The afternoon Azure CLI listings covered resource groups, resources and deployments. |

## Probes requiring fresh evidence

The [compatibility matrix](../compatibility.md) has the following observations
older than the 2026-12-02 cutoff. Dates are from the live observation field
when available, or the verification field for probed entries. A recently
edited page alone cannot refresh a service observation.

| Capability | Evidence to refresh | Previous date |
| --- | --- | --- |
| `token-counting` | Live observation | 2026-08-30 |
| `effort` | Live observation | 2026-08-30 |
| `sampling-controls-current-models` | Live observation | 2026-08-30 |
| `prompt-caching` | Live observation | 2026-08-30 |
| `prompt-cache-invalidation` | Live observation | 2026-08-30 |
| `agent-skills-api` | Live observation | 2026-08-31 |
| `foundry-hosted-agent-code-deployment` | Live observation | 2026-08-31 |
| `agent-sdk-query-entry-point` | Live observation | 2026-08-30 |
| `agent-sdk-cost-usage-reporting` | Live observation | 2026-08-31 |
| `foundry-responses-api-claude` | Probe | 2026-08-31 |
| `foundry-hosted-agent-claude-agent-sdk` | Probe | 2026-08-31 |

Reconcile the sequential live run with this list before repeating any calls.
For each remaining gap, record the actual model version, mode, date and outcome,
including any service refusal. Keep historical evidence separate. For release,
match the 62 notebook sources and outputs, run
`python scripts/check_executed.py --require --require-network`, then regenerate
the report with the reviewed receipt ledger. Refresh delivery costs, run sheets
and the inventory from those receipts. Browser checks and review of the npm
advisories remain open.
