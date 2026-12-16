---
lab: 4
notebook: 01-messages-api/04-failure-modes.ipynb
mode: live-all
duration_min: 15
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC on the Foundry resource, az login session for acquire_token, synthetic complaints dataset (data/synthetic/complaints.jsonl), httpx (installed with the workshop)]
capacity: {rpm_per_learner: 6, itpm_per_learner: 512, cold_start: false}
tasks: [CLD-007]
zt: [AI_107]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 04: failure modes that do not look alike

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 15 minutes. Most cells fail on purpose: two SDK calls raise `TypeError` before any request, four raw HTTPS calls are expected to return HTTP 400, one call uses a deployment name that does not exist, and one call is truncated with HTTP 200. Only the last call generates tokens.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 04-failure-modes --timeout 300` once. Pass condition: setup prints `repo root: ...`, `deployment: ...` and `hosting version: ...`; Section 1 prints `PASS: RAISED TypeError client-side` and the exception text for both `temperature=0` and `top_k=5`; Section 2 prints four `--- raw HTTPS, anthropic-version ..., ... ---` blocks with `HTTP 400` and a body excerpt, then `PASS: the platform rejected every sampling parameter under both API versions`; Section 3 prints `RAISED <ErrorClass> status=<code>` and the error text; Section 4 prints `HTTP 200 via SDK`, `stop_reason: max_tokens`, `text length`, `text repr`, and `PASS: detected truncation from stop_reason, not from HTTP status`.

A `CHECK: not every call returned 400` line in Section 2 is a finding for the T24 record, not something to hide. A `FAIL: this run did not demonstrate truncation` in Section 4 means the model finished inside 20 tokens; re-run once.

## Talk track (under two minutes)

Say: "Same request, broken four ways, and each break shows up in a different place. The Python SDK refuses sampling parameters before anything leaves the laptop. A raw HTTPS client gets a 400 from the platform, with a different message per API version. A bad deployment name is a routing error. And the dangerous one is HTTP 200 with stop_reason max_tokens: a dashboard that watches status codes stays green."

Avoid saying: "pinning anthropic-version 2023-06-01 brings temperature back" (the notebook shows it does not) or "monitoring error rates catches truncation" (Section 4 exists because it does not).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Top of notebook (after Example scenario), first code cell | `import os` | Finds the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` | `repo root` | Same setup as before | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Top of notebook, second code cell | `import httpx` | `workshop_client("small")`, loads complaint 0, builds a short system prompt and a `base` request dict with `max_tokens=200`; no network call | `base = dict(...)` | One base request, broken four ways | `deployment: ...`, `hosting version: ...` | Config error: rerun 00-setup; dataset missing: `python -m fsi_workshop.cli generate-data` |
| 2 | 1. Layer 1 - the SDK refuses deprecated parameters | `for label, extra in [("temperature=0", {"temperature": 0}), ("top_k=5", {"top_k": 5})]:` | `client.messages.create(**base, temperature=0)` and `top_k=5`; anthropic 2.x has no such arguments, so `TypeError` is raised client-side and nothing is sent or billed | The `TypeError` text | Expected failure: the SDK signature is the first enforcement point | Two `--- SDK call with ... ---` blocks, each `PASS: RAISED TypeError client-side` and the message | `FAIL: RAISED <class> status=...`: the installed SDK is not 2.x; check `uv.lock` and the kernel |
| 3 | 2. Layer 2 - the platform refuses them too | `base_url = (cfg.foundry.base_url or f"https://{cfg.foundry.resource}.services.ai.azure.com/anthropic").rstrip("/")` | `acquire_token()` from `src/fsi_workshop/auth.py` gets one Entra token (never printed); four `httpx.post` calls to `/v1/messages` with `max_tokens=64`, `temperature` or `top_k`, under `anthropic-version` `2023-06-01` and `2026-10-21` | The two different error messages | Expected failure: four HTTP 400s; the older version says deprecated, the newer one gives a schema error | Four blocks with `HTTP 400` and a body excerpt, then the PASS summary line | 401: token expired or wrong scope, `az login`; `CHECK:` line: record the statuses for T24 |
| 4 | 3. Routing errors - a bad deployment name | `print("--- bad deployment name ---")` | One SDK call with `model` replaced by a deployment name that does not exist in the resource | The status code and message | Deployment names are tenant-local; that is why labs resolve a role | `RAISED <ErrorClass> status=<code>` and the error text (expected a 4xx; exact class not yet recorded on 5.5) | `FAIL: request unexpectedly succeeded`: someone has a deployment with that name; say so |
| 5 | 4. The dangerous failure - HTTP 200, unusable answer | `msg = client.messages.create(**{**base, "max_tokens": 20})` | One real call with `max_tokens=20`; only text blocks are joined | `stop_reason: max_tokens` | HTTP 200, and the answer is unusable; check `stop_reason` in your app | `HTTP 200 via SDK`, `stop_reason`, `text length`, `text repr`, then the PASS line | `FAIL: this run did not demonstrate truncation`: re-run once; 429: wait and re-run |

## Room risks and fallback ladder

- Six requests per learner reach the endpoint (four 400s, one routing error, one real call); rejected requests may still count against RPM, so stagger tables if 429s appear.
- Section 2 needs a usable Entra token for the `https://ai.azure.com/.default` scope; an expired `az` session fails here first.
- The exact 400 messages are recorded from a 2026-12-14 probe on Haiku 5.5; the live re-run under T24 is an open check, so read the messages from the screen rather than from memory.
- Section 4 can show a non-empty but truncated text; empty text is possible, not guaranteed.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- Which of these four failures would your current monitoring catch, and which would look like success?
- Do any of your customer samples still pass `temperature`? What breaks when they move to anthropic 2.x?
- Where in your stack is `stop_reason` checked today?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Messages API](../../02-messages-api.md). Open check for the live run: "nb04: four raw HTTPS calls (two parameters times two API versions), each expected to return 400." Known issue `temperature-removed-in-sdk-1x` in `config/known-issues.yaml` records the 2026-12-14 raw HTTPS result under both API versions.

## Cleanup

The notebook writes no files and creates no Azure resources. The T-15 runner writes an executed copy under `.artifacts/executed/`.
