#%% md
# 08 - Needle-in-context retrieval method

**Duration** 15 minutes | **Tier** Core | **Path** Direct Anthropic SDK against Microsoft Foundry

## What you will do

Insert a checkable sentence at the start, middle and end of a synthetic filing section, then ask for the date and figure in that sentence.

## What you will learn

1. How to create a small, repeatable needle-in-context check.
2. Why passing this notebook proves the method, not long-context quality in general.
3. Why the result must name both expected facts, not just sound plausible.

## Example scenario

A credit analyst wants to know whether a model can retrieve one specific limit-change sentence from a filing extract. This notebook tests the harness before anyone points it at a much larger corpus.

All data in this notebook is synthetic. Do not paste a real confidential filing into a shared workshop resource.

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
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.telemetry import timed

client, model, cfg = workshop_client("small")
doc = (REPO_ROOT / "data" / "synthetic" / "meridian_10k_risk_factors.md").read_text(encoding="utf-8")
lines = doc.splitlines()
guard = BudgetGuard(max_usd=0.05, max_requests=4, max_turns=4, label="nb08")
NEEDLE = "The Board's Risk Committee reviewed the concentration limits on 2026-02-11 and reduced the single-counterparty ceiling to 8.5 percent of Tier 1 capital."
QUESTION = "On what date did the Board's Risk Committee review the concentration limits, and what did they reduce the single-counterparty ceiling to? Answer in one sentence, quoting the figure exactly."
print(f"deployment: {model.deployment}")
print(f"source lines: {len(lines)}")
print("budget ceiling: $0.05")

#%% md
## 1. Insert the same fact at three positions

The check is deliberately mechanical. The answer must contain `2026-02-11` and `8.5`. If it does not, the status is `INCOMPLETE` even if the sentence sounds fluent.

#%% code
positions = {
    "start": 1,
    "middle": max(1, len(lines) // 2),
    "end": max(1, len(lines) - 1),
}

for where, idx in positions.items():
    salted = lines[:idx] + ["", NEEDLE, ""] + lines[idx:]
    haystack = "\n".join(salted)
    counted = client.messages.count_tokens(
        model=model.deployment,
        system="Answer only from the document provided. If it is not there, say NOT STATED.",
        messages=[{"role": "user", "content": f"{haystack}\n\n{QUESTION}"}],
    ).input_tokens
    guard.check_before_request(model, counted, 200)
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=200,
            system="Answer only from the document provided. If it is not there, say NOT STATED.",
            messages=[{"role": "user", "content": f"{haystack}\n\n{QUESTION}"}],
        )
    guard.record(model, msg.usage)
    answer = "".join(b.text for b in msg.content if b.type == "text").strip()
    found = "2026-02-11" in answer and "8.5" in answer
    print(f"\n--- needle at {where} (line {idx} of {len(lines)}) ---")
    print(f"{'BOTH FACTS' if found else 'INCOMPLETE'} | in {msg.usage.input_tokens:,} out {msg.usage.output_tokens:,} stop={msg.stop_reason} | {t['ms']:.0f} ms")
    print(answer[:300])

print(f"\n{guard.summary()}")

#%% md
## 2. What you may and may not conclude

All three positions passed in the live workshop run. That is useful because it proves the harness can detect whether a known fact survives at different positions.

Scope boundary: the document is only about 1,700 tokens. This notebook proves the method, not a finding about long-context quality. Validate a 200k-token corpus with representative data before drawing conclusions.

REJECTED: claiming broad long-context reliability from a 1,700-token synthetic document, because the test size is too small for that claim.

## What this notebook did not cover

This notebook did not test a 200k-token corpus, retrieval over many documents, or adversarially similar facts.

## Primary sources

- Anthropic Messages API reference - context and response shape
- Microsoft Foundry documentation - Claude models on Foundry
- [`docs/03-prompting-and-context.md`](../docs/03-prompting-and-context.md) for the lab scenario and caveats
