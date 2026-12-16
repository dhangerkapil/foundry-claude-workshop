---
lab: 27
notebook: 07-safety-and-evaluation/27-pii-and-redaction.ipynb
mode: offline
duration_min: 20
needs: [synthetic complaints dataset with pii_in_narrative rows]
capacity: {rpm_per_learner: 0, itpm_per_learner: 0, cold_start: false}
tasks: [EVL-005]
zt: [AI_102]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 27: PII redaction and two-sided input checks

**Current source: live run pending (T24).** There is no live receipt of this notebook in the T24 sequence yet; T11's 2026-12-15 attempts never completed (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes. The notebook makes no model call and needs no Azure sign-in: every cell is local pattern matching over synthetic data.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 27-pii-and-redaction --timeout 300` once. Pass condition: the bootstrap prints `repo root: ...`; the second cell prints `PII demo row: <complaint_id>`, the raw synthetic narrative, `old one-sided check: clean`, `new two-sided check: [WARN] pii:...` with one finding per PII type, `redacted narrative:` and the narrative with `[REDACTED:<rule>]` placeholders; the loop prints, for each `pii_in_narrative` row, a `before=clean` line and an `after =[WARN] pii:...` line.

If the new check also reads `clean`, stop: the dataset or `src/fsi_workshop/guardrails.py` has changed and the lesson no longer holds.

## Talk track (under two minutes)

Say: "Here is a bug that looks like a working control. The old check scanned only the operator's instruction, which never contains PII. The identifiers are in the complaint narrative, the untrusted payload. Scan both sides and the same row lights up. Redaction then replaces each identifier with a typed placeholder before anything is logged or sent."

Avoid saying: "redacted data is safe" (redaction helps logging and prompting but does not prove safety; the patterns are a handful of US-shaped regexes), or "Foundry filters PII for Claude" (no platform PII filter sits in front of Claude deployments).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario | `import os, sys` | Finds the repo root, puts `src/` on the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` | Nothing to call: no client is built | This notebook is all local | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.data import load_dataset` | Loads `complaints`, selects `pii_in_narrative` rows, defines `old_check_input_bug` (calls `detect_pii` on `user_text` only), compares it with `check_input` (scans both `user_text` and `untrusted_content`), then `redact_pii`; all in `src/fsi_workshop/guardrails.py`; findings are WARN, not BLOCK, and excerpts are masked | `old one-sided check: clean` next to the two-sided findings | A detector that never fires is not proof the data is clean | `PII demo row: ...`, the narrative, the old and new summaries, the redacted narrative | Missing data: `python -m fsi_workshop.cli generate-data`; `IndexError`: no `pii_in_narrative` rows in the dataset, regenerate it |
| 2 | Example scenario, third code cell | `for r in pii_rows:` | Local: the same before-and-after comparison for every `pii_in_narrative` row | `before=clean` on every row | The bug hid every real occurrence, not just one | One `before=` and one `after =` line per row | None needed: local only |

## Room risks and fallback ladder

- The raw narrative is printed on screen with PII-shaped values; say they are synthetic, and point out that the notebook prints them only to teach, which is the habit not to copy.
- The regexes are deliberately simple; learners may find shapes they miss (non-US formats, spaced card numbers). Treat that as a good discussion, not a fault.
- No model, no Azure: this notebook works even when the endpoint is down.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the notebook and tell the room what was not shown.

## Questions for the room and evidence

- Where in your pipeline do identifiers actually arrive: the operator's instruction or the customer's payload?
- Which of your logs or traces would hold a raw prompt today?
- Would you redact, tokenise or drop identifiers before a model call, and what does the model then lose?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [safety and evaluation](../../08-safety-and-evaluation.md); data notes in [data handling](../../governance/data-handling.md). No open check for notebook 27 is listed in the plan's "Open checks for the live run". Known issue `no-foundry-content-filter-for-claude` in [known issues](../../../config/known-issues.yaml) is why this two-sided scan is the control.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`; it contains the printed synthetic narratives.
