#%% md
# 31 - Streaming client and in-process MCP tools

**Duration** 30 minutes | **Tier** Core | **Path** Claude Agent SDK MCP tools over Microsoft Foundry

## What you will learn

1. `ClaudeSDKClient` keeps a streaming session and uses `receive_response()`.
2. In-process MCP tools expose domain data without a subprocess.
3. `get_context_usage()` shows harness context and autocompact state.

## Example scenario

A banking analyst asks a read-only agent to inspect one synthetic fraud alert. No real customer data is used.

REJECTED: letting the agent browse the repository, because a specific read-only MCP tool is narrower and auditable.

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
from fsi_workshop.agent_sdk_demos import find_claude_cli, streaming_mcp_demo
cli = find_claude_cli()
print("Claude Code CLI:", cli or "NOT FOUND")
if cli is None:
    raise RuntimeError(
        "Claude Code CLI is missing. Reinstall with "
        '`pip install -e ".[notebooks,agent-sdk]"`, restart the kernel, and re-run.'
    )

#%% code
from fsi_workshop.auth import agent_sdk_env
from fsi_workshop.data import load_dataset
sdk_env = agent_sdk_env()
print("model:", sdk_env["ANTHROPIC_MODEL"])
print("fraud alerts:", len(load_dataset("fraud_alerts")))

#%% md
## Read the SDK code before you run it

This is the `ClaudeSDKClient` and in-process MCP implementation the next cell
executes. Read it here rather than treating the subprocess as a black box.

#%% code
print(inspect.getsource(streaming_mcp_demo))

#%% code
result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "streaming-mcp"], cwd=REPO_ROOT, text=True, capture_output=True, timeout=240)
print(result.stdout)
if result.returncode != 0:
    print(result.stderr[-2000:])
    raise RuntimeError("Agent SDK streaming MCP demo failed")
data = json.loads(result.stdout)
print("answer:", data["answer"])
print("total_cost_usd:", data["total_cost_usd"])
print("context totalTokens:", data["context"].get("totalTokens"))
print("context autoCompact:", data["context"].get("autoCompactEnabled"))
print("compaction/context-editing: SDK exposes context usage and autocompact state; this short run does not reach the 50,000-token compaction trigger and exposes no Messages API context-editing strategy option.")

#%% md
## What this notebook did not cover

External MCP servers or writes. It covered `agent-sdk-streaming-client`, `agent-sdk-in-process-mcp-tools`, `context-editing`, and `compaction` limits.

## Primary sources

- Claude Agent SDK Python reference - `ClaudeSDKClient`, `receive_response()`, `get_context_usage()`
- Claude Agent SDK MCP documentation - in-process MCP tools
- `config/compatibility.yaml` rows `agent-sdk-streaming-client`, `agent-sdk-in-process-mcp-tools`, `context-editing`, `compaction`
