---
lab: 17
notebook: 04-documents-and-citations/17-search-result-blocks.ipynb
mode: live-all
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, anthropic 2.x SDK (default anthropic-version 2026-10-21)]
capacity: {rpm_per_learner: 3, itpm_per_learner: 512, cold_start: false}
tasks: [KNW-001]
zt: [AI_097]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 17: Search result blocks, and the citations-on-user-text 400

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 17-search-result-blocks --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...`; the search-result cell prints `search-result block accepted: YES stop_reason=... latency_ms=...`, then `type=...` per block, the text and `citations=...`; the negative cell prints `SDK default anthropic-version: ...`, a `default (...): HTTP 400: ...` line with the service's message, and `PASS: HTTP 400 naming the citations on user text (the intended rejection)`, then `Control: identical body pinned to anthropic-version 2023-06-01`, `control outcome: ...` and either `Version contrast shown: ...` or the two `Version contrast not established ...` lines.

A `CHECK (inconclusive): ...` line means the 400 was about something else (for example citation field validation): read the printed message before the session and record it against the open check below. Do not present that run as the lesson.

## Talk track (under two minutes)

Say: "Retrieved snippets can go in as native `search_result` blocks with a source and title, and Claude can cite them. The second half is a deliberate failure: under API version 2026-10-21, which the anthropic 2.x SDK sends by default, a `citations` array on user text is refused with a 400. Citations are something Claude returns, not something you send back. The control pins the old 2023-06-01 version on the same body to show the change is the version, not the payload."

Avoid saying: "the 400 proves our citation shape is valid" (the cell only claims PASS when the message names the prohibition) or "pin 2023-06-01 to fix it" (strip echoed citations instead; the older version also brings back other old behaviour).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small` with `workshop_client` | The deployment line | Same small role as notebooks 14-16 | `role 'small' resolves to deployment : ...` | Config or sign-in error: re-run preflight from 00-setup |
| 1 | 1. Matrix check, second code cell | `search_block = {` | One Messages API call (`max_tokens=250`) with a `search_result` block (string `source`, required `title`, `content` as an array of text blocks) and a question; any exception is caught and printed | `citations=...` on the text block | This is the shape the endpoint accepts; the matrix says native, the call shows it | `search-result block accepted: YES stop_reason=... latency_ms=...`, `type=text`, the answer, `citations=...` (a list of `search_result_location` citations, or `None`) | `accepted: NO` with a 400: record the message as evidence; 429, 401 or 403: wait or re-run setup and run again |
| 2 | 2. The negative cell: citations on user text | `from anthropic import BadRequestError` | Builds a user `text` block carrying a `search_result_location` citation that covers the whole search result, then sends the same small body (`max_tokens=50`) twice: once with the SDK default `anthropic-version`, once with `extra_headers={"anthropic-version": "2023-06-01"}`. `classify` reads the service's own error message: `intended` only for a 400 that names citations and a prohibition, not a field-validation error | The `PASS:` line, then `control outcome:` | Designed to fail: the 400 on the default version is the expected result; the control is what makes it a version contrast | `SDK default anthropic-version: ...`, `default (...): HTTP 400: ...`, `PASS: ...`, a blank line, `Control: ...`, `control outcome: accepted` and `Version contrast shown: ...` | `CHECK (inconclusive)`: the 400 named a field, not the rule; show the message and say the lesson is not established today. `CHECK: citations on user text were accepted`: record the date and version. A non-400 error (429, auth) is not caught by this cell: wait or re-run setup |

## Room risks and fallback ladder

- The negative cell's citation shape is built from the API reference and has not been probed yet (open check below). If the live 400 is a schema complaint about the shape, the cell prints `CHECK (inconclusive)`; say so plainly.
- The negative cell only catches `BadRequestError`; a 429 or token error stops the cell with a traceback.
- Three calls per learner, all small; the control call is the only negative-cell request expected to produce a model answer.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the search-result answer and the version-dependent 400 were not demonstrated today).

## Questions for the room and evidence

- Does any of your code echo a previous answer's citations back into the next user turn?
- If you upgrade the SDK, which request fields would you check first for version-dependent rejections?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [documents and citations](../../05-documents-and-citations.md). Open check for the live run: the `search_result_location` citation shape on user text is built from the API reference, not yet probed; the live run must show that the 400 names the citations rule and is not a schema error about the shape. The `search-result-blocks` row in [config/compatibility.yaml](../../../config/compatibility.yaml) cites a notebook 41 run, not this notebook.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
