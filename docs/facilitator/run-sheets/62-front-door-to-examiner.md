---
lab: 62
notebook: 18-capstone/62-front-door-to-examiner.ipynb
mode: demo-then-hands-on
needs: [Claude Haiku 5.5 deployment, Entra inference RBAC, configured model prices]
capacity: {rpm_per_learner: 3, itpm_per_learner: 12000, cold_start: false}
tasks: [OPS-009, OPS-008, ORC-006, TLS-002, OPS-002]
zt: []
last_verified: 2026-12-17
last_live_attempt: 2026-12-24
live_status: executed
by: claude
audience: facilitator
---

# Notebook 62: capstone, from front door to examiner

**[24 December 2026 rehearsal](../../delivery/customer-rehearsal.md) · one authorized attempt on `c2a4ae6`.**
The hold note cited supplied sources and the SAR draft passed grounding. The
isolated run reported **nine missing upstream artifacts**. Check the drafts
and the receipt inventory separately. Board suggestions are not completed reviews.

**Historical troubleshooting.** On 17 December 2026 the SAR spent its entire 1,024-token allowance on thinking.
In a later attempt the hold note hit the same cap with 947 thinking tokens
and no usable text. Both drafts now allow 2,048 extra tokens for thinking.
Still ask for a two-sentence hold note and a SAR of at most 150 words.
`tests/unit/test_capstone.py` replays the notebook with offline responses.

## Before (T-30)

Run `python scripts/run_notebooks.py --match 62-front-door-to-examiner --timeout 600` once. For a full live pass, check the following results.

- Step 1 prints `WL-0004` below the 0.85 threshold and step 2 routes `hold_financial_crime_review`.
- Both drafts end with `end_turn` and visible text. Step 3 has at least one native citation, and every source matches a supplied `synthetic-policy/...` source.
- Step 4 shows `agent_never_approves` for all three payments. Step 5 shows `grounding: ok` with `narrative from: claude`, then `refused` and `released_to_case_file`. A labelled template allows the exercise to continue as a partial run.
- Step 6 prints HTTP 400 for `temperature`. Steps 7 and 8 write `.artifacts/62-capstone/examiner-pack.json` and `board-import.json`.

Check the local evidence available for **41, 43, 46, 53, 54, 56, 57, 60 and 61**.
Isolated runs do not share their artifact directories. An absent receipt means
this pack lacks the evidence, not that the upstream lab failed or never ran.
Do not relaunch earlier labs just to fill the inventory. Open the workshop
**Board** in a local or dedicated deployment for step 8.

The shared guard allows USD 0.05 for two drafts, each with 6,000 projected input tokens. Haiku allows up to 3,072 output tokens per draft, including thinking. The probe has its own USD 0.01 guard for one request with up to 128 output tokens on Haiku. The helper clamps each request to the configured OTPM. SDK and cell retries are off. The guard records actual draft usage even on an incomplete reply. A transport failure keeps its reservation and the pack records usage as unknown.

## Talk track (under two minutes)

Ask: "The examiner picked one customer. Which decisions can you support with
this pack? Which receipts would you still need, and who can supply them?"

A matching digest does not establish completeness or compliance. Check who
made each decision and whether the narrative came from Claude or the template.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | VS Code kernel picker | Setup cell | Entra refreshing provider; SDK retries off; crosswalk read | Eight A1 links across D01-D04 | One key joins every dataset | `Tidewater Provisions LLC MFG-C-10001 \| crosswalk links: 8` | Regenerate synthetic data; check preflight |
| 1 | Step 1 | `onboarding = capstone.onboarding_screen(customer)` | Lab 48 `screen_name`, local | Score 0.78 below 0.85 | Compliance dispositions, not code | `WL-0004`, `potential_match: false`, KYC medium | Assertion means the data or helper changed: stop |
| 2 | Step 2 | `credit = capstone.credit_route(...)` | Reads D04 application and D03 open cases | CP-8 is checked first | A good DSCR does not override a financial-crime hold | `hold_financial_crime_review`, `CASE-2026-0301` | Check D03 case status |
| 3 | Step 3 | `hold_note = capstone.cited_draft(...)` | Lab 41 blocks from local policy sections and one Haiku call | Citations and the guard line | Keep the alert out of the note | `end_turn`, two sentences and valid credit policy citations | A missing or unknown citation, incomplete text or failed call prints `hold note made: False`. Continue without rerunning |
| 4 | Step 4 | `payments = capstone.payment_reviews(...)` | Lab 57 POL-PAY-001 rules, local | USD 10,000 four-eyes column | An agent never approves or releases | Three rows, agent denied, releases allowed | Assertion: rule or data drift, stop |
| 5 | Step 5 | `sar_draft = capstone.cited_draft(...)` then decisions | Lab 46 checks every transaction ID after one Haiku call | Analyst refused, BSA officer released | Check the narrative source before reading the grounding result | `end_turn`, `grounding: ok`, `narrative from: claude` | An incomplete or ungrounded draft uses the labelled template. Record a partial run and do not rerun |
| 6 | Step 6 | `bounded_message(... temperature=0)` | Lab 60 helper, one real request | HTTP 400 | A configuration error is never retried | `{..., 'status': 'rejected', 'http_status': 400, ...}` | If accepted, stop and refresh the compatibility matrix; any other error is recorded as `not_run` |
| 7 | Step 7 | `pack = capstone.examiner_pack(...)` | Digests each section and inventories local receipt files and folders | All nine prior-lab rows | A governance check can pass while evidence is missing. | `present` or `missing` per lab | Check paths and permissions. Keep gaps visible and assign a human owner and date for each. |
| 8 | Step 8 then the Board page | `board = capstone.board_import(...)` | Validates against the board's rules | Owners, target dates and status | Import only `board-import.json`, never the examiner pack. | New tasks stay `not-reviewed`; `completed` is refused | Fix any invalid entry, not the validator. Review evidence before changing status. |

## Room risks and fallback ladder

Do not rerun a failed draft: the guard allows exactly two requests, so a rerun of step 3 leaves step 5 without one. The cell records the draft as not made and the run continues to both exports, which show the partial state. Without model access, set `MODEL_ACCESS = False` in the setup cell and run every cell: the drafts are recorded as not made, step 5 uses the template narrative, the probe is `not_run`, and steps 7 and 8 still write both files. Optionally show a recorded output, labelled as recorded. Never paste a model draft that failed grounding into the pack as approved text, and never mark a board task Completed from the notebook.

## Questions for the room and evidence

Ask who signs each decision, which earlier lab's evidence is missing and who owns closing it, and what the examiner would ask next. The policy retrieval in step 3 is a local stand-in for the lab 41 Foundry IQ response.

### Historical run: 17 December 2026

All nine cells ran at `29fa31f` with Claude Haiku 5.5.
Both drafts ended with `end_turn`. The two-sentence file note cited CP-8
and CP-9. The raw reply also included a separate comment for the reviewer.
The original pack included that comment. The subsequent offline fix removes
the labelled reviewer section before export. Check the file note for any
other commentary. The 107-word SAR used all eight
transaction IDs and passed grounding without a template. The unsupported
`temperature` probe returned HTTP 400 with no retry.

```text
[62 capstone drafts] 1 request(s) | in 1,300 out 1,286 | ~$0.0008 of $0.05 ceiling
[62 capstone drafts] 2 request(s) | in 3,007 out 3,195 | ~$0.0019 of $0.05 ceiling
```

The second line is cumulative. The pack verified 11 section digests and
reported prior evidence for lab 53 only. Eight other labs were absent
from the isolated runtime. All five exported tasks stayed `not-reviewed`.

## Cleanup

The notebook writes only `.artifacts/62-capstone/` and the executed notebook, and creates no Azure resource. Close the workshop with the [final cleanup inventory](../../delivery/cleanup.md#capstone-and-final-cleanup-62) and use the board's clear-data control when the workshop ends.
