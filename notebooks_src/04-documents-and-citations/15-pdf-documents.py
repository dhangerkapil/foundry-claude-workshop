#%% md
# 15 - PDF document blocks on the Foundry endpoint

**Duration** 20 minutes | **Tier** Core | **Path** Probe PDF document support

## What you will learn

1. How to generate a tiny synthetic PDF locally.
2. How to attempt a PDF document block.
3. How to treat an endpoint error as useful compatibility evidence.

## Example scenario

An insurance filing review PoC receives short PDF exhibits. Before designing citation workflows, the team must know whether PDF document blocks work on this Hosted on Azure endpoint.

The PDF is synthetic.

#%% md
## 1. Matrix check

The matrix combines vision and PDF under vision-and-pdf and marks Hosted on Azure partial. If this endpoint rejects the PDF block, that is a valid result and this notebook records the error instead of failing.

REJECTED: claiming PDF support from memory, because this is exactly the class of feature that changes by hosting path.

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

import anthropic

from fsi_workshop.clients import workshop_client
from fsi_workshop.lab_notebook_helpers import text_from, write_synthetic_pdf
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
pdf_b64 = write_synthetic_pdf(REPO_ROOT / ".artifacts" / "synthetic_claim_notice.pdf")
print(f"role 'small' resolves to deployment : {model.deployment}")
print("wrote synthetic PDF to .artifacts\\synthetic_claim_notice.pdf")

#%% md
## 2. Send the PDF block

Only an HTTP error from the endpoint counts as compatibility evidence here. Anything else (a local budget refusal, a network failure) stops the cell, because it says nothing about PDF support. When the block is accepted, the answer must be complete and must contain the claim ID and reserve printed in the PDF; otherwise the cell fails rather than reporting support.

#%% code
try:
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=output_cap(model, 400),
            **thinking_off(model),
            messages=[{"role": "user", "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64}},
                {"type": "text", "text": "Extract the claim id and stated reserve. If the PDF block is unsupported, this call should fail before answering."},
            ]}],
        )
except anthropic.APIStatusError as exc:
    print("PDF document block accepted: NO")
    print(f"observed HTTP status: {exc.status_code} error type: {type(exc).__name__}")
    print(str(exc)[:1000])
else:
    answer = text_from(msg)
    print(f"PDF document block accepted: YES stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
    print(f"usage input={msg.usage.input_tokens} output={msg.usage.output_tokens}")
    print(answer)
    if msg.stop_reason != "end_turn":
        raise RuntimeError(f"Incomplete PDF answer (stop_reason={msg.stop_reason}); do not interpret it.")
    normalised = answer.replace(",", "")
    found = {"claim id C-104": "C-104" in answer, "reserve 12500": "12500" in normalised}
    print(f"grounded fields: {found}")
    if not all(found.values()):
        raise AssertionError("The PDF was accepted but the answer does not contain the facts printed in it.")

#%% md
## What this notebook did not cover

It did not benchmark PDF extraction quality. If the endpoint rejected the PDF block, the workaround is to pre-extract text or convert pages to base64 images before sending them.

## Primary sources

- Microsoft Foundry Claude models documentation - hosted document and image input constraints
- Anthropic Messages API reference - document content blocks
- config/compatibility.yaml - vision-and-pdf row
