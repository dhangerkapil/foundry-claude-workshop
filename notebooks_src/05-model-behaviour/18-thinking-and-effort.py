#%% md
# 18 - Adaptive thinking and effort

**Duration** 35 minutes | **Tier** Core | **Path** Reasoning controls on current Claude models

## What you will learn

1. Why thinking controls differ per Claude 5.5 model, and why legacy extended thinking fails.
2. How adaptive thinking and `output_config.effort` behave on this endpoint.
3. How to compare output tokens, latency and estimated cost without overselling small differences.

## Example scenario

A fraud-operations team wants better explanations for escalations, but the shared deployment has strict RPM, TPM and cost ceilings.

The prompt uses synthetic fraud context.

#%% md
## 1. Matrix check

Adaptive thinking (`thinking.type="adaptive"` with `output_config.effort`) works on all three 5.5 models. What differs is how you turn thinking *off*, and the workshop probed it on 2026-12-15 (Hosted on Azure, `anthropic-version: 2026-10-21`):

| `thinking` value | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
| --- | --- | --- | --- |
| field omitted or `adaptive` | 200 | 200 | 200 (`adaptive` probed) |
| `enabled` + `budget_tokens` | 400 | 400 | 400 (documented, not sent) |
| `between_tools` | 400 | 200 (thinking off) | 400 |
| `disabled` | 200 (thinking off) | 400 | 400 |

No single "off" value works across the family, and Opus 5.5 has none. Code that sends one value to every role fails on at least one model. Evidence: `docs/probes/2026-12-15-thinking-modes.md`.

REJECTED: migrating every model to the same thinking syntax, because the matrix above shows the models disagree. Keep the thinking setting per role in configuration.

#%% code
import os
import re
import sys
import time
from pathlib import Path

REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate the repo root from this notebook.")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None)

from fsi_workshop.budget import BudgetGuard, estimate_usd
from fsi_workshop.clients import workshop_client
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
# Counts only the effort and per-model requests (five); the three probes above are tiny.
guard = BudgetGuard(max_usd=0.08, max_requests=5, label="nb18-thinking")
prompt = (
    "A synthetic card account has three failed ATM withdrawals, one successful "
    "foreign e-commerce charge and a customer travel note for another country. "
    "Explain whether to escalate in exactly three bullets of at most 25 words each."
)
print(f"role 'small' resolves to deployment : {model.deployment}")

#%% code
from anthropic import BadRequestError

# A valid budget: budget_tokens >= 1024 and below max_tokens, as in
# scripts/probes/p03_thinking_modes.py, so only the mode itself can be refused.
try:
    client.messages.create(
        model=model.deployment,
        max_tokens=1088,
        thinking={"type": "enabled", "budget_tokens": 1024},
        messages=[{"role": "user", "content": prompt}],
    )
    print("legacy thinking.type=enabled accepted: YES")
except BadRequestError as exc:
    print("legacy thinking.type=enabled accepted: NO (HTTP 400)")
    if "thinking" not in str(exc).lower():
        print("CHECK: the 400 does not mention thinking; it may be an unrelated request error")
    print(str(exc)[:700])

#%% md
### Turning thinking off on the small role

Two tiny requests (16 output tokens each) check the "off" row of the matrix on your small-role deployment. On Haiku 5.5 expect `disabled` to pass and `between_tools` to return 400; on Sonnet 5.5 the opposite.

#%% code
for off_value in ("disabled", "between_tools"):
    try:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=16,
            thinking={"type": off_value},
            messages=[{"role": "user", "content": "Reply with the single word OK."}],
        )
        print(f"thinking.type={off_value:<13} accepted=YES stop_reason={msg.stop_reason}")
    except Exception as exc:
        print(f"thinking.type={off_value:<13} accepted=NO  {type(exc).__name__}: {str(exc)[:200]}")

#%% md
### Effort ladder on the small role

Higher effort means more thinking, and thinking spends `max_tokens`. A cap sized for the answer alone truncates the higher efforts: on 2026-12-16 `effort="max"` stopped at a 4,000-token cap on Haiku 5.5. So each effort gets its own cap. A response that still stops at `max_tokens` is recorded as **truncated** and left out of the comparison: it is a measured result, not a crash, and it is never compared as if it were a complete answer.

There is a second ceiling: output tokens per minute (OTPM). The deployment reserves each request's whole `max_tokens` against its OTPM when the request starts, and `config/models.yaml` sets 8,000 OTPM per 5.5 deployment. A 16,000 cap could never be admitted, so every cap is clamped to the deployment's OTPM (`OtpmPacer.cap`), and `max` gets 8,000, the most one request can ask for. Two large caps also cannot share one minute, so `OtpmPacer.wait_for` sleeps until this notebook's own reservations from the last minute leave room (expect about two minutes of waiting in this cell). It sees only this kernel's requests: other learners on the same deployment still count, so stagger the room.

The notebook's ceiling is eight requests, and the three probes above have used three. So the ladder runs three efforts (`low`, `high`, `max`) and leaves two requests for the per-model comparison below. `medium` and `xhigh` sit between these points; `xhigh` is documented as equivalent to `max`.

#%% code
from fsi_workshop.budget import BudgetExceeded, OtpmPacer

# Wanted caps; max is clamped to the deployment's OTPM (8,000 in config/models.yaml).
EFFORT_CAPS = {effort: OtpmPacer.cap(model, wanted)
               for effort, wanted in {"low": 2000, "high": 8000, "max": 16000}.items()}
pacer = OtpmPacer()
# The legacy probe (1,088) and the two off probes (16 each) ran moments ago on this deployment.
pacer.note(model, 1088 + 16 + 16)
rows = []


def run_effort(spec, effort, cap):
    """One adaptive-thinking request at ``effort``; record it, complete or not."""
    guard.check_before_request(spec, projected_input=200, projected_output=cap)
    waited = pacer.wait_for(spec, cap)
    if waited:
        print(f"OTPM pacing: waited {waited:.0f}s so max_tokens={cap} fits {spec.otpm} output tokens per minute")
    request = dict(
        model=spec.deployment,
        max_tokens=cap,
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        messages=[{"role": "user", "content": prompt}],
    )
    with timed() as t:
        try:
            msg = client.messages.create(**request)
        except Exception as exc:
            if "RateLimit" not in type(exc).__name__ and "429" not in str(exc):
                raise
            wait = re.search(r"wait (\d+) seconds", str(exc))
            seconds = min(65, int(wait.group(1)) + 2) if wait else 20
            print(f"rate limit during effort={effort}; waiting {seconds}s and retrying once")
            time.sleep(seconds)
            guard.check_before_request(spec, projected_input=200, projected_output=cap)
            pacer.wait_for(spec, cap)
            msg = client.messages.create(**request)
    guard.record(spec, msg.usage)
    usd = estimate_usd(spec, msg.usage.input_tokens, msg.usage.output_tokens)
    row = {
        "model": spec.model_id or spec.deployment,
        "effort": effort,
        "max_tokens": cap,
        "stop_reason": msg.stop_reason,
        "complete": msg.stop_reason == "end_turn",
        "thinking_blocks": sum(block.type == "thinking" for block in msg.content),
        "output_tokens": msg.usage.output_tokens,
        "latency_ms": round(t["ms"]),
        "usd": round(usd, 6),
    }
    rows.append(row)
    status = "complete" if row["complete"] else f"TRUNCATED ({msg.stop_reason}): excluded from the comparison"
    print(f"{row['model']:<18} effort={effort:<6} max_tokens={cap:<6} {status} "
          f"thinking_blocks={row['thinking_blocks']} output_tokens={row['output_tokens']} "
          f"latency_ms={row['latency_ms']} cost=${usd:.6f}")
    return row


def record_error(spec, effort, exc):
    rows.append({"model": spec.model_id or spec.deployment, "effort": effort, "complete": False,
                 "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    print(f"{spec.model_id or spec.deployment:<18} effort={effort:<6} accepted=NO {type(exc).__name__}: {str(exc)[:300]}")


for effort, cap in EFFORT_CAPS.items():
    try:
        run_effort(model, effort, cap)
    except BudgetExceeded:
        raise
    except Exception as exc:
        record_error(model, effort, exc)
print(guard.summary())

#%% md
### Per-model comparison at one effort

The same prompt at `effort="low"`, once on each other configured 5.5 role, next to the small role's `low` row above. Adaptive thinking is the only mode all three models accept (Opus 5.5 cannot turn thinking off), so it is the only like-for-like comparison. A role that is not configured, or that resolves to the same deployment as the small role, is skipped and says so. One request per model is an observation, not a benchmark.

#%% code
COMPARE_EFFORT, COMPARE_CAP = "low", 1500
for role in ("sonnet", "opus"):
    try:
        spec = cfg.role(role)
    except KeyError:
        print(f"role {role!r} is not configured; its per-model row is skipped")
        continue
    if spec.deployment == model.deployment:
        print(f"role {role!r} resolves to the small-role deployment; skipped as a duplicate")
        continue
    try:
        run_effort(spec, COMPARE_EFFORT, COMPARE_CAP)
    except BudgetExceeded:
        raise
    except Exception as exc:
        record_error(spec, COMPARE_EFFORT, exc)
print(guard.summary())

#%% code
print("measured rows")
for row in rows:
    print(row)
complete = [row for row in rows if row.get("complete")]
excluded = [f"{row['model']} effort={row['effort']}" for row in rows if not row.get("complete")]
print(f"\ncompared: {len(complete)} complete responses; excluded (truncated or rejected): {excluded or 'none'}")
print(f"\nper model at effort={COMPARE_EFFORT}:")
for row in complete:
    if row["effort"] == COMPARE_EFFORT:
        print(f"  {row['model']:<18} output_tokens={row['output_tokens']:<6} latency_ms={row['latency_ms']:<6} cost=${row['usd']:.6f}")
print("If token or latency differences are small in this run, say they were small. One run is not a benchmark.")

#%% md
## What this notebook did not cover

It did not evaluate answer quality or prove one effort level is best. It measured this prompt on this endpoint once.

It also did not cover the beta controls for long-running work: effort set per message (so one turn can think harder than the rest of a conversation) and `task_budget`, a token budget the model paces itself against across an agentic task. Both are beta on Microsoft Foundry and are taught live in notebook 37.

## Primary sources

- Anthropic thinking troubleshooting documentation
- Anthropic effort documentation
- Microsoft Foundry Claude model documentation
- config/compatibility.yaml - adaptive-thinking, extended-thinking-legacy and effort rows
