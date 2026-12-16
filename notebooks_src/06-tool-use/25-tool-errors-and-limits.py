#%% md
# 25 - Tool errors and turn ceilings

**Duration** 25 minutes | **Tier** Core | **Path** Direct Anthropic SDK tool errors on Microsoft Foundry

## What you will learn

1. Tool exceptions should become `tool_result` blocks with `is_error`.
2. Empty, malformed and unknown-tool results need explicit handling.
3. A model can loop, so a max-turn ceiling is mandatory.

## Example scenario

A fraud-triage PoC calls downstream systems that can fail. The assistant must degrade safely, not invent certainty.

REJECTED: letting tool exceptions crash the notebook, because that skips the model-visible error path.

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
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.clients import workshop_client
TOOLS = [
 {"name":"raise_error","description":"Simulate a downstream exception.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
 {"name":"return_nothing","description":"Simulate no record found.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
 {"name":"return_malformed","description":"Simulate malformed data.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
 {"name":"legacy_card_system_lookup","description":"Declared but not implemented by this client.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
]
def raise_error(alert_id: str): raise RuntimeError(f"fraud service timeout for {alert_id}")
def return_nothing(alert_id: str): return None
def return_malformed(alert_id: str): return "{not valid json"
REGISTRY = {"raise_error":raise_error,"return_nothing":return_nothing,"return_malformed":return_malformed}
def dispatch(block):
    fn = REGISTRY.get(block.name)
    if fn is None:
        return {"type":"tool_result","tool_use_id":block.id,"is_error":True,"content":f"Error: tool {block.name!r} is declared but not implemented."}
    try:
        value = fn(**block.input)
        if value is None: return {"type":"tool_result","tool_use_id":block.id,"content":"NO_DATA: downstream returned no record."}
        return {"type":"tool_result","tool_use_id":block.id,"content":value if isinstance(value,str) else json.dumps(value)}
    except Exception as exc:
        return {"type":"tool_result","tool_use_id":block.id,"is_error":True,"content":f"{type(exc).__name__}: {exc}"}
LIVE = False
try:
    client, model, cfg = workshop_client("small"); LIVE = True; print(f"deployment: {model.deployment}")
except Exception as exc:
    print(f"LIVE CALLS SKIPPED: {type(exc).__name__}: {str(exc)[:300]}")

#%% code
if not LIVE:
    print("Skipped live error calls because the Foundry client is unavailable.")
else:
    guard = BudgetGuard(max_usd=0.08, max_requests=8, max_turns=8, label="nb25")
    for tool_name in ["raise_error","return_nothing","return_malformed","legacy_card_system_lookup"]:
        print(f"\n--- forcing {tool_name} ---")
        messages = [{"role":"user","content":"Call the selected diagnostic tool for FRD-2026-7000, then explain safe handling."}]
        guard.check_before_request(model, 800, 300)
        msg = client.messages.create(model=model.deployment, max_tokens=300, messages=messages, tools=TOOLS, tool_choice={"type":"tool","name":tool_name})
        guard.record(model, msg.usage)
        print("stop_reason:", msg.stop_reason)
        results = [dispatch(b) for b in msg.content if b.type == "tool_use"]
        for r in results: print(r)
    print(guard.summary())

#%% code
ceiling = BudgetGuard(max_usd=0.08, max_requests=10, max_turns=3, label="nb25-ceiling")
for turn in range(5):
    try:
        ceiling.check_turn(turn)
        print(f"turn {turn} allowed")
    except BudgetExceeded as exc:
        print("PASS: ceiling stopped the loop")
        print(str(exc))
        break
print(ceiling.summary())

#%% md
## What this notebook did not cover

Retries, circuit breakers, and service-level objectives for a real fraud platform. Asynchronous tools let a slow downstream call (a sanctions rescreen, a case-system lookup) return later instead of blocking the turn; they are documented for both hosting types but their request shape was not probed for this release, so this notebook keeps the synchronous loop and the same error rules apply when an async result fails.

## Primary sources

- Anthropic Messages API reference - `tool_result` and `is_error`
- Microsoft Foundry documentation - Claude Messages API on Foundry
- `src/fsi_workshop/budget.py` - workshop ceilings
