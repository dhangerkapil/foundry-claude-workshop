---
lab: 8
notebook: 02-prompting-and-context/08-long-context.ipynb
mode: live-all
duration_min: 15
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC on the Foundry resource, synthetic 10-K risk-factor section (data/synthetic/meridian_10k_risk_factors.md)]
capacity: {rpm_per_learner: 6, itpm_per_learner: 6144, cold_start: false}
tasks: [CLD-003]
zt: [AI_025]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 08: needle-in-context retrieval method

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 15 minutes. Three Messages calls (`max_tokens=200` each), each preceded by a `count_tokens` check, under a `BudgetGuard` of $0.05 and four requests.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 08-long-context --timeout 300` once. Pass condition: setup prints `repo root: ...`; the client cell prints `deployment: ...`, `source lines: N` and `budget ceiling: $0.05`; the needle cell prints three blocks, `--- needle at start (line 1 of N) ---`, `--- needle at middle ...` and `--- needle at end ...`, each followed by `BOTH FACTS` or `INCOMPLETE` with `in ... out ... stop=...` and ms, then the answer; the cell ends with the `[nb08] 3 request(s) | ...` guard summary.

`BOTH FACTS` means the answer contains both `2026-02-11` and `8.5`. An `INCOMPLETE` is a real result for that position, not a broken run; read the answer.

## Talk track (under two minutes)

Say: "We plant one checkable sentence at the start, middle and end of a filing extract and ask for its date and figure. The check is mechanical: both facts must appear in the answer or it is incomplete, however fluent it sounds. This proves the harness, not long-context quality: the document is only about 1,700 tokens."

Avoid saying: "Claude has no lost-in-the-middle problem" (a 1,700-token test cannot show that) or "this validates our 200k-token corpus" (the notebook says to validate a large corpus with representative data separately).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Top of notebook (after Example scenario), first code cell | `import os` | Finds the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` | `repo root` | Same setup as before | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Top of notebook, second code cell | `from fsi_workshop.budget import BudgetGuard` | `workshop_client("small")`, reads and splits the synthetic 10-K, defines `NEEDLE` and `QUESTION`, `BudgetGuard(max_usd=0.05, max_requests=4, max_turns=4, label="nb08")` | `NEEDLE` | One synthetic fact with a date and a figure | `deployment: ...`, `source lines: N`, `budget ceiling: $0.05` | File missing: check `data/synthetic/` |
| 2 | 1. Insert the same fact at three positions | `positions = {` | For start, middle and end: inserts the needle at that line, `count_tokens`, guard check, one `messages.create` with `max_tokens=200` and a system prompt "Answer only from the document provided. If it is not there, say NOT STATED."; checks both facts by substring | BOTH FACTS vs INCOMPLETE per position | The check names both facts; fluency does not count | Three `--- needle at ... ---` blocks with status, usage, ms and up to 300 characters of answer, then the guard summary | 429: wait and re-run; `BudgetExceeded` after a re-run: restart the kernel; INCOMPLETE: read the answer aloud and discuss |

## Room risks and fallback ladder

- Six requests per learner (three counts, three calls) with about 1,700 input tokens per call; stagger tables if 429s appear.
- `BudgetGuard` allows four requests: one re-run of the needle cell in the same kernel exceeds it. Restart the kernel.
- The notebook prose says all three positions passed in an earlier workshop run; that run predates the 5.5 refresh, so present today's result, not that claim.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- What would a representative needle test look like on your real document sizes?
- Which facts in your documents are adversarially similar (two dates, two limits) and would make this test harder?
- What status would you give an answer with the right date and the wrong figure?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [prompting and context](../../03-prompting-and-context.md). The plan lists 08 as "to review" in slice B; no open check for this notebook is listed in the plan or `config/known-issues.yaml`.

## Cleanup

The notebook writes no files and creates no Azure resources. The T-15 runner writes an executed copy under `.artifacts/executed/`.
