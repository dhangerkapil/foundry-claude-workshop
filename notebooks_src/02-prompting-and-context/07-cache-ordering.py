#%% md
# 07 - Cache ordering: stable text first or no cache hit

**Duration** 15 minutes | **Tier** Core | **Path** Direct Anthropic SDK against Microsoft Foundry

## What you will do

Send the same document and two questions in two orderings. The token count is roughly the same. The cache result is not.

## What you will learn

1. Prompt cache prefixes match from the start of the request.
2. `cache_creation_input_tokens` and `cache_read_input_tokens` are the evidence that matters.
3. A cacheable document only slightly above the minimum is fragile.

## Example scenario

A credit analyst asks several questions about the same synthetic 10-K section. You want the stable filing text cached, but a timestamp, request id or question placed before the filing changes the prefix and destroys reuse.

All data in this notebook is synthetic. Do not paste a real confidential filing into a shared workshop resource.

#%% code
import os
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
print(f"repo root: {REPO_ROOT}")

#%% code
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
doc = (REPO_ROOT / "data" / "synthetic" / "meridian_10k_risk_factors.md").read_text(encoding="utf-8")
guard = BudgetGuard(max_usd=0.05, max_requests=6, max_turns=6, label="nb07")
# The 250-token setting truncated all four responses in the dated validation:
# Haiku 5.5 spent the cap on adaptive thinking that was never requested.
# Thinking is turned off where the model allows it (thinking_off), and the cap
# leaves room for a one-sentence answer plus any thinking that cannot be turned
# off. The guard reserves this full ceiling; dollar and request ceilings are unchanged.
MAX_TOKENS = output_cap(model, 600)
print(f"deployment: {model.deployment}")
print("budget ceiling: $0.05")

#%% md
## 1. Check the cache minimum before you rely on caching

The minimum cacheable prompt is 512 tokens on the Claude 5.5 models (older models needed 1,024 or more, so check the table for the model you deploy). The 1,676-token synthetic filing clears it comfortably on 5.5. If an edit drops the stable block below the minimum, `cache_control` is accepted and silently does nothing.

Two cache facts for Microsoft Foundry: the default time to live is 5 minutes and a 1-hour TTL is available (`"cache_control": {"type": "ephemeral", "ttl": "1h"}`, at a higher write price); and Anthropic's cache diagnostics are not available on Foundry, so the `usage` fields below are your only evidence.

REJECTED: assuming a cache marker means a cache hit, because the usage fields are the only evidence.

#%% code
counted = client.messages.count_tokens(
    model=model.deployment,
    messages=[{"role": "user", "content": doc}],
).input_tokens
print(f"cache minimum for {model.deployment}: {model.cache_min_tokens} tokens")
print(f"document size: {counted:,} tokens")
if counted < model.cache_min_tokens:
    print("BELOW MINIMUM: cache_control may be accepted and still do nothing.")
else:
    print("ABOVE MINIMUM: cache write is possible, but the margin may be fragile.")

#%% md
## 2. Same content, two orderings, four calls

Stable-first puts the document first and marks that block cacheable. Volatile-first puts the changing question first and the document second. Both calls look reasonable. Only one order can reuse the prefix.

An earlier live run (history: the Sonnet deployment before the 5.5 refresh) showed the pattern; your token counts on 5.5 will differ slightly:

- stable-first call 1: `cache_write 1,675`
- stable-first call 2: `cache_read 1,675`
- volatile-first call 1: `cache_write 1,706`
- volatile-first call 2: `cache_write 1,698` and never a read

Volatile-first pays the cache-write premium twice and gets nothing. It is worse than sending no `cache_control` at all.

#%% code
def usage_line(msg) -> str:
    u = msg.usage
    parts = [f"in {u.input_tokens:,}", f"out {u.output_tokens:,}"]
    write = getattr(u, "cache_creation_input_tokens", None)
    read = getattr(u, "cache_read_input_tokens", None)
    if type(write) is not int or type(read) is not int or write < 0 or read < 0:
        raise ValueError("Cache usage is missing or invalid; never interpret it as zero.")
    if write:
        parts.append(f"cache_write {write:,}")
    if read:
        parts.append(f"cache_read {read:,}")
    parts.append(f"stop={msg.stop_reason}")
    return " | ".join(parts)

questions = [
    "Which risk in this filing is most likely to affect the next four quarters of earnings? One sentence.",
    "Which risk in this filing would a regulator ask about first? One sentence.",
]
incomplete = []
cache_observations = []

for ordering in ["stable-first", "volatile-first"]:
    print(f"\n=== {ordering} ===")
    for i, question in enumerate(questions, start=1):
        if ordering == "stable-first":
            content = [
                {"type": "text", "text": doc, "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": question},
            ]
        else:
            content = [
                {"type": "text", "text": question},
                {"type": "text", "text": doc, "cache_control": {"type": "ephemeral"}},
            ]
        projected = client.messages.count_tokens(model=model.deployment, messages=[{"role": "user", "content": content}]).input_tokens
        guard.check_before_request(model, projected, MAX_TOKENS)
        with timed() as t:
            msg = client.messages.create(
                model=model.deployment,
                max_tokens=MAX_TOKENS,
                **thinking_off(model),
                messages=[{"role": "user", "content": content}],
            )
        guard.record(model, msg.usage)
        print(f"call {i}: {usage_line(msg)} | {t['ms']:.0f} ms")
        answer = "".join(block.text for block in msg.content if block.type == "text")
        print(f"complete answer: {answer}")
        if msg.stop_reason != "end_turn" or not answer.strip():
            incomplete.append(f"{ordering} call {i}")
        cache_observations.append((ordering, i, msg.usage.cache_read_input_tokens))
        if i == 1:
            time.sleep(1)

print("\nRead cache_read, not wall-clock time. Latency on a shared endpoint is noisy.")
print(f"\n{guard.summary()}")
if incomplete:
    raise RuntimeError(f"Incomplete answers cannot pass cache lesson acceptance: {incomplete}")
if cache_observations[1][2] == 0:
    raise ValueError("Stable-first second call did not demonstrate a cache read.")
if any(read for ordering, _, read in cache_observations if ordering == "volatile-first"):
    raise ValueError("Volatile-first prefix was already cached; the cold-prefix contrast is unverified.")

#%% md
## What this notebook did not cover

This notebook did not measure end-to-end savings over a real analyst session, and it did not test cache behaviour below the minimum beyond explaining the risk.

## Primary sources

- Anthropic prompt caching documentation - cacheable prefix and `cache_control`
- Anthropic Messages API reference - usage fields for cache writes and reads
- Anthropic pricing documentation - cache write and read rates
- `config/models.yaml` for the workshop's live cache minimum values
