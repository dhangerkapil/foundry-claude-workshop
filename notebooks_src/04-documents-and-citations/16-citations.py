#%% md
# 16 - Native citations over a filing excerpt

**Duration** 25 minutes | **Tier** Core | **Path** Document citations

## What you will learn

1. How to enable citations on a document block.
2. What citation structures look like in returned content.
3. Why native citations are preferable to a manual quote check when available.
4. How negative controls show that a citation check can fail.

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
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
doc = load_text("meridian_10k_risk_factors.md")
print(f"role 'small' resolves to deployment : {model.deployment}")
print(f"loaded synthetic 10-K risk-factor excerpt characters={len(doc)}")

#%% md
## 2. Positive call: citations enabled

The document block sets `citations.enabled`. The cell fails if the call does not finish, if no citation comes back, or if any citation does not point at the exact source text: each `char_location` citation must name document 0, and `doc[start_char_index:end_char_index]` must equal its `cited_text`. Thinking is turned off where the model allows it, so the cap is spent on the answer.

#%% code
DOC_TITLE = "Meridian Bancorp synthetic 10-K risk factors"
MAX_TOKENS = output_cap(model, 900)


def ask(question: str, *, citations: bool):
    block = {"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": doc},
             "title": DOC_TITLE, "citations": {"enabled": citations}}
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=MAX_TOKENS,
            **thinking_off(model),
            messages=[{"role": "user", "content": [block, {"type": "text", "text": question}]}],
        )
    print(f"stop_reason={msg.stop_reason} usage in={msg.usage.input_tokens} out={msg.usage.output_tokens} latency_ms={t['ms']:.0f}")
    if msg.stop_reason != "end_turn":
        raise RuntimeError(f"Incomplete response (stop_reason={msg.stop_reason}); do not interpret its citations.")
    return msg


def citations_of(msg) -> list:
    return [c for b in msg.content if b.type == "text" for c in (getattr(b, "citations", None) or [])]


def verify_citation(citation, source: str) -> list[str]:
    """Problems with one citation; an empty list means it anchors to the source exactly."""
    problems = []
    if getattr(citation, "type", None) != "char_location":
        return [f"unexpected citation type {getattr(citation, 'type', None)!r}"]
    if citation.document_index != 0:
        problems.append(f"document_index {citation.document_index} is not 0")
    start, end = citation.start_char_index, citation.end_char_index
    if not 0 <= start < end <= len(source):
        problems.append(f"offsets {start}-{end} fall outside the source")
    elif source[start:end] != citation.cited_text:
        problems.append(f"source[{start}:{end}] does not equal cited_text")
    if not citation.cited_text.strip():
        problems.append("empty cited_text")
    return problems


positive = ask("List two material risk themes. Use citations from the document.", citations=True)
for i, block in enumerate(positive.content):
    print(f"block {i} type={block.type}")
    if block.type == "text":
        print(block.text)
cited = citations_of(positive)
print(f"\ncitations returned: {len(cited)}")
for c in cited:
    print(f"  [{c.start_char_index}-{c.end_char_index}] doc={c.document_index} title={c.document_title!r} cited_text={c.cited_text!r}")
problems = [p for c in cited for p in verify_citation(c, doc)]
if not cited:
    raise AssertionError("Citations were enabled but none came back.")
if problems:
    raise AssertionError(f"Citations do not anchor to the source: {problems}")
print("every citation anchors to the exact source span: PASS")

#%% md
## 3. Negative controls

A citation check that can never fail proves nothing. Three controls show that each part of the evidence can fail:

1. **Checker control (local, no send):** a citation whose `cited_text` was altered, and one whose offsets were shifted, must be rejected by `verify_citation`.
2. **Citations disabled:** the same document with `citations.enabled` false must return no citations, so the citations in section 2 came from the feature, not from free text.
3. **Absent topic:** the filing says nothing about cryptocurrency custody. The answer must say NOT STATED, and no citation may claim text about it. Any citation it does return must still anchor to the source.

#%% code
from types import SimpleNamespace

sample = cited[0]
tampered_text = SimpleNamespace(type="char_location", document_index=0, start_char_index=sample.start_char_index,
                                end_char_index=sample.end_char_index, cited_text=sample.cited_text + " (invented)")
shifted = SimpleNamespace(type="char_location", document_index=0, start_char_index=sample.start_char_index + 1,
                          end_char_index=sample.end_char_index + 1, cited_text=sample.cited_text)
for label, fake in [("altered cited_text", tampered_text), ("shifted offsets", shifted)]:
    rejected = verify_citation(fake, doc)
    print(f"checker control, {label}: {'REJECTED' if rejected else 'ACCEPTED'} {rejected}")
    if not rejected:
        raise AssertionError(f"The citation checker accepted a {label}; it cannot be trusted.")

disabled = ask("List two material risk themes. Use citations from the document.", citations=False)
print(f"citations-disabled control: {len(citations_of(disabled))} citation(s) returned")
if citations_of(disabled):
    raise AssertionError("Citations came back although the document disabled them.")

if "crypto" in doc.lower():
    raise RuntimeError("The absent-topic control needs a topic the source does not mention.")
absent = ask("Does this filing disclose a risk relating to cryptocurrency custody? Answer only from the "
             "document. If it is not disclosed, reply NOT STATED and cite nothing for it.", citations=True)
absent_text = "".join(b.text for b in absent.content if b.type == "text")
print(absent_text)
absent_cited = citations_of(absent)
absent_problems = [p for c in absent_cited for p in verify_citation(c, doc)]
claims_absent = [c.cited_text for c in absent_cited if "crypto" in c.cited_text.lower()]
print(f"absent-topic control: says NOT STATED={'not stated' in absent_text.lower()} "
      f"citations={len(absent_cited)} unanchored={len(absent_problems)} citing the absent topic={len(claims_absent)}")
if "not stated" not in absent_text.lower() or absent_problems or claims_absent:
    raise AssertionError("Absent-topic control failed: the model did not decline, or a citation does not anchor to the source.")
print("negative controls: PASS")

#%% md
## Native citations versus manual quote checking

notebooks 06-09 used manual verbatim-quote checking because it works everywhere and is transparent. When native citations are available, I would trust them more for source anchoring because offsets and cited document metadata are returned as structured fields. I would still keep a manual quote audit in evaluation, because citations do not prove the summary is complete or balanced.

## What this notebook did not cover

It did not combine citations with strict structured outputs. The matrix says structured outputs with citations are missing because the formats conflict; use a two-pass cite-then-structure pattern.

## Primary sources

- Anthropic citations documentation - document citations
- Anthropic Messages API reference - content block structure
- config/compatibility.yaml - citations and structured-outputs-with-citations rows
