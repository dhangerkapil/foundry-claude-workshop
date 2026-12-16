---
lab: 3
notebook: 01-messages-api/03-token-counting.ipynb
mode: live-all
duration_min: 15
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC on the Foundry resource, synthetic complaints dataset (data/synthetic/complaints.jsonl)]
capacity: {rpm_per_learner: 7, itpm_per_learner: 512, cold_start: false}
tasks: []
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 03: count tokens before you spend on Microsoft Foundry

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 15 minutes. The notebook makes one Messages call and six `count_tokens` calls; the RPM estimate above counts all seven requests conservatively.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 03-token-counting --timeout 300` once. Pass condition: setup prints `repo root: ...`; the client cell prints `role 'small' resolves to deployment : ...`, `RPM / configured ITPM`, the `OTPM ... separate subscription-tier limit` line, `cache minimum`, and `loaded N synthetic complaints`; the payload cell prints the `<complaint>` block; the count-then-spend cell prints `count_tokens input_tokens: ...`, the "does not run inference" line, then `messages input_tokens`, `messages output_tokens`, `stop_reason`, `latency`, `delta counted vs usage`, `estimated cost` and the answer text; the history cell prints `turn 1` to `turn 5`, each with `messages=N input_tokens=...`, growing turn by turn, then the closing sentence about history.

The notebook prose cites one earlier reference run where count and usage matched; do not quote that figure as today's result. Read the delta your own run printed.

## Talk track (under two minutes)

Say: "count_tokens sizes the exact payload before we spend: same system prompt, same messages. Then we make the real call and compare with the billed usage. The second half is the budget surprise: the API is stateless, so every turn replays the history you send, and the input grows even when the new question is short."

Avoid saying: "count_tokens predicts your bill to the token" (the notebook says it is not a contract) or "count_tokens is free and has no rate limit" (the source makes no claim about its pricing or limits on Foundry).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Top of notebook (after Example scenario), first code cell | `import os` | Finds the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` | `repo root` | Same setup as notebook 02 | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Top of notebook, second code cell | `from fsi_workshop.clients import workshop_client` | `workshop_client("small")` builds the Entra-authenticated `AnthropicFoundry` client; prints `rpm`, `tpm` and `cache_min_tokens` from `config/models.yaml`; loads complaints | The RPM and ITPM line | These are the limits the room shares | Deployment, `RPM / configured ITPM`, OTPM note, `cache minimum`, `loaded N synthetic complaints` | Config error: rerun 00-setup; dataset missing: `python -m fsi_workshop.cli generate-data` |
| 2 | 1. The exact payload you intend to send | `SYSTEM_PROMPT = """\` | Builds the system prompt and one-message list reused by both count and call | `messages = [...]` | Counting a different payload is self-deception | The `<complaint>` block | None: local only |
| 3 | 2. Count first, then spend | `from fsi_workshop.telemetry import timed` | `client.messages.count_tokens` (no inference), then one `client.messages.create` with `max_tokens=400`; cost from `estimate_usd` | `delta counted vs usage` | Zero or non-zero, only say what this call showed | `count_tokens input_tokens: ...`, the no-inference line, usage in and out, `stop_reason`, `latency`, a signed delta, `estimated cost`, then `--- answer text ---` and the answer | 401: `az login`; 429: wait and re-run once; a count error alone: check the endpoint path in `config/models.yaml` |
| 4 | 3. The budget surprise: conversation history | `history = []` | Five `count_tokens` calls, one per turn, each with the full history so far; no inference | The growth from turn 1 to turn 5 | The last user message is short; the request is not | `turn 1` to `turn 5`, each `messages=N input_tokens=...`, then the history sentence | A 400 on a turn that ends with an assistant message: record the message for T24 and explain the growth from the turns that did print |

## Room risks and fallback ladder

- Seven requests per learner in a few seconds: on a full room this is the first notebook where RPM can bind. Stagger by table if 429s appear.
- Turns 2 and 4 of the history loop end with an assistant message; whether `count_tokens` accepts that shape on Claude 5.5 is not yet recorded live (part of T24). The loop has no error handling, so if turn 2 is refused the cell stops there with a `BadRequestError` and turns 3 and 5 never print. Fallback: in a scratch cell below, count only the user-ending prefixes, which reuses the notebook's own `turns`, `client`, `model` and `SYSTEM_PROMPT` (three `count_tokens` calls, no generation):
  `for i in (1, 3, 5): print(f"turn {i}: messages={i} input_tokens={client.messages.count_tokens(model=model.deployment, system=SYSTEM_PROMPT, messages=[{'role': r, 'content': c} for r, c in turns[:i]]).input_tokens}")`
  The growth lesson then rests on turns 1, 3 and 5. If you hit this at T-15, record it for T24 and use the scratch cell in the room rather than letting learners hit the error.
- Entra token expiry on idle kernels: the client refreshes, but a signed-out `az` session still fails; `az login` again.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- In your multi-turn flows, who decides how much history is replayed on each turn?
- Would you build a billing control on `count_tokens`, or only a pre-send size check?
- Which limit binds first for your team: RPM, ITPM or OTPM?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Messages API](../../02-messages-api.md), which lists `count_tokens` as one of the two supported Anthropic APIs on Foundry. No open check for this notebook is listed in the plan or `config/known-issues.yaml`.

## Cleanup

The notebook writes no files and creates no Azure resources. The T-15 runner writes an executed copy under `.artifacts/executed/`.
