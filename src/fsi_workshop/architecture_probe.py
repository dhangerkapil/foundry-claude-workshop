"""notebook 01 - architecture and hosting probe.

Answers three questions from live platform state rather than from a label:

1. Which hosting version am I actually on?
2. Which capabilities does that cost me?
3. Does my class fit inside the deployment's rate limits?

The hosting answer is derived from quota *consumption*, not from a name. Two
hosting versions meter from different pools, so whichever pool shows the
deployment's capacity as consumed is the pool the deployment lives in. Names are
arbitrary; consumption is not.

Run:
    python -m fsi_workshop.architecture_probe --show all --class-size 12
"""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

# Lives inside the installed package: src/fsi_workshop/architecture_probe.py,
# so the repo root is three levels up and no sys.path shim is needed.
_REPO_ROOT = Path(__file__).resolve().parents[2]

import yaml  # noqa: E402

from fsi_workshop.azcli import az_json as _az  # noqa: E402
from fsi_workshop.budget import projected_class_load  # noqa: E402
from fsi_workshop.config import get_config  # noqa: E402

HOSTED_ON_AZURE = "azure"
HOSTED_ON_ANTHROPIC = "anthropic"


@dataclass
class HostingEvidence:
    deployment: str
    detected: str = "unknown"
    evidence: str = ""
    model: str = ""
    model_version: str = ""
    sku: str = ""


@dataclass
class ProbeResult:
    resource: str = ""
    region: str = ""
    configured_hosting: str = ""
    detected_hosting: str = "unknown"
    hosting_match: str = "unknown"
    deployments: list[HostingEvidence] = field(default_factory=list)
    capabilities_lost: list[dict[str, str]] = field(default_factory=list)
    capacity: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "resource": self.resource,
            "region": self.region,
            "configured_hosting": self.configured_hosting,
            "detected_hosting": self.detected_hosting,
            "hosting_match": self.hosting_match,
            "deployments": [vars(d) for d in self.deployments],
            "capabilities_lost": self.capabilities_lost,
            "capacity": self.capacity,
            "notes": self.notes,
        }


# ---------------------------------------------------------------------------
# 1. Hosting version, from quota consumption
# ---------------------------------------------------------------------------


def _deployment_hosting(
    name: str, deployment: dict[str, Any], usages: list[dict[str, Any]]
) -> HostingEvidence:
    """Resolve an alias from ARM, then corroborate its version with its quota pool."""
    properties = deployment.get("properties")
    model = properties.get("model") if isinstance(properties, dict) else None
    model = model if isinstance(model, dict) else {}
    model_name = str(model.get("name", ""))
    version = str(model.get("version", ""))
    sku_record = deployment.get("sku")
    sku = str(sku_record.get("name", "")) if isinstance(sku_record, dict) else ""
    evidence = HostingEvidence(name, model=model_name, model_version=version, sku=sku)
    match = re.fullmatch(r"claude-(?:opus|sonnet|haiku)-(\d+)-(\d+)(?:-fast)?", model_name)
    version_hosting = {"1": HOSTED_ON_ANTHROPIC, "2": HOSTED_ON_AZURE}.get(version)
    if not match or tuple(map(int, match.groups())) < (5, 5) or not sku or not version_hosting:
        evidence.evidence = "live deployment model, hosting version or SKU is unresolved"
        return evidence

    pools: dict[str, tuple[str, dict[str, Any]]] = {}
    for hosting, suffix in ((HOSTED_ON_AZURE, ".Azure"), (HOSTED_ON_ANTHROPIC, "")):
        expected = f".{sku}.{model_name}{suffix}"
        matching = []
        for usage in usages:
            raw = usage.get("name") or {}
            key = raw.get("value") if isinstance(raw, dict) else str(raw)
            if isinstance(key, str) and key.endswith(expected):
                matching.append((key, usage))
        if len(matching) > 1:
            evidence.evidence = "multiple quota pools match the live model and SKU"
            return evidence
        if matching:
            pools[hosting] = matching[0]

    consumed = {}
    for hosting in (HOSTED_ON_AZURE, HOSTED_ON_ANTHROPIC):
        pool = pools.get(hosting)
        if pool is None:
            consumed[hosting] = 0.0
            continue
        value = pool[1].get("currentValue")
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            evidence.evidence = "quota consumption is missing or invalid"
            return evidence
        consumed[hosting] = float(value)
    positive = [hosting for hosting, used in consumed.items() if used > 0]
    if len(positive) != 1:
        evidence.evidence = (
            f"ambiguous quota for {model_name} ({sku}): "
            f"azure_pool={consumed[HOSTED_ON_AZURE]:g} "
            f"anthropic_pool={consumed[HOSTED_ON_ANTHROPIC]:g}"
        )
        return evidence
    detected = positive[0]
    if detected != version_hosting:
        evidence.evidence = f"live model.version {version} contradicts quota hosting {detected}"
        return evidence
    pool_name, selected_pool = pools[detected]
    limit = selected_pool.get("limit")
    limit_text = (
        f"{limit:g}"
        if isinstance(limit, (int, float)) and not isinstance(limit, bool) and math.isfinite(limit)
        else "unknown"
    )
    evidence.detected = detected
    evidence.evidence = (
        f"live model {model_name} version {version}; "
        f"{pool_name} consumed {consumed[detected]:g}/{limit_text}"
    )
    return evidence


def detect_hosting(
    result: ProbeResult,
    resource: str,
    region: str,
    claude_deployments: list[str],
    *,
    resource_group: str | None = None,
    subscription_id: str | None = None,
) -> None:
    """Classify each Claude deployment as Azure- or Anthropic-hosted.

    Deployment names are aliases, so read their actual model, version and SKU
    from the account's control plane before selecting quota pools. A single
    consumed hosting pool must agree with the deployment's model.version.
    Missing, mixed or contradictory evidence never becomes a match.
    """
    result.deployments.clear()
    result.detected_hosting = "unknown"
    result.hosting_match = "unverified"
    if resource_group is None or subscription_id is None:
        settings, _ = get_config()
        resource_group = settings.resource_group if resource_group is None else resource_group
        subscription_id = settings.subscription_id if subscription_id is None else subscription_id
    if not resource or not resource_group or not subscription_id or not region:
        result.notes.append(
            "Hosting detection requires the resource, region, AZURE_RESOURCE_GROUP and AZURE_SUBSCRIPTION_ID."
        )
        result.deployments.extend(
            HostingEvidence(name, evidence="explicit resource scope is missing")
            for name in claude_deployments
        )
        return
    ok_deployments, deployments = _az(
        "cognitiveservices",
        "account",
        "deployment",
        "list",
        "--name",
        resource,
        "--resource-group",
        resource_group,
        "--subscription",
        subscription_id,
    )
    if (
        not ok_deployments
        or not isinstance(deployments, list)
        or not all(isinstance(d, dict) for d in deployments)
    ):
        result.notes.append(
            "The live deployment inventory is unreadable; configured model IDs are not evidence."
        )
        result.deployments.extend(
            HostingEvidence(name, evidence="deployment inventory unreadable")
            for name in claude_deployments
        )
        return
    ok, usages = _az(
        "cognitiveservices", "usage", "list", "-l", region, "--subscription", subscription_id
    )
    if not ok or not isinstance(usages, list) or not all(isinstance(u, dict) for u in usages):
        result.notes.append(
            f"Could not read quota usage for region {region!r}: {usages}. "
            "Hosting version could not be established; validate the configured hosting type."
        )
        for name in claude_deployments:
            result.deployments.append(HostingEvidence(name, "unknown", "quota unreadable"))
        return

    for name in claude_deployments:
        matching = [d for d in deployments if d.get("name") == name]
        if len(matching) != 1:
            result.deployments.append(
                HostingEvidence(
                    name, evidence="deployment is missing or ambiguous in live inventory"
                )
            )
            continue
        result.deployments.append(_deployment_hosting(name, matching[0], usages))

    detected = {d.detected for d in result.deployments}
    if "unknown" in detected or not detected:
        result.notes.append(
            "At least one configured deployment lacks complete hosting evidence; no overall match is asserted."
        )
    elif len(detected) == 1:
        result.detected_hosting = detected.pop()
    elif len(detected) > 1:
        result.detected_hosting = "mixed"
        result.notes.append(
            "Deployments are split across hosting versions. Feature availability "
            "differs per deployment, so a single hosting_version setting cannot "
            "describe this resource correctly."
        )

    if result.detected_hosting == "unknown":
        result.hosting_match = "unverified"
    elif result.detected_hosting == result.configured_hosting:
        result.hosting_match = "MATCH"
    else:
        result.hosting_match = "MISMATCH"
        result.notes.append(
            f"config/models.yaml declares hosting_version={result.configured_hosting!r} "
            f"but the platform shows {result.detected_hosting!r}. Later labs will "
            "promise features you do not have. Fix the config."
        )


# ---------------------------------------------------------------------------
# 2. Capability consequences
# ---------------------------------------------------------------------------


def load_capabilities(result: ProbeResult) -> None:
    """List matrix rows whose status is worse on the detected hosting version.

    ``config/compatibility.yaml`` stores status as a two-key map:
    ``{hosted_on_azure: <status>, hosted_on_anthropic: <status>}``. A row is a
    hosting *consequence* when those two values differ, or when the value for
    the detected hosting is ``missing``. That is a factual comparison rather
    than a keyword search over free text.
    """
    result.capabilities_lost.clear()
    path = _REPO_ROOT / "config" / "compatibility.yaml"
    if not path.exists():
        result.notes.append(f"{path} not found; cannot list capability consequences.")
        return

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rows = data.get("capabilities") or []
    hosting = result.detected_hosting
    if hosting not in (HOSTED_ON_AZURE, HOSTED_ON_ANTHROPIC):
        result.notes.append(
            "Hosting version unknown; capability list suppressed "
            "because no hosting evidence is available."
        )
        return

    mine_key = f"hosted_on_{hosting}"
    other_key = "hosted_on_anthropic" if hosting == HOSTED_ON_AZURE else "hosted_on_azure"
    # Ordered worst-to-best so "worse than the alternative" is a rank comparison.
    rank = {
        "missing": 0,
        "not_documented": 1,
        "conflict": 1,
        "custom": 2,
        "partial": 3,
        "preview": 4,
        "native": 5,
    }

    for row in rows:
        status = row.get("status")
        if not isinstance(status, dict):
            continue
        mine = str(status.get(mine_key, "")).strip()
        other = str(status.get(other_key, "")).strip()
        if not mine:
            continue
        worse = rank.get(mine, 9) < rank.get(other, 9)
        if not (worse or mine == "missing"):
            continue

        qualifier = row.get("qualifier") or {}
        note = ""
        if isinstance(qualifier, dict):
            note = str(
                qualifier.get(mine_key) or qualifier.get(hosting) or qualifier.get("both") or ""
            )
        result.capabilities_lost.append(
            {
                "capability": str(row.get("capability", "?")),
                "scope": str(row.get("scope", "")),
                "status": mine,
                "status_on_alternative": other or "n/a",
                "workshop_treatment": str(row.get("workshop_treatment", "")),
                "note": note,
            }
        )

    result.capabilities_lost.sort(key=lambda c: (rank.get(c["status"], 9), c["capability"]))


# ---------------------------------------------------------------------------
# 3. Capacity
# ---------------------------------------------------------------------------


def compute_capacity(result: ProbeResult, class_size: int) -> None:
    _, cfg = get_config()
    cap = cfg.capacity
    for role in ("sonnet", "opus"):
        spec = cfg.models.get(role)
        if spec is None:
            continue
        # This report adds presentation fields to the projected-load dictionary.
        load = cast(
            dict[str, Any],
            projected_class_load(
                spec, class_size, cap.avg_tokens_per_request, cap.synchronised_fraction
            ),
        )
        load["role"] = role
        load["over_limit"] = (
            load["rpm_utilisation"] > cap.max_pool_utilisation
            or load["tpm_utilisation"] > cap.max_pool_utilisation
        )
        result.capacity.append(load)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render(result: ProbeResult, show: str) -> None:
    if show in ("all", "hosting"):
        print("\nHosting version")
        if not result.deployments:
            print("  (no Claude deployments found)")
        for d in result.deployments:
            label = {
                HOSTED_ON_AZURE: "hosted-on-azure",
                HOSTED_ON_ANTHROPIC: "hosted-on-anthropic",
            }.get(d.detected, "unknown")
            print(f"  {d.deployment:<20} {label:<20} evidence: {d.evidence}")
        print(
            f"  configured: {result.configured_hosting}   "
            f"detected: {result.detected_hosting}   {result.hosting_match}"
        )

    if show in ("all", "capabilities"):
        print("\nCapabilities that are worse or missing on this hosting version")
        if not result.capabilities_lost:
            print("  none identified from config/compatibility.yaml")
        for c in result.capabilities_lost:
            print(
                f"  - {c['capability']:<34} {c['status']:<15} "
                f"(alternative hosting: {c['status_on_alternative']})"
            )
            if c["note"]:
                print(f"      {c['note']}")

    if show in ("all", "capacity"):
        print("\nCapacity")
        for c in result.capacity:
            verdict = "OVER" if c.get("over_limit") else "OK"
            binding = "ITPM" if c["binding_constraint"] == "tpm" else "RPM"
            print(
                f"  {c['role']:<8} {c['deployment_rpm']:>4} RPM / "
                f"{c['deployment_tpm']:>7,} ITPM  "
                f"{c['concurrent_requests']:>3} concurrent -> "
                f"RPM {c['rpm_utilisation'] * 100:>3.0f}%, "
                f"ITPM {c['tpm_utilisation'] * 100:>4.0f}%   "
                f"BINDING: {binding:<4} {verdict}"
            )

    if result.notes:
        print("\nNotes")
        for n in result.notes:
            print(f"  ! {n}")


def main() -> int:
    ap = argparse.ArgumentParser(description="notebook 01 architecture and hosting probe")
    ap.add_argument("--show", choices=["all", "hosting", "capabilities", "capacity"], default="all")
    ap.add_argument("--class-size", type=int, default=12)
    ap.add_argument(
        "--json", dest="json_path", default=None, help="also write the result as JSON to this path"
    )
    args = ap.parse_args()

    _, models = get_config()
    result = ProbeResult(
        resource=models.foundry.resource or "",
        region=models.foundry.region or "",
        configured_hosting=models.foundry.hosting_version or "",
    )

    claude_deployments = sorted(
        {
            spec.deployment
            for spec in models.models.values()
            if "claude" in (spec.model_id or spec.deployment or "").lower()
        }
    )

    if args.show in ("all", "hosting", "capabilities"):
        if not result.region:
            result.notes.append(
                "foundry.region is not set in config/models.yaml; hosting detection needs it."
            )
        else:
            detect_hosting(result, result.resource, result.region, claude_deployments)

    if args.show in ("all", "capabilities"):
        load_capabilities(result)

    if args.show in ("all", "capacity"):
        compute_capacity(result, args.class_size)

    render(result, args.show)

    if args.json_path:
        out = Path(args.json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")
        print(f"\nWrote {out}")

    return (
        1
        if args.show in ("all", "hosting", "capabilities") and result.hosting_match != "MATCH"
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
