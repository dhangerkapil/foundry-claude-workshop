#%% md
# 30 - Claude Agent SDK on Microsoft Foundry

**Duration** 30 minutes | **Tier** Core | **Path** Claude Agent SDK against Microsoft Foundry

## What you will learn

1. The Agent SDK (through its bundled Claude Code runtime) has a native Foundry mode: `CLAUDE_CODE_USE_FOUNDRY=1` plus `ANTHROPIC_FOUNDRY_RESOURCE` (or `ANTHROPIC_FOUNDRY_BASE_URL`, never both). It signs in through the Azure credential chain and refreshes tokens itself, so there is no static `ANTHROPIC_AUTH_TOKEN` to expire.
2. `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL` and `ANTHROPIC_DEFAULT_HAIKU_MODEL` pin the harness's model aliases to deployment names that exist; `agent_sdk_env()` resolves them from the `opus`, `sonnet` and `small` roles (Claude Opus, Sonnet and Haiku 5.5).
3. Authentication precedence: an `ANTHROPIC_API_KEY` or `ANTHROPIC_FOUNDRY_API_KEY` in the environment wins over Entra ID, so the workshop removes both before it starts.
4. A cold Agent SDK session carries a large Claude Code harness cost.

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
from fsi_workshop.auth import agent_sdk_env
from fsi_workshop.clients import workshop_client
client, direct_model, cfg = workshop_client("small")
sdk_env = agent_sdk_env(set_process=False)
print("Messages API deployment:", direct_model.deployment)
for name in sorted(sdk_env):
    value = sdk_env[name]
    shown = "<set>" if name in {"ANTHROPIC_FOUNDRY_RESOURCE", "ANTHROPIC_FOUNDRY_BASE_URL", "AZURE_CONFIG_DIR"} else value
    print(f"Agent SDK {name}: {shown}")
for legacy in ["ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_SMALL_FAST_MODEL"]:
    assert legacy not in sdk_env, legacy
print("Legacy gateway variables absent: PASS")
key_vars = [n for n in ("ANTHROPIC_API_KEY", "ANTHROPIC_FOUNDRY_API_KEY") if os.environ.get(n)]
print("API-key variables that would take precedence over Entra ID:", key_vars or "none (PASS)")
print("Token lifetime: refreshed by the runtime's Azure credential; nothing to re-mint.")

#%% md
## Read the SDK code before you run it

The live call is isolated in an importable function so the headless notebook
runner can execute it reliably. Print that function now: the SDK API should not
be hidden behind a subprocess.

#%% code
print(inspect.getsource(cost_demo))

#%% md
## Prominent cost finding - the harness is expensive

The equivalent direct Messages API baseline from notebooks 02-05 is about 300 input tokens. The verified reference cold Agent SDK run reported 32,329 input-related tokens and $0.0799765. The default pay-as-you-go quota for the 5.x models is 40,000 input tokens per minute (subscription-wide per model and version), so one cold Agent SDK session can use most of a minute's budget. The reference figures above were recorded on the Opus deployment before the 5.5 refresh (history); the live run in this release prints its own numbers below.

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
