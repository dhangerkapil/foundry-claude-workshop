---
lab: 5
notebook: 01-messages-api/05-improving-the-prompt.ipynb
mode: demo-then-hands-on
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC on the Foundry resource, synthetic complaints dataset with analyst answer key (first ten rows of data/synthetic/complaints.jsonl)]
capacity: {rpm_per_learner: 4, itpm_per_learner: 8192, cold_start: false}
tasks: []
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 05: improve the complaint triage prompt

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 20 minutes. Two batch calls (ten complaints each, `max_tokens=3500`) plus two `count_tokens` calls, under a `BudgetGuard` of $0.05 and four requests.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 05-improving-the-prompt --timeout 300` once. Pass condition: setup prints `repo root: ...`; the client cell prints `using deployment: ...`, `budget ceiling: $0.05` and `loaded 10 synthetic complaints for the comparison`; the teaching-case cell prints the first complaint and `analyst key:` with its fields; the before/after cell prints `=== BEFORE first complaint ===` and `=== AFTER first complaint ===`, each with `category`, `severity`, `regulatory_flags`, `requires_human_review`, `stop_reason` and `usage in ... out ... | ... ms`; the scoring cell prints `=== BEFORE agreement over 10 complaints ===` and the AFTER block, each with `category N/10`, `severity N/10`, `requires_human_review N/10` and one `PASS/FAIL` line per complaint, then the guard summary `[nb05] 2 request(s) | ... of $0.05 ceiling`.

If a line reads `BEFORE omitted ...` or `AFTER omitted ...`, the model dropped a complaint from the batch: the notebook treats that as a prompt-contract failure and keeps going. A `RuntimeError: ... truncated at max_tokens` stops the cell; raise `max_tokens` before scoring.

## Talk track (under two minutes)

Say: "Notebook 02's prompt never said how to break the tie between billing dispute and fee transparency, so the model and the analyst can both be defensible. Here we turn the prompt into a contract: definitions, tie-breakers, a severity policy, regulatory flags and human-review rules. Same ten complaints, before and after, and we measure agreement with one analyst's key."

Avoid saying: "the improved prompt is more accurate" (the notebook rejects that claim: the key is one analyst's opinion, not adjudicated ground truth) or "the after prompt will always score higher" (the notebook says the exact score can vary).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Top of notebook (after Example scenario), first code cell | `import json` | Finds the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` | `repo root` | Same setup as before | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Top of notebook, second code cell | `from fsi_workshop.budget import BudgetGuard` | `workshop_client("small")`, first ten complaints, `BudgetGuard(max_usd=0.05, max_requests=4, max_turns=4, label="nb05")` from `src/fsi_workshop/budget.py` | The budget ceiling | The guard stops a runaway notebook before it spends | `using deployment: ...`, `budget ceiling: $0.05`, `loaded 10 synthetic complaints for the comparison` | Dataset missing: `python -m fsi_workshop.cli generate-data` |
| 2 | Top of notebook, third code cell | `MEDIOCRE_PROMPT = """\` | Defines the notebook 02 prompt, the improved contract, the complaint wrapper and the JSON parser; no output | The tie-breaker line in `IMPROVED_PROMPT` | A prompt is a reviewable contract, not a request | Nothing printed | None: local only |
| 3 | 1. The teaching case | `row = rows[0]` | Prints complaint 0 and its analyst key | `category` in the key | Both labels are defensible until the prompt says how to choose | The `<complaint>` block and `analyst key:` fields | None: local only |
| 4 | 2. Before and after on the same ten complaints | `def batch_block(rows: list[dict]) -> str:` | Per prompt: `count_tokens`, `guard.check_before_request` (projected output 1200), one `messages.create` with `max_tokens=3500` and all ten complaints, `guard.record`; raises if `stop_reason="max_tokens"`; normalises short keys | BEFORE vs AFTER category for complaint 0 | The tie-breaker should move this complaint; read it, do not assume | `=== BEFORE first complaint ===` and `=== AFTER first complaint ===` blocks with the fields, `stop_reason`, and usage plus ms | `BudgetExceeded`: someone re-ran too often, restart the kernel; truncation `RuntimeError`: raise `max_tokens`; `ValueError` from parsing: show the raw text; 429: wait and re-run |
| 5 | 3. Measure agreement over ten complaints | `def score(results: list[dict], label: str) -> dict:` | Local comparison of category, severity and `requires_human_review` against each analyst key; prints the guard summary | The per-complaint FAIL rows | Agreement, not accuracy; read the failed rows before editing | BEFORE and AFTER blocks with `N/10` counts and one PASS/FAIL line per complaint, then the `[nb05] ...` guard summary | If AFTER is not higher, that is a discussion, not a broken run: read the rows |

## Room risks and fallback ladder

- Output-heavy: two calls of up to 3,500 output tokens each. The small role is configured at 8,000 OTPM in `config/models.yaml`, so a room running step 4 together will hit output limits before RPM. Demo it first, then let tables run in waves.
- `BudgetGuard` allows four requests; a learner who re-runs step 4 twice hits `BudgetExceeded`. Restart the kernel to reset it.
- Batch output can omit a complaint; the notebook prints the omission and scores it as a miss.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- Who owns the tie-breaker rules in your triage prompt, and who reviews a change to them?
- If agreement with the key rises, how would you tell whether the prompt improved or just learned one analyst's habits?
- Which parts of this policy would you move into code for exact reproducibility?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Messages API](../../02-messages-api.md). No open check for this notebook is listed in the plan or `config/known-issues.yaml`.

## Cleanup

The notebook writes no files and creates no Azure resources. The T-15 runner writes an executed copy under `.artifacts/executed/`.
