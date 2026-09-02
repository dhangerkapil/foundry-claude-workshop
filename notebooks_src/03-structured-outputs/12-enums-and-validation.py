#%% md
# 12 - Enums, required fields and one validation retry

**Duration** 30 minutes | **Tier** Core | **Path** Validate and retry once

## What you will learn

1. How enums and required fields fail closed.
2. How to feed validator errors back once.
3. Why schema-valid is not the same as factually correct.

## Example scenario

A KYC queue cannot accept free-form risk labels. It needs low, medium or high, plus structured flags analysts know how to search.

The data is synthetic and exists only for this workshop.

#%% md
## 1. Setup

A retry loop is useful but not free. It spends extra tokens, adds latency and can still return the wrong business judgement.

REJECTED: unbounded retries, because a bad prompt can become a cost loop.

#%% code
import json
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
from fsi_workshop.data import load_dataset, validate_against_schema
from fsi_workshop.lab_notebook_helpers import forced_kyc_extract

client, model, cfg = workshop_client("small")
row = load_dataset("kyc")[5]
print(f"role 'small' resolves to deployment : {model.deployment}")

#%% code
attempts = []
msg, record, ms = forced_kyc_extract(client, model, row["narrative"])
errors = validate_against_schema(record, "kyc_customer_risk")
attempts.append((msg, record, errors, ms))
if errors:
    msg, record, ms = forced_kyc_extract(client, model, row["narrative"], "\n".join(errors))
    errors = validate_against_schema(record, "kyc_customer_risk")
    attempts.append((msg, record, errors, ms))

for i, (msg, record, errors, ms) in enumerate(attempts, 1):
    print(f"attempt {i}: stop_reason={msg.stop_reason} latency_ms={ms:.0f} errors={len(errors)}")
    for err in errors:
        print(f"  {err}")
    print(json.dumps(record, indent=2)[:1200])

#%% code
final = attempts[-1][1]
expected = row["expected"]
print("analyst label versus schema-valid extraction")
for key in ["entity_type", "risk_rating", "enhanced_due_diligence_required", "flags"]:
    print(f"{key:<34} expected={expected.get(key)} model={final.get(key)}")
print("Schema-valid means the shape is acceptable. It does not prove the risk decision is correct.")

#%% md
## What this notebook did not cover

It did not run a dataset-level pass rate or implement human approval for high-risk cases. That is the batch notebook.

## Primary sources

- Anthropic tool use documentation - tool input schema
- JSON Schema validation
- Anthropic Messages API reference - stop_reason and usage
- config/compatibility.yaml - structured output status
