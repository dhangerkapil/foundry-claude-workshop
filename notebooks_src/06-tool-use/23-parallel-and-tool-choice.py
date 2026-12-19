#%% md
# 23 - Parallel tool use and tool choice for fraud triage

**Duration** 25 minutes | **Tier** Core | **Path** Direct Anthropic SDK tool controls on Microsoft Foundry

## What you will learn

1. Parallel tool use must be measured on the endpoint you run.
2. `tool_choice` can be `auto`, `any`, or a specific tool.
3. A specific tool choice should be measured too; this endpoint can still return additional independent tool calls.

## Example scenario

A fraud analyst needs alert, cardholder and transaction context before deciding. The data is synthetic.

REJECTED: asserting parallel calls happen, because a bank capacity plan needs observed behaviour.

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
alerts = load_dataset("fraud_alerts")
alert_id = alerts[1]["alert_id"]
TOOLS = [
 {"name":"get_alert","description":"Return alert facts.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
 {"name":"get_cardholder","description":"Return cardholder facts.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
 {"name":"get_transaction","description":"Return transaction facts.","input_schema":{"type":"object","properties":{"alert_id":{"type":"string"}},"required":["alert_id"]}},
]
LIVE = False
try:
    client, model, cfg = workshop_client("small"); LIVE = True; print(f"deployment: {model.deployment}")
except Exception as exc:
    print(f"LIVE CALLS SKIPPED: {type(exc).__name__}: {str(exc)[:300]}")

#%% code
def observe(choice, label):
    prompt = f"For alert {alert_id}, gather alert, cardholder and transaction context. Request independent tools before answering."
    kwargs = {"model":model.deployment,"max_tokens":500,"messages":[{"role":"user","content":prompt}],"tools":TOOLS}
    if choice is not None: kwargs["tool_choice"] = choice
    guard.check_before_request(model, 800, 500)
    msg = client.messages.create(**kwargs)
    guard.record(model, msg.usage)
    uses = [b for b in msg.content if b.type == "tool_use"]
    print(f"\n{label}: stop_reason={msg.stop_reason} tool_use_blocks={len(uses)}")
    for b in uses: print(f"  {b.name} {b.input}")
    print("OBSERVED:", "parallel tool calls returned" if len(uses) > 1 else "no parallel tool calls in this run")

if not LIVE:
    print("Skipped because the Foundry client is unavailable.")
else:
    guard = BudgetGuard(max_usd=0.08, max_requests=3, max_turns=3, label="nb23")
    observe({"type":"auto"}, "tool_choice auto")
    observe({"type":"any"}, "tool_choice any")
    observe({"type":"tool","name":"get_alert"}, "tool_choice specific get_alert")
    print(guard.summary())

#%% md
## What this notebook did not cover

Server tools. Anthropic's web search tool runs on the API side; on Azure-hosted Claude deployments only `web_search_20250305` is accepted (no dynamic filtering), so check the version string before reusing Anthropic-hosted samples. A bank would normally keep web search off for fraud triage. Client-side execution of the returned tools; notebook 22 runs the full loop. In the executed reference run, the specific-tool request still returned extra tool calls, so do not treat it as an exclusivity guarantee without testing your endpoint.

## Primary sources

- Anthropic Messages API reference - `tool_choice`
- Microsoft Foundry documentation - Claude on Foundry
- `config/compatibility.yaml` - living compatibility matrix
