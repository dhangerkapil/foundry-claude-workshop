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
guard = BudgetGuard(max_usd=0.08, max_requests=8, label="nb18-thinking")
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

#%% code
efforts = ["low", "medium", "high", "xhigh", "max"]
rows = []
for effort in efforts:
    try:
        guard.check_before_request(model, projected_input=200, projected_output=4000)
        with timed() as t:
            try:
                msg = client.messages.create(
                    model=model.deployment,
                    max_tokens=4000,
                    thinking={"type": "adaptive"},
                    output_config={"effort": effort},
                    messages=[{"role": "user", "content": prompt}],
                )
            except Exception as exc:
                if "RateLimit" not in type(exc).__name__ and "429" not in str(exc):
                    raise
                wait = re.search(r"wait (\d+) seconds", str(exc))
                seconds = min(65, int(wait.group(1)) + 2) if wait else 20
                print(f"rate limit during effort={effort}; waiting {seconds}s and retrying once")
                time.sleep(seconds)
                msg = client.messages.create(
                    model=model.deployment,
                    max_tokens=4000,
                    thinking={"type": "adaptive"},
                    output_config={"effort": effort},
                    messages=[{"role": "user", "content": prompt}],
                )
        guard.record(model, msg.usage)
        if msg.stop_reason == "max_tokens":
            raise RuntimeError(
                f"effort={effort} truncated at max_tokens; the comparison is invalid"
            )
        usd = estimate_usd(model, msg.usage.input_tokens, msg.usage.output_tokens)
        rows.append({"effort": effort, "ok": True, "stop_reason": msg.stop_reason, "output_tokens": msg.usage.output_tokens, "latency_ms": round(t["ms"]), "usd": round(usd, 6)})
        print(f"effort={effort:<6} accepted=YES stop_reason={msg.stop_reason} output_tokens={msg.usage.output_tokens} latency_ms={t['ms']:.0f} cost=${usd:.6f}")
    except RuntimeError:
        raise
    except Exception as exc:
        rows.append({"effort": effort, "ok": False, "error": str(exc)[:300]})
        print(f"effort={effort:<6} accepted=NO error={type(exc).__name__}: {str(exc)[:300]}")
print(guard.summary())

#%% code
print("measured rows")
for row in rows:
    print(row)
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
