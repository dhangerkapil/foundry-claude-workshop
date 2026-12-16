---
lab: 14
notebook: 04-documents-and-citations/14-vision-and-images.ipynb
mode: live-all
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, writable .artifacts/ folder for the generated synthetic PNG]
capacity: {rpm_per_learner: 1, itpm_per_learner: 512, cold_start: false}
tasks: [KNW-001]
zt: [AI_097]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 14: Vision input with a base64 image

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 14-vision-and-images --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...` and `wrote synthetic image to .artifacts\synthetic_claim_chart.png`; the call cell prints `stop_reason=... latency_ms=...`, `usage input=... output=...` and one cautious paragraph describing the chart (three coloured bars on a light background). Open `.artifacts/synthetic_claim_chart.png` once yourself so you can show the room what the model was given.

## Talk track (under two minutes)

Say: "Before anyone designs an OCR or claims-packet workflow, we prove the endpoint accepts an image at all. On Hosted on Azure that means a base64 or URL image in the message; the Files API and its `file_id` references are not on this path. The image is generated in code, so there is nothing real in it and anyone can regenerate it."

Avoid saying: "Claude can now read our scanned claim forms" (the image is three coloured bars; OCR accuracy is not tested) or "the Files API works here" (the matrix says it does not on Hosted on Azure, and the notebook does not try it).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Matrix check | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small` with `workshop_client`, and calls `write_synthetic_png` (`src/fsi_workshop/lab_notebook_helpers.py`), which writes a 220x120 PNG with three coloured bars and returns it base64-encoded | `write_synthetic_png(...)` | The image is built from code, not shipped as a binary, so it is auditable and repeatable | `role 'small' resolves to deployment : ...`, then `wrote synthetic image to .artifacts\synthetic_claim_chart.png` | Repo root not found: open the notebook from inside the repository; config or sign-in error: re-run preflight from 00-setup; write error: check `.artifacts/` is writable |
| 1 | 1. Matrix check, second code cell | `with timed() as t:` | One Messages API call (`max_tokens=250`) whose user content is an `image` block with `source.type="base64"`, `media_type="image/png"`, followed by a text instruction not to infer customer facts; `text_from` joins the text blocks | The `image` block shape and the `usage input=` line | Image input is billed as input tokens; record `stop_reason` and usage like any other call | `stop_reason=... latency_ms=...`, `usage input=... output=...`, then a short paragraph about the chart | 429: wait and re-run once; 400 naming the image: record the message and the date, it is compatibility evidence; 401/403: Entra token or RBAC, re-run setup |

## Room risks and fallback ladder

- One call per learner with a small image keeps rate-limit risk low, but a whole room pressing run together can still see a 429.
- Entra token expiry on idle kernels: re-run setup.
- The description is model output about a synthetic chart; it may name colours or bar heights differently on each run. That is fine; do not grade it as OCR.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (that the endpoint accepted a base64 image today).

## Questions for the room and evidence

- Which of your document inputs arrive as images today, and which as PDFs or text?
- If your design depended on Files API `file_id` references, what would you change on Hosted on Azure?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [documents and citations](../../05-documents-and-citations.md). The `vision-and-pdf` row in [config/compatibility.yaml](../../../config/compatibility.yaml) is documentation-derived (`verification_method: fetched`), not probed live.

## Cleanup

The notebook writes `.artifacts/synthetic_claim_chart.png` (synthetic, local, ignored). The T-15 runner also writes an executed copy under `.artifacts/executed/`. No Azure resources are created.
