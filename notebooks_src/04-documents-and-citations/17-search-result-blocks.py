#%% md
# 17 - Search result blocks compatibility probe

**Duration** 20 minutes | **Tier** Core | **Path** Search-result content blocks

## What you will learn

1. Why a conflict row in the matrix deserves a live probe.
2. How to attempt search-result blocks without pretending the outcome is known.
3. How to capture the observed behavior as evidence.

## Example scenario

A filing-review PoC may want RAG snippets with source URLs. Search-result blocks would be convenient if this Hosted on Azure endpoint accepts them.

All snippets are synthetic.

#%% md
## 1. Matrix check

The matrix marks search-result-blocks as conflict on Hosted on Azure because sources disagree. This notebook records what the endpoint actually does today.

REJECTED: teaching this as supported or unsupported without a probe, because the matrix explicitly says the evidence is unresolved.

This probe uses the shape accepted by the endpoint: a string `source`, a required `title`, and `content` as an array of text blocks.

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
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
print(f"role 'small' resolves to deployment : {model.deployment}")

#%% code
search_block = {
    "type": "search_result",
    "source": "synthetic_filings_index",
    "title": "Meridian Bancorp synthetic risk excerpt",
    "content": [{"type": "text", "text": "Meridian reports elevated operational risk from legacy core-banking integration and third-party payment processors."}],
}
try:
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=250,
            messages=[{"role": "user", "content": [
                search_block,
                {"type": "text", "text": "Using only the search result, state the main operational risk and cite the source if citations are returned."},
            ]}],
        )
    print(f"search-result block accepted: YES stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
    for block in msg.content:
        print(f"type={block.type}")
        if block.type == "text":
            print(block.text)
            print(f"citations={getattr(block, 'citations', None)}")
except Exception as exc:
    print("search-result block accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:1200])

#%% md
## What this notebook did not cover

It did not build a retriever. If search-result blocks are rejected, the workaround is to pass retrieved snippets as normal text with source metadata and verify quotes manually or use document citations where supported.

## Primary sources

- Anthropic search result blocks documentation
- Anthropic Messages API reference - content block types
- config/compatibility.yaml - search-result-blocks conflict row
