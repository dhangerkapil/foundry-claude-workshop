# Capstone: front door to examiner

[Lab 62](62-front-door-to-examiner.ipynb) follows Tidewater Provisions LLC from
onboarding to the examiner evidence pack and a workshop board export. Bring
the [payment challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/)
handoff and, if available, the [Lab 57](../16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb)
enforcement receipt. The [17 December 2026 evidence](../WORKSHOP-VALIDATION-REPORT.md#what-to-expect-in-the-room)
predates the offline fix that removes a reviewer comment from the file note.

In the [24 December 2026 rehearsal](../docs/delivery/customer-rehearsal.md)
(one authorized attempt on `c2a4ae6`), the hold note cited supplied sources
and the SAR draft passed grounding. The isolated run still reported **nine
missing upstream artifacts**. A good draft does not make a complete pack.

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

For live calls, complete [setup and preflight](../00-setup/README.md) with
Entra ID, the `small` role pointing at Claude Haiku 5.5 and nonzero prices in
the local model configuration. For an **offline rehearsal**, set
`MODEL_ACCESS = False` in the setup cell. You still need the workshop environment
and model configuration. The pack records which drafts were not made.
Use synthetic data only. Notebooks 37-61 are recommended, not mandatory.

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
step 7 inventory checks for local receipts from **41, 43, 46, 53, 54, 56,
57, 60 and 61**. Check each `present` or `missing` entry against the local
artifacts. An absent receipt does not prove that the earlier lab failed.
Record the gap, an owner and a due date. Do not fill it with a past result.

## Evidence and cleanup

Keep `.artifacts/62-capstone/examiner-pack.json` local. On the
[challenge board](https://dhangerkapil.github.io/foundry-claude-workshop/board/?workshop=challenge-a1),
choose **Merge with my entries**, then **Import file**. Import the challenge
handoff and `.artifacts/62-capstone/board-import.json` once each. Do not import
the examiner pack. On **TLS-002**, compare the challenge's release denial
with the capstone's approval denial. New suggestions stay **Not Reviewed**
until a person examines the evidence. Confirm the owner, date and status
with the team, then export the board.

The notebook creates no Azure resources. Use the [run sheet](../docs/facilitator/run-sheets/62-front-door-to-examiner.md)
and [final cleanup inventory](../docs/delivery/cleanup.md#capstone-and-final-cleanup-62)
to close out shared resources from earlier labs.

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

**1 notebook, about 1.5 hours.**

<!-- END GENERATED: track-index -->

Return to the [published learning path](../README.md#learning-path).
