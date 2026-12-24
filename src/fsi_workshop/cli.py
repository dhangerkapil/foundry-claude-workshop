"""Workshop CLI: preflight, config validation, live smoke, and data generation.

    python -m fsi_workshop.cli preflight
    python -m fsi_workshop.cli preflight --class-size 15
    python -m fsi_workshop.cli validate-config
    python -m fsi_workshop.cli run-live-smoke
    python -m fsi_workshop.cli generate-data
    python -m fsi_workshop.cli cleanup

Preflight is the gate for the whole workshop. Its job is to convert every
failure that would otherwise surface mid-lab as a confusing exception into a
named check with a remediation line, *before* a class of people is watching.

It never silently skips an identity, role, or credential check. A check that
cannot be evaluated is reported as MANUAL, not as a pass.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from fsi_workshop import __version__
from fsi_workshop.config import (
    FORBIDDEN_CREDENTIAL_VARS,
    ModelsConfig,
    Settings,
    load_env,
    load_models_config,
    models_config_path,
    repo_root,
)

if TYPE_CHECKING:
    from anthropic.types import TextBlock

console = Console()

# Roles that must resolve for the core path to run.
REQUIRED_ROLES = ("opus", "sonnet", "small")

# Inference roles that grant data-plane access to a Foundry account. Owner and
# Contributor are deliberately absent: they carry no data actions, so holding
# one of them is not evidence that inference works (research 8.7).
INFERENCE_ROLES = {
    "Azure AI User",
    "Cognitive Services User",
    "Cognitive Services OpenAI User",
    "Cognitive Services Contributor",
    "Azure AI Developer",
    "Azure AI Project Manager",
    "Foundry User",
    "Foundry Project Manager",
}

# `properties.model.version` on a Claude deployment is its hosting type.
HOSTING_BY_MODEL_VERSION = {"1": "anthropic", "2": "azure"}

# Preflight profiles. "regulated" turns posture warnings into failures.
PROFILES = ("standard", "regulated")

MAX_DEPLOYMENTS_PER_RESOURCE = 32


class Status(StrEnum):
    PASS = "PASS"  # noqa: S105 - status label, not a credential.
    FAIL = "FAIL"
    WARN = "WARN"
    MANUAL = "MANUAL"
    SKIP = "SKIP"


_STYLE = {
    Status.PASS: "green",
    Status.FAIL: "bold red",
    Status.WARN: "yellow",
    Status.MANUAL: "cyan",
    Status.SKIP: "dim",
}

# Status is rendered as a word, never colour alone - see docs/accessibility.md.
# Keep these free of characters Rich treats as markup control tokens; they are
# escaped at render time as well, belt and braces.
_GLYPH = {
    Status.PASS: "[ ok ]",
    Status.FAIL: "[fail]",
    Status.WARN: "[warn]",
    Status.MANUAL: "[man ]",
    Status.SKIP: "[skip]",
}


@dataclass
class Check:
    name: str
    status: Status
    detail: str = ""
    remediation: str = ""


@dataclass
class Report:
    checks: list[Check] = field(default_factory=list)

    def add(self, name: str, status: Status, detail: str = "", remediation: str = "") -> Check:
        check = Check(name, status, detail, remediation)
        self.checks.append(check)
        return check

    @property
    def failed(self) -> list[Check]:
        return [c for c in self.checks if c.status is Status.FAIL]

    @property
    def ok(self) -> bool:
        return not self.failed

    def render(self, title: str) -> None:
        table = Table(title=title, show_lines=False, header_style="bold")
        table.add_column("", width=6, no_wrap=True)
        table.add_column("Check", style="bold", no_wrap=False)
        table.add_column("Detail", overflow="fold")
        for c in self.checks:
            # Detail strings carry live API error bodies, regexes and JSON
            # fragments. Any of those can contain square brackets, which Rich
            # parses as console markup - an unbalanced one raises MarkupError
            # and takes the whole preflight down before the operator sees a
            # single result. Escape every operator-supplied string.
            table.add_row(
                f"[{_STYLE[c.status]}]{escape(_GLYPH[c.status])}[/]",
                escape(c.name),
                escape(c.detail or ""),
            )
        console.print(table)

        remediations = [
            c
            for c in self.checks
            if c.status in (Status.FAIL, Status.MANUAL) and c.remediation
        ]
        if remediations:
            console.print("\n[bold]Actions required[/bold]")
            for c in remediations:
                console.print(
                    f"  [{_STYLE[c.status]}]{escape(_GLYPH[c.status])}[/] {escape(c.name)}"
                    f"\n      {escape(c.remediation)}"
                )

    def as_dict(self) -> dict[str, Any]:
        return {
            "workshop_version": __version__,
            "ok": self.ok,
            "checks": [
                {"name": c.name, "status": c.status.value, "detail": c.detail,
                 "remediation": c.remediation}
                for c in self.checks
            ],
        }


# ---------------------------------------------------------------------------
# Azure CLI helpers
# ---------------------------------------------------------------------------


def _az(*args: str, timeout: int = 90) -> tuple[bool, Any]:
    """Run an ``az`` command and parse JSON output.

    Returns ``(ok, payload)``. ``payload`` is parsed JSON on success or the
    stderr text on failure.
    """
    exe = shutil.which("az") or shutil.which("az.cmd")
    if not exe:
        return False, "Azure CLI not found on PATH"
    try:
        proc = subprocess.run(  # noqa: S603 - fixed executable, no shell
            [exe, *args, "--output", "json"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"az {' '.join(args)} timed out after {timeout}s"
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout).strip()
    try:
        return True, json.loads(proc.stdout or "null")
    except json.JSONDecodeError:
        return True, proc.stdout.strip()


def _sub_args(settings: Settings) -> tuple[str, ...]:
    """Pin az calls to the .env subscription instead of the shared CLI default."""
    return ("--subscription", settings.subscription_id) if settings.subscription_id else ()


# ---------------------------------------------------------------------------
# Individual check groups
# ---------------------------------------------------------------------------


def check_local_tooling(report: Report) -> None:
    py = sys.version_info
    if py >= (3, 10):
        report.add("Python version", Status.PASS, f"{py.major}.{py.minor}.{py.micro}")
    else:
        report.add(
            "Python version", Status.FAIL, f"{py.major}.{py.minor}.{py.micro}",
            "Install Python 3.10 or later and recreate the virtual environment.",
        )

    try:
        import anthropic

        version = anthropic.__version__
        major = int(version.split(".")[0])
        if major >= 1:
            report.add("anthropic SDK", Status.PASS, f"{version} (AnthropicFoundry available)")
        else:
            report.add(
                "anthropic SDK", Status.FAIL, version,
                'Upgrade: pip install -U "anthropic>=1.0". Pre-1.0 clients reject '
                "output_config and cannot reach Foundry.",
            )
    except ImportError:
        report.add("anthropic SDK", Status.FAIL, "not installed",
                   'pip install -e ".[dev]"')

    try:
        import azure.identity

        report.add(
            "azure-identity",
            Status.PASS,
            getattr(azure.identity, "__version__", "installed"),
        )
    except ImportError:
        report.add("azure-identity", Status.FAIL, "not installed", 'pip install -e ".[dev]"')

    # Cells require ipykernel. VS Code's Jupyter extension supplies the notebook
    # interface without a local browser server, as documented in setup. Keep
    # these checks separate: a server never substitutes for a missing kernel.
    has_kernel = importlib.util.find_spec("ipykernel") is not None
    if has_kernel:
        report.add("Jupyter kernel (ipykernel)", Status.PASS, "importable")
    else:
        report.add(
            "Jupyter kernel (ipykernel)", Status.FAIL, "not installed",
            "Run uv sync --locked --python 3.13 --extra notebooks, then select .venv "
            "as the notebook kernel. Without ipykernel no lab cell can run.",
        )

    servers = [n for n in ("jupyterlab", "notebook") if importlib.util.find_spec(n) is not None]
    if servers:
        report.add("Notebook server", Status.PASS, ", ".join(servers))
    elif has_kernel:
        report.add(
            "Notebook server", Status.WARN,
            "No browser notebook server; use VS Code Jupyter (ms-toolsai.jupyter) "
            "with the .venv kernel.",
            "Install or enable VS Code Jupyter (ms-toolsai.jupyter), then select .venv "
            "as the notebook kernel. For an optional browser UI: uv pip install jupyterlab.",
        )
    else:
        report.add(
            "Notebook server", Status.FAIL, "no notebook kernel or browser server installed",
            "Run uv sync --locked --python 3.13 --extra notebooks, then install or enable "
            "VS Code Jupyter (ms-toolsai.jupyter) and select the .venv kernel. "
            "For an optional browser UI: uv pip install jupyterlab.",
        )

    claude_cli = shutil.which("claude")
    if claude_cli:
        try:
            proc = subprocess.run(  # noqa: S603
                [claude_cli, "--version"], capture_output=True, text=True, timeout=30, check=False
            )
            report.add("Claude Code CLI", Status.PASS, (proc.stdout or proc.stderr).strip()[:60])
        except Exception:  # noqa: BLE001
            report.add("Claude Code CLI", Status.WARN, "found but version check failed")
    else:
        report.add(
            "Claude Code CLI", Status.SKIP, "not installed (not required)",
            "The claude-agent-sdk wheel ships its own bundled binary, so the Agent SDK "
            "track works without this. Install it only if you want the standalone CLI.",
        )


def check_credentials_absent(report: Report) -> None:
    """The single most important check in this file.

    ``ANTHROPIC_FOUNDRY_AUTH_TOKEN`` and ``ANTHROPIC_FOUNDRY_API_KEY`` take
    precedence over the Azure credential chain inside the Anthropic SDK. If
    either holds a value, every lab still works - while quietly never using the
    keyless path the workshop exists to teach.
    """
    leaked = [n for n in FORBIDDEN_CREDENTIAL_VARS if os.getenv(n, "").strip()]
    if leaked:
        report.add(
            "Entra-only credentials", Status.FAIL,
            f"set and would override Entra: {', '.join(leaked)}",
            "Unset these variables and restart your shell/kernel:\n"
            f"      PowerShell:  {'; '.join(f'$env:{n}=$null' for n in leaked)}\n"
            f"      bash:        unset {' '.join(leaked)}\n"
            "      Then remove them from .env. See docs/authentication.md.",
        )
    else:
        report.add("Entra-only credentials", Status.PASS,
                   "no Foundry key/token variables set")


def check_locator_exclusivity(report: Report) -> None:
    """``base_url`` and ``resource`` are mutually exclusive in the SDK."""
    base_url = os.getenv("ANTHROPIC_FOUNDRY_BASE_URL", "").strip()
    resource = os.getenv("ANTHROPIC_FOUNDRY_RESOURCE", "").strip()
    if base_url and resource:
        report.add(
            "Foundry locator", Status.FAIL,
            "both ANTHROPIC_FOUNDRY_BASE_URL and ANTHROPIC_FOUNDRY_RESOURCE are set",
            "AnthropicFoundry() reads both from the environment and raises "
            'ValueError("base_url and resource are mutually exclusive"). '
            "Comment out one of them in .env.",
        )
    elif base_url or resource:
        report.add("Foundry locator", Status.PASS,
                   f"{'base_url' if base_url else 'resource'} set")
    else:
        report.add(
            "Foundry locator", Status.FAIL, "neither variable set",
            "Set ANTHROPIC_FOUNDRY_BASE_URL in .env (see .env.example).",
        )


def check_azure_account(report: Report, settings: Settings) -> dict[str, Any] | None:
    # Check the subscription named in .env directly rather than the CLI's
    # machine-wide default, which other tools and sessions share. Preflight
    # never changes that default.
    if not settings.subscription_id.strip():
        report.add("Azure CLI sign-in", Status.FAIL, "no workshop subscription selected",
                   "Set AZURE_SUBSCRIPTION_ID in .env. Preflight does not use the shared default.")
        return None
    ok, account = _az("account", "show", *_sub_args(settings))
    if not ok or not isinstance(account, dict):
        report.add("Azure CLI sign-in", Status.FAIL, "cannot read the workshop subscription",
                   "Sign in to the workshop tenant, then confirm access with: "
                   f"az account show --subscription {settings.subscription_id}")
        return None

    principal = (account.get("user") or {}).get("name")
    if not principal:
        report.add("Azure CLI sign-in", Status.FAIL, "cannot identify the signed-in principal",
                   "Check the signed-in user for the workshop subscription.")
        return None
    report.add("Azure CLI sign-in", Status.PASS, f"{principal} | {account.get('name', '?')}")

    if account.get("state") == "Enabled":
        report.add("Subscription state", Status.PASS, "Enabled")
    else:
        report.add(
            "Subscription state", Status.FAIL, str(account.get("state")),
            "A disabled or expired subscription cannot deploy or call models.",
        )
        return None

    sub_id = account.get("id") or ""
    if settings.subscription_id.lower() != sub_id.lower():
        report.add(
            "Subscription matches .env", Status.FAIL,
            f"CLI={sub_id} .env={settings.subscription_id}",
            "Check AZURE_SUBSCRIPTION_ID in .env and that your sign-in can see it.",
        )
        return None
    report.add("Subscription matches .env", Status.PASS, sub_id)

    tenant = account.get("tenantId") or ""
    if not tenant or (settings.tenant_id and tenant.lower() != settings.tenant_id.lower()):
        report.add(
            "Tenant matches .env", Status.FAIL,
            f"CLI={tenant} .env={settings.tenant_id}",
            "Confirm you signed in to the workshop tenant.",
        )
        return None
    report.add("Tenant matches .env", Status.PASS, tenant)

    # Free Trial has zero model quota even when every other setup step passes,
    # which produces a deployment failure that looks like a permissions problem.
    #
    # REJECTED: `az account subscription show`. It lives in the `account`
    # extension, so on a machine without that extension the CLI tries to
    # dynamic-install and blocks on an interactive prompt - which in a
    # non-interactive preflight fails with "EOF when reading a line". `az rest`
    # hits ARM directly and needs no extension.
    ok_sub, sub = _az(
        "rest", "--method", "get",
        "--url", f"https://management.azure.com/subscriptions/{sub_id}?api-version=2022-12-01",
        *_sub_args(settings),
    )
    quota_id = ""
    if ok_sub and isinstance(sub, dict):
        quota_id = (sub.get("subscriptionPolicies") or {}).get("quotaId", "")
    if quota_id.startswith("FreeTrial"):
        report.add(
            "Subscription category", Status.FAIL, quota_id,
            "Free Trial subscriptions have zero Claude quota. Upgrade to "
            "pay-as-you-go or use an Enterprise Agreement subscription.",
        )
    elif quota_id:
        report.add("Subscription category", Status.PASS, quota_id)
    else:
        report.add("Subscription category", Status.MANUAL, "could not read quotaId",
                   "Confirm the subscription is not a Free Trial.")
    return account


def check_foundry_resource(report: Report, settings: Settings,
                           cfg: ModelsConfig, profile: str = "standard") -> list[dict[str, Any]]:
    resource = cfg.foundry.resource or _resource_from_base_url(cfg.foundry.base_url)
    rg = settings.resource_group
    if not resource or not rg:
        report.add(
            "Foundry resource", Status.FAIL, f"resource={resource!r} rg={rg!r}",
            "Set AZURE_RESOURCE_GROUP in .env and foundry.resource (or base_url) "
            "in config/models.yaml.",
        )
        return []

    ok, account = _az("cognitiveservices", "account", "show", "--name", resource,
                      "--resource-group", rg, *_sub_args(settings))
    if not ok or not isinstance(account, dict) or not isinstance(account.get("properties"), dict):
        report.add(
            "Foundry resource", Status.FAIL, "could not read the workshop account properties",
            f"Confirm the resource {resource!r} exists in {rg!r} and that you have "
            "at least Reader on it.",
        )
        return []

    props = account.get("properties", {})
    local_auth_disabled = props.get("disableLocalAuth")
    report.add("Foundry resource", Status.PASS,
               f"{resource} ({account.get('location', '?')}) kind={account.get('kind', '?')}")
    if local_auth_disabled:
        report.add("API key authentication", Status.PASS,
                   "disabled at the resource (Entra enforced)")
    elif profile == "regulated":
        report.add(
            "API key authentication", Status.FAIL,
            "enabled (disableLocalAuth=false) - keys would work",
            "The regulated profile requires Entra-only access. Set "
            "properties.disableLocalAuth=true on the account.",
        )
    else:
        report.add(
            "API key authentication", Status.WARN,
            "enabled - keys would work, but this workshop does not use them",
            "Consider disableLocalAuth=true. The workshop is Entra-only regardless.",
        )

    ok_dep, deployments = _az("cognitiveservices", "account", "deployment", "list",
                              "--name", resource, "--resource-group", rg,
                              *_sub_args(settings))
    if not ok_dep:
        report.add("Deployments", Status.FAIL, "could not read the deployment inventory",
                   "Check CLI sign-in and Reader access to the selected Foundry account.")
        return []

    if not isinstance(deployments, list) or not deployments:
        report.add("Deployments", Status.FAIL, "no visible deployments",
                   "Check the selected account and ask its owner to verify the workshop deployments.")
        return []

    count = len(deployments)
    if count >= MAX_DEPLOYMENTS_PER_RESOURCE:
        report.add(
            "Deployment count", Status.FAIL, f"{count}/{MAX_DEPLOYMENTS_PER_RESOURCE}",
            "The resource is at the per-resource deployment limit. Delete an unused "
            "deployment before adding another.",
        )
    elif count >= MAX_DEPLOYMENTS_PER_RESOURCE - 4:
        report.add("Deployment count", Status.WARN,
                   f"{count}/{MAX_DEPLOYMENTS_PER_RESOURCE} - close to the limit")
    else:
        report.add("Deployment count", Status.PASS, f"{count}/{MAX_DEPLOYMENTS_PER_RESOURCE}")
    return deployments


def check_role_assignments(report: Report, settings: Settings, cfg: ModelsConfig, principal: str) -> None:
    resource = cfg.foundry.resource or _resource_from_base_url(cfg.foundry.base_url)
    if not (settings.subscription_id and settings.resource_group and resource and principal):
        report.add("Inference role", Status.MANUAL, "insufficient context to check",
                   "Verify you hold Azure AI User (or equivalent) on the Foundry account.")
        return

    scope = (
        f"/subscriptions/{settings.subscription_id}"
        f"/resourceGroups/{settings.resource_group}"
        f"/providers/Microsoft.CognitiveServices/accounts/{resource}"
    )
    ok, assignments = _az("role", "assignment", "list", "--assignee", principal,
                          "--scope", scope, "--include-inherited", "--include-groups",
                          "--fill-principal-name", "false", *_sub_args(settings))
    if ok and isinstance(assignments, list):
        held = {a.get("roleDefinitionName") for a in assignments if isinstance(a, dict)}
        matched = INFERENCE_ROLES.intersection(held)
        if matched:
            report.add("Inference role", Status.PASS, ", ".join(sorted(matched)))
            return
    report.add(
        "Inference role", Status.MANUAL, "could not confirm a grant for the signed-in principal",
        "Check this identity's effective access on the Foundry account. Directory restrictions, "
        "group membership or custom roles can make the assignment list inconclusive.",
    )


def check_model_deployments(report: Report, cfg: ModelsConfig,
                            deployments: list[dict[str, Any]]) -> None:
    by_name = {d.get("name"): d for d in deployments}

    for role in REQUIRED_ROLES:
        try:
            spec = cfg.role(role)
        except KeyError as exc:
            report.add(f"Role '{role}'", Status.FAIL, str(exc),
                       "Add the role to config/models.yaml.")
            continue

        dep = by_name.get(spec.deployment)
        if dep is None:
            available = ", ".join(sorted(n for n in by_name if n)) or "<none>"
            report.add(
                f"Role '{role}' -> {spec.deployment}", Status.FAIL, "deployment not found",
                f"Deployments present: {available}. Fix the deployment name in "
                "config/models.yaml or create the deployment.",
            )
            continue

        props = dep.get("properties", {})
        state = props.get("provisioningState")
        model = props.get("model", {})
        detail = f"{model.get('name')} v{model.get('version')} | {state}"

        # Report the observed throttle so the capacity check uses measured inputs.
        limits = {rl.get("key"): rl.get("count") for rl in (props.get("rateLimits") or [])}
        rpm, tpm = limits.get("request"), limits.get("token")
        if rpm and tpm:
            detail += f" | {int(rpm)} RPM / {int(tpm):,} ITPM"
            drift = []
            if spec.rpm and int(rpm) != spec.rpm:
                drift.append(f"rpm {spec.rpm}->{int(rpm)}")
            if spec.tpm and int(tpm) != spec.tpm:
                drift.append(f"tpm {spec.tpm}->{int(tpm)}")
            if drift:
                report.add(
                    f"Role '{role}' capacity drift", Status.WARN, ", ".join(drift),
                    "config/models.yaml disagrees with the live deployment. Update it "
                    "so the cost and capacity model stay accurate.",
                )

        status = Status.PASS if state == "Succeeded" else Status.FAIL
        report.add(f"Role '{role}' -> {spec.deployment}", status, detail,
                   "" if status is Status.PASS else "Deployment is not in a Succeeded state.")

        if model.get("format") == "Anthropic":
            _report_hosting(report, cfg, role, model)

    _report_small_role(report, cfg, by_name)

    # ANTHROPIC_MODEL is consumed by the official hosted-agent sample, whose
    # upstream default is an Anthropic-hosted-only model. Inheriting it on a
    # Hosted-on-Azure resource fails at the first model call.
    env_model = os.getenv("ANTHROPIC_MODEL", "").strip()
    if env_model:
        if env_model in by_name:
            report.add("ANTHROPIC_MODEL resolves", Status.PASS, env_model)
        else:
            report.add(
                "ANTHROPIC_MODEL resolves", Status.FAIL,
                f"{env_model!r} is not a deployment in this resource",
                "Set ANTHROPIC_MODEL to a deployment name that exists. Never inherit "
                "an upstream sample default.",
            )

    # Claude Code refuses to start unless all three tiers resolve.
    for var in ("ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
        value = os.getenv(var, "").strip()
        if not value:
            report.add(var, Status.WARN, "unset",
                       "Claude Code labs require all three tiers to resolve.")
        elif value not in by_name:
            report.add(var, Status.FAIL, f"{value!r} not deployed",
                       "Point it at a deployment that exists in this resource.")
        else:
            report.add(var, Status.PASS, value)


def _report_hosting(report: Report, cfg: ModelsConfig, role: str,
                    model: dict[str, Any]) -> None:
    """Read the hosting type from the deployment's ``model.version`` (1/2)."""
    version = str(model.get("version", ""))
    hosting = HOSTING_BY_MODEL_VERSION.get(version)
    if hosting is None:
        report.add(f"Role '{role}' hosting", Status.MANUAL,
                   f"model.version={version!r} is not 1 or 2",
                   "Check the hosting type in the Foundry portal.")
    elif hosting == cfg.foundry.hosting_version:
        report.add(f"Role '{role}' hosting", Status.PASS, f"{hosting} (model.version {version})")
    else:
        report.add(
            f"Role '{role}' hosting", Status.FAIL,
            f"deployment is hosted on {hosting} (model.version {version}); "
            f"config says {cfg.foundry.hosting_version!r}",
            f"Set foundry.hosting_version: {hosting} in config/models.yaml, or point "
            "the role at a deployment with the hosting type you intend.",
        )


def _report_small_role(report: Report, cfg: ModelsConfig,
                       by_name: dict[str | None, dict[str, Any]]) -> None:
    """The small role should run Haiku: the cost model assumes Haiku prices."""
    try:
        small = cfg.role("small")
    except KeyError:
        return
    dep = by_name.get(small.deployment) or {}
    name = dep.get("properties", {}).get("model", {}).get("name") or small.model_id
    if "haiku" in (name or "").lower():
        report.add("Haiku for the small role", Status.PASS, f"{small.deployment} ({name})")
    else:
        report.add(
            "Haiku for the small role", Status.WARN,
            f"{small.deployment} runs {name or 'an unknown model'}",
            "Deploy claude-haiku-5-5 and point the small role at it; until then "
            "high-volume steps are billed at Sonnet or Opus prices.",
        )


def check_hosting_version(report: Report, settings: Settings, cfg: ModelsConfig) -> None:
    """Confirm the declared hosting version against consumed quota rows.

    Foundry publishes separate quota pools for Hosted-on-Azure
    (``...<model>.Azure``) and Hosted-on-Anthropic (``...<model>``). Whichever
    pool shows consumption is the one the deployment actually uses. This turns a
    config declaration into evidence.
    """
    region = cfg.foundry.region
    if not region:
        report.add("Hosting version", Status.MANUAL, "no region in config/models.yaml",
                   "Set foundry.region so quota pools can be checked.")
        return

    ok, usages = _az("cognitiveservices", "usage", "list", "--location", region,
                     *_sub_args(settings))
    if not ok:
        report.add("Hosting version", Status.MANUAL, "quota list unavailable",
                   f"Declared as {cfg.foundry.hosting_version!r}; could not verify.")
        return

    consumed = {
        u.get("name", {}).get("value", ""): (u.get("currentValue") or 0)
        for u in usages
    }
    evidence: list[str] = []
    for role in ("opus", "sonnet"):
        try:
            spec = cfg.role(role)
        except KeyError:
            continue
        azure_key = next(
            (k for k, v in consumed.items()
             if k.endswith(".Azure") and spec.model_id.replace(".", "-") in k and v > 0),
            None,
        )
        if azure_key:
            evidence.append(f"{role}: {azure_key} consumed")

    if evidence and cfg.foundry.hosted_on_azure:
        report.add("Hosting version", Status.PASS,
                   f"azure (confirmed) | {'; '.join(evidence)}")
    elif evidence and not cfg.foundry.hosted_on_azure:
        report.add(
            "Hosting version", Status.FAIL,
            f"config says 'anthropic' but Azure-hosted quota is consumed: {'; '.join(evidence)}",
            "Set foundry.hosting_version: azure in config/models.yaml. "
            "Anthropic-hosted-only features will return 400.",
        )
    else:
        report.add("Hosting version", Status.MANUAL,
                   f"declared {cfg.foundry.hosting_version!r}, no matching quota evidence",
                   "Verify in the Foundry portal which hosting version the deployment uses.")


def check_capacity(report: Report, cfg: ModelsConfig, class_size: int) -> None:
    """Project a synchronised class moment against observed RPM/ITPM limits."""
    from fsi_workshop.budget import projected_class_load

    cap = cfg.capacity
    for role in ("sonnet", "opus"):
        try:
            spec = cfg.role(role)
        except KeyError:
            continue
        if not (spec.rpm and spec.tpm):
            report.add(f"Capacity '{role}'", Status.MANUAL, "no rpm/itpm in config",
                       "Fill rpm/tpm in config/models.yaml from the live deployment.")
            continue

        load = projected_class_load(spec, class_size, cap.avg_tokens_per_request,
                                    cap.synchronised_fraction)
        worst = max(load["rpm_utilisation"], load["tpm_utilisation"])
        binding = "ITPM" if load["binding_constraint"] == "tpm" else "RPM"
        detail = (
            f"{class_size} learners -> {load['concurrent_requests']} concurrent | "
            f"RPM {load['rpm_utilisation']:.0%} of {spec.rpm} | "
            f"ITPM {load['tpm_utilisation']:.0%} of {spec.tpm:,} | "
            f"binding: {binding}"
        )
        if worst > 1.0:
            report.add(
                f"Capacity '{role}'", Status.FAIL, detail,
                f"A synchronised moment exceeds the {binding} "
                f"limit. Options: raise deployment capacity, stagger learners into "
                f"waves, or reduce class size to about "
                f"{_max_class(spec, cap)} for this role.",
            )
        elif worst > cap.max_pool_utilisation:
            report.add(
                f"Capacity '{role}'", Status.WARN, detail,
                f"Above the {cap.max_pool_utilisation:.0%} comfort threshold. Expect 429s "
                "during synchronised steps; instruct learners to run in waves.",
            )
        else:
            report.add(f"Capacity '{role}'", Status.PASS, detail)


def _max_class(spec: Any, cap: Any) -> int:
    by_rpm = spec.rpm / cap.synchronised_fraction
    by_tpm = (spec.tpm / cap.avg_tokens_per_request) / cap.synchronised_fraction
    return max(1, int(min(by_rpm, by_tpm) * cap.max_pool_utilisation))


def check_budget_alert(report: Report, settings: Settings) -> None:
    if not settings.subscription_id:
        report.add("Cost guardrail", Status.MANUAL, "no subscription id",
                   "Create an Azure budget with an action group at your workshop ceiling.")
        return
    ok, budgets = _az("consumption", "budget", "list", *_sub_args(settings))
    if ok and isinstance(budgets, list) and budgets:
        names = ", ".join(b.get("name", "?") for b in budgets[:3])
        report.add("Cost guardrail", Status.PASS, f"{len(budgets)} budget(s): {names}")
    else:
        report.add(
            "Cost guardrail", Status.MANUAL, "no Azure budget found",
            "Create a budget with an action-group alert at the numeric workshop "
            "ceiling. In-process ceilings limit a single run; only an Azure budget "
            "catches a whole cohort. See docs/delivery/cost-model.md.",
        )


def check_secret_hygiene(report: Report) -> None:
    """Fail if a real ``.env`` would be committed or a key appears in tracked files."""
    root = repo_root()
    gitignore = root / ".gitignore"
    ignored_env = gitignore.exists() and ".env" in gitignore.read_text(encoding="utf-8")
    if ignored_env:
        report.add("Secret hygiene: .gitignore", Status.PASS, ".env is ignored")
    else:
        report.add("Secret hygiene: .gitignore", Status.FAIL, ".env is not ignored",
                   "Add `.env` to .gitignore before committing anything.")

    example = root / ".env.example"
    if example.exists():
        text = example.read_text(encoding="utf-8")
        offenders = [
            line.split("=", 1)[0]
            for line in text.splitlines()
            if "=" in line
            and not line.strip().startswith("#")
            and line.split("=", 1)[0].strip() in FORBIDDEN_CREDENTIAL_VARS
            and line.split("=", 1)[1].strip()
        ]
        if offenders:
            report.add("Secret hygiene: .env.example", Status.FAIL,
                       f"credential variables carry values: {', '.join(offenders)}",
                       "Remove the values. .env.example holds placeholders only.")
        else:
            report.add("Secret hygiene: .env.example", Status.PASS, "placeholders only")


def _smoke_error(exc: Exception) -> str:
    # SDK errors may embed request headers or response bodies in their text.
    code = getattr(exc, "status_code", None)
    name = type(exc).__name__
    return f"{name} (HTTP {code})" if isinstance(code, int) else name


def check_smoke_call(report: Report, cfg: ModelsConfig, role: str = "sonnet") -> None:
    """The check that proves the whole chain works end to end."""
    try:
        from fsi_workshop.auth import acquire_token, redact_token
        from fsi_workshop.clients import build_client

        token = acquire_token()
        report.add("Entra token", Status.PASS, redact_token(token))
    except Exception as exc:  # noqa: BLE001
        report.add("Entra token", Status.FAIL, _smoke_error(exc),
                   "Check the workshop subscription, tenant and CLI sign-in privately.")
        return

    try:
        spec = cfg.role(role)
        client = build_client(cfg.foundry)
        raw = client.messages.with_raw_response.create(
            model=spec.deployment,
            max_tokens=16,
            messages=[{"role": "user", "content": "Reply with exactly: READY"}],
        )
        message = raw.parse()
        text = "".join(cast("TextBlock", b).text for b in message.content if getattr(b, "type", "") == "text").strip()
        usage = message.usage
        report.add(
            "Inference smoke call", Status.PASS,
            f"{spec.deployment} -> {text!r} "
            f"(in {usage.input_tokens} / out {usage.output_tokens})",
        )
        report.add("anthropic-version accepted", Status.PASS,
                   raw.http_request.headers.get("anthropic-version", "<sdk default>"))
    except Exception as exc:  # noqa: BLE001
        report.add(
            "Inference smoke call", Status.FAIL, _smoke_error(exc),
            "401/403 -> missing inference role or RBAC not yet propagated (wait 5 min).\n"
            "      400    -> see the anthropic-version check below.\n"
            "      404    -> deployment name is wrong; check config/models.yaml.\n"
            "      429    -> quota exhausted; check capacity above.",
        )
        if getattr(exc, "status_code", None) == 400 and not cfg.foundry.anthropic_version:
            check_anthropic_version_fallback(report, cfg, role)


def check_anthropic_version_fallback(report: Report, cfg: ModelsConfig, role: str) -> None:
    """After a 400 on the SDK default version, try the 2023-06-01 fallback once."""
    from fsi_workshop.clients import build_client

    fallback = cfg.foundry.model_copy(update={"anthropic_version": "2023-06-01"})
    try:
        build_client(fallback).messages.create(
            model=cfg.role(role).deployment,
            max_tokens=16,
            messages=[{"role": "user", "content": "Reply with exactly: READY"}],
        )
    except Exception as exc:  # noqa: BLE001
        report.add("anthropic-version fallback", Status.FAIL,
                   f"2023-06-01 also failed: {_smoke_error(exc)}",
                   "Verify the endpoint, deployment and supported API version privately.")
        return
    report.add(
        "anthropic-version fallback", Status.WARN,
        "the SDK default version was rejected; 2023-06-01 works",
        'Set foundry.anthropic_version: "2023-06-01" in config/models.yaml.',
    )


def _resource_from_base_url(base_url: str) -> str:
    if not base_url:
        return ""
    host = base_url.split("//", 1)[-1].split("/", 1)[0]
    return host.split(".", 1)[0]


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_assess(args: argparse.Namespace) -> int:
    """Read configuration metadata and save a locally reviewed board import."""
    from fsi_workshop.assess import Target, run_assessment, write_report

    load_env()
    endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT", "").rstrip("/")
    values = {
        "subscription": args.subscription or os.getenv("AZURE_SUBSCRIPTION_ID", ""),
        "tenant": args.tenant or os.getenv("AZURE_TENANT_ID", ""),
        "resource_group": args.resource_group or os.getenv("AZURE_RESOURCE_GROUP", ""),
        "account": args.account or os.getenv("ANTHROPIC_FOUNDRY_RESOURCE", ""),
        "project": args.project or (endpoint.rsplit("/", 1)[-1] if "/projects/" in endpoint else ""),
    }
    try:
        target = Target(**values, principal_id=args.principal_id, search=args.search,
                        search_index=args.search_index, vault=args.vault,
                        workspace=args.workspace, workspace_id=args.workspace_id)
        report = run_assessment(target, profile=args.profile, dry_run=args.dry_run,
                                smoke=args.smoke, root=repo_root(), auth_timeout=args.auth_timeout)
        write_report(report, Path(args.json_out))
    except ValueError as exc:
        console.print(f"Assessment configuration error: {escape(str(exc))}")
        return 2
    counts = report["summary"]
    console.print("Readiness observations: " + ", ".join(f"{n} {s}" for s, n in counts.items()))
    console.print(f"Local redacted export: {escape(str(args.json_out))}")
    console.print("Review MANUAL, WARN and suggestions before accepting any board task.")
    return 1 if counts["FAIL"] or counts["ERROR"] or report.get("smoke", {}).get("status") == "ERROR" else 0


def cmd_validate_config(args: argparse.Namespace) -> int:
    """Offline validation: no network, no quota consumed."""
    load_env()
    report = Report()
    check_local_tooling(report)
    check_credentials_absent(report)
    check_locator_exclusivity(report)
    check_secret_hygiene(report)

    try:
        cfg = load_models_config()
        report.add("config/models.yaml", Status.PASS,
                   f"{len(cfg.models)} role(s): {', '.join(sorted(cfg.models))}")
        for role in REQUIRED_ROLES:
            if role not in cfg.models:
                report.add(f"Required role '{role}'", Status.FAIL, "missing",
                           "Add it to config/models.yaml (see models.example.yaml).")
        for name, spec in cfg.models.items():
            if spec.provider == "anthropic" and not spec.thinking_modes:
                report.add(f"Role '{name}' thinking_modes", Status.WARN, "empty",
                           "Labs branch on this; an empty list disables thinking lessons.")
    except FileNotFoundError as exc:
        report.add("config/models.yaml", Status.FAIL, str(exc)[:200],
                   f"cp config/models.example.yaml {models_config_path()}")
    except Exception as exc:  # noqa: BLE001
        report.add("config/models.yaml", Status.FAIL, f"{type(exc).__name__}: {exc}",
                   "Fix the YAML and rerun.")

    report.render("Config validation (offline)")
    _finish(report, args)
    return 0 if report.ok else 1


def cmd_preflight(args: argparse.Namespace) -> int:
    load_env()
    settings = Settings.from_env()
    report = Report()

    console.print(Panel.fit(
        f"[bold]Claude on Microsoft Foundry Workshop preflight[/bold]\n"
        f"workshop v{__version__} | env {settings.env_name} | class size {args.class_size}"
        f" | profile {getattr(args, 'profile', 'standard')}",
        border_style="blue",
    ))

    check_local_tooling(report)
    check_credentials_absent(report)
    check_locator_exclusivity(report)
    check_secret_hygiene(report)

    try:
        cfg = load_models_config()
    except Exception as exc:  # noqa: BLE001
        report.add("config/models.yaml", Status.FAIL, str(exc)[:200],
                   f"cp config/models.example.yaml {models_config_path()} and edit it.")
        report.render("Preflight")
        _finish(report, args)
        return 1

    report.add("config/models.yaml", Status.PASS,
               f"{len(cfg.models)} role(s) | hosting={cfg.foundry.hosting_version}")

    account = check_azure_account(report, settings)
    if account is not None:
        deployments = check_foundry_resource(report, settings, cfg,
                                             getattr(args, "profile", "standard"))
        if deployments:
            check_role_assignments(report, settings, cfg, account["user"]["name"])
            check_model_deployments(report, cfg, deployments)
        check_budget_alert(report, settings)

    check_capacity(report, cfg, args.class_size)

    if args.offline:
        report.add("Inference smoke call", Status.SKIP, "--offline requested")
    elif not report.ok:
        report.add("Inference smoke call", Status.SKIP, "fix failed prerequisites before inference")
    else:
        check_smoke_call(report, cfg)

    report.render("Preflight")
    _summary(report)
    _finish(report, args)
    return 0 if report.ok else 1


def cmd_run_live_smoke(args: argparse.Namespace) -> int:
    load_env()
    cfg = load_models_config()
    report = Report()
    check_credentials_absent(report)
    if report.ok:
        check_smoke_call(report, cfg, role=args.role)
    else:
        report.add("Inference smoke call", Status.SKIP, "fix the credential check before inference")
    report.render(f"Live smoke ({args.role})")
    _finish(report, args)
    return 0 if report.ok else 1


def cmd_generate_data(args: argparse.Namespace) -> int:
    from fsi_workshop.generate_data import generate_all

    written = generate_all(seed=args.seed)
    for path, count in written:
        console.print(f"  [green][ok][/] {path.relative_to(repo_root())}  ({count} records)")
    console.print(f"\n[bold]{len(written)} dataset(s) written.[/bold] All records are synthetic.")
    return 0


def cmd_cleanup(args: argparse.Namespace) -> int:
    root = repo_root()
    targets = [root / ".artifacts", root / "runs"]
    removed = 0
    for target in targets:
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
            console.print(f"  removed {target.relative_to(root)}")
            removed += 1
    console.print(f"[bold]{removed} artifact director(ies) removed.[/bold]")
    console.print(
        "\n[yellow]Note:[/yellow] this only cleans local files. To release Azure "
        "resources use `azd down --force --purge`. Soft-deleted Foundry accounts "
        "keep holding model quota for up to 48 hours unless purged."
    )
    return 0


def _first_notebook() -> str:
    """Name the first notebook by looking at disk, not by hard-coding a number.

    This string went stale once already: it said "notebook 02" after a
    renumbering made 01 the first lab. Deriving it means a future renumber
    cannot leave a learner staring at a notebook that does not exist.
    """
    root = Path(__file__).resolve().parents[2]
    candidates = sorted(
        p.name
        for d in root.iterdir()
        if d.is_dir() and re.match(r"^\d\d-", d.name) and d.name != "00-setup"
        for p in d.glob("*.ipynb")
    )
    return candidates[0] if candidates else "the first notebook"


def _summary(report: Report) -> None:
    counts: dict[Status, int] = {}
    for c in report.checks:
        counts[c.status] = counts.get(c.status, 0) + 1
    parts = [f"{escape(_GLYPH[s])} {n} {s.value}" for s, n in counts.items()]
    if report.ok:
        skipped = any(c.name == "Inference smoke call" and c.status is Status.SKIP for c in report.checks)
        guidance = ("Inference not tested. Review manual checks before starting a live lab."
                    if skipped else f"Review any manual checks before starting {_first_notebook()}.")
        console.print(Panel.fit(
            "[bold green]PREFLIGHT PASSED[/bold green]  " + "  ".join(parts) + f"\n{guidance}",
            border_style="green"))
    else:
        console.print(Panel.fit(
            "[bold red]PREFLIGHT FAILED[/bold red]  " + "  ".join(parts) +
            f"\n{len(report.failed)} blocking issue(s). Fix them before starting a lab.",
            border_style="red"))


def _finish(report: Report, args: argparse.Namespace) -> None:
    if getattr(args, "json_out", None):
        path = Path(args.json_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report.as_dict(), indent=2), encoding="utf-8")
        console.print(f"\nReport written to {escape(str(path))}. Keep account and deployment details private.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m fsi_workshop.cli",
        description="Claude on Microsoft Foundry workshop tooling.",
    )
    parser.add_argument("--version", action="version", version=f"fsi-workshop {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("assess", help="Read-only readiness assessment; no default inference.")
    for flag in ("subscription", "tenant", "resource-group", "account", "project",
                 "principal-id", "search", "search-index", "vault", "workspace", "workspace-id"):
        p.add_argument("--" + flag, default="")
    p.add_argument("--profile", choices=("workshop", "regulated"), default="workshop")
    p.add_argument("--dry-run", action="store_true", help="No credentials or network; emit SKIP checks.")
    p.add_argument("--smoke", action="store_true", help="Opt into one billable Haiku call, at most 16 output tokens.")
    p.add_argument("--json-out", default="agentic-readiness.json")
    p.add_argument("--auth-timeout", type=int, default=60,
                   help="Azure CLI credential timeout in seconds (1-900).")
    p.set_defaults(func=cmd_assess)

    p = sub.add_parser("preflight", help="Check Azure setup and run billable inference unless --offline.")
    p.add_argument("--class-size", type=int, default=1,
                   help="Learners sharing this resource; drives the capacity check.")
    p.add_argument("--offline", action="store_true", help="Skip inference; still read Azure metadata.")
    p.add_argument("--profile", choices=PROFILES, default="standard",
                   help="'regulated' fails posture gaps such as disableLocalAuth=false.")
    p.add_argument("--json-out", help="Write a private JSON report, including account details.")
    p.set_defaults(func=cmd_preflight)

    p = sub.add_parser("validate-config", help="Offline config and hygiene checks.")
    p.add_argument("--json-out")
    p.set_defaults(func=cmd_validate_config)

    p = sub.add_parser("run-live-smoke", help="Run a billable Claude check; retries and a version probe are possible.")
    p.add_argument("--role", default="sonnet", choices=["opus", "sonnet", "small"])
    p.add_argument("--json-out")
    p.set_defaults(func=cmd_run_live_smoke)

    p = sub.add_parser("generate-data", help="Regenerate the synthetic workshop datasets.")
    p.add_argument("--seed", type=int, default=20260101)
    p.set_defaults(func=cmd_generate_data)

    p = sub.add_parser("cleanup", help="Remove local run artifacts.")
    p.set_defaults(func=cmd_cleanup)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
