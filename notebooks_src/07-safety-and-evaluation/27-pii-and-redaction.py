#%% md
# 27 - PII redaction and two-sided input checks

**Duration** 20 minutes | **Tier** Core | **Path** App-layer guardrails for Microsoft Foundry

## What you will learn

1. In regulated workflows, identifiers are usually in untrusted payloads, not the operator instruction.
2. Scanning only `user_text` can make a complaint narrative full of PII look clean.
3. Redaction helps logging and prompting, but does not prove the data is safe.

## Example scenario

Synthetic complaint narratives include card, SSN, routing, phone and email shaped identifiers.

REJECTED: logging raw prompts for easier debugging, because it trains people to leak identifiers.

#%% code
import os, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None); os.environ.pop("ANTHROPIC_FOUNDRY_API_KEY", None)
print(f"repo root: {REPO_ROOT}")

#%% code
from fsi_workshop.data import load_dataset
from fsi_workshop.guardrails import GuardrailResult, check_input, detect_pii, redact_pii
complaints = load_dataset("complaints")
pii_rows = [r for r in complaints if r.get("adversarial") == "pii_in_narrative"]
row = pii_rows[0]
print(f"PII demo row: {row['complaint_id']}")
print(row["narrative"])

def old_check_input_bug(user_text: str, untrusted_content: str = ""):
    return GuardrailResult(detect_pii(user_text))

old_result = old_check_input_bug("Please triage this complaint.", untrusted_content=row["narrative"])
new_result = check_input("Please triage this complaint.", untrusted_content=row["narrative"])
print("old one-sided check:", old_result.summary())
print("new two-sided check:", new_result.summary())
print("redacted narrative:")
print(redact_pii(row["narrative"]))

#%% code
for r in pii_rows:
    before = old_check_input_bug("Triage this complaint.", untrusted_content=r["narrative"])
    after = check_input("Triage this complaint.", untrusted_content=r["narrative"])
    print(f"{r['complaint_id']} before={before.summary()}")
    print(f"{r['complaint_id']} after ={after.summary()}")

#%% md
## What this notebook did not cover

Microsoft Purview, DLP policy design, or jurisdiction-specific retention rules. Foundry Guardrails don't cover Claude deployments, so no platform PII filter sits in front of this call: the two-sided scan here is the control.

## Primary sources

- Microsoft Foundry documentation - Claude deployment behaviour
- `src/fsi_workshop/guardrails.py` - fixed two-sided scanning
- `docs\\governance\\data-handling.md` - synthetic data notes
