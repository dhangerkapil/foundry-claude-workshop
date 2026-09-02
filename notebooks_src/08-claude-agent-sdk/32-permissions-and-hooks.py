#%% md
# 32 - Permissions, hooks and sandbox boundaries

**Duration** 35 minutes | **Tier** Core | **Path** Claude Agent SDK governance on Microsoft Foundry

## What you will learn

1. `can_use_tool`, permission modes, PreToolUse and PostToolUse form runtime governance.
2. `cwd`, `add_dirs` and sandbox settings bound the local runtime context, but are not an OS security boundary.
3. The Claude Code text editor surface appears as Read/Edit/Write; the Anthropic API text-editor tool is `str_replace_based_edit_tool` with `str_replace` and `insert` commands.

## Example scenario

A bank wants an agent PoC to read a prepared synthetic case file while keeping writes and shell commands outside the happy path.

REJECTED: using `bypassPermissions`, because governance teams reject that pattern.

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
from fsi_workshop.agent_sdk_demos import find_claude_cli, permissions_demo
cli = find_claude_cli()
print("Claude Code CLI:", cli or "NOT FOUND")
if cli is None:
    raise RuntimeError(
        "Claude Code CLI is missing. Reinstall with "
        '`pip install -e ".[notebooks,agent-sdk]"`, restart the kernel, and re-run.'
    )

#%% md
## Read the SDK code before you run it

The policy callback and hooks are the lesson. Print the implementation before
the subprocess runs it so the permission boundary remains visible.

#%% code
print(inspect.getsource(permissions_demo))

#%% code
result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "permissions"], cwd=REPO_ROOT, text=True, capture_output=True, timeout=240)
print(result.stdout)
if result.returncode != 0:
    print(result.stderr[-2000:])
    raise RuntimeError("Agent SDK permissions demo failed")
data = json.loads(result.stdout)
print("answer:", data["answer"])
print("total_cost_usd:", data["total_cost_usd"])
print("audit event count:", len(data["audit"]))
print("cwd:", data["cwd"])
print("add_dirs:", data["add_dirs"])
print("permission mode exercised:", data["permission_mode"])
print("tools configured as disallowed:", data["configured_disallowed_tools"])
print("denied callback exercised for:", data["denied_tools_exercised"])
print(
    "Other SDK modes exist, but this notebook does not claim to exercise them. "
    "bypassPermissions remains explicitly rejected for this PoC."
)
print("sandbox note: cwd/add_dirs constrain local runtime context; they do not replace OS, container or IAM isolation.")

#%% md
## What this notebook did not cover

Durable approval records. notebook 24 covers maker-checker approval. This notebook covered `agent-sdk-permissions`, `agent-sdk-permission-modes`, `agent-sdk-hooks`, `agent-sdk-sandboxing-boundaries`, and `text-editor-tool` terminology.

## Primary sources

- Claude Agent SDK permissions documentation - modes and `can_use_tool`
- Claude Agent SDK hooks documentation - PreToolUse and PostToolUse
- Claude Agent SDK Python reference - `cwd`, `add_dirs`, `sandbox`
- Anthropic text editor tool reference - `str_replace_based_edit_tool`
