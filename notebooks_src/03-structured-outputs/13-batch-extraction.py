#%% md
# 13 - Batch KYC extraction with a budget guard

**Duration** 35 minutes | **Tier** Core | **Path** Controlled batch extraction

## What you will learn

1. How to run a validated extractor across a dataset.
2. How to measure schema pass rate and per-record cost.
3. What a PoC still needs before anyone should trust it.

## Example scenario

The onboarding team wants to know whether schema-enforced extraction is reliable enough for a PoC backlog triage.

All records are synthetic. Do not upload real onboarding files.

#%% md
## 1. Setup

The guard is intentionally visible. Cost control is part of the design, not an afterthought.

REJECTED: running an unconstrained notebook loop against a shared deployment,
because its independent RPM, ITPM, and OTPM limits are easy to exhaust.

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

from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_dataset, validate_against_schema
from fsi_workshop.lab_notebook_helpers import forced_kyc_extract

client, model, cfg = workshop_client("small")
rows = load_dataset("kyc")
guard = BudgetGuard(max_usd=0.074, max_requests=len(rows), label="nb13-batch-kyc")
print(f"role 'small' resolves to deployment : {model.deployment}")
print(f"records: {len(rows)}")

#%% code
records = []
for i, row in enumerate(rows, 1):
    try:
        guard.check_before_request(model, projected_input=2200, projected_output=700)
    except BudgetExceeded as exc:
        print(f"stopping before record {i}: {type(exc).__name__}: {exc}")
        print("The budget cap is part of the lab. Raise it deliberately for a full-dataset run.")
        break
    msg, record, ms = forced_kyc_extract(client, model, row["narrative"])
    guard.record(model, msg.usage)
    errors = validate_against_schema(record, "kyc_customer_risk")
    records.append({"id": row["application_id"], "errors": errors, "stop_reason": msg.stop_reason})
    print(f"{i:02d} {row['application_id']} stop_reason={msg.stop_reason} schema={'PASS' if not errors else 'FAIL'} cost_so_far=${guard.usage.usd:.4f}")

#%% code
passed = [r for r in records if not r["errors"]]
if records:
    print(
        f"schema-pass rate: {len(passed)}/{len(records)} = "
        f"{len(passed) / len(records):.1%}"
    )
else:
    print("schema-pass rate: no records processed; the budget cap stopped the first request")
print(f"per-record cost: ${guard.usage.usd / max(1, len(records)):.6f}")
print(guard.summary())
for r in records:
    if r["errors"]:
        print(f"first failure: {r['id']}")
        for err in r["errors"]:
            print(f"  {err}")
        break
else:
    print("no schema failures observed in this run")

#%% md
## What a PoC still needs

A PoC still needs analyst-labelled evaluation, adversarial prompt-injection tests, drift monitoring, queue-owner sign-off, and a human review rule for high-risk or low-confidence cases.

Schema-pass rate is necessary. It is not sufficient.

## Why this is a loop, not the Batch API

Anthropic's Message Batches API (asynchronous, discounted) is not available for Claude on Microsoft Foundry. A bounded synchronous loop with a budget guard, as above, is the Foundry pattern; for large volumes, spread the work over time within your RPM, ITPM and OTPM quota.

## What this notebook did not cover

It did not prove factual accuracy, fairness, model drift resistance or regulatory suitability.

## Primary sources

- Anthropic tool use documentation - tool_choice and tool_use.input
- Anthropic pricing and Microsoft Foundry CCU billing - token cost basis; customer-specific discounts, currency and tax are excluded
- Microsoft Foundry quota documentation - deployment RPM, ITPM and OTPM limits
- Anthropic documentation for Claude in Microsoft Foundry - feature availability (Message Batches not available)
- config/compatibility.yaml - structured output status
