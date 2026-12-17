<!-- GENERATED FILE - DO NOT EDIT.
     Offline section generated with: python scripts/validation_report.py [--receipt-ledger <private-ledger.json>] -->

# Workshop validation report

**0.2.0 release candidate · Live validation pending T101.** The clean exports
had no saved network outputs. The required execution check failed on all three
Python versions. The report generator skips this check when evidence is absent.
No current live result or cost is asserted.

## Release checks on 16 December 2026

The locked Linux runs used the workshop sources at `2ebf0f0` with the 0.2.0
package metadata and draft documentation, tree `a1ca9ba0c28ead041f67d51f7eaae06bb5790b08`.
The report and final inventory were assembled afterward.
[Evidence and outstanding probes](docs/probes/t24-phase2-checkpoint.md)
lists the checks needed before release.

| Python | Tests passed | Skipped | mypy | Other offline checks | Required network output |
| --- | ---: | ---: | --- | --- | --- |
| 3.11.18 | 1,890 | 1 | Clean on 60 files | Passed | Failed, no outputs |
| 3.13.18 | 1,890 | 1 | Clean on 60 files | Passed | Failed, no outputs |
| 3.14.10 | 1,890 | 1 | Clean on 60 files | Passed | Failed, no outputs |

The offline checks covered locked installation, startup hooks, package
consistency, Ruff, generated tables and navigation, 62 notebook builds and
lint, strict capability coverage and relative links. The 3.13 report below
identifies the skipped test as Windows path translation.

The report environment used `fsi-workshop` 0.2.0,
`anthropic` 2.18.0, `azure-ai-projects` 2.12.0,
`claude-agent-sdk` 0.2.190, `agent-framework-core` 1.27.0,
pytest 9.2.0, Ruff 0.17.6 and mypy 2.4.1.
The [deployment inventory](docs/delivery/cleanup.md#inventory-on-16-december-2026)
records Claude 5.5 version 2 and GPT-5.5 version 2026-04-24. Model use by
individual notebooks still requires execution receipts.

- **Site** — Node v22.24.0 and npm 10.9.9 built 199 customer pages
  and 262 facilitator pages. All 32 tests passed. The lockfile stayed unchanged.
  Installation reported 6 moderate npm advisories. Browser and accessibility
  acceptance remain outstanding.
- **Python dependencies** — pip-audit 2.10.1 reported no known vulnerabilities
  on 16 December for the workshop and governance requirements, both checked
  in and regenerated from `c51f551`. The three checked-in exports still match
  those receipts byte for byte. This is the earlier audit of those inputs.

**9 of 10 offline gates passed.** 1 skipped for lack of evidence. Generated 2026-12-16 17:20 UTC on Linux 6.18.64.2-microsoft-standard-WSL2, Python 3.13.18.

The offline checks below run without credentials or model calls. When a private receipt ledger is supplied, the current notebook section is derived from those saved executions. Offline gates, saved execution receipts and historical observations have separate scopes; none proves that a different deployment will work.

## Offline gates

| Gate | Result | If it fails |
| --- | --- | --- |
| Lint (ruff) | PASS | Style or an unused import. Cosmetic, but it blocks CI. |
| Unit and contract tests | PASS | The config contract, budget maths, guardrails or the compatibility schema are broken. Do not run a workshop on this commit. |
| Compatibility matrix is regenerated | PASS | The published matrix no longer matches config/compatibility.yaml. The living document is lying. Run scripts/render_matrix.py. |
| Concept capability tables are regenerated | PASS | A deep dive in docs/ shows a capability table that no longer matches config/compatibility.yaml. Run scripts/render_concepts.py. |
| README navigation blocks are regenerated | PASS | The structure tree, learning path or a track index disagrees with config/lab-catalog.yaml. Run scripts/render_readme.py. |
| Notebooks match their specs | PASS | A committed .ipynb has drifted from notebooks_src. Either someone hand-edited a notebook or forgot to rebuild. |
| Notebook code cells lint | PASS | The Python inside a notebook cell has an undefined name or a syntax error. The notebook will crash mid-lab in front of a room. |
| Claimed capability coverage is present | PASS | A capability marked core or extension is not mentioned in the teaching content. Either teach it or change the matrix treatment. |
| Relative markdown links resolve | PASS | A cross-reference points at a file that does not exist. Learners will hit a 404 mid-lab. |
| Executed notebooks produced real output | SKIP - no evidence | A notebook errored during its last real run, or executed cleanly while proving nothing because every interesting cell was skipped. This reads the last execution artifacts; it does not re-run anything. |

A **SKIP** means the gate had nothing to check, not that it passed. `.artifacts/executed/` is gitignored, so a fresh clone has no execution evidence until someone runs the notebooks against a live endpoint. Run `python scripts/run_notebooks.py` to produce it, or `python scripts/check_executed.py --require` to make its absence a hard failure in CI.

No failures. Output tails for the record:

<details><summary>Lint (ruff)</summary>

```text
All checks passed!
```

</details>

<details><summary>Unit and contract tests</summary>

```text
........................................................................ [ 95%]
........................................................................ [ 98%]
...................                                                      [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/unit/test_payment_controls.py:59: Windows path translation only
1890 passed, 1 skipped in 94.48s (0:01:34)
```

</details>

<details><summary>Compatibility matrix is regenerated</summary>

```text
docs/compatibility.md is up to date
```

</details>

<details><summary>Concept capability tables are regenerated</summary>

```text
15 concept tables are up to date
```

</details>

<details><summary>README navigation blocks are regenerated</summary>

```text
20 README file(s) up to date.
```

</details>

<details><summary>Notebooks match their specs</summary>

```text
all 62 notebook(s) up to date
```

</details>

<details><summary>Notebook code cells lint</summary>

```text
code cells clean in 62 spec(s)
lint passed for 62 notebook spec(s)
```

</details>

<details><summary>Claimed capability coverage is present</summary>

```text
  rate-limit-headers
  subscription-eligibility
  teardown-quota-hold
This is not automatically a defect. Procurement, regional and data-retention
facts are correctly taught as prose. It is a defect when something a learner
could run is only described.
```

</details>

<details><summary>Relative markdown links resolve</summary>

```text
checked 995 relative links across 231 markdown files
no broken relative links
```

</details>

<details><summary>Executed notebooks produced real output</summary>

```text
No executed notebooks at .artifacts/executed
SKIPPED, not passed. This gate proves nothing until you run:
  python scripts/run_notebooks.py --match 02-
Pass --require to make missing evidence a hard failure (use in CI).
```

</details>

## Synthetic datasets

Measured from the committed files when this report ran, next to the inventory the generator declares. The dated row under Live validation is a separate, historical observation of the original datasets.

| Dataset | Path | Committed | Generator inventory | Labs |
| --- | --- | --- | --- | --- |
| core | `data/synthetic/complaints.jsonl` | 44 rows | 44 rows | 02-05 |
| core | `data/synthetic/kyc_onboarding.jsonl` | 24 rows | 24 rows | 10-13 |
| core | `data/synthetic/fraud_alerts.jsonl` | 30 rows | 30 rows | 22-25 |
| core | `data/synthetic/meridian_10k_risk_factors.md` | 4.8 KB | 8 sections | 06-09 |
| D01 | `data/synthetic/meridian_customers.jsonl` | 60 rows | 60 rows | 37-62 |
| D01 | `data/synthetic/crosswalk.jsonl` | 34 rows | 34 rows | 62 capstone |
| D02 | `data/synthetic/accounts_transactions.jsonl` | 558 rows | 558 rows (101 accounts, 457 transactions) | 40, 46, 49 |
| D03 | `data/synthetic/aml_alerts_cases.jsonl` | 30 rows | 30 rows | 46, 51, 56 |
| D03 | `data/synthetic/aml_watchlist_lookalike.jsonl` | 24 rows | 24 rows | 46, 48 |
| D04 | `data/synthetic/loan_packets/` | 52 files | 6 packets, 50 packet files | 43 |
| D05 | `data/synthetic/policy_corpus/` | 28 files | 24 documents, 40 questions | 41, 42 |
| D06 | `data/synthetic/contact_center_calls/` | 40 files | 36 transcripts | 52, 54, 61 |
| D07 | `data/synthetic/payments_ops/` | 9 files | 78 payments, 18 disputes, 14 approvers, 5 run logs | 40, 50, 57 |
| D08 | `data/synthetic/agent_estate_cost.jsonl` | 26 rows | 26 rows | 53-62 (planned), S20 evidence pack |

Every committed data and schema file matches the generator (`python -m fsi_workshop.generate_data --check`).

## Current notebook execution receipts

**Live validation is pending T101.** No current receipt ledger was supplied. The historical 36-notebook observations below do not validate the current 62-notebook candidate.

**Notebook 22 · Client tools and tool search — live result pending T101.**
The tool-search demo budgets for one request under a $0.03 guard. It assumes
at most 10 sampling passes and reserves ten times the full input estimate plus
one output cap. The SDK cannot enforce that assumption. If the receipt shows
more than 10 passes, validation records the overrun, keeps the reservation
with cost unknown and stops the attempt without a pass.

## Historical live observations (August–September 2026)

These retained observations were recorded by hand for the earlier 36-notebook workshop. They are historical evidence, not current validation of the 62-notebook candidate or the current model lineup.

Reproduce with:

```bash
python -m fsi_workshop.cli preflight --class-size 12
python -m fsi_workshop.cli run-live-smoke
python scripts/run_notebooks.py
python scripts/check_executed.py --require --require-network
```

| Check | Last observed | Result |
| --- | --- | --- |
| Full published notebook path | 2026-09-01 | 36/36 executed cleanly against the reference project |
| Live Sonnet endpoint smoke suite | 2026-09-01 | 4/4 passed after the final dependency install |
| Preflight, class size 1 | 2026-09-01 | 33 PASS, 1 WARN (no Haiku deployment) |
| Preflight, class size 12 on Sonnet | 2026-08-30 | FAIL - 125% of TPM. This is the expected, correct behaviour. |
| Foundry Agent Service path, notebooks 34-36 | 2026-09-01 | Prompt agents, Toolbox MCP, and both hosted-agent containers executed live |
| `07-cache-ordering` probe | 2026-08-30 | Cache hit proven; volatile-first proven to never hit |
| Synthetic data generation (original datasets) | 2026-08-30 | 44 complaints, 24 KYC, 30 fraud alerts |

The class-size-12 failure is not a defect. The reference deployment has 20,000 TPM on Sonnet and a synchronised class of 12 needs roughly 25,000. Preflight is supposed to refuse. If you change it to a warning you have not fixed anything, you have only moved the discovery to the middle of a customer session.

## Validation scope and exclusions

The validation claim excludes the following:

- Catalog modules marked `designed` do not have standalone notebooks and were outside the historical 36-notebook execution claim. A `covered_here` reference means the material is folded into a shipped notebook, not that the standalone roadmap module exists.
- The capability coverage gate proves that claimed core and extension topics are present. It does not prove teaching depth or model quality; the attendee review remains a separate human check.
- Microsoft documents no built-in content filtering for direct Claude model-deployment calls. Hosted-agent guardrails are a separate preview surface. The workshop builds application-layer controls for direct calls.
- Microsoft documents CCU conversion from Anthropic's published model rates. Private-offer discounts, currency conversion and tax are outside the workshop estimate.
- Nothing here has been run against a Hosted-on-Anthropic deployment. Every Anthropic-hosted status in the compatibility matrix comes from documentation, not observation.
