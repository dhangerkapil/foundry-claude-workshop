---
lab: 15
notebook: 04-documents-and-citations/15-pdf-documents.ipynb
mode: live-all
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, writable .artifacts/ folder for the generated synthetic PDF]
capacity: {rpm_per_learner: 1, itpm_per_learner: 2048, cold_start: false}
tasks: [KNW-001]
zt: [AI_097]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 15: PDF document blocks on the Foundry endpoint

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 15-pdf-documents --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...` and `wrote synthetic PDF to .artifacts\synthetic_claim_notice.pdf`; the probe cell prints either `PDF document block accepted: YES stop_reason=... latency_ms=...` followed by the extracted claim id and reserve, or `PDF document block accepted: NO`, `observed error type: ...` and the error text. Both outcomes are a pass: the cell is a compatibility probe and catches the error by design. Note which one you got, so you can tell the room before they run it.

## Talk track (under two minutes)

Say: "The matrix marks vision and PDF as partial on Hosted on Azure, so we do not answer from memory: we send a one-page synthetic PDF as a `document` block and record what the endpoint does. If it accepts, we see the claim id and reserve come back. If it refuses, the error is the evidence, and the workaround is to pre-extract text or send pages as images."

Avoid saying: "PDF support is confirmed on Foundry" (until today's run shows YES, it is not) or "Claude extracts PDFs accurately" (one synthetic page does not measure extraction quality).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, and calls `write_synthetic_pdf` (`src/fsi_workshop/lab_notebook_helpers.py`), which hand-builds a one-page PDF stating "Claim C-104" and a 12500 USD water-damage reserve, and returns it base64-encoded | `write_synthetic_pdf(...)` | The PDF is synthetic and built in code; you can read its one line of text in the helper | `role 'small' resolves to deployment : ...`, then `wrote synthetic PDF to .artifacts\synthetic_claim_notice.pdf` | Config or sign-in error: re-run preflight from 00-setup; write error: check `.artifacts/` is writable |
| 1 | 1. Matrix check, second code cell | `try:` | One Messages API call (`max_tokens=250`) with a `document` block (`source.type="base64"`, `media_type="application/pdf"`) and a text instruction to extract the claim id and reserve; any exception is caught and printed instead of failing the notebook | The `accepted: YES` or `NO` line | Either answer is a result; write it in your design record with the date | `PDF document block accepted: YES stop_reason=... latency_ms=...` plus text naming the claim id and reserve, or `PDF document block accepted: NO`, `observed error type: ...` and up to 1000 characters of the error | A 400 here is a probe result, not a broken run. A 429, 401 or 403 is not a PDF result: wait or re-run setup, then run again before recording anything |

## Room risks and fallback ladder

- The cell catches every exception, so a rate limit or an expired token also prints `accepted: NO`. Read `observed error type` before telling the room the PDF block was refused.
- One call per learner; a PDF page is billed as input tokens, so input per call is larger than the text alone suggests.
- Entra token expiry on idle kernels: re-run setup.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (whether this endpoint accepts a PDF document block today).

## Questions for the room and evidence

- If the endpoint refused the PDF, would you pre-extract text or convert pages to images, and what would each lose?
- Who in your organisation should own the record of which input types each hosting path accepts?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [documents and citations](../../05-documents-and-citations.md). The `vision-and-pdf` row in [config/compatibility.yaml](../../../config/compatibility.yaml) is documentation-derived (`verification_method: fetched`), not probed live.

## Cleanup

The notebook writes `.artifacts/synthetic_claim_notice.pdf` (synthetic, local, ignored). The T-15 runner also writes an executed copy under `.artifacts/executed/`. No Azure resources are created.
