---
lab: 62
notebook: 18-capstone/62-front-door-to-examiner.ipynb
mode: demo-then-hands-on
needs: [Claude Haiku 5.5 deployment, Entra inference RBAC, configured model prices]
capacity: {rpm_per_learner: 3, itpm_per_learner: 12000, cold_start: false}
tasks: [OPS-009, OPS-008, ORC-006, TLS-002, OPS-002]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 62: capstone, from front door to examiner

**Live run pending (T24).** The offline rehearsal (`MODEL_ACCESS = False`, every
cell) and a live run whose first draft fails are both replayed in a fresh namespace by
`tests/unit/test_capstone.py`, with the model calls stubbed. The two cited Claude
drafts (steps 3 and 5) and the parameter probe (step 6) have not yet run against the
reference project.

## Before (T-30)

Run `python scripts/run_notebooks.py --match 62-front-door-to-examiner --timeout 600` once. Pass condition: step 1 prints `WL-0004` below the 0.85 threshold; step 2 routes `hold_financial_crime_review`; step 3 prints at least one citation naming a `synthetic-policy/...` source; step 4 shows `agent_never_approves` for all three payments; step 5 prints `refused` then `released_to_case_file`; step 6 prints HTTP 400 for `temperature`; steps 7 and 8 write `.artifacts/62-capstone/examiner-pack.json` and `board-import.json`.

For the richest pack, run notebooks 41, 43, 46, 53, 54, 56, 57, 60 and 61 first: step 7 reports which of them left local evidence. Missing evidence is shown as missing and becomes an action-plan item on purpose. Open the workshop **Board** page in a local or dedicated deployment so you can import the file in step 8.

The shared guard allows USD 0.05 and two requests for the drafts; the probe has its own USD 0.01 guard and one request. SDK retries are disabled and no cell retries. Each draft reserves its worst-case cost before it is sent; a call that fails after sending keeps that reservation, and the pack records its usage as unknown.

## Talk track (under two minutes)

Say: "The examiner picked one customer. Every control we built in the earlier labs either fires on that customer or leaves evidence that it did not run. Claude wrote two drafts; people made every decision."

Avoid saying: "The pack proves the bank is compliant" or "the model approved the SAR". A digest proves the pack was not edited, not that its content is right.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | VS Code kernel picker | Setup cell | Entra refreshing provider; SDK retries off; crosswalk read | Eight A1 links across D01-D04 | One key joins every dataset | `Tidewater Provisions LLC MFG-C-10001 | crosswalk links: 8` | Regenerate synthetic data; check preflight |
| 1 | Step 1 | `onboarding = capstone.onboarding_screen(customer)` | Lab 48 `screen_name`, local | Score 0.78 below 0.85 | Compliance dispositions, not code | `WL-0004`, `potential_match: false`, KYC medium | Assertion means the data or helper changed: stop |
| 2 | Step 2 | `credit = capstone.credit_route(...)` | Reads D04 application and D03 open cases | CP-8 is checked first | A good DSCR does not override a financial-crime hold | `hold_financial_crime_review`, `CASE-2026-0301` | Check D03 case status |
| 3 | Step 3 | `hold_note = capstone.cited_draft(...)` | Lab 41 blocks from local policy sections; one Haiku call | Citations and the guard line | The note must not mention the alert | Two sentences; citation sources from credit policy | 429 or timeout: the cell prints `hold note made: False` and continues. Do not rerun it (that would use step 5's request) |
| 4 | Step 4 | `payments = capstone.payment_reviews(...)` | Lab 57 POL-PAY-001 rules, local | USD 10,000 four-eyes column | An agent never approves or releases | Three rows, agent denied, releases allowed | Assertion: rule or data drift, stop |
| 5 | Step 5 | `sar_draft = capstone.cited_draft(...)` then decisions | Lab 46 evidence and grounding; one Haiku call | Analyst refused, BSA officer released | Authority is checked in code | `grounding: ok` or the labelled template fallback | A failed draft or failed grounding uses the template narrative, labelled; record it. Do not rerun |
| 6 | Step 6 | `bounded_message(... temperature=0)` | Lab 60 helper, one real request | HTTP 400 | A configuration error is never retried | `{..., 'status': 'rejected', 'http_status': 400, ...}` | If accepted, stop and refresh the compatibility matrix; any other error is recorded as `not_run` |
| 7 | Step 7 | `pack = capstone.examiner_pack(...)` | Digests each section; hashes earlier receipt files, and each receipt folder by its path-and-hash manifest | Missing rows | Missing evidence is an action, not a gap to fill | `present`/`missing` per lab; zero governance gaps | Check `.artifacts/` permissions |
| 8 | Step 8 then the Board page | `board = capstone.board_import(...)` | Validates with the board's rules | Owners and target dates | The room accepts or rejects each suggestion | Pillars and task ids; a refused `completed` status | Import errors list the field; fix the entry, never the validator |

## Room risks and fallback ladder

Do not rerun a failed draft: the guard allows exactly two requests, so a rerun of step 3 leaves step 5 without one. The cell records the draft as not made and the run continues to both exports, which show the partial state. Without model access, set `MODEL_ACCESS = False` in the setup cell and run every cell: the drafts are recorded as not made, step 5 uses the template narrative, the probe is `not_run`, and steps 7 and 8 still write both files. Optionally show a recorded output, labelled as recorded. Never paste a model draft that failed grounding into the pack as approved text, and never mark a board task Completed from the notebook.

## Questions for the room and evidence

Ask who signs each decision, which earlier lab's evidence is missing and who owns closing it, and what the examiner would ask next. Evidence: live run pending (T24); record the date, model, the two `guard.summary()` lines and the probe result here when it runs. Known limitation: the policy retrieval in step 3 is a local stand-in for the lab 41 Foundry IQ response.

## Cleanup

The notebook writes only `.artifacts/62-capstone/` and the executed notebook, and creates no Azure resource. Close the workshop with the [final cleanup inventory](../../delivery/cleanup.md#capstone-and-final-cleanup-62) and use the board's clear-data control when the workshop ends.
