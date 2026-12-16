#%% md
# 21 - Token counting and shared limits

**Duration** 25 minutes | **Tier** Core | **Path** count_tokens, RPM/ITPM arithmetic and safe 429 handling

## What you will learn

1. How to count tokens before sending a request.
2. Why per-token comparisons across model generations can mislead.
3. How RPM, ITPM, and OTPM constrain a shared Sonnet deployment.

## Example scenario

A workshop facilitator needs to know whether a class exercise will exceed a shared Sonnet deployment before everyone runs it together.

The prompt uses synthetic filing text.

#%% md
## 1. Setup

Microsoft Foundry enforces three Claude limits: requests per minute (RPM),
uncached input tokens per minute (ITPM) and output tokens per minute (OTPM).
The default pay-as-you-go quota for the 5.x models is 40 RPM, 40,000 ITPM and
8,000 OTPM. Quota is subscription-wide per model and version in a region, so
every deployment of the same model draws from one pool. The cell below prints
what your configuration declares for the small role.
This notebook uses arithmetic and at most one normal request; it does not
deliberately create a sustained 429.

REJECTED: load-testing the shared reference resource, because it has no spare quota and would disrupt other users.

#%% code
import os
import sys
from pathlib import Path

REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate the repo root from this notebook.")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None)

from fsi_workshop.budget import projected_class_load
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_text
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
doc = load_text("meridian_10k_risk_factors.md")
messages = [{"role": "user", "content": "Summarize these synthetic risk factors in five bullets.\n\n" + doc}]
print(f"role 'small' resolves to deployment : {model.deployment}")

#%% code
try:
    count = client.messages.count_tokens(model=model.deployment, messages=messages)
    input_tokens = count.input_tokens
    print(f"count_tokens input_tokens={input_tokens}")
except Exception as exc:
    input_tokens = 2200
    print("count_tokens failed; using conservative fallback for arithmetic")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:800])

print(f"deployment RPM={model.rpm} configured input-token limit={model.tpm}")
for learners in [5, 10, 20, 30]:
    projection = projected_class_load(
        model,
        class_size=learners,
        avg_tokens_per_request=input_tokens,
        synchronised_fraction=1.0,
    )
    binding = "ITPM" if projection["binding_constraint"] == "tpm" else "RPM"
    print(
        f"learners={learners:<2} "
        f"input_tokens_needed={projection['tokens_per_minute_needed']:<6.0f} "
        f"itpm_util={projection['tpm_utilisation']:.1f} "
        f"rpm_util={projection['rpm_utilisation']:.1f} "
        f"binding={binding}"
    )

#%% code
with timed() as t:
    msg = client.messages.create(
        model=model.deployment,
        max_tokens=120,
        messages=messages,
    )
print(f"normal request stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
print(f"usage input={msg.usage.input_tokens} output={msg.usage.output_tokens}")
print("The 120-token output cap is deliberate: generated tokens count against the separate OTPM limit.")
print("A 429 is a rate-limit response. In the Python SDK it is surfaced as an exception rather than a Message with stop_reason.")
print("No deliberate 429 was triggered in this run.")

#%% md
## Tokenizer generation note

The Claude 5.5 models use the newer tokenizer generation (history: it arrived with the 4.7 generation), which can produce roughly 30 percent more tokens for the same text than earlier generations. That means a same-price-per-token comparison can understate the newer model cost for a fixed piece of prose. This notebook verifies the current deployment count only; it does not have an older deployment in this tenant for a live cross-generation comparison.

## What this notebook did not cover

It did not create a 429 storm. If a single controlled 429 is observed during normal class use, capture the exception type, request id and retry-after metadata, then stop.

## Primary sources

- Anthropic token counting documentation
- Microsoft Foundry Claude model documentation - RPM, ITPM, and OTPM limits
- Anthropic Messages API reference - errors and stop_reason
- config/compatibility.yaml - model behavior and quota rows
