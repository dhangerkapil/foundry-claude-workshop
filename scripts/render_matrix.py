"""Render `config/compatibility.yaml` into the published compatibility document.

This is the generator behind the workshop's central claim: a *living* record of
what works, what is degraded and what is missing when you run Claude on
Microsoft Foundry. The YAML is the source of truth. The markdown is a build
artefact and must never be hand-edited, because a hand-edit is exactly how a
living document quietly dies - the table says one thing, the YAML says another,
and nobody can tell which was checked most recently.

REJECTED: maintaining the markdown by hand, because there is no way to enforce
that `last_verified` dates, status enums and source pins stay consistent across
99 rows, and a stale row that still looks authoritative is worse than a missing
row.

REJECTED: generating this from live probes at render time, because most rows
cannot be probed without a subscription, a deployment and real spend, and a
document that silently degrades when a probe fails is not trustworthy. Evidence
is captured deliberately and recorded with a date.

Usage::

    python scripts\\render_matrix.py
    python scripts\\render_matrix.py --check   # exit 1 if the doc is stale
"""

from __future__ import annotations

import argparse
import datetime as dt
from collections import Counter, defaultdict
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "config" / "compatibility.yaml"
TARGET = REPO_ROOT / "docs" / "compatibility.md"

# Word labels, never colour or an icon alone. A screen reader and a monochrome
# terminal must convey the same information as a colour display.
STATUS_LABEL = {
    "native": "Native",
    "partial": "Partial",
    "custom": "Custom work",
    "missing": "Missing",
    "not_documented": "Not documented",
    "preview": "Preview",
    "conflict": "Conflicting sources",
}

STATUS_MEANING = {
    "native": "Works as Anthropic documents it, with no workshop-specific workaround.",
    "partial": "Works, but with a documented limitation. The qualifier column says which.",
    "custom": "Achievable only by building something yourself. The platform does not provide it.",
    "missing": "Not available on this hosting type. Plan around it.",
    "not_documented": "No primary source found either way. Treat as unverified, not as working.",
    "preview": "Available but prerelease. Do not build a customer commitment on it.",
    "conflict": "Primary sources disagree, or live behaviour disagrees with the documentation.",
}

SCOPE_TITLE = {
    "claude-model-api": "Claude model API",
    "foundry-platform": "Microsoft Foundry platform",
    "claude-agent-sdk": "Claude Agent SDK",
    "agent-framework": "Microsoft Agent Framework",
}

SCOPE_ORDER = ["claude-model-api", "claude-agent-sdk", "agent-framework",
               "foundry-platform"]


def _esc(text: object) -> str:
    """Make a value safe inside a markdown table cell."""
    s = "" if text is None else str(text)
    return s.replace("|", "\\|").replace("\n", " ").strip()


def _qualifier(row: dict) -> str:
    """Render the qualifier, which may be a string or a per-hosting dict.

    The YAML uses `{both: "..."}` when a limitation applies to both hosting
    types and `{hosted_on_azure: "...", hosted_on_anthropic: "..."}` when it
    differs. Printing the dict raw leaks Python syntax into a customer-facing
    document, so flatten it into readable prose.
    """
    q = row.get("qualifier")
    if not q:
        return "-"
    if isinstance(q, str):
        return _esc(q)
    if isinstance(q, dict):
        if set(q) == {"both"}:
            return _esc(q["both"])
        parts = []
        for key, label in (("hosted_on_azure", "Azure"),
                           ("hosted_on_anthropic", "Anthropic"),
                           ("both", "Both")):
            if q.get(key):
                parts.append(f"**{label}:** {_esc(q[key])}")
        for key, val in q.items():
            if key not in {"hosted_on_azure", "hosted_on_anthropic", "both"}:
                parts.append(f"**{_esc(key)}:** {_esc(val)}")
        return " ".join(parts) if parts else "-"
    return _esc(q)


def _sources(row: dict) -> str:
    urls = row.get("source_urls") or []
    if not urls:
        return "-"
    return " ".join(f"[{i}]({u})" for i, u in enumerate(urls, start=1))


def render(data: dict) -> str:
    caps = data["capabilities"]
    meta = data.get("meta", {}) or {}
    today = dt.date.today()

    def as_date(value: object) -> dt.date | None:
        if isinstance(value, dt.date):
            return value
        try:
            return dt.date.fromisoformat(str(value))
        except (TypeError, ValueError):
            return None

    lines: list[str] = []
    add = lines.append

    add("<!-- GENERATED FILE - DO NOT EDIT.")
    add("     Source of truth: config/compatibility.yaml")
    add("     Regenerate with: python scripts/render_matrix.py -->")
    add("")
    add("# Claude on Microsoft Foundry - capability compatibility matrix")
    add("")
    add("This is a living document. It records what works, what is degraded "
        "and what is missing when Claude models run on Microsoft Foundry, "
        "compared with the same models hosted by Anthropic.")
    add("")
    add("It exists because the gap is real and moves. Building a design on a "
        "capability that is missing on your hosting type is an expensive way "
        "to find out. Every row carries the date it was last checked and the "
        "primary sources it was checked against, so you can judge how much to "
        "trust it rather than taking it on faith.")
    add("")

    # --- headline numbers -------------------------------------------------
    az = Counter(c["status"]["hosted_on_azure"] for c in caps)
    an = Counter(c["status"]["hosted_on_anthropic"] for c in caps)
    degraded = [
        c for c in caps
        if c["status"]["hosted_on_azure"] != c["status"]["hosted_on_anthropic"]
    ]

    add(f"**{len(caps)} capabilities tracked.** "
        f"**{len(degraded)} carry a different status** on Hosted on Azure "
        "compared with Hosted on Anthropic. That count is a strict "
        "status-to-status comparison, so it understates the practical gap: a "
        "capability that is Partial on both hosting types can still be partial "
        "for different reasons. Read the qualifier, not just the count.")
    add("")
    add("| Status | Hosted on Azure | Hosted on Anthropic | Meaning |")
    add("| --- | ---: | ---: | --- |")
    for key in ["native", "partial", "preview", "custom", "conflict",
                "not_documented", "missing"]:
        if not az.get(key) and not an.get(key):
            continue
        add(f"| {STATUS_LABEL[key]} | {az.get(key, 0)} | {an.get(key, 0)} "
            f"| {STATUS_MEANING[key]} |")
    add("")

    # --- how to read ------------------------------------------------------
    add("## How to read this")
    add("")
    add("- **Hosted on Azure** and **Hosted on Anthropic** are the two hosting "
        "types for Claude on Microsoft Foundry. They are not interchangeable, "
        "and the portal label is not authoritative. Prove which one you are on "
        "by inspecting quota consumption for the `*.Azure` model pool - see "
        "`01-messages-api/01-hosting-and-capacity-probe.ipynb`.")
    add("- **Qualifier** is the limitation in plain words. Read it before you "
        "treat a Partial as a Native.")
    add("- **Verified** is the date a human last checked the row against the "
        "listed sources. A row past its review date is flagged below and "
        "should be treated as unverified.")
    add("- **Treatment** is how the workshop handles it: `core` is taught in "
        "the main path, `extension` is self-paced, `demo` is shown but not "
        "run by learners, `gated` needs a prerequisite or carries a caveat, "
        "`excluded` is deliberately out of scope.")
    add("")

    # --- the honest summary ----------------------------------------------
    missing_az = sorted(
        c["capability"] for c in caps
        if c["status"]["hosted_on_azure"] == "missing"
    )
    if missing_az:
        add("## What you give up on Hosted on Azure")
        add("")
        add("These capabilities are **missing** on Hosted on Azure. If your "
            "design depends on any of them, that is a blocking architectural "
            "constraint and not something a workaround makes go away.")
        add("")
        for cap in missing_az:
            row = next(c for c in caps if c["capability"] == cap)
            detail = _qualifier(row)
            if detail == "-":
                detail = _esc(row.get("evidence"))
            add(f"- `{cap}` - {detail}")
        add("")

    # --- stale rows -------------------------------------------------------
    stale = []
    for c in caps:
        nxt = as_date(c.get("next_review"))
        if nxt and nxt < today:
            stale.append((c["capability"], nxt))
    add("## Review status")
    add("")
    if stale:
        add(f"**{len(stale)} row(s) are past their review date.** Treat these "
            "as unverified until re-checked.")
        add("")
        add("| Capability | Review was due |")
        add("| --- | --- |")
        for cap, when in sorted(stale, key=lambda x: x[1]):
            add(f"| `{cap}` | {when.isoformat()} |")
    else:
        add("No rows are past their review date as of generation.")
    add("")

    # --- the tables -------------------------------------------------------
    by_scope: dict[str, list[dict]] = defaultdict(list)
    for c in caps:
        by_scope[c["scope"]].append(c)

    for scope in SCOPE_ORDER + [s for s in sorted(by_scope) if s not in SCOPE_ORDER]:
        rows = by_scope.get(scope)
        if not rows:
            continue
        add(f"## {SCOPE_TITLE.get(scope, scope)}")
        add("")
        add(f"{len(rows)} capabilities.")
        add("")
        add("| Capability | Hosted on Azure | Hosted on Anthropic | Qualifier "
            "| Treatment | Verified | Sources |")
        add("| --- | --- | --- | --- | --- | --- | --- |")
        for c in sorted(rows, key=lambda r: r["capability"]):
            a = STATUS_LABEL.get(c["status"]["hosted_on_azure"],
                                 c["status"]["hosted_on_azure"])
            b = STATUS_LABEL.get(c["status"]["hosted_on_anthropic"],
                                 c["status"]["hosted_on_anthropic"])
            add(
                f"| `{c['capability']}` | {a} | {b} "
                f"| {_qualifier(c)} "
                f"| {_esc(c.get('workshop_treatment')) or '-'} "
                f"| {_esc(c.get('last_verified'))} | {_sources(c)} |"
            )
        add("")

    # --- live-observed behaviour -----------------------------------------
    live = [c for c in caps if c.get("live_evidence")]
    if live:
        add("## What we actually observed against a live endpoint")
        add("")
        add("Documentation says what a platform is supposed to do. These rows "
            "record what it did. Where the two disagree, the observation wins "
            "and the disagreement is stated rather than smoothed over.")
        add("")
        dep = next((c.get("live_deployments") for c in live if c.get("live_deployments")), None)
        if dep:
            add(f"Probed against {_esc(dep)}. Behaviour is model-specific and "
                "version-specific; re-run the probes in "
                "the capability notebooks against your own deployment before "
                "relying on any of it.")
            add("")
        for c in sorted(live, key=lambda r: r["capability"]):
            add(f"### `{c['capability']}`")
            add("")
            when = _esc(c.get("live_verified")) or _esc(c.get("last_verified"))
            add(f"*Observed {when}.* {_esc(c['live_evidence'])}")
            add("")

    # --- evidence ---------------------------------------------------------
    add("## Evidence and verification method")
    add("")
    add("Each row below records what was actually observed and how. Rows "
        "verified by a live probe carry more weight than rows verified by "
        "reading documentation, and the method column says which you are "
        "getting.")
    add("")
    add("| Capability | Method | Evidence |")
    add("| --- | --- | --- |")
    for c in sorted(caps, key=lambda r: (r["scope"], r["capability"])):
        add(f"| `{c['capability']}` | {_esc(c.get('verification_method'))} "
            f"| {_esc(c.get('evidence'))} |")
    add("")

    add("## Contributing a correction")
    add("")
    add("Edit `config/compatibility.yaml`, not this file. Update "
        "`last_verified`, `next_review`, `evidence` and `source_urls` "
        "together - a status change without new evidence and a new date is "
        "not a correction, it is an opinion. Then run "
        "`python scripts/render_matrix.py` and commit both files.")
    add("")
    add("The contract test in `tests/contract/` enforces the schema, the "
        "status enum, id uniqueness and the date rules, so a malformed row "
        "fails CI rather than silently producing a wrong table.")
    add("")
    if meta:
        add("## Teaching areas")
        add("")
        add("The same 100 rows, grouped for learning rather than by API surface. Each "
            "area has a concept document explaining what the capability is, how it "
            "behaves on Foundry and which lab exercises it.")
        add("")
        add("| Area | What it covers |")
        add("| --- | --- |")
        for area in meta.get("areas", []) or []:
            # The matrix and the deep dives are siblings in docs/, so a `doc:`
            # value of `docs/07-tool-use.md` links as a bare filename.
            doc = str(area.get("doc", "")).replace("docs/", "", 1)
            add(f"| [{_esc(area.get('title'))}]({doc}) | {_esc(area.get('summary'))} |")
        add("")
        add("## Source metadata")
        add("")
        for k, v in meta.items():
            if k == "areas":
                # Rendered as the table above. Dumping the raw list here would
                # produce an unreadable single-line Python repr.
                continue
            add(f"- **{k}**: {_esc(v)}")
        add("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="do not write; exit 1 if the published doc is stale")
    args = ap.parse_args(argv)

    data = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    text = render(data)

    if args.check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != text:
            print(f"STALE: {TARGET.relative_to(REPO_ROOT)} does not match "
                  f"{SOURCE.relative_to(REPO_ROOT)}")
            print("Run: python scripts/render_matrix.py")
            return 1
        print(f"{TARGET.relative_to(REPO_ROOT)} is up to date")
        return 0

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text, encoding="utf-8")
    caps = data["capabilities"]
    print(f"wrote {TARGET.relative_to(REPO_ROOT)}  "
          f"({len(caps)} capabilities, {len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
