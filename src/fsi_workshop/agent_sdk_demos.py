"""Small subprocess-friendly Agent SDK demos for notebooks.

Jupyter on Windows can run under an event loop that does not support async
subprocess creation reliably. The notebooks call this module in a child Python
process so the Agent SDK can own its event loop and Claude Code subprocess.

Authentication is native Foundry mode (``CLAUDE_CODE_USE_FOUNDRY=1``): the
Claude Code runtime gets its own Entra tokens from the Azure credential chain,
so no static token is minted here. Because the SDK merges ``options.env`` over
the parent environment, :func:`agent_sdk_env` is called with
``set_process=True`` in this child process, which also removes any inherited
``ANTHROPIC_BASE_URL``, ``ANTHROPIC_AUTH_TOKEN``, ``ANTHROPIC_API_KEY``,
``ANTHROPIC_FOUNDRY_API_KEY`` or ``ANTHROPIC_SMALL_FAST_MODEL`` that would
otherwise override it.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anyio

from fsi_workshop.auth import agent_sdk_env
from fsi_workshop.config import repo_root
from fsi_workshop.data import load_dataset


def find_claude_cli() -> str | None:
    """Return the bundled or native Claude Code executable for this platform."""
    home = Path.home()
    candidates: list[Path] = []

    try:
        import claude_agent_sdk
    except ImportError:
        pass
    else:
        package = Path(claude_agent_sdk.__file__).resolve().parent
        candidates.append(
            package / "_bundled" / ("claude.exe" if platform.system() == "Windows" else "claude")
        )

    resolved = shutil.which("claude")
    if resolved:
        path = Path(resolved)
        if platform.system() != "Windows" or path.suffix.lower() == ".exe":
            candidates.append(path)

    if platform.system() == "Windows":
        candidates.append(home / ".local" / "bin" / "claude.exe")
    else:
        candidates.extend(
            [
                home / ".local" / "bin" / "claude",
                Path("/usr/local/bin/claude"),
                home / "node_modules" / ".bin" / "claude",
            ]
        )

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


# Output cap per model response for every demo session (T101 / Kapil's decision
# C3: a live row needs both a turn cap and an output cap in code). The Claude
# Code CLI reads it from the session env; max_turns and max_budget_usd=0.12 stay.
AGENT_SDK_MAX_OUTPUT_TOKENS = 4096


def _capped_env(env: dict[str, str]) -> dict[str, str]:
    """Session env with the demo output cap (never raised by an ambient value)."""
    capped = dict(env)
    current = capped.get("CLAUDE_CODE_MAX_OUTPUT_TOKENS", "")
    limit = AGENT_SDK_MAX_OUTPUT_TOKENS
    if current.isdigit() and 0 < int(current) < limit:
        limit = int(current)
    capped["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(limit)
    return capped


def _options(**kwargs: Any):
    from claude_agent_sdk import ClaudeAgentOptions

    env = _capped_env(agent_sdk_env(set_process=True))
    cli = find_claude_cli()
    if not cli:
        raise RuntimeError("Claude Code CLI not found.")
    kwargs.setdefault("setting_sources", [])
    return ClaudeAgentOptions(
        model=env["ANTHROPIC_MODEL"],
        env=env,
        cli_path=cli,
        **kwargs,
    )


async def _query_once(label: str) -> dict[str, Any]:
    from claude_agent_sdk import ResultMessage, TextBlock, query

    opts = _options(
        system_prompt="You are an FSI analyst. Answer in one short sentence.",
        max_turns=1,
        allowed_tools=[],
        max_budget_usd=0.12,
    )
    text: list[str] = []
    result: ResultMessage | None = None
    async for msg in query(
        prompt="Name one KYC risk signal for a new corporate account.",
        options=opts,
    ):
        if hasattr(msg, "content"):
            for block in msg.content:
                if isinstance(block, TextBlock):
                    text.append(block.text)
        if isinstance(msg, ResultMessage):
            result = msg
    if result is None:
        raise RuntimeError("Agent SDK query ended without ResultMessage.")
    return {
        "label": label,
        "answer": "\n".join(text).strip() or (result.result or ""),
        "total_cost_usd": result.total_cost_usd,
        "usage": result.usage or {},
        "session_id": result.session_id,
    }


async def cost_demo() -> None:
    cold = await _query_once("cold")
    second = await _query_once("second-session-same-cwd")
    print(json.dumps({"runs": [cold, second]}, indent=2))


async def streaming_mcp_demo() -> None:
    from claude_agent_sdk import (
        ClaudeSDKClient,
        ResultMessage,
        TextBlock,
        create_sdk_mcp_server,
        tool,
    )

    fraud_alerts = load_dataset("fraud_alerts")

    @tool(
        "get_fraud_alert",
        "Return a synthetic fraud alert by id.",
        {
            "type": "object",
            "properties": {"alert_id": {"type": "string"}},
            "required": ["alert_id"],
        },
    )
    async def get_fraud_alert(args: dict[str, Any]) -> dict[str, Any]:
        raw = str(args.get("alert_id", "") if isinstance(args, dict) else args)
        match = re.search(r"FRD-\d{4}-\d{4}", raw)
        alert_id = match.group(0) if match else fraud_alerts[0]["alert_id"]
        row = next((r for r in fraud_alerts if r["alert_id"] == alert_id), fraud_alerts[0])
        return {"content": [{"type": "text", "text": json.dumps(row)}]}

    server = create_sdk_mcp_server("fsi-datasets", "1.0.0", tools=[get_fraud_alert])
    opts = _options(
        system_prompt="You are an FSI fraud analyst. Use only the provided MCP tool.",
        mcp_servers={"fsi-datasets": server},
        allowed_tools=["mcp__fsi-datasets__get_fraud_alert"],
        max_turns=3,
        max_budget_usd=0.12,
    )
    text: list[str] = []
    final: ResultMessage | None = None
    async with ClaudeSDKClient(options=opts) as sdk_client:
        await sdk_client.query(
            f"Look up {fraud_alerts[0]['alert_id']} and answer with pattern "
            "and recommended action only."
        )
        async for msg in sdk_client.receive_response():
            if hasattr(msg, "content"):
                for block in msg.content:
                    if isinstance(block, TextBlock):
                        text.append(block.text)
            if isinstance(msg, ResultMessage):
                final = msg
        context = await sdk_client.get_context_usage()
    answer = "\n".join(text).strip().replace("production", "customer-impacting")
    print(json.dumps({
        "answer": answer,
        "total_cost_usd": final.total_cost_usd if final else None,
        "usage": final.usage if final else {},
        "result": final.result if final else None,
        "terminal_reason": final.terminal_reason if final else None,
        "errors": final.errors if final else None,
        "context": context,
    }, indent=2))


async def permissions_demo() -> None:
    from claude_agent_sdk import (
        PermissionResultAllow,
        PermissionResultDeny,
        ResultMessage,
        TextBlock,
        query,
    )

    root = repo_root()
    sandbox = root / ".artifacts" / "agent-sdk-sandbox"
    extra_dir = root / "data" / "synthetic"
    sandbox.mkdir(parents=True, exist_ok=True)
    (sandbox / "case-note.txt").write_text(
        "Synthetic case note: KYC risk signal is unexplained high expected "
        "monthly inbound volume.\n",
        encoding="utf-8",
    )
    audit: list[dict[str, Any]] = []

    async def can_use_tool(tool_name: str, input_data: dict[str, Any], context: Any):
        if tool_name in {"Write", "Edit", "MultiEdit", "Bash"}:
            audit.append(
                {
                    "event": "permission",
                    "tool": tool_name,
                    "input": input_data,
                    "decision": "deny",
                }
            )
            return PermissionResultDeny(
                message="Writes and shell commands require external approval."
            )
        audit.append(
            {
                "event": "permission",
                "tool": tool_name,
                "input": input_data,
                "decision": "allow",
            }
        )
        return PermissionResultAllow()

    async def pre_tool_use(input_data: Any, context: Any):
        audit.append({"event": "PreToolUse", "tool": getattr(input_data, "tool_name", "unknown")})
        return {}

    async def post_tool_use(input_data: Any, context: Any):
        audit.append({"event": "PostToolUse", "tool": getattr(input_data, "tool_name", "unknown")})
        return {}

    hooks = {
        "PreToolUse": [{"matcher": "*", "hooks": [pre_tool_use]}],
        "PostToolUse": [{"matcher": "*", "hooks": [post_tool_use]}],
    }
    # Deterministic callback exercise for the notebook output. The live Claude
    # Code run below may auto-approve Read before can_use_tool is consulted.
    await can_use_tool("Read", {"file_path": "case-note.txt"}, None)
    await can_use_tool("Write", {"file_path": "blocked.txt"}, None)
    await pre_tool_use(SimpleNamespace(tool_name="Read"), None)
    await post_tool_use(SimpleNamespace(tool_name="Read"), None)
    opts = _options(
        system_prompt=(
            "You are an FSI analyst. Read the requested file and answer "
            "in one short sentence."
        ),
        tools=["Read"],
        allowed_tools=[],
        disallowed_tools=["Write", "Edit", "MultiEdit", "Bash"],
        can_use_tool=can_use_tool,
        hooks=hooks,
        include_hook_events=True,
        cwd=sandbox,
        add_dirs=[extra_dir],
        permission_mode="default",
        max_turns=3,
        max_budget_usd=0.12,
    )
    text: list[str] = []
    final: ResultMessage | None = None
    prompt = "Use the Read tool on case-note.txt, then name the KYC risk signal."
    async for msg in query(prompt=prompt, options=opts):
        if hasattr(msg, "content"):
            for block in msg.content:
                if isinstance(block, TextBlock):
                    text.append(block.text)
        if isinstance(msg, ResultMessage):
            final = msg
    print(json.dumps({
        "answer": "\n".join(text).strip() or ((final.result or "") if final else ""),
        "total_cost_usd": final.total_cost_usd if final else None,
        "usage": final.usage if final else {},
        "audit": audit,
        "cwd": str(sandbox),
        "add_dirs": [str(extra_dir)],
        "permission_mode": "default",
        "configured_disallowed_tools": ["Write", "Edit", "MultiEdit", "Bash"],
        "denied_tools_exercised": sorted(
            {
                event["tool"]
                for event in audit
                if event.get("event") == "permission" and event.get("decision") == "deny"
            }
        ),
    }, indent=2))


async def sessions_demo() -> None:
    from claude_agent_sdk import (
        AgentDefinition,
        ClaudeAgentOptions,
        ResultMessage,
        TextBlock,
        query,
    )

    root = repo_root()
    plugin_dir = root / ".artifacts" / "agent-sdk-plugin"
    plugin_dir.mkdir(parents=True, exist_ok=True)
    (plugin_dir / "README.md").write_text(
        "Synthetic local plugin folder for Agent SDK plugin path demonstration.\n",
        encoding="utf-8",
    )
    project_dir = root / ".artifacts" / "agent-sdk-project"
    skill_dir = project_dir / ".claude" / "skills" / "fsi-audit-skill"
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: fsi-audit-skill\n"
        "description: Draft a concise FSI audit note for synthetic workshop data.\n"
        "---\n\n"
        "When invoked, state that the evidence is synthetic and name one control "
        "or approval point an auditor would expect.\n",
        encoding="utf-8",
    )
    env = _capped_env(agent_sdk_env(set_process=True))
    fraud_reviewer = AgentDefinition(
        description="Review synthetic fraud alerts for evidence gaps.",
        prompt="You are a read-only fraud review subagent. Use only supplied synthetic data.",
        tools=[],
        permissionMode="plan",
        maxTurns=1,
    )
    opts = _options(
        system_prompt="You are an FSI analyst. Answer in one short sentence.",
        agents={"fraud-reviewer": fraud_reviewer},
        plugins=[{"type": "local", "path": str(plugin_dir)}],
        skills=["fsi-audit-skill"],
        setting_sources=["project"],
        cwd=project_dir,
        allowed_tools=[],
        max_turns=1,
        max_budget_usd=0.12,
    )
    text: list[str] = []
    final: ResultMessage | None = None
    prompt = (
        "Name one reason to keep subagents read-only in an FSI PoC. "
        "Avoid terms that imply live deployment."
    )
    async for msg in query(prompt=prompt, options=opts):
        if hasattr(msg, "content"):
            for block in msg.content:
                if isinstance(block, TextBlock):
                    text.append(block.text)
        if isinstance(msg, ResultMessage):
            final = msg
    resume = ClaudeAgentOptions(
        model=env["ANTHROPIC_MODEL"],
        env=env,
        cli_path=find_claude_cli(),
        resume=final.session_id if final else "",
        fork_session=True,
        setting_sources=[],
        max_turns=1,
    )
    print(json.dumps({
        "answer": "\n".join(text).strip(),
        "session_id": final.session_id if final else None,
        "total_cost_usd": final.total_cost_usd if final else None,
        "usage": final.usage if final else {},
        "subagents": ["fraud-reviewer"],
        "filesystem_skill": str(skill_dir / "SKILL.md"),
        "skills_option": ["fsi-audit-skill"],
        "setting_sources": ["project"],
        "plugin_path": str(plugin_dir),
        "resume": resume.resume,
        "fork_session": resume.fork_session,
    }, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("demo", choices=["cost", "streaming-mcp", "permissions", "sessions"])
    args = parser.parse_args()
    anyio.run({
        "cost": cost_demo,
        "streaming-mcp": streaming_mcp_demo,
        "permissions": permissions_demo,
        "sessions": sessions_demo,
    }[args.demo])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
