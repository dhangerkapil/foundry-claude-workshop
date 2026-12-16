---
lab: 7
notebook: 02-prompting-and-context/07-cache-ordering.ipynb
mode: live-all
duration_min: 15
needs: [Claude Haiku 5.5 deployment (role small) with cache_min_tokens set in config/models.yaml, Entra inference RBAC on the Foundry resource, synthetic 10-K risk-factor section (data/synthetic/meridian_10k_risk_factors.md)]
capacity: {rpm_per_learner: 9, itpm_per_learner: 8192, cold_start: false}
tasks: [CLD-003, CLD-004]
zt: [AI_025]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 07: cache ordering, stable text first or no cache hit

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 15 minutes. Four Messages calls with `cache_control` (`max_tokens=250` each) and five `count_tokens` calls, under a `BudgetGuard` of $0.05 and six requests.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 07-cache-ordering --timeout 300` once. Pass condition: setup prints `repo root: ...`; the client cell prints `deployment: ...` and `budget ceiling: $0.05`; the minimum cell prints `cache minimum for <deployment>: 512 tokens` (the configured value), `document size: ... tokens` and `ABOVE MINIMUM: ...`; the ordering cell prints `=== stable-first ===` and `=== volatile-first ===`, each with `call 1:` and `call 2:` usage lines. Expected pattern: stable-first call 1 shows `cache_write`, stable-first call 2 shows `cache_read`; volatile-first shows `cache_write` on both calls and never `cache_read`. The cell ends with the "Read cache_read, not wall-clock time" line and the `[nb07] 4 request(s) | ...` guard summary with cache write and read totals.

If stable-first call 2 shows no `cache_read`, that is a real finding (minimum, TTL or prefix changed), not a broken run. The notebook's example counts come from an earlier, pre-5.5 run; do not quote them as today's numbers.

## Talk track (under two minutes)

Say: "Same document, same two questions, two orderings. The cache matches a prefix from the start of the request, so the stable filing must come first. The usage fields are the only evidence: cache_creation_input_tokens for a write, cache_read_input_tokens for a hit. On Foundry there are no cache diagnostics, so if you do not read those fields you do not know."

Avoid saying: "adding cache_control guarantees a cache hit" (below the minimum or with a changed prefix it silently does nothing) or "the second call was faster, so it hit the cache" (the notebook says latency on a shared endpoint is noisy; read `cache_read`).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Top of notebook (after Example scenario), first code cell | `import os` | Finds the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` | `repo root` | Same setup as before | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Top of notebook, second code cell | `from fsi_workshop.budget import BudgetGuard` | `workshop_client("small")`, reads the synthetic 10-K, `BudgetGuard(max_usd=0.05, max_requests=6, max_turns=6, label="nb07")` | `budget ceiling` | Four real calls fit inside six | `deployment: ...`, `budget ceiling: $0.05` | File missing: check `data/synthetic/` |
| 2 | 1. Check the cache minimum before you rely on caching | `counted = client.messages.count_tokens(` | One `count_tokens` on the document alone; compares with `model.cache_min_tokens` from `config/models.yaml` | ABOVE or BELOW MINIMUM | Check the minimum before you trust a cache marker | `cache minimum for ...: ... tokens`, `document size: ... tokens`, then `ABOVE MINIMUM: ...` or `BELOW MINIMUM: ...` | BELOW: the cache demo cannot work; say so and continue to show the usage fields |
| 3 | 2. Same content, two orderings, four calls | `def usage_line(msg) -> str:` | For each ordering and question: `count_tokens`, guard check, one `messages.create` with `max_tokens=250` and two text blocks, the document block carrying `cache_control: {"type": "ephemeral"}` (default 5-minute TTL); stable-first puts the document first, volatile-first puts the question first; 1 s pause after call 1 | `cache_read` on stable-first call 2 | Volatile-first pays the write premium twice and reads nothing | Two `=== ... ===` sections, each `call 1:` and `call 2:` with in, out, `cache_write` and or `cache_read`, `stop=...` and ms; then the latency note and the guard summary | No read on stable-first call 2: check the minimum line, re-run within five minutes; 429: wait and re-run; `BudgetExceeded`: restart the kernel |

## Room risks and fallback ladder

- Every learner sends the same document; the notebook does not show whether one learner's cache entry is reused by another, so do not promise it.
- Nine requests per learner in a short burst; stagger tables if 429s appear.
- A re-run more than five minutes later starts cold again; a re-run within five minutes may show a read on stable-first call 1. Explain rather than hide it.
- Cache diagnostics are not available on Foundry, per the notebook; the usage fields are the only evidence.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- What volatile values (timestamps, request ids, user names) sit at the top of your prompts today?
- When would the 1-hour TTL be worth its higher write price for your analysts?
- How would you alert on a cache hit rate that silently drops to zero after a prompt edit?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [prompting and context](../../03-prompting-and-context.md). Slice B of the plan records the 5.5 edits for this notebook (512-token minimum, 1-hour TTL, no cache diagnostics); no open check for this notebook is listed in the plan or `config/known-issues.yaml`.

## Cleanup

The notebook writes no files and creates no Azure resources. Cache entries expire on their own (default five minutes). The T-15 runner writes an executed copy under `.artifacts/executed/`.
