---
lab: 16
notebook: 04-documents-and-citations/16-citations.ipynb
mode: live-all
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic 10-K excerpt data/synthetic/meridian_10k_risk_factors.md]
capacity: {rpm_per_learner: 1, itpm_per_learner: 2048, cold_start: false}
tasks: [KNW-001]
zt: [AI_097]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 16: Native citations over a filing excerpt

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 16-citations --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...` and `loaded synthetic 10-K risk-factor excerpt characters=...`; the call cell prints `citations call accepted: YES stop_reason=... latency_ms=...`, then for each content block `block N type=...`, and for text blocks the text, `citations on block: N` and up to four citation objects. `accepted: NO` with an error is caught by design; read the error type before deciding whether it is a compatibility result or a rate limit or sign-in problem.

## Talk track (under two minutes)

Say: "We pass the filing excerpt as a text `document` block with citations enabled, and Claude returns its answer as text blocks that carry structured citations pointing back into the document. That is source anchoring your code can check, rather than a quote string it has to trust. It does not prove the summary is complete or balanced; we still audit that in evaluation."

Avoid saying: "citations prove the answer is correct" (they anchor claims to source text, nothing more) or "you can combine citations with strict structured outputs" (the matrix marks that combination missing; use cite-then-structure).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, reads `meridian_10k_risk_factors.md` from `data/synthetic` with `load_text` (`src/fsi_workshop/data.py`) | The character count | The excerpt is a synthetic company; nothing in it is real | `role 'small' resolves to deployment : ...`, `loaded synthetic 10-K risk-factor excerpt characters=...` | `FileNotFoundError`: regenerate data with `python -m fsi_workshop.cli generate-data`; sign-in error: re-run preflight |
| 1 | 1. Matrix check, second code cell | `try:` | One Messages API call (`max_tokens=700`) with a `document` block (`source.type="text"`, `media_type="text/plain"`, a `title`, `citations={"enabled": True}`) and an instruction to list two risk themes with citations; loops over `msg.content` by `block.type`, printing up to four citations per text block | `citations on block: N` and the citation objects' cited text and location fields | The answer comes back split into text blocks, each with its own citations; downstream code must iterate blocks, not read one string | `citations call accepted: YES stop_reason=... latency_ms=...`, then `block N type=text` lines with text, `citations on block: N` and citation objects | `accepted: NO` with a 400: record it as compatibility evidence with the date; with a 429, 401 or 403: wait or re-run setup and run again before drawing a conclusion |

## Room risks and fallback ladder

- Some text blocks legitimately carry no citations (connecting sentences); `citations on block: 0` on a short block is not a failure.
- The cell catches every exception, so a rate limit or expired token also prints `accepted: NO`. Read `observed error type` first.
- One call per learner with about five thousand characters of input; low rate-limit risk.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the returned citation structure on this endpoint today).

## Questions for the room and evidence

- Which fields of the returned citation would your application store next to the answer for an auditor?
- Where do you still need a manual quote audit even with native citations?
- Your pipeline needs both citations and strict JSON: where would you split it into two passes?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [documents and citations](../../05-documents-and-citations.md). The `citations` and `structured-outputs-with-citations` rows in [config/compatibility.yaml](../../../config/compatibility.yaml) are documentation-derived, not probed live by this notebook.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
