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

from fsi_workshop.clients import workshop_client
from fsi_workshop.lab_notebook_helpers import text_from, write_synthetic_pdf
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
pdf_b64 = write_synthetic_pdf(REPO_ROOT / ".artifacts" / "synthetic_claim_notice.pdf")
print(f"role 'small' resolves to deployment : {model.deployment}")
print("wrote synthetic PDF to .artifacts\\synthetic_claim_notice.pdf")

#%% code
try:
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=250,
            messages=[{"role": "user", "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64}},
                {"type": "text", "text": "Extract the claim id and stated reserve. If the PDF block is unsupported, this call should fail before answering."},
            ]}],
        )
    print(f"PDF document block accepted: YES stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
    print(text_from(msg))
except Exception as exc:
    print("PDF document block accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:1000])

#%% md
## What this notebook did not cover

It did not benchmark PDF extraction quality. If the endpoint rejected the PDF block, the workaround is to pre-extract text or convert pages to base64 images before sending them.

## Primary sources

- Microsoft Foundry Claude models documentation - hosted document and image input constraints
- Anthropic Messages API reference - document content blocks
- config/compatibility.yaml - vision-and-pdf row
