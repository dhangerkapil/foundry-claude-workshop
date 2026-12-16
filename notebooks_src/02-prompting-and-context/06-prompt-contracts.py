#%% md
# 06 - Prompt contracts for grounded risk analysis

**Duration** 20 minutes | **Tier** Core | **Path** Direct Anthropic SDK against Microsoft Foundry

## What you will do

Ask one vague question and one contracted question against a synthetic 10-K risk-factor section, then check whether every returned quote is actually in the source.

## What you will learn

1. Why readable prose is not enough for a credit file.
2. How a structured prompt turns the output into something testable.
3. Why a naive citation checker can fail loud and wrong when markdown wraps lines.

## Example scenario

You are a credit analyst at Meridian Financial Group. Before extending a counterparty line, you need a risk summary that a credit committee can trace back to the filing. The source document is synthetic and contains no real issuer information.

Every document and answer in this notebook uses synthetic data. Do not paste real filings containing confidential customer information into a shared workshop resource.

#%% code
import json
import os
import re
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
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.prompt_checks import QUOTE_LIMIT, quote_length_violations, validate_risk_contract
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
DOC_PATH = REPO_ROOT / "data" / "synthetic" / "meridian_10k_risk_factors.md"
doc = DOC_PATH.read_text(encoding="utf-8")
# 2600 tokens for the visible answer, plus room for any thinking this model
# cannot turn off (none on Haiku 5.5; see fsi_workshop.thinking).
MAX_TOKENS = output_cap(model, 2600)
guard = BudgetGuard(max_usd=0.05, max_requests=4, max_turns=4, label="nb06")
print(f"deployment: {model.deployment}")
print(f"document path: {DOC_PATH.relative_to(REPO_ROOT)}")
print(f"document characters: {len(doc):,}")
print("budget ceiling: $0.05")

#%% md
## 1. The vague prompt

The vague prompt is not stupid. It often produces readable analysis. The problem is that the output has no contract: no stable shape, no required evidence, and no place to say the document is silent.

#%% code
VAGUE_PROMPT = "Summarise the key risks in this filing."
counted = client.messages.count_tokens(
    model=model.deployment,
    messages=[{"role": "user", "content": f"{VAGUE_PROMPT}\n\n{doc}"}],
).input_tokens
guard.check_before_request(model, counted, MAX_TOKENS)
with timed() as t:
    vague = client.messages.create(
        model=model.deployment,
        max_tokens=MAX_TOKENS,
        **thinking_off(model),
        messages=[{"role": "user", "content": f"{VAGUE_PROMPT}\n\n{doc}"}],
    )
guard.record(model, vague.usage)
vague_text = "".join(b.text for b in vague.content if b.type == "text")
print(f"usage: in {vague.usage.input_tokens:,} out {vague.usage.output_tokens:,} stop={vague.stop_reason} | {t['ms']:.0f} ms")
if vague.stop_reason != "end_turn" or not vague_text.strip():
    raise RuntimeError("The vague response is incomplete; do not interpret partial analysis.")
print("--- complete vague response ---")
print(vague_text)

#%% md
## 2. The structured contract

The structured prompt requires `quote` for every risk and a `not_stated` array for risks the analyst looked for but did not find. `MAX_TOKENS = 2600` is intentional. A 900-token ceiling truncated this response during development and made JSON parsing fail for the wrong reason.

#%% code
STRUCTURED_PROMPT = """\
You are a credit analyst reading the Item 1A risk-factor section of a 10-K.

Return a JSON object with exactly these fields:
  risks              array of at most 6 objects, each with:
                       id          short slug, lowercase, hyphenated
                       title       the risk as the filing names it
                       category    one of: credit, market, liquidity,
                                   operational, regulatory, technology,
                                   climate, strategic
                       severity    one of: low, medium, high
                       quote       a verbatim span from the document, under 240
                                   characters, that supports this risk
                       why_it_matters  one sentence for a credit committee
  not_stated         array of strings naming any risk you looked for and did
                     NOT find in the document

Grounding rules:
  - Every `quote` must appear verbatim in the document. Do not paraphrase into
    the quote field.
  - If the document does not support a claim, put it in `not_stated`. Do not
    infer from what a bank of this type usually discloses.
  - Return only the JSON object.
"""

def parse_json(text: str) -> dict:
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    raw = fenced.group(1) if fenced else text
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found")
    return json.loads(raw[start:end + 1])

def squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()

counted = client.messages.count_tokens(
    model=model.deployment,
    system=STRUCTURED_PROMPT,
    messages=[{"role": "user", "content": doc}],
).input_tokens
guard.check_before_request(model, counted, MAX_TOKENS)
with timed() as t:
    structured = client.messages.create(
        model=model.deployment,
        max_tokens=MAX_TOKENS,
        **thinking_off(model),
        system=STRUCTURED_PROMPT,
        messages=[{"role": "user", "content": doc}],
    )
guard.record(model, structured.usage)
structured_text = "".join(b.text for b in structured.content if b.type == "text")
print(f"usage: in {structured.usage.input_tokens:,} out {structured.usage.output_tokens:,} stop={structured.stop_reason} | {t['ms']:.0f} ms")
if structured.stop_reason != "end_turn":
    raise RuntimeError("The structured response is incomplete; do not interpret partial JSON.")
data = parse_json(structured_text)
# Shape errors stop here. The quote-length rule is measured in section 3, so a
# model that breaks it is recorded as a contract failure, not a crash.
validate_risk_contract(data, max_quote_chars=None)
print("--- complete structured response for evidence review ---")
print(json.dumps(data, indent=2, ensure_ascii=False))
print(f"parsed risks: {len(data.get('risks', []))}")
print(f"not_stated : {data.get('not_stated', [])}")

#%% md
## 3. The whitespace-normalisation lesson

A plain `quote in doc` check reported 0 of 6 quotes as fabricated in one live run even though all 6 were verbatim. The document wraps markdown paragraphs across lines; the model may return the same words with spaces where the source has newlines.

The right lesson is not "do not check citations". The lesson is that a naive citation checker does not fail safe. It fails loud and wrong.

The same cell measures the contract's quote-length rule. A quote that is not under 240 characters is printed as a `CONTRACT FAILURE (measured)` line: the model broke a stated rule, and the contract is what made that visible. A quote that is not in the document after whitespace normalization still stops the notebook, because that is a grounding failure.

#%% code
risks = validate_risk_contract(data, max_quote_chars=None)
over_limit = dict(quote_length_violations(risks))
naive_found = 0
normalised_found = 0
for r in risks:
    quote = (r.get("quote") or "").strip()
    naive = quote in doc
    normalised = squash(quote) in squash(doc)
    naive_found += naive
    normalised_found += normalised
    length = f"length={len(quote)} {'OVER-LIMIT' if r['id'] in over_limit else 'ok'}"
    print(f"[{'VERBATIM' if normalised else 'NOT-FOUND'}] naive={'PASS' if naive else 'FAIL'} normalised={'PASS' if normalised else 'FAIL'} {length} {r.get('id', '?')}")
    print(f"  quote: {quote}")

print(f"\nnaive quote check      : {naive_found}/{len(risks)}")
print(f"normalised quote check : {normalised_found}/{len(risks)}")
print(f"quote length contract  : {len(risks) - len(over_limit)}/{len(risks)} under {QUOTE_LIMIT} characters")
if over_limit:
    print(f"CONTRACT FAILURE (measured): {len(over_limit)} quote(s) not under {QUOTE_LIMIT} characters: "
          + ", ".join(f"{rid}={n}" for rid, n in over_limit.items())
          + ". The model broke a stated rule; the contract made that detectable.")
print(f"\n{guard.summary()}")
if normalised_found != len(risks):
    raise ValueError("At least one nonempty quote is unsupported after whitespace normalization.")

#%% md
## What this notebook did not cover

This notebook did not cover citations as a first-class API feature, retrieval over a corpus that does not fit in context, or legal review of risk summaries.

## Primary sources

- Anthropic Messages API reference - Messages request and response
- Anthropic prompt engineering guidance - clear instructions and output format
- Microsoft Foundry documentation - Claude deployments on Foundry
- [`docs/03-prompting-and-context.md`](../docs/03-prompting-and-context.md) for the source lab narrative
