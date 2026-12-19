#%% md
# 04 - Failure modes that do not look alike

**Duration** 15 minutes | **Tier** Core | **Path** Direct Anthropic SDK and raw HTTPS against Microsoft Foundry

## What you will do

Break the same request four ways and read where each failure appears: Python SDK signature, platform validation, deployment routing and a 200 response that is unusable.

## What you will learn

1. Why `temperature` and `top_k` fail client-side in `anthropic` 2.x.
2. Why a non-Python client still sees platform 400 responses for the same parameters, under both `anthropic-version` values (`2023-06-01` and `2026-10-21`), with different messages.
3. Why `stop_reason="max_tokens"` is a failure even when HTTP status is 200.

## Example scenario

A bank's complaint triage PoC is monitored only by HTTP status. The dashboard is green, but a low `max_tokens` ceiling is returning empty or truncated answers. This is the failure you want to catch in the notebook, not in front of a regulator.

Every complaint in this notebook is synthetic. Do not paste real customer text into a shared workshop resource.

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
print(f"repo root: {REPO_ROOT}")

#%% code
import httpx

from fsi_workshop.auth import acquire_token
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_dataset
from fsi_workshop.validation_budget import validation_raw_call

client, model, cfg = workshop_client("small")
row = load_dataset("complaints")[0]
print(f"deployment: {model.deployment}")
print(f"hosting version: {cfg.foundry.hosting_version}")

SYSTEM_PROMPT = """\
You triage retail banking complaints for a bank. Return JSON with category, severity, reportable, route and rationale. Return only JSON.
"""

def complaint_block(row: dict) -> str:
    return (
        "<complaint>\n"
        f"id: {row['complaint_id']}\n"
        f"product: {row['product']}\n"
        f"channel: {row['channel']}\n"
        f"narrative: {row['narrative']}\n"
        "</complaint>"
    )

messages = [{"role": "user", "content": complaint_block(row)}]
base = dict(model=model.deployment, max_tokens=200, system=SYSTEM_PROMPT, messages=messages)

#%% md
## 1. Layer 1 - the SDK refuses deprecated parameters

In `anthropic` 2.x (the workshop locks 2.18.0), `client.messages.create()` has no `temperature`, `top_p` or `top_k` parameter. Passing one raises `TypeError` before a request is sent, so no tokens are billed.

REJECTED: hiding this in a wrapper, because the learner needs to recognise the real exception in their own notebook.

#%% code
for label, extra in [("temperature=0", {"temperature": 0}), ("top_k=5", {"top_k": 5})]:
    print(f"\n--- SDK call with {label} ---")
    try:
        client.messages.create(**base, **extra)
        print("FAIL: request unexpectedly succeeded")
    except TypeError as exc:
        print("PASS: RAISED TypeError client-side")
        print(str(exc))
    except Exception as exc:
        print(f"FAIL: RAISED {type(exc).__name__} status={getattr(exc, 'status_code', '?')}")
        print(str(exc)[:300])

#%% md
## 2. Layer 2 - the platform refuses them too

The SDK is not the only enforcement point. A raw HTTPS call with an Entra token reaches Microsoft Foundry and gets a 400 from the platform. `anthropic` 2.x sends `anthropic-version: 2026-10-21` by default; older clients send `2023-06-01`. The loop below sends each parameter under both versions so you can compare the error messages: "deprecated for this model" under `2023-06-01`, a schema error ("Extra inputs are not permitted") under `2026-10-21`. Setting the older version header does not bring sampling back.

Four small requests, each capped at 64 output tokens; the platform rejects them before any generation.

The token is acquired with `fsi_workshop.auth.acquire_token`. The token itself is never printed.

#%% code
base_url = (cfg.foundry.base_url or f"https://{cfg.foundry.resource}.services.ai.azure.com/anthropic").rstrip("/")
url = base_url + "/v1/messages"
token = acquire_token()

def raw_call(extra: dict, version: str = "2026-10-21") -> tuple[int, str]:
    payload = {
        "model": model.deployment,
        "max_tokens": 64,
        "messages": [{"role": "user", "content": "Reply with OK."}],
        **extra,
    }
    resp = validation_raw_call(payload, lambda: httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "anthropic-version": version,
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=60,
    ))
    return resp.status_code, resp.text

raw_results = {}
for version in ("2023-06-01", "2026-10-21"):
    for label, extra in [("temperature=0", {"temperature": 0}), ("top_k=5", {"top_k": 5})]:
        print(f"\n--- raw HTTPS, anthropic-version {version}, {label} ---")
        status, body = raw_call(extra, version)
        raw_results[(version, label)] = status
        print(f"HTTP {status}")
        print(body[:300])

if all(status == 400 for status in raw_results.values()):
    print("\nPASS: the platform rejected every sampling parameter under both API versions")
else:
    print(f"\nCHECK: not every call returned 400: {raw_results}")

#%% md
## 3. Routing errors - a bad deployment name

Deployment names are tenant-local. That is why the workshop resolves a role with `workshop_client("small")` and sends `model.deployment`. The next call deliberately bypasses that indirection.

#%% code
print("--- bad deployment name ---")
try:
    client.messages.create(**{**base, "model": "claude-sonnet-9"})
    print("FAIL: request unexpectedly succeeded")
except Exception as exc:
    print(f"RAISED {type(exc).__name__} status={getattr(exc, 'status_code', '?')}")
    print(str(exc)[:500])

#%% md
## 4. The dangerous failure - HTTP 200, unusable answer

A low `max_tokens` ceiling can return HTTP 200 with `stop_reason="max_tokens"` and possibly empty text. Error-rate monitoring never sees this. Your application has to check `stop_reason`.

#%% code
msg = client.messages.create(**{**base, "max_tokens": 20})
text = "".join(b.text for b in msg.content if b.type == "text")
print("HTTP 200 via SDK")
print(f"stop_reason: {msg.stop_reason}")
print(f"text length : {len(text)}")
print(f"text repr   : {text[:160]!r}")
if msg.stop_reason == "max_tokens":
    print("PASS: detected truncation from stop_reason, not from HTTP status")
else:
    print("FAIL: this run did not demonstrate truncation")

#%% md
## What this notebook did not cover

This notebook did not cover retry policy, 429 handling, or application-level fallback design.

## Primary sources

- Anthropic Messages API reference - request fields and `stop_reason`
- Anthropic API versioning - what changed in `2026-10-21`
- Workshop probe evidence: `docs/probes/claude-foundry-2026-12-14.md` (probe 1, sampling under both API versions)
- Anthropic documentation for Claude in Microsoft Foundry
- Microsoft Foundry documentation - Entra-authenticated data-plane calls
- `src/fsi_workshop/auth.py` for the workshop token helper
