#%% md
# 14 - Vision input with a base64 image

**Duration** 20 minutes | **Tier** Core | **Path** Image content block on Microsoft Foundry

## What you will learn

1. How to send a base64 PNG image to Claude through Microsoft Foundry.
2. Why the compatibility matrix marks vision-and-pdf as partial on Hosted on Azure.
3. How to record stop_reason and cost for image analysis.

## Example scenario

An insurance operations team receives claim packets with scanned forms and simple charts. The PoC needs to prove the endpoint accepts image input before OCR or document workflows are designed.

The generated image is synthetic.

#%% md
## 1. Matrix check

The matrix says vision-and-pdf is partial on Hosted on Azure: base64 or URL images only. The Files API is not available on Microsoft Foundry, so `file_id` references are not part of this hosted path.

REJECTED: shipping a binary file in the repo, because a generated synthetic image is easier to audit and repeat.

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

from fsi_workshop.clients import workshop_client
from fsi_workshop.lab_notebook_helpers import text_from, write_synthetic_png
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
image_b64 = write_synthetic_png(REPO_ROOT / ".artifacts" / "synthetic_claim_chart.png")
print(f"role 'small' resolves to deployment : {model.deployment}")
print("wrote synthetic image to .artifacts\\synthetic_claim_chart.png")

#%% code
with timed() as t:
    msg = client.messages.create(
        model=model.deployment,
        max_tokens=output_cap(model, 500),
        **thinking_off(model),
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image_b64}},
            {"type": "text", "text": "Describe the visible claim severity chart in one cautious paragraph. Do not infer customer facts."},
        ]}],
    )
print(f"stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
print(f"usage input={msg.usage.input_tokens} output={msg.usage.output_tokens}")
answer = text_from(msg)
print(answer)
if msg.stop_reason != "end_turn" or not answer.strip():
    raise RuntimeError(f"Incomplete image description (stop_reason={msg.stop_reason}); do not interpret it.")

#%% md
## What this notebook did not cover

It did not test Files API file_id image references, because the matrix says Hosted on Azure accepts base64 or URL images only. It also did not prove OCR accuracy.

## Primary sources

- Microsoft Foundry Claude models documentation - hosted image input limitations
- Anthropic Messages API reference - image content blocks
- config/compatibility.yaml - vision-and-pdf row
