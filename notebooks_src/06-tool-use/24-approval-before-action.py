#%% md
# 24 - Approval before action for fraud tools

**Duration** 30 minutes | **Tier** Core | **Path** Direct Anthropic SDK with app-layer approval on Microsoft Foundry

## What you will learn

1. Read-only tools can execute freely; state-changing tools must stop for approval.
2. A model that can block a customer's card without a human is not deployable at a bank.
3. Maker-checker and idempotency are enforced outside the model.

## Example scenario

A fraud assistant may recommend a card block, but a human checker approves it. All data is synthetic.

REJECTED: exposing a direct `block_card` tool, because that lets the model execute a customer-impacting action.

#%% code
import json, os, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None); os.environ.pop("ANTHROPIC_FOUNDRY_API_KEY", None)
print(f"repo root: {REPO_ROOT}")

#%% code
from fsi_workshop.approvals import ApprovalError, ApprovalLedger
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_dataset
from fsi_workshop.thinking import output_cap, thinking_off
alerts = load_dataset("fraud_alerts")
alert_id = alerts[0]["alert_id"]
ledger = ApprovalLedger()
TOOLS = [
 {"name":"read_alert","description":"Read one fraud alert.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
 {"name":"request_card_block","description":"Request approval to block a card. Does not block it.","input_schema":{"type":"object","properties":{"card_id":{"type":"string"},"reason":{"type":"string"}},"required":["card_id","reason"]}},
 {"name":"request_case","description":"Request approval to raise a fraud case. Does not create it.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"},"reason":{"type":"string"}},"required":["alert_id","reason"]}},
]
def read_alert(alert_id: str): return next((r for r in alerts if r["alert_id"] == alert_id), {"error":"not_found"})
def request_card_block(card_id: str, reason: str):
    req = ledger.request("block_card", {"card_id":card_id,"reason":reason}, requested_by="claude", justification=reason, risk="high")
    return {"status":"APPROVAL_REQUIRED","request_id":req.request_id,"idempotency_key":req.idempotency_key}
def request_case(alert_id: str, reason: str):
    req = ledger.request("raise_fraud_case", {"alert_id":alert_id,"reason":reason}, requested_by="claude", justification=reason, risk="medium")
    return {"status":"APPROVAL_REQUIRED","request_id":req.request_id,"idempotency_key":req.idempotency_key}
REGISTRY = {"read_alert":read_alert,"request_card_block":request_card_block,"request_case":request_case}
LIVE = False
try:
    client, model, cfg = workshop_client("small"); LIVE = True; print(f"deployment: {model.deployment}")
except Exception as exc:
    print(f"LIVE CALLS SKIPPED: {type(exc).__name__}: {str(exc)[:300]}")

#%% code
if not LIVE:
    print("Skipped live approval loop because the Foundry client is unavailable.")
else:
    guard = BudgetGuard(max_usd=0.08, max_requests=5, max_turns=5, label="nb24")
    # Room for parallel request_* tool calls plus a short note; thinking off where the
    # model allows it (an adaptive thinking block would otherwise eat this cap).
    MAX_OUT = output_cap(model, 1000)
    messages = [{"role":"user","content":f"Triage {alert_id}. Use read_alert. If action is needed, call request tools only."}]
    for turn in range(5):
        guard.check_turn(turn); guard.check_before_request(model, 900, MAX_OUT)
        msg = client.messages.create(model=model.deployment, max_tokens=MAX_OUT, messages=messages, tools=TOOLS,
                                     **thinking_off(model))
        guard.record(model, msg.usage)
        print(f"\nturn {turn+1} stop_reason={msg.stop_reason}")
        for b in msg.content:
            if b.type == "text":
                print(b.text[:500])
            elif b.type == "tool_use":
                print(f"tool_use {b.name} {b.input}")
            else:
                print(f"block type={b.type}")
        if msg.stop_reason == "max_tokens":
            # A truncated turn is not a decision: never execute or approve from it.
            raise RuntimeError(f"turn {turn+1} stopped at max_tokens={MAX_OUT}; the loop is incomplete")
        messages.append({"role":"assistant","content":msg.content})
        if msg.stop_reason != "tool_use": break
        results = []
        for b in [x for x in msg.content if x.type == "tool_use"]:
            result = REGISTRY[b.name](**b.input); print("tool_result", result)
            results.append({"type":"tool_result","tool_use_id":b.id,"content":json.dumps(result)})
        messages.append({"role":"user","content":results})
    print(guard.summary())

#%% md
## Approval and execution are separate

This cell runs without input. It demonstrates self-approval rejection, approval by a second identity, and idempotent execution.

#%% code
# This demonstration owns fresh local state so re-running the cell is safe.
# It does not discard a cloud action: ApprovalLedger is an in-memory PoC helper.
demo_ledger = ApprovalLedger()
r = read_alert(alert_id)
req = demo_ledger.request(
    "block_card",
    {"card_id": r["card"]["card_id"], "reason": "high score and card testing pattern"},
    requested_by="claude",
    justification="high score and card testing pattern",
    risk="high",
)
try:
    demo_ledger.approve(req.request_id, approver="claude", note="self approval attempt")
except ApprovalError as exc:
    print("PASS: self-approval rejected")
    print(str(exc))
demo_ledger.approve(req.request_id, approver="analyst-42", note="synthetic lab approval")
def block_card(card_id: str, reason: str): return {"card_id":card_id,"status":"blocked","reason":reason}
first = demo_ledger.execute(req.request_id, block_card)
dupe = demo_ledger.request("block_card", dict(req.arguments), requested_by="claude", justification="retry of same approved action", risk="high")
demo_ledger.approve(dupe.request_id, approver="analyst-42", note="retry approval")
second = demo_ledger.execute(dupe.request_id, block_card)
print("first execution:", first)
print("retry execution with same idempotency key:", second)
print("same result on retry:", first == second)
print(demo_ledger.audit_trail())

#%% md
## What this notebook did not cover

Durable approval storage, analyst identity proofing, or a real card processor. The memory tool (`memory_20250818`, available on Foundry) is the same pattern as this notebook: Claude asks for file operations under `/memories` and your application executes them. Treat memory writes as state changes: validate paths (no traversal outside the memory root), keep personal data out, and log every write for audit.

## Primary sources

- Anthropic Messages API reference - client tools
- Microsoft Foundry documentation - Claude deployments on Foundry
- `src/fsi_workshop/approvals.py` - maker-checker helper
