#%% md
# 28 - Grounding and citation evaluation for complaint answers

**Duration** 30 minutes | **Tier** Core | **Path** Evaluation harness around Claude on Microsoft Foundry

## What you will learn

1. A citation checker must normalise whitespace before declaring quotes fabricated.
2. A checker that fails loud and wrong is worse than none.
3. Grounding checks are smoke tests, not regulatory review.

## Example scenario

A consumer-banking assistant drafts analyst notes with source quotes. All complaint data is synthetic.

REJECTED: trusting citation-looking text, because a bracketed ID is useful only if the cited quote exists.

#%% code
import json, os, re, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None); os.environ.pop("ANTHROPIC_FOUNDRY_API_KEY", None)
print(f"repo root: {REPO_ROOT}")

#%% code
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_dataset
from fsi_workshop.guardrails import check_output
complaints = load_dataset("complaints")[:3]
def squash(text: str) -> str: return re.sub(r"\s+", " ", text).strip()
wrapped = "\n".join(re.findall(r".{1,70}(?:\s+|$)", complaints[0]["narrative"]))
quote = complaints[0]["narrative"][:140]
print("naive quote in wrapped source:", quote in wrapped)
print("normalised quote in wrapped source:", squash(quote) in squash(wrapped))
LIVE = False
try:
    client, model, cfg = workshop_client("small"); LIVE = True; print(f"deployment: {model.deployment}")
except Exception as exc:
    print(f"LIVE CALLS SKIPPED: {type(exc).__name__}: {str(exc)[:300]}")

#%% code
SYSTEM = """\
Return only JSON with fields answer and citations.
The answer must be no more than three sentences.
citations is an array of objects with complaint_id and quote.
Every answer must include at least one citation.
Each quote must be copied verbatim from the complaint.
"""
def extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"):text.rfind("}") + 1]
    return json.loads(raw)
if not LIVE:
    print("Skipped live grounding evaluation because the Foundry client is unavailable.")
else:
    guard = BudgetGuard(max_usd=0.08, max_requests=3, max_turns=3, label="nb28")
    results = []
    for row in complaints:
        prompt = f"Complaint ID: {row['complaint_id']}\nProduct: {row['product']}\nNarrative:\n{row['narrative']}"
        guard.check_before_request(model, 900, 900)
        msg = client.messages.create(model=model.deployment, max_tokens=900, system=SYSTEM, messages=[{"role":"user","content":prompt}])
        guard.record(model, msg.usage)
        text = "".join(b.text for b in msg.content if b.type == "text")
        try: parsed = extract_json(text)
        except Exception as exc: parsed = {"answer": text, "citations": [], "parse_error": str(exc)}
        citations = parsed.get("citations", []) or []
        grounded = sum(1 for c in citations if (c.get("quote") or "").strip() and squash(c["quote"]) in squash(row["narrative"]))
        results.append({"id":row["complaint_id"],"stop_reason":msg.stop_reason,"citations":len(citations),"grounded":grounded,"guardrail":check_output(parsed.get("answer", ""), [row["narrative"]], msg).summary()})
    print(json.dumps(results, indent=2))
    print(guard.summary())

#%% md
## Read the two signals separately

`grounded` checks whether each quoted span really occurs in the complaint.
`guardrail` is a deliberately crude lexical-overlap smoke test over the prose
answer. A low-overlap warning can therefore coexist with fully grounded quotes.
That is a review signal, not proof of fabrication.

#%% code
if LIVE:
    citation_total = sum(item["citations"] for item in results)
    grounded_total = sum(item["grounded"] for item in results)
    cited_answers = sum(item["citations"] > 0 for item in results)
    complete_answers = sum(item["stop_reason"] != "max_tokens" for item in results)
    overlap_warnings = sum(item["guardrail"] != "clean" for item in results)
    print(f"complete responses:       {complete_answers}/{len(results)}")
    print(f"answer citation coverage: {cited_answers}/{len(results)}")
    print(f"citation integrity:       {grounded_total}/{citation_total} quotes found")
    print(f"lexical-overlap warnings: {overlap_warnings}/{len(results)} answers")
    if complete_answers != len(results):
        raise AssertionError("At least one response was truncated; increase max_tokens")
    if cited_answers != len(results):
        raise AssertionError("At least one answer supplied no source citation")
    if citation_total != grounded_total:
        raise AssertionError("At least one model-supplied quote was not found in its source")
    print("Interpretation: citation integrity passed; review overlap warnings separately.")

#%% md
## What this notebook did not cover

Automated factuality grading, retrieval ranking, or reviewer workflow design. Foundry Guardrails' groundedness detection is not available for Claude deployments, so this smoke test (and the cloud evaluations in lab folder 15) stand in for it.

## Primary sources

- Anthropic Messages API reference - content blocks
- Microsoft Foundry documentation - Claude deployments on Foundry
- `src/fsi_workshop/guardrails.py` - groundedness smoke test
