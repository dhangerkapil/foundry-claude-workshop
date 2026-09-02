#%% md
# 18 - Adaptive thinking and effort

**Duration** 35 minutes | **Tier** Core | **Path** Reasoning controls on current Claude models

## What you will learn

1. Why legacy extended thinking fails on current Claude 5 deployments.
2. How adaptive thinking and `output_config.effort` behave on this endpoint.
3. How to compare output tokens, latency and estimated cost without overselling small differences.

## Example scenario

A fraud-operations team wants better explanations for escalations, but the shared deployment has strict RPM, TPM and cost ceilings.

The prompt uses synthetic fraud context.

#%% md
## 1. Matrix check

The matrix says legacy `thinking.type="enabled"` returns 400 for Claude 4.7+ and current Claude 5 models. Adaptive thinking uses `thinking.type="adaptive"` and `output_config.effort`.

REJECTED: migrating every model to the same thinking syntax, because Haiku 4.5 has different behavior and this tenant has no Haiku deployment.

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
try:
    client.messages.create(
        model=model.deployment,
        max_tokens=200,
        thinking={"type": "enabled", "budget_tokens": 1024},
        messages=[{"role": "user", "content": prompt}],
    )
    print("legacy thinking.type=enabled accepted: YES")
except Exception as exc:
    print("legacy thinking.type=enabled accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:700])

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

## Primary sources

- Anthropic thinking troubleshooting documentation
- Anthropic effort documentation
- Microsoft Foundry Claude model documentation
- config/compatibility.yaml - adaptive-thinking, extended-thinking-legacy and effort rows
