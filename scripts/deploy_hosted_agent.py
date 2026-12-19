"""Deploy the workshop hosted agents to Microsoft Foundry.

    python scripts/deploy_hosted_agent.py                  # deploy both, wait, smoke test
    python scripts/deploy_hosted_agent.py --agent sdk      # just the Agent SDK one
    python scripts/deploy_hosted_agent.py --status         # read-only: what is deployed
    python scripts/deploy_hosted_agent.py --no-wait        # fire and forget

Two containers do the same example task at different layers:

    messages   raw Anthropic Messages API - you own the tool loop and the skill
               loading, and you can see every step
    sdk        the Claude Agent SDK - the harness owns the loop, skill discovery
               and tool permissions

Notebook 36 compares them. This is a slow script: `remote_build` means Foundry
pip-installs the requirements and builds a container image, which takes minutes.

Nothing here deletes anything - see docs/delivery/cleanup.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from azure.core.exceptions import HttpResponseError

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from fsi_workshop.foundry_agents import (  # noqa: E402
    activate_agent,
    agent_name,
    deploy_hosted_agent,
    hosted_agent_identity,
    project_client,
    run_hosted_agent,
    wait_for_hosted_agent,
)


@dataclass(frozen=True)
class Target:
    key: str
    suffix: str
    source: Path
    description: str


TARGETS: dict[str, Target] = {
    "messages": Target(
        key="messages",
        suffix="hosted-analyst",
        source=REPO / "src" / "hosted_agents" / "fsi-claude-hosted",
        description="FSI analyst - raw Anthropic Messages API loop with Agent Skills.",
    ),
    "sdk": Target(
        key="sdk",
        suffix="hosted-agent-sdk",
        source=REPO / "src" / "hosted_agents" / "fsi-claude-agent-sdk",
        description="FSI analyst - Claude Agent SDK harness with Agent Skills.",
    ),
}

SMOKE_PROMPT = (
    "Review customer CUS-8890 for suspicious activity and give me your decision."
)
# The surveillance skill mandates this output shape. Checking for it is the
# difference between "the container replied" and "the skill was actually used".
SKILL_MARKERS = ("CUSTOMER:", "BASELINE:", "REVIEWED:", "FINDINGS:", "DECISION:", "GAPS:")
# Phrases that only appear in the SKILL.md body, never in a finished analysis. If
# these come back, the skill text is being echoed into the reply rather than
# applied - which passes a naive marker check while being useless output.
LEAK_MARKERS = (
    "Test each pattern explicitly",
    "a clean negative is a finding",
    "Do not describe a",
)


def status() -> int:
    """Read-only view of both hosted agents."""
    rc = 0
    with project_client() as p:
        for target in TARGETS.values():
            name = agent_name(target.suffix)
            print(f"\n{name}  [{target.key}]")
            try:
                agent = p.agents.get(agent_name=name)
            except HttpResponseError as exc:
                if exc.status_code != 404:
                    raise
                print("  not deployed (HTTP 404)")
                rc = 1
                continue

            endpoint = getattr(agent, "agent_endpoint", None)
            selector = getattr(endpoint, "version_selector", None) if endpoint else None
            rules = getattr(selector, "version_selection_rules", None) or []
            if rules:
                for rule in rules:
                    print(
                        f"  traffic -> {getattr(rule, 'agent_version', '?')} "
                        f"at {getattr(rule, 'traffic_percentage', '?')}%"
                    )
            else:
                print("  traffic -> NONE. No version served; invokes will fail.")

            versions = list(p.agents.list_versions(agent_name=name))
            for version in versions:
                raw = getattr(version, "status", "")
                print(f"  version {version.version}: {getattr(raw, 'value', raw)}")
            if versions:
                ident = hosted_agent_identity(target.suffix, versions[0].version, client=p)
                print(f"  identity: {ident.get('principal_id', 'unknown')}")
    return rc


def deploy_one(
    target: Target,
    *,
    wait: bool,
    smoke: bool,
    client,
    rai_config=None,
    egress_policy=None,
) -> int:
    if not (target.source / "main.py").exists():
        print(f"no main.py in {target.source}", file=sys.stderr)
        return 1
    if not (target.source / "requirements.txt").exists():
        # remote_build fails without it, and the failure surfaces minutes later in
        # a build log rather than here. Catching it now saves a slow round trip.
        print(f"no requirements.txt in {target.source}", file=sys.stderr)
        return 1

    # Both layouts exist on purpose: the Messages API container loads skills
    # itself from skills/, the Agent SDK container needs them where the harness
    # looks, at .claude/skills/. Globbing both means a missing skill shows up here
    # rather than as a plausible-but-wrong answer after a slow deploy.
    skills = sorted(
        p.parent.name
        for p in [
            *target.source.glob("skills/*/SKILL.md"),
            *target.source.glob(".claude/skills/*/SKILL.md"),
        ]
    )
    print(f"\n=== {target.key}: {agent_name(target.suffix)} ===")
    print(f"source: {target.source.relative_to(REPO)}")
    print(f"skills: {', '.join(skills) or 'none'}")
    print("checking for an unchanged version; otherwise starting remote build ...")

    try:
        version = deploy_hosted_agent(
            target.suffix,
            target.source,
            model_role="sonnet",
            cpu="1",
            memory="2Gi",
            runtime="python_3_13",
            description=target.description,
            rai_config=rai_config,
            egress_policy=egress_policy,
            client=client,
        )
        print(f"created or reused version {version.version}")

        if not wait:
            print("--no-wait set. Check with --status, then rerun without --no-wait to pin traffic.")
            return 0

        print("waiting for the container build. Minutes, not seconds.")
        final = wait_for_hosted_agent(target.suffix, version.version, client=client)
        raw = getattr(final, "status", "")
        print(f"build status: {getattr(raw, 'value', raw)}")
        activate_agent(target.suffix, str(version.version), client=client)
        print(f"traffic pinned to version {version.version}")
    except Exception as exc:  # noqa: BLE001 - leave failed build unpromoted
        print(f"DEPLOY FAILED: {type(exc).__name__}: {str(exc)[:400]}", file=sys.stderr)
        return 2

    ident = hosted_agent_identity(target.suffix, version.version, client=client)
    print(f"identity: {ident.get('principal_id', 'unknown')}")
    print("  (needs Foundry User on the Foundry account behind the project endpoint)")

    if not smoke:
        return 0

    print(f"\nsmoke: {SMOKE_PROMPT}")
    print("-" * 70)
    try:
        answer = run_hosted_agent(target.suffix, SMOKE_PROMPT, client=client)
    except Exception as exc:  # noqa: BLE001
        print(f"INVOKE FAILED: {type(exc).__name__}: {str(exc)[:400]}")
        print("\nA bare 500 usually means the container crashed. Two common causes:")
        print("  - a missing async transport (aiohttp) for azure.identity.aio")
        print("  - the agent identity has no data-plane role on the AI resource")
        return 2
    print(answer[:2000])
    print("-" * 70)

    hit = [m for m in SKILL_MARKERS if m in answer]
    leaked = [m for m in LEAK_MARKERS if m in answer]
    ok = len(hit) >= 4 and not leaked
    print(f"skill markers: {len(hit)}/{len(SKILL_MARKERS)}")
    if leaked:
        print(f"SKILL TEXT LEAKED into the reply: {leaked}")
        print("  the skill body is being echoed, not applied - check which message")
        print("  types the response handler collects (tool results are UserMessage)")
    print(f"skill applied: {'YES' if ok else 'NO'}")
    return 0 if ok else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="read-only: show what is deployed")
    parser.add_argument("--agent", choices=[*TARGETS, "all"], default="all")
    parser.add_argument("--no-wait", action="store_true", help="do not wait for the build")
    parser.add_argument("--skip-smoke", action="store_true", help="deploy but do not invoke")
    parser.add_argument(
        "--rai-policy-name",
        help="attach an existing RAI policy by name (preview; does not create a policy)",
    )
    parser.add_argument(
        "--egress-policy",
        type=Path,
        help="JSON file with EgressPolicy credential_rules (preview; empty rules retain existing behavior)",
    )
    args = parser.parse_args()

    if args.status:
        return status()

    rai_config = None
    egress_policy = None
    if args.rai_policy_name is not None:
        from azure.ai.projects.models import RaiConfig

        policy_name = args.rai_policy_name.strip()
        if not policy_name:
            parser.error("--rai-policy-name must be nonempty")
        rai_config = RaiConfig(rai_policy_name=policy_name)
    if args.egress_policy is not None:
        from azure.ai.projects.models import EgressPolicy

        try:
            payload = json.loads(args.egress_policy.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or set(payload) - {"credential_rules"}:
                raise ValueError("expected an object containing only credential_rules")
            rules = payload.get("credential_rules", [])
            if not isinstance(rules, list) or not all(isinstance(rule, dict) for rule in rules):
                raise ValueError("credential_rules must be a list of rule objects")
            egress_policy = EgressPolicy(payload)
        except (OSError, ValueError, TypeError) as exc:
            parser.error(f"invalid --egress-policy: {exc}")

    chosen = list(TARGETS.values()) if args.agent == "all" else [TARGETS[args.agent]]
    rc = 0
    with project_client(allow_preview=rai_config is not None or egress_policy is not None) as client:
        for target in chosen:
            rc |= deploy_one(
                target,
                wait=not args.no_wait,
                smoke=not args.skip_smoke,
                client=client,
                rai_config=rai_config,
                egress_policy=egress_policy,
            )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
