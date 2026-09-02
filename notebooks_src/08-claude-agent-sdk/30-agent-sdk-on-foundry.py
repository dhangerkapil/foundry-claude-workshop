#%% md
# 30 - Claude Agent SDK on Microsoft Foundry

**Duration** 30 minutes | **Tier** Core | **Path** Claude Agent SDK against Microsoft Foundry

## What you will learn

1. Agent SDK and Claude Code use `ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN`, not the Messages API `ANTHROPIC_FOUNDRY_*` variables.
2. `ANTHROPIC_SMALL_FAST_MODEL` must be pinned to a deployment that exists, because this tenant has no Haiku deployment and the harness defaults to a Haiku name. `agent_sdk_env()` pins it to `claude-opus-5`, the same deployment as `ANTHROPIC_MODEL`.
3. A cold Agent SDK session carries a large Claude Code harness cost.

## Example scenario

You are building a governed KYC analyst PoC. All prompts are synthetic.

REJECTED: using Agent SDK for every one-shot prompt, because the harness can cost roughly 100x the input tokens of a direct Messages API call.

#%% code
import inspect, json, os, shutil, subprocess, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None); os.environ.pop("ANTHROPIC_FOUNDRY_API_KEY", None)
print(f"repo root: {REPO_ROOT}")
try:
    import claude_agent_sdk as cas
    print("claude_agent_sdk version:", getattr(cas, "__version__", "unknown"))
except ImportError as exc:
    raise RuntimeError(
        "claude-agent-sdk is missing. Reinstall with "
        '`pip install -e ".[notebooks,agent-sdk]"`, restart the kernel, and re-run.'
    ) from exc
from fsi_workshop.agent_sdk_demos import cost_demo, find_claude_cli
cli = find_claude_cli()
print("Claude Code CLI:", cli or "NOT FOUND")
if cli is None:
    raise RuntimeError(
        "Claude Code CLI is missing. Reinstall with "
        '`pip install -e ".[notebooks,agent-sdk]"`, restart the kernel, and re-run.'
    )

#%% code
from fsi_workshop.auth import agent_sdk_env, redact_token
from fsi_workshop.clients import workshop_client
client, direct_model, cfg = workshop_client("small")
sdk_env = agent_sdk_env(set_process=False)
print("Messages API deployment:", direct_model.deployment)
print("Agent SDK ANTHROPIC_BASE_URL:", sdk_env["ANTHROPIC_BASE_URL"])
print("Agent SDK ANTHROPIC_AUTH_TOKEN:", redact_token(sdk_env["ANTHROPIC_AUTH_TOKEN"]))
print("Agent SDK ANTHROPIC_MODEL:", sdk_env["ANTHROPIC_MODEL"])
print("Agent SDK ANTHROPIC_SMALL_FAST_MODEL:", sdk_env["ANTHROPIC_SMALL_FAST_MODEL"])
print("Token lifetime: static string, about one hour. Re-run agent_sdk_env() to re-mint.")

#%% md
## Read the SDK code before you run it

The live call is isolated in an importable function so the headless notebook
runner can execute it reliably. Print that function now: the SDK API should not
be hidden behind a subprocess.

#%% code
print(inspect.getsource(cost_demo))

#%% md
## Prominent cost finding - the harness is expensive

The equivalent direct Messages API baseline from notebooks 02-05 is about 300 input tokens. The verified reference cold Agent SDK run reported 32,329 input-related tokens and $0.0799765. The Sonnet deployment has 20,000 TPM, so one cold Agent SDK session can exceed the entire per-minute budget.

Do not soften this: the agent harness is the right trade only when you need sessions, tools, permissions or subagents.

#%% code
result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "cost"], cwd=REPO_ROOT, text=True, capture_output=True, timeout=240)
print(result.stdout)
if result.returncode != 0:
    print(result.stderr[-2000:])
    raise RuntimeError("Agent SDK cost demo failed")
data = json.loads(result.stdout)
print("path | input_related_tokens | cache_read_input_tokens | total_cost_usd")
print("Messages API notebooks 02-05 baseline | ~300 | n/a | lower")
for run in data["runs"]:
    u = run["usage"]
    related = sum(int(u.get(k, 0) or 0) for k in ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"])
    print(f"Agent SDK {run['label']} | {related} | {u.get('cache_read_input_tokens', 0)} | {run['total_cost_usd']}")

#%% md
## What this notebook did not cover

Custom tools, permissions, hooks or session resume. It covered `agent-sdk-query-entry-point`, `agent-sdk-system-prompt-output-style`, and `agent-sdk-cost-usage-reporting`.

## Primary sources

- Claude Agent SDK Python reference - `query()`, `ClaudeAgentOptions`, usage and cost
- Claude Code documentation - Microsoft Foundry configuration
- `src/fsi_workshop/auth.py` - `agent_sdk_env()` helper
