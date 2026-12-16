#%% md
# 22 - Client-side tools for card-fraud alert triage

**Duration** 25 minutes | **Tier** Core | **Path** Direct Anthropic SDK tool use on Microsoft Foundry

## What you will learn

1. How `tool_use` and `tool_result` blocks form the raw protocol.
2. That tools execute in your client, not inside the model.
3. Why a max-turn ceiling is required even for read-only tools.
4. How tool search loads deferred tool definitions only when Claude needs them.

## Example scenario

You triage synthetic card-fraud alerts for a bank. No real customers, cards or transactions are used.

REJECTED: starting with a framework abstraction, because learners need to see the protocol before hiding it.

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
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.clients import workshop_client
from fsi_workshop.data import load_dataset
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off

alerts = load_dataset("fraud_alerts")
print(f"loaded {len(alerts)} synthetic fraud alerts")
print(json.dumps(alerts[0], indent=2)[:800])

LIVE = False
try:
    client, model, cfg = workshop_client("small")
    LIVE = True
    print(f"deployment: {model.deployment}")
except Exception as exc:
    print(f"LIVE CALLS SKIPPED: {type(exc).__name__}: {str(exc)[:300]}")

#%% md
## 1. Tool definitions

Both tools are read-only lookups over `load_dataset("fraud_alerts")`.

#%% code
TOOLS = [
    {"name":"get_alert","description":"Return one synthetic fraud alert by alert_id.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
    {"name":"get_card_profile","description":"Return card and cardholder details for alert_id.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
]

def get_alert(alert_id: str):
    return next((r for r in alerts if r["alert_id"] == alert_id), {"error":"not_found","alert_id":alert_id})

def get_card_profile(alert_id: str):
    r = get_alert(alert_id)
    return r if "error" in r else {"alert_id":alert_id,"card":r["card"],"cardholder":r["cardholder"]}

REGISTRY = {"get_alert": get_alert, "get_card_profile": get_card_profile}
print("tools:", ", ".join(t["name"] for t in TOOLS))

#%% md
## 2. Execute the loop

Print the whole turn structure. Stop when `stop_reason` is no longer `tool_use`.

#%% code
def dump_message(label, msg):
    print(f"\n--- {label} stop_reason={msg.stop_reason} ---")
    for i, b in enumerate(msg.content):
        if b.type == "text": print(f"[{i}] text {b.text[:500]}")
        elif b.type == "tool_use": print(f"[{i}] tool_use id={b.id} name={b.name} input={b.input}")
        else: print(f"[{i}] type={b.type}")

if not LIVE:
    print("Skipped because the Foundry client is unavailable.")
else:
    guard = BudgetGuard(max_usd=0.08, max_requests=5, max_turns=5, label="nb22")
    # Thinking off where the model allows it, and room for whatever thinking remains:
    # an adaptive thinking block would otherwise spend the answer's output cap.
    MAX_OUT = output_cap(model, 500)
    messages = [{"role":"user","content":f"Triage {alerts[0]['alert_id']}. Use tools first. Return concise JSON."}]
    for turn in range(5):
        guard.check_turn(turn)
        counted = client.messages.count_tokens(model=model.deployment, messages=messages, tools=TOOLS).input_tokens
        guard.check_before_request(model, counted, MAX_OUT)
        with timed() as t:
            msg = client.messages.create(model=model.deployment, max_tokens=MAX_OUT, messages=messages, tools=TOOLS,
                                         **thinking_off(model))
        guard.record(model, msg.usage)
        dump_message(f"assistant turn {turn + 1} | {t['ms']:.0f} ms", msg)
        messages.append({"role":"assistant","content":msg.content})
        if msg.stop_reason != "tool_use": break
        results = []
        for b in [x for x in msg.content if x.type == "tool_use"]:
            result = REGISTRY[b.name](**b.input)
            block = {"type":"tool_result","tool_use_id":b.id,"content":json.dumps(result)}
            print("tool_result", block)
            results.append(block)
        messages.append({"role":"user","content":results})
    print(guard.summary())

#%% md
## 3. Tool search: load tool definitions on demand

With many tools, sending every definition on every turn costs input tokens and hurts tool selection. Mark rarely used tools with `defer_loading: true` and add a server-side tool search tool; Claude searches the catalog and only the matching definitions are loaded. Azure-hosted Claude deployments on Foundry accept `tool_search_tool_regex_20251119` and `tool_search_tool_bm25_20251119` (`config/compatibility.yaml`, row `tool-search`). The search runs on the API side; the matched tool still executes in your client.

This cell makes one call and prints the block types. Expect a `server_tool_use` block for the search, its result block, then a client `tool_use` for the deferred tool.

#%% code
if not LIVE:
    print("Skipped because the Foundry client is unavailable.")
else:
    import anthropic
    DEFERRED = [dict(t, defer_loading=True) for t in TOOLS] + [
        {"name": f"legacy_report_{i:02d}", "description": f"Synthetic placeholder report {i:02d} for branch operations; unrelated to fraud.",
         "input_schema": {"type": "object", "properties": {"branch": {"type": "string"}}, "required": ["branch"]}, "defer_loading": True}
        for i in range(8)
    ]
    SEARCH_TOOLS = [{"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"}] + DEFERRED
    ts_guard = BudgetGuard(max_usd=0.03, max_requests=1, max_turns=1, label="nb22-tool-search")
    TS_MAX_OUT = output_cap(model, 400)
    ts_messages = [{"role": "user", "content": f"Look up fraud alert {alerts[0]['alert_id']}. Find the right tool first."}]
    try:
        ts_guard.check_before_request(model, 3000, TS_MAX_OUT)
        ts_msg = client.messages.create(model=model.deployment, max_tokens=TS_MAX_OUT, messages=ts_messages,
                                        tools=SEARCH_TOOLS, **thinking_off(model))
        ts_guard.record(model, ts_msg.usage)
        print("stop_reason:", ts_msg.stop_reason, "| input_tokens:", ts_msg.usage.input_tokens)
        for i, b in enumerate(ts_msg.content):
            detail = getattr(b, "name", "") or (b.text[:200] if b.type == "text" else "")
            print(f"[{i}] {b.type} {detail}")
        loaded = [b.name for b in ts_msg.content if b.type == "tool_use"]
        print("PASS: deferred tool selected after search" if set(loaded) & {"get_alert", "get_card_profile"} else "CHECK: no deferred fraud tool was called in this turn")
    except anthropic.BadRequestError as exc:
        print(f"FAIL: tool search rejected by this deployment: {str(exc)[:400]}")
    print(ts_guard.summary())

#%% md
## What this notebook did not cover

State-changing fraud actions, parallel tool choice, and external service retries. Asynchronous (client-managed) tools are introduced in notebook 25.

## Primary sources

- Anthropic Messages API reference - tool use and `tool_result`
- Anthropic documentation - tool search tool (`defer_loading`)
- Microsoft Foundry documentation - Claude deployments on Foundry
- `config/compatibility.yaml` - workshop compatibility matrix
