#%% md
# 19 - Streaming messages

**Duration** 20 minutes | **Tier** Core | **Path** Server-sent event streaming

## What you will learn

1. How to use `client.messages.stream`.
2. Which event types arrive before the final message.
3. Why streaming changes perceived latency but not token cost.

## Example scenario

An analyst-facing fraud assistant should start showing progress quickly, even though policy validation happens after the full answer is available.

The case is synthetic.

#%% md
## 1. Setup

Streaming is a UX and operations choice. It is not a discount.

REJECTED: validating partial JSON while streaming, because the schema cannot be trusted until the stream is complete.

#%% code
import json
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

from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_dataset
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
alert = load_dataset("fraud_alerts")[0]
print(f"role 'small' resolves to deployment : {model.deployment}")

#%% code
system = """\
Summarize only the supplied synthetic alert. You did not query external systems
and did not take any customer action. Never claim that you checked, searched,
contacted, verified, or blocked anything beyond the supplied record.
Return exactly six numbered, one-sentence steps. Distinguish observed evidence,
information gaps, and the recorded analyst recommendation. End with:
RECOMMENDATION: <label> - HUMAN APPROVAL REQUIRED
"""
prompt = "Synthetic alert record:\n" + json.dumps(alert, indent=2)
event_types = []
text_parts = []
try:
    first_text_ms = None
    start = time.perf_counter()
    with client.messages.stream(
        model=model.deployment,
        # Six steps plus the recommendation line. Thinking is off where the model
        # allows it; output_cap leaves room where it cannot be turned off.
        max_tokens=output_cap(model, 900),
        system=system,
        **thinking_off(model),
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for event in stream:
            event_type = getattr(event, "type", type(event).__name__)
            if event_type not in event_types:
                event_types.append(event_type)
                print(f"event: {event_type}")
            delta = getattr(event, "delta", None)
            text = getattr(delta, "text", None) if delta is not None else None
            if text:
                if first_text_ms is None:
                    first_text_ms = (time.perf_counter() - start) * 1000
                text_parts.append(text)
        final = stream.get_final_message()
    total_ms = (time.perf_counter() - start) * 1000
    print(f"first_text_ms={first_text_ms:.0f}" if first_text_ms is not None else "first_text_ms not observed")
    print(f"total_ms={total_ms:.0f}")
    print(f"stop_reason={final.stop_reason}")
    print(f"usage input={final.usage.input_tokens} output={final.usage.output_tokens}")
    print("accumulated text:")
    answer = "".join(text_parts)
    print(answer[:1600])
    if final.stop_reason == "max_tokens":
        raise RuntimeError("The streamed answer was truncated; increase max_tokens")
    unsupported = [
        marker
        for marker in ("credit bureau", "government database", "device fingerprint")
        if marker in answer.lower()
    ]
    if unsupported:
        raise AssertionError(f"Unsupported external-check claims: {unsupported}")
    print("grounding check: no unsupported external-system claims detected")
except Exception as exc:
    print("streaming accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:1000])
    raise

#%% md
## What this notebook did not cover

It did not stream tool calls or structured output. The operational downside is real: validation, policy checks and final usage accounting happen only after the stream completes.

It also did not demonstrate a dropped stream. A stream that sends no event for about 5 minutes (the idle timeout) is closed, and `anthropic` 2.x raises `APIConnectionError` mid-iteration. Long generations should keep `max_tokens` bounded, catch that error, and treat partial text as incomplete rather than retrying blindly.

## Primary sources

- Anthropic streaming Messages documentation
- Anthropic Messages API reference - final usage and stop_reason
- config/compatibility.yaml - streaming row
