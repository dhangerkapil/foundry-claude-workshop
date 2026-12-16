---
lab: 19
notebook: 05-model-behaviour/19-streaming.ipynb
mode: live-all
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic fraud_alerts dataset]
capacity: {rpm_per_learner: 1, itpm_per_learner: 512, cold_start: false}
tasks: [CLD-006]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 19: Streaming messages

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 19-streaming --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...`; the streaming cell prints one `event: ...` line the first time each event type arrives (message start, content-block events, deltas, message stop), then `first_text_ms=...`, `total_ms=...`, `stop_reason=end_turn`, `usage input=... output=...`, `accumulated text:` with six numbered steps ending in a `RECOMMENDATION: ... - HUMAN APPROVAL REQUIRED` line, and `grounding check: no unsupported external-system claims detected`. Note the gap between `first_text_ms` and `total_ms` in your run; that gap is the point of the lesson.

## Talk track (under two minutes)

Say: "Streaming changes when the analyst sees the first words, not what the answer costs: the usage on the final message is the same accounting as a non-streamed call. And because the answer is only complete at `message_stop`, validation and policy checks still run on the whole text. Here the check after the stream rejects any claim that the assistant consulted a credit bureau, a government database or a device fingerprint, because it consulted nothing."

Avoid saying: "streaming is faster" (the total time is not reduced; only time to first text is visible earlier) or "streaming is cheaper" (it is not a discount), and do not claim the three-marker check is a full grounding evaluation.

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Setup | `import json` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, loads the first record of `fraud_alerts` with `load_dataset` (`src/fsi_workshop/data.py`) | The deployment line | The alert record is synthetic | `role 'small' resolves to deployment : ...` | `FileNotFoundError` for the dataset: regenerate data with `python -m fsi_workshop.cli generate-data`; sign-in error: re-run preflight |
| 1 | 1. Setup, second code cell | `system = """\` | One streamed call through `client.messages.stream(...)` with `max_tokens=700`, a system prompt forbidding claims of external checks and requiring six steps and a human-approval line; prints each new event type, measures time to first text delta and total time, then `stream.get_final_message()` for `stop_reason` and usage. After the stream: raises if `stop_reason` is `max_tokens`, and raises `AssertionError` if the text mentions a credit bureau, government database or device fingerprint | `first_text_ms` against `total_ms`, then the final `usage` line | The first words arrive early; validation waits for the whole answer | `event: ...` lines, `first_text_ms=...`, `total_ms=...`, `stop_reason=...`, `usage input=... output=...`, `accumulated text:`, the six steps, `grounding check: no unsupported external-system claims detected` | The cell prints `streaming accepted: NO` for any exception and re-raises, including its own checks: read `observed error type`. `AssertionError` is an unsupported-claim finding to discuss; `RuntimeError` means truncation; a 429 or auth error is not a streaming result, so wait or re-run setup |

## Room risks and fallback ladder

- The failure branch prints `streaming accepted: NO` even when the stream worked and the after-stream check failed; tell the room to read the error type, not the label.
- A slow or buffering proxy on the venue network can deliver events in bursts, so `first_text_ms` may sit close to `total_ms`. Say what you saw rather than the textbook gap.
- One call per learner with a small input; low rate-limit risk.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the event sequence and the time-to-first-text gap on this endpoint today).

## Questions for the room and evidence

- Which of your checks can run on partial text, and which must wait for the final message?
- What should the analyst's screen show if the stream drops halfway?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [model behaviour](../../06-model-behaviour.md). The `streaming` row in [config/compatibility.yaml](../../../config/compatibility.yaml) is documentation-derived. The notebook does not demonstrate a dropped stream (the roughly five-minute idle timeout that raises `APIConnectionError`).

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.
