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

def detect_hosting(result: ProbeResult, resource: str, region: str,
                   claude_deployments: list[str]) -> None:
    """Classify each Claude deployment as Azure- or Anthropic-hosted.

    A deployment's capacity is drawn from exactly one quota pool. Anthropic
    models on Foundry expose two pools per model: one whose usage name ends in
    `.Azure` and one that does not. Whichever pool reports non-zero
    `currentValue` for that model is where the deployment actually runs.

    REJECTED: reading a `hostingVersion` style property off the deployment,
    because no such property is exposed on this resource - `az cognitiveservices
    account deployment show` returns model name, version, SKU and rate limits
    only. Quota consumption is the strongest evidence available without a
    portal.
    """
    ok, usages = _az("cognitiveservices", "usage", "list", "-l", region)
    if not ok or not isinstance(usages, list):
        result.notes.append(
            f"Could not read quota usage for region {region!r}: {usages}. "
            "Hosting version could not be established; validate the configured hosting type."
        )
        for name in claude_deployments:
            result.deployments.append(HostingEvidence(name, "unknown", "quota unreadable"))
        return

    by_name: dict[str, dict[str, Any]] = {}
    for u in usages:
        raw = (u.get("name") or {})
        key = raw.get("value") if isinstance(raw, dict) else str(raw)
        if key:
            by_name[key] = u

    for name in claude_deployments:
        azure_pool = next(
            (k for k in by_name if k.endswith(f".{name}.Azure") or k.endswith(f"{name}.Azure")),
            None,
        )
        anthropic_pool = next(
            (k for k in by_name
             if (k.endswith(f".{name}") or k.endswith(name)) and not k.endswith(".Azure")),
            None,
        )
        azure_entry = by_name.get(azure_pool) if azure_pool is not None else None
        anthropic_entry = by_name.get(anthropic_pool) if anthropic_pool is not None else None
        azure_used = float((azure_entry or {}).get("currentValue") or 0)
        anthropic_used = float((anthropic_entry or {}).get("currentValue") or 0)

        if azure_used > 0 and anthropic_used == 0:
            limit = (azure_entry or {}).get("limit")
            result.deployments.append(HostingEvidence(
                name, HOSTED_ON_AZURE,
                f"{azure_pool} consumed {azure_used:g}/{float(limit or 0):g}",
            ))
        elif anthropic_used > 0 and azure_used == 0:
            limit = (anthropic_entry or {}).get("limit")
            result.deployments.append(HostingEvidence(
                name, HOSTED_ON_ANTHROPIC,
                f"{anthropic_pool} consumed {anthropic_used:g}/{float(limit or 0):g}",
            ))
        else:
            result.deployments.append(HostingEvidence(
                name, "unknown",
                f"ambiguous: azure_pool={azure_used:g} anthropic_pool={anthropic_used:g}",
            ))

    detected = {d.detected for d in result.deployments if d.detected != "unknown"}
    if len(detected) == 1:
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
    path = _REPO_ROOT / "config" / "compatibility.yaml"
    if not path.exists():
        result.notes.append(f"{path} not found; cannot list capability consequences.")
        return

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rows = data.get("capabilities") or []
    hosting = (result.detected_hosting
               if result.detected_hosting in (HOSTED_ON_AZURE, HOSTED_ON_ANTHROPIC)
               else result.configured_hosting)
    if hosting not in (HOSTED_ON_AZURE, HOSTED_ON_ANTHROPIC):
        result.notes.append("Hosting version unknown; capability list suppressed "
                            "because no hosting evidence is available.")
        return

    mine_key = f"hosted_on_{hosting}"
    other_key = ("hosted_on_anthropic" if hosting == HOSTED_ON_AZURE
                 else "hosted_on_azure")
    # Ordered worst-to-best so "worse than the alternative" is a rank comparison.
    rank = {"missing": 0, "not_documented": 1, "conflict": 1, "custom": 2,
            "partial": 3, "preview": 4, "native": 5}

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
            note = str(qualifier.get(mine_key)
                       or qualifier.get(hosting)
                       or qualifier.get("both")
                       or "")
        result.capabilities_lost.append({
            "capability": str(row.get("capability", "?")),
            "scope": str(row.get("scope", "")),
            "status": mine,
            "status_on_alternative": other or "n/a",
            "workshop_treatment": str(row.get("workshop_treatment", "")),
            "note": note,
        })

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
        load = cast(dict[str, Any], projected_class_load(
            spec, class_size, cap.avg_tokens_per_request, cap.synchronised_fraction
        ))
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
        print(f"  configured: {result.configured_hosting}   "
              f"detected: {result.detected_hosting}   {result.hosting_match}")

    if show in ("all", "capabilities"):
        print("\nCapabilities that are worse or missing on this hosting version")
        if not result.capabilities_lost:
            print("  none identified from config/compatibility.yaml")
        for c in result.capabilities_lost:
            print(f"  - {c['capability']:<34} {c['status']:<15} "
                  f"(alternative hosting: {c['status_on_alternative']})")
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
    ap.add_argument("--show", choices=["all", "hosting", "capabilities", "capacity"],
                    default="all")
    ap.add_argument("--class-size", type=int, default=12)
    ap.add_argument("--json", dest="json_path", default=None,
                    help="also write the result as JSON to this path")
    args = ap.parse_args()

    _, models = get_config()
    result = ProbeResult(
        resource=models.foundry.resource or "",
        region=models.foundry.region or "",
        configured_hosting=models.foundry.hosting_version or "",
    )

    claude_deployments = sorted({
        spec.deployment for spec in models.models.values()
        if "claude" in (spec.model_id or spec.deployment or "").lower()
    })

    if args.show in ("all", "hosting", "capabilities"):
        if not result.region:
            result.notes.append("foundry.region is not set in config/models.yaml; "
                                "hosting detection needs it.")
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

    return 1 if result.hosting_match == "MISMATCH" else 0


if __name__ == "__main__":
    raise SystemExit(main())
