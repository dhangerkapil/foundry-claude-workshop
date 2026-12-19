#%% md
# 33 - Sessions, plugins and subagents

**Duration** 30 minutes | **Tier** Core | **Path** Claude Agent SDK sessions on Microsoft Foundry

## What you will learn

1. Sessions can be resumed and forked through SDK options; in native Foundry mode the runtime refreshes its Entra token, so a long session does not need a re-minted credential.
2. Subagents are separate agent definitions with their own instructions and tool limits.
3. Plugins are local filesystem paths; the SDK passes them to Claude Code with `--plugin-dir`.
4. `setting_sources=[]` prevents inheriting user/project/local settings; filesystem skills are loaded with the `skills` option when you choose to allow them.

## Example scenario

A bank analyst wants to resume a synthetic case-review session and fork an alternate path without giving broad tools to every helper.

REJECTED: using subagents for every helper function, because extra agents add cost and context overhead.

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
from fsi_workshop.agent_sdk_demos import find_claude_cli, sessions_demo
cli = find_claude_cli()
print("Claude Code CLI:", cli or "NOT FOUND")
if cli is None:
    raise RuntimeError(
        "Claude Code CLI is missing. Reinstall with "
        '`pip install -e ".[notebooks,agent-sdk]"`, restart the kernel, and re-run.'
    )

#%% md
## Read the SDK code before you run it

The session, subagent, plugin and filesystem-skill options are constructed in
the function below. Read them before executing the bounded live call.

#%% code
print(inspect.getsource(sessions_demo))

#%% code
result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "sessions"], cwd=REPO_ROOT, text=True, capture_output=True, timeout=240)
print(result.stdout)
if result.returncode != 0:
    print(result.stderr[-2000:])
    raise RuntimeError("Agent SDK sessions demo failed")
data = json.loads(result.stdout)
print("answer:", data["answer"])
print("session_id:", data["session_id"])
print("total_cost_usd:", data["total_cost_usd"])
print("subagents:", data["subagents"])
print("filesystem SKILL.md:", data["filesystem_skill"])
print("skills option:", data["skills_option"])
print("setting_sources:", data["setting_sources"])
print("plugin path:", data["plugin_path"])
print("prepared resume:", data["resume"])
print("prepared fork_session:", data["fork_session"])

#%% md
## What this notebook did not cover

This lab creates a real filesystem `SKILL.md`, passes it explicitly through the
`skills` option, and sets `setting_sources=["project"]` so only the prepared
project settings are loaded. It does not inherit user or local settings. It did
not execute a subagent handoff or a forked second call in the reference run, to
keep the lab budget controlled. It constructed the real `AgentDefinition`,
plugin config, and resume/fork options.

## Primary sources

- Claude Agent SDK Python reference - session resume and fork options
- Claude Agent SDK subagents documentation - `AgentDefinition`
- Claude Agent SDK plugins documentation - local plugin paths
- `config/compatibility.yaml` rows `agent-sdk-session-resume-fork`, `agent-sdk-subagents`, `agent-sdk-plugins`
