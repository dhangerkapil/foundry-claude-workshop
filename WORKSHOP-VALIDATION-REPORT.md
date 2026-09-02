<!-- GENERATED FILE - DO NOT EDIT.
     Regenerate with: python scripts/validation_report.py -->

# Workshop validation report

**10 of 10 offline gates passed.** Generated 2026-09-02 17:02 on Windows 11, Python 3.14.5.

This report covers the checks that run without credentials and without spending money. It does not, and cannot, tell you that the live labs work against your deployment - only `python -m fsi_workshop.cli preflight` and an actual notebook run can do that. Both sections matter; neither substitutes for the other.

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
| Executed notebooks produced real output | PASS | A notebook errored during its last real run, or executed cleanly while proving nothing because every interesting cell was skipped. This reads the last execution artifacts; it does not re-run anything. |

No failures. Output tails for the record:

<details><summary>Lint (ruff)</summary>

```text
All checks passed!
```

</details>

<details><summary>Unit and contract tests</summary>

```text
........................................................................ [ 27%]
........................................................................ [ 54%]
........................................................................ [ 82%]
...............................................                          [100%]
263 passed in 28.46s
```

</details>

<details><summary>Compatibility matrix is regenerated</summary>

```text
docs\compatibility.md is up to date
```

</details>

<details><summary>Concept capability tables are regenerated</summary>

```text
11 concept tables are up to date
```

</details>

<details><summary>README navigation blocks are regenerated</summary>

```text
10 README file(s) up to date.
```

</details>

<details><summary>Notebooks match their specs</summary>

```text
all 36 notebook(s) up to date
```

</details>

<details><summary>Notebook code cells lint</summary>

```text
code cells clean in 36 spec(s)
lint passed for 36 notebook spec(s)
```

</details>

<details><summary>Claimed capability coverage is present</summary>

```text
  subscription-eligibility
  teardown-quota-hold
  zero-data-retention
This is not automatically a defect. Procurement, regional and data-retention
facts are correctly taught as prose. It is a defect when something a learner
could run is only described.
```

</details>

<details><summary>Relative markdown links resolve</summary>

```text
checked 356 relative links across 59 markdown files
no broken relative links
```

</details>

<details><summary>Executed notebooks produced real output</summary>

```text
08-claude-agent-sdk/32-permissions-and-hooks.ipynb                  3    3    0     0    2
08-claude-agent-sdk/33-sessions-and-subagents.ipynb                 3    3    0     0    2
09-foundry-agent-service/34-claude-agents-in-foundry.ipynb          9    9    0     0    2
09-foundry-agent-service/35-toolbox-and-skills.ipynb                7    7    0     0    1
09-foundry-agent-service/36-hosted-claude-agent.ipynb              12   12    0     0    2
36 notebooks, 0 with errors, 0 with no network evidence (2 local by design)
```

</details>

## Live validation

Live results are recorded by hand because they cost money and depend on your own deployment, quota and region. Anything in this section is a human observation, not a machine result.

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
| Synthetic data generation | 2026-08-30 | 44 complaints, 24 KYC, 30 fraud alerts |

The class-size-12 failure is not a defect. The reference deployment has 20,000 TPM on Sonnet and a synchronised class of 12 needs roughly 25,000. Preflight is supposed to refuse. If you change it to a warning you have not fixed anything, you have only moved the discovery to the middle of a customer session.

## Validation scope and exclusions

The validation claim excludes the following:

- Catalog modules marked `designed` do not have standalone notebooks and are outside the 36-notebook execution claim. A `covered_here` reference means the material is folded into a shipped notebook, not that the standalone roadmap module exists.
- The capability coverage gate proves that claimed core and extension topics are present. It does not prove teaching depth or model quality; the attendee review remains a separate human check.
- Microsoft documents no built-in content filtering for direct Claude model-deployment calls. Hosted-agent guardrails are a separate preview surface. The workshop builds application-layer controls for direct calls.
- Microsoft documents CCU conversion from Anthropic's published model rates. Private-offer discounts, currency conversion and tax are outside the workshop estimate.
- Nothing here has been run against a Hosted-on-Anthropic deployment. Every Anthropic-hosted status in the compatibility matrix comes from documentation, not observation.
