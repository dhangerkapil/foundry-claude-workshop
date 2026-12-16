#%% md
# 20 - Prompt caching measured on a 10-K excerpt

**Duration** 35 minutes | **Tier** Core | **Path** Cache write, cache read and invalidation

## What you will learn

1. How to create an explicit cache breakpoint.
2. How to read `cache_creation_input_tokens` and `cache_read_input_tokens`.
3. How a one-character change in the cached prefix invalidates the read.

## Example scenario

A risk-review assistant asks several questions over the same synthetic 10-K excerpt. Caching can reduce repeated-input cost if the prefix is long enough and stable.

The filing excerpt is synthetic.

#%% md
## 1. Setup

Microsoft documents that Foundry converts usage from Anthropic's published per-model rates before CCU billing. This notebook uses those rates for an estimate; customer-specific discounts, currency and tax are excluded.

REJECTED: claiming savings from theory alone, because prompts below the minimum cacheable length can silently produce no cache read.

On the Claude 5.5 models the minimum cacheable prefix is 512 tokens; a shorter prefix is accepted with `cache_control` and simply never cached. Microsoft Foundry supports the 5-minute default TTL and the 1-hour TTL, and automatic caching (a top-level `cache_control` that places the breakpoint for you). This notebook keeps an explicit breakpoint so you can see exactly what is cached. Anthropic's cache diagnostics are not available on Foundry: the `usage` fields are the evidence.

#%% code
import os
import sys
from pathlib import Path
from anthropic import BadRequestError

REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate the repo root from this notebook.")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None)

from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_text
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
doc = load_text("meridian_10k_risk_factors.md")
guard = BudgetGuard(max_usd=0.08, max_requests=5, label="nb20-cache")
print(f"role 'small' resolves to deployment : {model.deployment}")
print(f"document characters={len(doc)}")
print(f"cache rates per Mtok input=${model.input_cost_per_mtok} write=${model.cache_write_cost_per_mtok} read=${model.cache_read_cost_per_mtok}")

#%% code
def ask_cached(document, question, cache_control=None):
    content = {"type": "text", "text": document}
    if cache_control:
        content["cache_control"] = cache_control
    guard.check_before_request(model, projected_input=2400, projected_output=500)
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=500,
            messages=[{"role": "user", "content": [content, {"type": "text", "text": question}]}],
        )
    guard.record(model, msg.usage)
    u = msg.usage
    print(f"stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f} in={u.input_tokens} out={u.output_tokens} cache_write={getattr(u, 'cache_creation_input_tokens', 0)} cache_read={getattr(u, 'cache_read_input_tokens', 0)}")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError(
            "Cached response truncated; raise max_tokens before interpreting the run"
        )
    return msg

print("first call - expected cache write, or cache read if this prefix is already warm")
first = ask_cached(doc, "Name one operational risk in one sentence.", {"type": "ephemeral"})
print("second call - expected cache read if a usable cached prefix exists")
second = ask_cached(doc, "Name one liquidity risk in one sentence.", {"type": "ephemeral"})

#%% code
print("testing one-hour TTL support")
try:
    ttl_msg = ask_cached(doc, "Say whether this request accepted a one-hour cache control.", {"type": "ephemeral", "ttl": "1h"})
    print("ttl 1h accepted: YES")
except BadRequestError as exc:
    print("ttl 1h accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:800])

#%% code
print("changing one character in the cached prefix")
mutated = doc.replace("Meridian", "MeridiaN", 1)
mutated_msg = ask_cached(mutated, "Name one operational risk in one sentence.", {"type": "ephemeral"})
mutated_read = getattr(mutated_msg.usage, "cache_read_input_tokens", 0) or 0
mutated_write = getattr(mutated_msg.usage, "cache_creation_input_tokens", 0) or 0
print(
    "EXPECTED after changing the cached prefix: a cache write, not a cache read. "
    f"Observed write={mutated_write}, read={mutated_read}."
)
if mutated_read and not mutated_write:
    print(
        "WARNING: the mutation did not invalidate the prefix as expected. "
        "Do not claim cache invalidation from this run."
    )
read_tokens = getattr(second.usage, "cache_read_input_tokens", 0) or 0
saved = read_tokens * ((model.input_cost_per_mtok or 0) - (model.cache_read_cost_per_mtok or 0)) / 1_000_000
print(f"estimated dollars saved on second call versus full-price input: ${saved:.6f}")
print(guard.summary())

#%% md
## What this notebook did not cover

It did not prove a 5-minute expiry boundary by waiting five minutes, and it did not claim Foundry invoice amounts. It measured usage fields returned by the API.

## Primary sources

- Anthropic prompt caching documentation - breakpoints, TTL and pricing
- Anthropic pricing and Microsoft Foundry CCU billing - cache rates and conversion basis; customer-specific invoice terms are excluded
- config/compatibility.yaml - prompt-caching and prompt-cache-invalidation rows
