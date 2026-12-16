---
lab: 37
notebook: 10-claude-advanced/37-long-running-claude.ipynb
mode: demo-then-hands-on
needs: [Claude small role (Haiku 5.5), Entra ID inference access, anthropic 2.18+, S04 synthetic case file]
capacity: {requests_per_learner: 20, max_output_tokens: 8000, cold_start: false}
tasks: []
zt: []
last_verified: pending
by: claude
---

# 37 - Long-running Claude: compaction, task budgets, threads and effort

## Before (T-1)

From the repository root run `python scripts/run_notebooks.py --match 37-long-running-claude --timeout 600`.
Pass condition: the notebook succeeds; step 3 prints `compaction block in reply: True`;
step 8 prints `refused=True` with HTTP 400 for each of the four combinations; the
guard summary stays under USD 0.20. Feature acceptance on Hosted on Azure was probed
live on 2026-12-15 (`docs/probes/2026-12-15-long-running-claude.md`). **Live run
pending (T24):** this sheet's `last_verified` stays `pending` until the full notebook run passes.

Check the `small` role maps to Claude Haiku 5.5. On Sonnet 5.5 the same run costs
about twenty times more, and a room of 30 learners each sending three 60,000-token
requests in the same minute will exceed most deployments' tokens-per-minute limit.
Stagger steps 2 and 3, or demonstrate them once from the front.

## Talk track (under two minutes)

"A credit review re-reads the same 60,000-token case file every turn. Compaction lets
the service summarise it, at a billed price and sometimes more than once; a task budget tells Claude how much room the memo has;
per-message effort lets a routine lookup run cheap without restarting the cache; a
thread shrinks the upload but not the bill. Then we break each one on purpose."

Avoid saying compaction is free or always saves money (every summarising pass is billed,
and the probe saw it compact on two turns in a row), that a task budget caps
spend (it is advisory), or that threads reduce cost (they do not).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | Code under `Step 1: size the case file` | Free `count_tokens` call | Total input tokens | Count before you send. | One line per document (the 10-K extract, three `POL-CRD` policies, every text file of the six loan packets, and the account extract: 56 lines on the current synthetic data), and a total between 50,000 and 100,000 tokens | Check setup, `small` role and Entra sign-in. If the total is outside the window, change `LEDGER_CHARS` at the top of the cell and rerun it. |
| 2 | Next code cell | Code under `Step 2: the baseline` | Three stateless turns resending the file | Input tokens per turn | Every turn pays for the file again. | Three rows of 60,000+ input tokens | On 429 wait a minute; on budget error stop and inspect the guard. |
| 3 | Next code cell | Code under `Step 3: the same conversation with compaction` | Compaction beta, trigger 50,000 | `compaction_in` column, the later turns' input, and the count of turns that ran a summarising pass | Every summarising pass is billed; read the ledger, not the promise. | `compaction block in reply: True`; check `compaction_in` and `input` (the probe saw the first turn read the file twice and the next turn compact again) | If no block appears, read the trigger and the counted tokens. |
| 4 | Next code cell | Code under `Step 4: task budget` | Streamed memo with and without a 20,000 budget | Output tokens and stop reasons | The budget paces; `max_tokens` cuts. | Two DRAFT memos | A 400 here means the beta header is missing. |
| 5 | Next code cell | Code under `Step 5: per-message effort` | Empty system messages with `output_config.effort` | Output tokens, low against high | Effort moves without touching the cached prefix. | Two answers, or a printed refusal | A refusal is evidence; say so, do not retry with other headers. |
| 6 | Next code cell | Code under `Step 6: a mid-conversation system message` | One `role: system` message after the user turn | `refused` flag | Documentation disagrees; we measured. | An answer and `accepted (matches the 2026-12-15 probe)`, or a printed HTTP 400 refusal | Any non-400 error stops the cell: inspect it. A refusal is a change from the probe; record it. |
| 7 | Next code cell | Code under `Step 7: a message thread` | SDK thread helper, two turns | Input tokens still include history | Smaller request, same bill. | Two short answers | `thread_not_found` is replayed by the helper; other errors, stop. |
| 8 | Next code cell | Code under `Step 8: negative tests` | Four invalid combinations | Four HTTP 400s | The service refuses these before inference. | Four `refused=True status=400` lines | Any other error (401, 403, 404, an unrelated 400, 429) stops the cell: it is not evidence about the feature. If the service accepts a combination, the cell records its usage and fails with an `AssertionError`; record that, it is a finding. |
| 9 | Next code cell | Code under `Step 9: the token and cost ledger` | Local table | Run total against USD 0.20 | Read cost per completed task, not per request. | One row per billed turn | None (local). |

## Room risks and fallback ladder

The case-file requests are the heavy part. If the deployment throttles, run steps 2 and
3 from the front once and let learners start at step 4 with their own copy of the
compacted conversation. If the model is unavailable, show the probe note and say no
inference ran. Never present the sample output as a live result.

Step 3 is the safe stop point.

## Questions for the room

- After how many turns does compaction pay for itself on this case file?
- Who checks that the compaction summary did not drop a covenant figure?
- Where does real spend control live, if a task budget is not one?
