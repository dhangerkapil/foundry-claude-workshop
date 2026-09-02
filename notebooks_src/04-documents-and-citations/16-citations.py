#%% md
# 16 - Native citations over a filing excerpt

**Duration** 25 minutes | **Tier** Core | **Path** Document citations

## What you will learn

1. How to enable citations on a document block.
2. What citation structures look like in returned content.
3. Why native citations are preferable to a manual quote check when available.

## Example scenario

A bank risk team reviews a synthetic 10-K risk-factor excerpt and wants every summary sentence traceable to source text.

The filing excerpt is synthetic.

#%% md
## 1. Matrix check

The compatibility matrix marks citations as native on Hosted on Azure. This notebook still prints the observed structure because the shape matters to downstream code.

REJECTED: manual citation strings alone, because they are easy for application code to trust without source offsets.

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
from fsi_workshop.data import load_text
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
doc = load_text("meridian_10k_risk_factors.md")
print(f"role 'small' resolves to deployment : {model.deployment}")
print(f"loaded synthetic 10-K risk-factor excerpt characters={len(doc)}")

#%% code
try:
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=700,
            messages=[{"role": "user", "content": [
                {"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": doc}, "title": "Meridian Bancorp synthetic 10-K risk factors", "citations": {"enabled": True}},
                {"type": "text", "text": "List two material risk themes. Use citations from the document."},
            ]}],
        )
    print(f"citations call accepted: YES stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
    for i, block in enumerate(msg.content):
        print(f"block {i} type={block.type}")
        if block.type == "text":
            print(block.text)
            citations = getattr(block, "citations", None) or []
            print(f"citations on block: {len(citations)}")
            for c in citations[:4]:
                print(c)
except Exception as exc:
    print("citations call accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:1000])

#%% md
## Native citations versus manual quote checking

notebooks 06-09 used manual verbatim-quote checking because it works everywhere and is transparent. When native citations are available, I would trust them more for source anchoring because offsets and cited document metadata are returned as structured fields. I would still keep a manual quote audit in evaluation, because citations do not prove the summary is complete or balanced.

## What this notebook did not cover

It did not combine citations with strict structured outputs. The matrix says structured outputs with citations are missing because the formats conflict; use a two-pass cite-then-structure pattern.

## Primary sources

- Anthropic citations documentation - document citations
- Anthropic Messages API reference - content block structure
- config/compatibility.yaml - citations and structured-outputs-with-citations rows
