---
lab: 20
notebook: 05-model-behaviour/20-prompt-caching-measured.ipynb
mode: demo-then-hands-on
duration_min: 35
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic 10-K excerpt data/synthetic/meridian_10k_risk_factors.md, configured input and cache prices for the small role in config/models.yaml]
capacity: {rpm_per_learner: 4, itpm_per_learner: 5120, cold_start: false}
tasks: [CLD-004]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 20: Prompt caching measured on a 10-K excerpt

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 35 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 20-prompt-caching-measured --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...`, `document characters=...` and `cache rates per Mtok input=$... write=$... read=$...`; the cached-pair cell prints `first call - expected cache write, ...`, a `stop_reason=... latency_ms=... in=... out=... cache_write=... cache_read=...` line, `second call - expected cache read ...` and a second such line with a non-zero `cache_read`; the TTL cell prints `testing one-hour TTL support`, a usage line and `ttl 1h accepted: YES` (or `ttl 1h accepted: NO` with the error); the mutation cell prints `changing one character in the cached prefix`, a usage line, `EXPECTED after changing the cached prefix: a cache write, not a cache read. Observed write=..., read=....`, no `WARNING:` line, `estimated dollars saved on second call versus full-price input: $...` and the `[nb20-cache]` guard summary with cache write and read counts.

If your own first call already shows a cache read, the prefix was warm from an earlier run within the TTL: that is expected, and the notebook says so.

## Talk track (under two minutes)

Say: "We put an explicit cache breakpoint on the filing excerpt and ask two questions over it. The evidence is in the usage fields: `cache_creation_input_tokens` on the write, `cache_read_input_tokens` on the read. Then we try the one-hour TTL, and change one character of the prefix to show the read disappear and a new write appear. The dollar figure is an estimate from configured rates, not an invoice."

Avoid saying: "caching saved us X on our Foundry bill" (the notebook estimates from configured rates and excludes discounts, currency and tax) or "the cache expires after exactly five minutes" (the notebook does not wait to prove expiry).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Setup | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, reads the synthetic 10-K excerpt with `load_text`, creates `BudgetGuard(max_usd=0.08, max_requests=5, label="nb20-cache")` | The three cache rates | Cache writes cost more than plain input, reads much less; the configured rates drive the estimate | `role 'small' resolves to deployment : ...`, `document characters=...`, `cache rates per Mtok input=$... write=$... read=$...` | Rates print `None` or 0: fill the small role's prices in `config/models.yaml`; sign-in error: re-run preflight |
| 1 | 1. Setup, second code cell | `def ask_cached(document, question, cache_control=None):` | Defines `ask_cached`: one Messages API call (`max_tokens=500`) whose first user text block is the document with `cache_control` set, then the question; guard check before (2400 in, 500 out projected) and record after; raises on a `max_tokens` stop. Calls it twice with `{"type": "ephemeral"}` and two different questions | `cache_write` on the first line, `cache_read` on the second | The prefix is identical, so the second call reads what the first wrote | `first call - ...`, a usage line with `cache_write=...` above zero (or `cache_read` if already warm), `second call - ...`, a usage line with `cache_read=...` above zero | Both lines show zero cache fields: the prefix may be under the 512-token minimum or the breakpoint was dropped; show it as a finding. `BudgetExceeded`: re-run setup to reset the guard |
| 2 | 1. Setup, third code cell | `print("testing one-hour TTL support")` | One `ask_cached` call with `cache_control={"type": "ephemeral", "ttl": "1h"}`; only `BadRequestError` is caught | The `ttl 1h accepted:` line | Microsoft Foundry documents the 1-hour TTL; this call checks it on your deployment | `testing one-hour TTL support`, a usage line, `ttl 1h accepted: YES`; or `ttl 1h accepted: NO`, `observed error type: ...` and the error | `NO` with a 400: record it with the date as compatibility evidence. A 429 or `BudgetExceeded` is not caught: wait, or re-run setup, then this cell |
| 3 | 1. Setup, fourth code cell | `print("changing one character in the cached prefix")` | Replaces the first `Meridian` with `MeridiaN` and calls `ask_cached` once; compares write and read on the mutated call; estimates the second call's saving as read tokens times (input rate minus read rate); prints the guard summary | The `Observed write=..., read=...` line | A one-character change in the prefix is a different prefix: expect a write, not a read | Usage line, `EXPECTED after changing the cached prefix: ... Observed write=..., read=....`, `estimated dollars saved on second call versus full-price input: $...`, then the `[nb20-cache]` summary | A `WARNING: the mutation did not invalidate ...` line: do not claim invalidation from this run (see room risks). `BudgetExceeded`: re-run setup, then cells 1 to 3 once each |

## Room risks and fallback ladder

- Every learner sends the same excerpt and the same one-character mutation to the same deployment. Once one person has run it, others may see a read on their "first" call and a read on the mutated call, which prints the `WARNING:` line. That shows caching works across requests, but it hides the invalidation lesson. Demo the notebook on the facilitator's screen first, then let learners run it, and explain the warm cache if it appears.
- The guard is created once in setup and allows five requests; a full run uses four (2 + 1 + 1), leaving one. So one extra re-run of the TTL cell or the mutation cell still fits (if the $0.08 cost ceiling also allows it), but re-running the two-call cell stops on its second request with `request ceiling reached`, and any second extra call does too. Separately, a call whose projected spend would pass $0.08 stops with `cost ceiling reached`; read the exception text to tell which. Re-running the setup cell creates a fresh guard.
- Each call sends about five thousand characters of input; four calls per learner across a full room is the heaviest input load in this lab folder.
- Saving estimates depend on the rates in `config/models.yaml`; if they are wrong, the dollar line is wrong.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (cache write, read and invalidation on this endpoint today).

## Questions for the room and evidence

- Which part of your prompts is stable enough to cache, and what in it changes per request without anyone noticing (dates, IDs, whitespace)?
- What would you need to see before claiming caching savings on an invoice rather than an estimate?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [model behaviour](../../06-model-behaviour.md). The `prompt-caching` and `prompt-cache-invalidation` rows in [config/compatibility.yaml](../../../config/compatibility.yaml) are documentation-derived. Anthropic's cache diagnostics are not available on Foundry, so the `usage` fields are the only evidence.

## Cleanup

No files or Azure resources are created by the notebook. Cached prefixes expire on their own (5-minute default, or 1 hour after the TTL cell). The T-15 runner writes an executed copy under `.artifacts/executed/`.
