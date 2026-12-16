---
lab: 16
notebook: 04-documents-and-citations/16-citations.ipynb
mode: live-all
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic 10-K excerpt data/synthetic/meridian_10k_risk_factors.md]
capacity: {rpm_per_learner: 3, itpm_per_learner: 2048, cold_start: false}
tasks: [KNW-001]
zt: [AI_097]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 16: Native citations over a filing excerpt

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 16-citations --timeout 300` once. The notebook makes three Messages API calls (positive, citations disabled, absent topic), each with `max_tokens=output_cap(model, 900)` (900 on a Haiku 5.5 small role) and thinking turned off with `thinking_off(model)` (`{"type": "disabled"}` on Haiku 5.5). There is no budget guard and no exception handling: any failure stops the cell with a traceback. Pass condition: setup prints `role 'small' resolves to deployment : ...` and `loaded synthetic 10-K risk-factor excerpt characters=...`; the positive cell prints `stop_reason=end_turn usage in=... out=... latency_ms=...`, then `block N type=...` for each content block with the text of text blocks, then `citations returned: N` (N at least 1), one `  [start-end] doc=0 title='Meridian Bancorp synthetic 10-K risk factors' cited_text='...'` line per citation and `every citation anchors to the exact source span: PASS`; the negative-controls cell prints `checker control, altered cited_text: REJECTED [...]` and `checker control, shifted offsets: REJECTED [...]`, a `stop_reason=end_turn ...` line and `citations-disabled control: 0 citation(s) returned`, a second `stop_reason=end_turn ...` line, the model's answer text, `absent-topic control: says NOT STATED=True citations=N unanchored=0 citing the absent topic=0` and `negative controls: PASS`.

## Talk track (under two minutes)

Say: "We pass the filing excerpt as a text `document` block with citations enabled, and Claude returns its answer as text blocks that carry structured `char_location` citations: a document index, start and end character offsets and the cited text. The notebook does not take them on trust: it slices the source at those offsets and checks the slice equals the cited text. Then three negative controls show the check can fail: a tampered citation is rejected, citations switched off return none, and a question about a topic the filing never mentions must get NOT STATED with no citation for it. Citations anchor claims to source text; they do not prove the summary is complete or balanced; we still audit that in evaluation."

Avoid saying: "citations prove the answer is correct" (they anchor claims to source text, nothing more) or "you can combine citations with strict structured outputs" (the matrix marks that combination missing; use cite-then-structure).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, imports `output_cap` and `thinking_off` (`src/fsi_workshop/thinking.py`), builds the Entra client for role `small`, reads `meridian_10k_risk_factors.md` from `data/synthetic` with `load_text` (`src/fsi_workshop/data.py`) | The character count | The excerpt is a synthetic company; nothing in it is real | `role 'small' resolves to deployment : ...`, `loaded synthetic 10-K risk-factor excerpt characters=...` | `FileNotFoundError`: regenerate data with `python -m fsi_workshop.cli generate-data`; sign-in error: re-run preflight |
| 1 | 2. Positive call: citations enabled | `DOC_TITLE = "Meridian Bancorp synthetic 10-K risk factors"` | Defines `ask`: one `messages.create` with a `document` block (`source.type="text"`, `media_type="text/plain"`, the title, `citations={"enabled": ...}`), `max_tokens=output_cap(model, 900)` (900 on Haiku 5.5, 1412 on Sonnet 5.5, 2948 on Opus 5.5) and `**thinking_off(model)`; prints usage and latency and raises `RuntimeError` unless `stop_reason` is `end_turn`. Defines `citations_of` (collects citations from every text block) and `verify_citation` (type must be `char_location`, `document_index` 0, offsets inside the source, `doc[start_char_index:end_char_index] == cited_text`, cited text not empty). Sends one call asking for two risk themes with citations, prints every citation and checks each one | `citations returned: N` and the `[start-end]` offsets next to the cited text | The answer comes back split into text blocks, each with its own citations; downstream code must iterate blocks. The offsets are checked against the source, not taken on trust | `stop_reason=end_turn usage in=... out=... latency_ms=...`, `block N type=text` lines with text, `citations returned: N`, one `  [start-end] doc=0 title=... cited_text=...` line per citation, `every citation anchors to the exact source span: PASS` | `RuntimeError: Incomplete response (stop_reason=max_tokens) ...`: the cap was spent before the answer finished; check which model the small role maps to. `AssertionError: Citations were enabled but none came back.` or `Citations do not anchor to the source: [...]`: record it with the date as compatibility evidence. A 400: record it as compatibility evidence with the date; a 429, 401 or 403: wait or re-run setup and run again before drawing a conclusion |
| 2 | 3. Negative controls | `from types import SimpleNamespace` | Checker control, local, no send: builds two fake citations from the first real one (cited text with `" (invented)"` appended; offsets shifted by one) and requires `verify_citation` to reject both. Then two more `ask` calls: the same question with `citations.enabled` false (must return zero citations), and a cryptocurrency-custody question the filing does not cover (the cell first raises `RuntimeError` if the source mentions "crypto"); that answer must contain NOT STATED, every returned citation must anchor, and none may cite text containing "crypto" | The two `REJECTED` lines and the `absent-topic control:` line | A check that can never fail proves nothing: each part of the evidence is shown failing when it should | `checker control, altered cited_text: REJECTED [...]`, `checker control, shifted offsets: REJECTED [...]`, `stop_reason=... usage ...`, `citations-disabled control: 0 citation(s) returned`, `stop_reason=... usage ...`, the answer text, `absent-topic control: says NOT STATED=True citations=N unanchored=0 citing the absent topic=0`, `negative controls: PASS` | `NameError` on `cited`: run section 2 first. `AssertionError: The citation checker accepted a ...`: the checker is broken; stop and report it. `Citations came back although the document disabled them.`: record it with the date. `Absent-topic control failed: ...`: read the printed answer; the model answered without the words NOT STATED, or returned a citation that does not anchor or cites the absent topic. Say what it did; do not re-run until it passes |

## Room risks and fallback ladder

- Three calls per learner, each with about five thousand characters of input. Each call reserves its whole `max_tokens` (900 on Haiku 5.5) against the deployment's OTPM (8000 per deployment in `config/models.yaml`), so about eight of these calls fit in one minute across the whole room, which is two to three learners' full runs. In a larger room, demo the notebook and let learners run it staggered.
- No exception is caught: a rate limit or expired token stops the cell with a traceback. Read the error type before drawing a compatibility conclusion.
- The positive and absent-topic checks depend on what the model returns in one run: no citations, an unanchored citation or an answer without NOT STATED fails the cell by design. That is a real result; say what happened.
- If the small role is not Haiku 5.5, `output_cap` adds thinking headroom (1412 on Sonnet 5.5; 2948 on Opus 5.5, which has no off value), so each call reserves more of the OTPM.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live calls and tell the room what was not shown (the returned citation structure, its span check and the two live negative controls on this endpoint today; the local checker control can still be explained from the code).

## Questions for the room and evidence

- Which fields of the returned citation would your application store next to the answer for an auditor?
- Where do you still need a manual quote audit even with native citations?
- Your pipeline needs both citations and strict JSON: where would you split it into two passes?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [documents and citations](../../05-documents-and-citations.md). The `citations` and `structured-outputs-with-citations` rows in [config/compatibility.yaml](../../../config/compatibility.yaml) are documentation-derived, not probed live by this notebook.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
