---
lab: 37
notebook: 10-claude-advanced/37-long-running-claude.ipynb
mode: demo-then-hands-on
needs: [Claude small role (Haiku 5.5), Entra ID inference access, anthropic 2.18+, S04 synthetic case file]
capacity: {requests_per_learner: 20, max_output_tokens: 8000, cold_start: false}
tasks: []
zt: []
last_verified: 2026-12-17
by: claude
---

# 37 - Long-running Claude: compaction, task budgets, threads and effort

**Accepted on 2026-12-17.** The 50,000 ITPM classroom path ran with pacing. Use the separate probe to teach server compaction. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

## Before (T-1)

From the repository root run `python scripts/run_notebooks.py --match 37-long-running-claude --timeout 600`.
Check the capacity path printed in step 1. For a successful classroom run, step 3 must report `No server compaction observed`. For a successful full run, require `compaction block in reply: True` and a positive `compaction_in`. In both paths require four `refused=True` HTTP 400 results in step 8 and a guard total under USD 0.20. Feature acceptance on Hosted on Azure was probed
live on 2026-12-15 (`docs/probes/2026-12-15-long-running-claude.md`).

Check Haiku 5.5 and the deployment's actual `tpm` and `otpm` in `config/models.yaml`.
The reference 50,000 ITPM pool cannot take a cold request above the 50,000-token
trigger. A summarising and answering pass can each read the entire case. Below
200,000 ITPM the lab uses the six applications, tax returns and credit policy.
Show the [dated probe](../../probes/2026-12-15-long-running-claude.md) for the
two billed iterations and identify it as recorded evidence. At 200,000 ITPM
or above the lab uses the full file and checks for actual compaction.

## Talk track (under two minutes)

"A credit review reuses the same case file every turn. Compaction lets
the service summarise it, at a billed price and sometimes more than once; a task budget tells Claude how much room the memo has;
per-message effort lets a routine lookup run cheap without restarting the cache; a
thread shrinks the upload but not the bill. Then we break each one on purpose."

Avoid saying compaction is free or always saves money (every summarising pass is billed,
and the probe saw it compact on two turns in a row), that a task budget caps
spend (it is advisory), or that threads reduce cost (they do not).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Notebook, select workshop kernel | Code under `Step 1: size the case file` | Free `count_tokens` call | Total input tokens | Count before you send. | Classroom below 50,000 tokens or full file between 50,000 and 100,000 | Check pool limits and Entra sign-in. Only adjust `LEDGER_CHARS` for the full case. |
| 2 | Next code cell | Code under `Step 2: the baseline` | Three stateless turns resending the file | Input tokens per turn | Compare ordinary input with cache writes and reads. | Three paced turns with a stable cache breakpoint | If throttled, stop and check for other users of the pool. |
| 3 | Next code cell | Code under `Step 3: the same conversation with compaction` | Compaction beta, trigger 50,000 | `compaction_in` column, the later turns' input, and the count of turns that ran a summarising pass | Every summarising pass is billed; read the ledger, not the promise. | Classroom expects zero passes. The full case requires a block and billed summary input. | Check the selected path, counted tokens and trigger before claiming compaction. |
| 4 | Next code cell | Code under `Step 4: task budget` | Streamed memo with and without a 20,000 budget | Output tokens and stop reasons | The budget paces; `max_tokens` cuts. | Two DRAFT memos | A 400 here means the beta header is missing. |
| 5 | Next code cell | Code under `Step 5: per-message effort` | Empty system messages with `output_config.effort` | Output tokens, low against high | Effort moves without touching the cached prefix. | Two answers, or a printed refusal | A refusal is evidence; say so, do not retry with other headers. |
| 6 | Next code cell | Code under `Step 6: a mid-conversation system message` | One `role: system` message after the user turn | `refused` flag | Documentation disagrees; we measured. | An answer and `accepted (matches the 2026-12-15 probe)`, or a printed HTTP 400 refusal | Any non-400 error stops the cell: inspect it. A refusal is a change from the probe; record it. |
| 7 | Next code cell | Code under `Step 7: a message thread` | SDK thread helper, two turns | Input tokens still include history | Smaller request, same bill. | Two short answers | `thread_not_found` is replayed by the helper; other errors, stop. |
| 8 | Next code cell | Code under `Step 8: negative tests` | Four invalid combinations | Four HTTP 400s | The service refuses these before inference. | Four `refused=True status=400` lines | Any other error (401, 403, 404, an unrelated 400, 429) stops the cell: it is not evidence about the feature. If the service accepts a combination, the cell records its usage and fails with an `AssertionError`; record that, it is a finding. |
| 9 | Next code cell | Code under `Step 9: the token and cost ledger` | Local table | Run total against USD 0.20 | Read cost per completed task, not per request. | One row per billed turn | None (local). |

## Room risks and fallback ladder

Use one demonstration kernel per shared pool or give groups separate capacity.
The rolling minute covers only that kernel. It budgets a cache miss on every turn
and reserves output at the request cap. On the 8,000 OTPM reference pool
each streamed memo can occupy its own minute. Allow about ten minutes for pacing
plus service time. During a wait compare the cache columns or review the policy.
Keep the kernel and its ledger alive for steps 4 to 8. If the model is unavailable,
show the dated probe and say no inference ran.

Step 3 is the safe stop point.

## Questions for the room

- After how many turns does compaction pay for itself on this case file?
- Who checks that the compaction summary did not drop a covenant figure?
- Where does real spend control live, if a task budget is not one?
