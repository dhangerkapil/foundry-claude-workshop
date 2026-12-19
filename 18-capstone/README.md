# Capstone: front door to examiner

One built notebook follows anchor customer A1, Tidewater Provisions LLC, from
onboarding to the examiner evidence pack and a workshop board export. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) records a cited hold note and grounded SAR on 17 December 2026. A later offline fix removes the labelled reviewer comment from the exported file note.

| | |
| --- | --- |
| SDK | `anthropic, azure-ai-projects, agent-framework-core` |
| Runs where | Your machine; bounded Claude inference at a Microsoft Foundry resource; reuses the earlier labs' local evidence |
| Concept background | [15-operate-and-cost.md](../docs/15-operate-and-cost.md) |
| Time and budget | One 90-minute core lab; USD 0.06 and at most three requests per learner |

## Scenario

S01-S20: Meridian Financial Group's model-risk lead prepares for an examiner who
picked one customer. The notebook replays Tidewater Provisions LLC through the
story spine: the onboarding screen (S02), the loan packet held under credit
policy CP-8 (S03, S04), payments under the USD 10,000 four-eyes rule (S16), the
cash-structuring alert to a SAR draft (S06), and the evidence pack with cost per
case (S20). Claude drafts and cites. The credit officer, the payments checker
and the BSA officer decide.

## Prerequisites

Complete [setup and preflight](../00-setup/README.md), using Entra ID and
synthetic data only, with the `small` role pointing at a Claude Haiku 5.5
deployment and nonzero prices in the gitignored model configuration. Notebooks
37-61 are recommended first: the capstone reuses their helpers and reports which
of their local receipts exist, without reading or copying their contents.

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

Review the [compatibility matrix](../docs/compatibility.md) for model, hosting
and maturity constraints.

## Exercise and honest stop points

| Notebook specification | Outcome | Safe stop |
| --- | --- | --- |
| `62-front-door-to-examiner.py` | Screen, route, replay payments and draft a grounded SAR for A1; apply two human decisions; assemble a digested examiner pack; export a validated board import. | After step 5: screen, credit hold, payment replay, grounded SAR draft and decisions. Without model access, set `MODEL_ACCESS = False` and run every cell: the drafts are recorded as not made and both exports are still written. |

The specification is under `notebooks_src/18-capstone/`. It reuses, and does not
re-implement, these helpers through `src/fsi_workshop/capstone.py`:

| Act | Helper | From lab |
| --- | --- | --- |
| Onboarding screen | `a2a_kyc.screen_name` | 48 |
| Policy citation blocks | `knowledge_iq.search_result_blocks` | 41 |
| USD 10,000 four-eyes rule | `payment_controls.reference_verdict` | 57 |
| AML alert to SAR draft and authority | `aml_workflow` triage, evidence, grounding, `decide` | 46 |
| Identities and estate gaps | `agent_governance` | 58 |
| Cost per case | `operate_cost.estate_cost_rows`, `bounded_message` | 60 |
| Board task catalog | `assess.catalog_mapping` | readiness assessment |

The policy sections for the cited hold note come from a local stand-in shaped
like the lab 41 Foundry IQ response; lab 41 performs the live retrieval. The
trace, evaluation and release-gate sections record only whether labs 53, 54 and
56 left evidence; a missing receipt is reported as missing and becomes an
action-plan item.

## Evidence and cleanup

Run sheet: [62](../docs/facilitator/run-sheets/62-front-door-to-examiner.md).
The notebook writes `.artifacts/62-capstone/examiner-pack.json` and
`.artifacts/62-capstone/board-import.json`; both stay gitignored. Import the
board file with **Merge with my entries**; every status stays Not Reviewed with
a suggestion, an owner role and a target date for the room to accept or reject.
The notebook creates no Azure resource and contains no deletion code. Finish
with the [final cleanup inventory](../docs/delivery/cleanup.md#capstone-and-final-cleanup-62).

Legacy module 21 maps to module 50 (notebook 62). Legacy modules 12, 14, 16 and
17 elsewhere are already covered by built module 13. These retained identifiers
are not additional notebooks.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Capstone: front door to examiner** - 1 notebook, 90 min. Example scenario: S01-S20: Tidewater Provisions onboarding through the examiner evidence pack - concept: [15-operate-and-cost.md](../docs/15-operate-and-cost.md)

| Notebook | What it covers |
| --- | --- |
| [`62-front-door-to-examiner.ipynb`](62-front-door-to-examiner.ipynb) | Capstone: from front door to examiner |

**1 notebooks, about 1.5 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
