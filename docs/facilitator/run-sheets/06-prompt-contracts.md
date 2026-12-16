---
lab: 6
notebook: 02-prompting-and-context/06-prompt-contracts.ipynb
mode: demo-then-hands-on
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC on the Foundry resource, synthetic 10-K risk-factor section (data/synthetic/meridian_10k_risk_factors.md)]
capacity: {rpm_per_learner: 4, itpm_per_learner: 4096, cold_start: false}
tasks: [CLD-003]
zt: [AI_025]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 06: prompt contracts for grounded risk analysis

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 20 minutes. Two Messages calls over the same synthetic filing (vague, then contracted), each with `max_tokens=2600` and a `count_tokens` pre-check, under a `BudgetGuard` of $0.05 and four requests.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 06-prompt-contracts --timeout 300` once. Pass condition: setup prints `repo root: ...`; the client cell prints `deployment: ...`, `document path: data/synthetic/meridian_10k_risk_factors.md`, `document characters: ...` and `budget ceiling: $0.05`; the vague cell prints `usage: in ... out ... stop=... | ... ms` and `--- output excerpt ---` with prose; the structured cell prints the usage line, `parsed risks: N` (at most 6) and `not_stated : [...]`, with no `TRUNCATED:` line; the quote-check cell prints one `[VERBATIM]` or `[NOT-FOUND]` line per risk with `naive=PASS/FAIL normalised=PASS/FAIL length=N ok|OVER-LIMIT`, the quote, then `naive quote check : N/M`, `normalised quote check : N/M`, `quote length contract : N/M under 240 characters` and the `[nb06] ...` guard summary. A quote of 240 characters or more prints a `CONTRACT FAILURE (measured): ...` line: the model broke a stated rule and the contract caught it, which is the teaching point; the notebook still stops on a quote that is not in the document.

A naive count lower than the normalised count is the teaching point, not a fault. A `NOT-FOUND` under normalisation is a real grounding finding to discuss.

## Talk track (under two minutes)

Say: "The vague prompt gives readable analysis with no contract. The structured prompt demands a fixed shape, a verbatim quote for every risk, and a not_stated list for what the filing does not say. Then we check the quotes, and find that a naive substring check can call real quotes fabricated because the source wraps lines. A citation checker that is wrong is wrong loudly."

Avoid saying: "every quote is verified as true" (the check proves a span appears in the document, not that it supports the risk) or "the structured prompt prevents hallucination" (the notebook only checks quote presence for this one synthetic document).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Top of notebook (after Example scenario), first code cell | `import json` | Finds the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` | `repo root` | Same setup as before | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Top of notebook, second code cell | `from fsi_workshop.budget import BudgetGuard` | `workshop_client("small")`, reads the synthetic 10-K file, `MAX_TOKENS = 2600`, `BudgetGuard(max_usd=0.05, max_requests=4, max_turns=4, label="nb06")` | `document characters` | One synthetic filing; no real issuer data | `deployment: ...`, `document path: ...`, `document characters: ...`, `budget ceiling: $0.05` | File missing: check `data/synthetic/` is present in the checkout |
| 2 | 1. The vague prompt | `VAGUE_PROMPT = "Summarise the key risks in this filing."` | `count_tokens`, `guard.check_before_request`, one `messages.create` with `max_tokens=2600`, no system prompt; only text blocks joined | The excerpt | Readable, but no shape, no evidence, no place to say silent | `usage: in ... out ... stop=... ` with ms, then `--- output excerpt ---` and up to 900 characters | 429: wait and re-run once; `BudgetExceeded`: restart the kernel |
| 3 | 2. The structured contract | `STRUCTURED_PROMPT = """\` | `count_tokens`, guard check, one `messages.create` with the contract as `system` and the document as the user message, `max_tokens=2600`; `parse_json` strips fences and parses | `parsed risks` and `not_stated` | The contract makes the output testable | Usage line, optional `TRUNCATED:` warning, `parsed risks: N`, `not_stated : [...]` | `TRUNCATED:` then a parse error: the ceiling, not the model, failed; `ValueError: no JSON object found`: show the raw text |
| 4 | 3. The whitespace-normalisation lesson | `risks = data.get("risks", [])` | Local: per risk, `quote in doc` (naive) and the same check after collapsing whitespace with `squash` | naive vs normalised counts | A naive checker does not fail safe; it fails loud and wrong | One `[VERBATIM]` or `[NOT-FOUND]` line per risk with naive and normalised PASS/FAIL, the quote, both `N/M` totals, the `[nb06] ...` guard summary | None: local only. If naive and normalised agree, say so; the earlier mismatch was one run's observation |

## Room risks and fallback ladder

- Output-heavy: two calls with a 2,600-token ceiling each. The small role is configured at 8,000 OTPM in `config/models.yaml`; demo first, then run tables in waves.
- `BudgetGuard` allows four requests; a learner who re-runs both calls twice hits `BudgetExceeded`. Restart the kernel.
- The notebook prose cites one earlier run where the naive check failed every quote; this run may differ. Present whatever the counts show.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- What would a credit committee need to trace each risk back to the filing?
- Where else in your pipelines does an exact-match check on model text quietly fail?
- What should happen downstream when `not_stated` is non-empty?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [prompting and context](../../03-prompting-and-context.md). The plan lists 06 as "to review" in slice B; no open check for this notebook is listed in the plan or `config/known-issues.yaml`.

## Cleanup

The notebook writes no files and creates no Azure resources. The T-15 runner writes an executed copy under `.artifacts/executed/`.
