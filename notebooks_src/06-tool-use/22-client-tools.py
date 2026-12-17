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

With many tools, sending every definition on every turn costs input tokens and can make selection harder. Mark rarely used tools with `defer_loading: true` so Claude can search the catalog and load matching definitions on demand. The [compatibility matrix](../config/compatibility.yaml) lists regex and BM25 search. Here we use regex. The service searches the catalog. Your client decides whether to run the selected lookup.

One request can trigger several sampling passes, each of which can bill the input again. The $0.03 guard and validation ledger assume **at most 10 passes**. They budget for ten copies of the full input plus one output cap. The SDK has no field to enforce this assumption. If the receipt reports more than 10 passes, record the overrun and stop.

Look for `server_tool_use`, `tool_search_tool_result` and then a client `tool_use`. This cell stops at selection, before executing the lookup.

#%% code
if not LIVE:
    print("Skipped because the Foundry client is unavailable.")
else:
    import anthropic
    from fsi_workshop.budget import BudgetExceeded
    from fsi_workshop.validation_budget import bounded_tool_passes, message_usage_rows, text_input_estimate

    DEFERRED = [dict(t, defer_loading=True) for t in TOOLS] + [
        {"name": f"legacy_report_{i:02d}", "description": f"Synthetic placeholder report {i:02d} for branch operations; unrelated to fraud.",
         "input_schema": {"type": "object", "properties": {"branch": {"type": "string"}}, "required": ["branch"]}, "defer_loading": True}
        for i in range(8)
    ]
    SEARCH_TOOLS = [{"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"}] + DEFERRED
    ts_guard = BudgetGuard(max_usd=0.03, max_requests=1, max_turns=1, label="nb22-tool-search")
    ts_request = dict(model=model.deployment, max_tokens=output_cap(model, 400), tools=SEARCH_TOOLS,
                      messages=[{"role": "user", "content": f"Look up fraud alert {alerts[0]['alert_id']}. Find the right tool first."}],
                      **thinking_off(model))
    reserved_passes = bounded_tool_passes(SEARCH_TOOLS)
    projected_input = reserved_passes * text_input_estimate(ts_request)
    ts_guard.check_before_request(model, projected_input, ts_request["max_tokens"])
    try:
        ts_msg = client.with_options(max_retries=0).messages.create(**ts_request)
    except BudgetExceeded as exc:
        # During validation the ledger can record an overrun before create returns.
        print(f"STOP: {exc}")
        raise
    except anthropic.BadRequestError as exc:
        print(f"FAIL: tool search rejected by this deployment: {str(exc)[:400]}")
        raise
    ts_usage = ts_msg.usage.model_dump()
    iterations = ts_usage.get("iterations") or []
    print("stop_reason:", ts_msg.stop_reason, "| sampling passes:", len(iterations) or "not reported")
    for i, block in enumerate(ts_msg.content):
        print(f"[{i}] {block.type}", getattr(block, "name", ""))
    if len(iterations) > reserved_passes:
        print(f"STOP: recorded {len(iterations)} sampling passes, reserved {reserved_passes}.")
        raise BudgetExceeded("more sampling passes than reserved; stop and record")

    # One request slot, even when multiple passes contribute to its cost.
    first, *remaining = message_usage_rows(ts_usage)
    ts_guard.record(model, first)
    for usage_row in remaining:
        ts_guard.record_usage(model, usage_row)
    loaded = {b.name for b in ts_msg.content if b.type == "tool_use"}
    if loaded & {"get_alert", "get_card_profile"}:
        print("PASS: deferred tool selected after search")
    else:
        print("CHECK: no deferred fraud tool was called in this turn")
    print(ts_guard.summary())

#%% md
## What this notebook did not cover

State-changing fraud actions, parallel tool choice, and external service retries. Asynchronous (client-managed) tools are introduced in notebook 25.

## Primary sources

- Anthropic Messages API reference - tool use and `tool_result`
- Anthropic documentation - tool search tool (`defer_loading`)
- Microsoft Foundry documentation - Claude deployments on Foundry
- `config/compatibility.yaml` - workshop compatibility matrix
