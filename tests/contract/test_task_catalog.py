"""Contract tests for the workshop task catalog (catalog/tasks/*.yaml).

The catalog drives the site's pillar pages, the per-task pages and the board.
A duplicate id, a lab number that points nowhere or an invented Zero Trust
reference would ship silently to customers, so the shape is enforced here.
See research section 8.6 for the field specification.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from jsonschema import Draft202012Validator

CATALOG_DIR = Path("catalog")
SCHEMA_PATH = CATALOG_DIR / "schema.json"
TASKS_DIR = CATALOG_DIR / "tasks"

EXPECTED_PILLARS = {
    "foundations": "FND",
    "claude-on-foundry": "CLD",
    "tools-mcp-skills": "TLS",
    "knowledge-iq": "KNW",
    "frameworks-orchestration": "ORC",
    "hosted-agents": "HST",
    "evaluate-observe": "EVL",
    "secure-govern": "SEC",
    "operate-cost": "OPS",
}

# Planned notebooks 37-62 (research section 10). They are valid lab references
# before they are built; anything else must exist on disk.
PLANNED_LABS = set(range(37, 63))


def _expand(spec: str) -> set[str]:
    ids: set[str] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-")
            ids.update(f"AI_{n:03d}" for n in range(int(lo), int(hi) + 1))
        else:
            ids.add(f"AI_{int(part):03d}")
    return ids


# ZT AI cross-reference map, copied from research section 8.6 (IDs only).
ALLOWED_ZT_REFS = set().union(
    _expand("000, 003-006, 012, 017-019, 084, 149, 184, 185, 188, 189"),
    _expand("001, 002, 118, 148, 177, 186, 187"),
    _expand("047, 050, 054, 061, 097, 101, 131, 164, 179"),
    _expand("025, 029, 031, 072, 103, 191, 192"),
    _expand("069, 075, 077, 105, 107, 128, 170, 171"),
    _expand("081-083, 102"),
    _expand("045, 089, 091, 096, 104, 106, 134, 162, 173, 174, 182"),
)


def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def pillars() -> dict[str, dict[str, Any]]:
    return {p.stem: _load(p) for p in sorted(TASKS_DIR.glob("*.yaml"))}


@pytest.fixture(scope="module")
def built_labs() -> set[int]:
    labs = {0} if Path("00-setup").is_dir() else set()
    for folder in Path(".").glob("[0-9][0-9]-*"):
        if not folder.is_dir():
            continue
        for item in folder.iterdir():
            m = re.match(r"^(\d{2})-", item.name)
            if m:
                labs.add(int(m.group(1)))
    return labs


def test_schema_is_valid(schema: dict[str, Any]) -> None:
    Draft202012Validator.check_schema(schema)


def test_expected_pillar_files(pillars: dict[str, dict[str, Any]]) -> None:
    assert set(pillars) == set(EXPECTED_PILLARS)
    for slug, data in pillars.items():
        assert data["pillar"] == slug
        assert data["prefix"] == EXPECTED_PILLARS[slug]
    assert sorted(d["order"] for d in pillars.values()) == list(range(1, 10))


def test_files_match_schema(schema: dict[str, Any], pillars: dict[str, dict[str, Any]]) -> None:
    validator = Draft202012Validator(schema)
    errors = [
        f"{slug}: {'/'.join(map(str, e.path))}: {e.message}"
        for slug, data in pillars.items()
        for e in validator.iter_errors(data)
    ]
    assert not errors, "\n".join(errors)


def test_task_counts(pillars: dict[str, dict[str, Any]]) -> None:
    for slug, data in pillars.items():
        assert 8 <= len(data["tasks"]) <= 15, slug


def test_ids_unique_prefixed_and_sequential(pillars: dict[str, dict[str, Any]]) -> None:
    seen: set[str] = set()
    for slug, data in pillars.items():
        prefix = EXPECTED_PILLARS[slug]
        ids = [t["id"] for t in data["tasks"]]
        assert all(i.startswith(prefix + "-") for i in ids), slug
        assert ids == [f"{prefix}-{n:03d}" for n in range(1, len(ids) + 1)], slug
        dupes = seen & set(ids)
        assert not dupes, dupes
        seen.update(ids)


def test_area_and_swimlane_declared(pillars: dict[str, dict[str, Any]]) -> None:
    for slug, data in pillars.items():
        lanes = {(a["name"], s) for a in data["areas"] for s in a["swimlanes"]}
        for task in data["tasks"]:
            assert (task["area"], task["swimlane"]) in lanes, f"{slug} {task['id']}"


def test_labs_exist_or_are_planned(
    pillars: dict[str, dict[str, Any]], built_labs: set[int]
) -> None:
    assert 0 in built_labs, "00-setup is lab 0"
    valid = built_labs | PLANNED_LABS
    for data in pillars.values():
        for task in data["tasks"]:
            for lab in task["labs"]:
                assert lab in valid, f"{task['id']} references lab {lab}"


def test_zt_refs_are_from_the_cross_reference_map(pillars: dict[str, dict[str, Any]]) -> None:
    for data in pillars.values():
        for task in data["tasks"]:
            unknown = set(task.get("zt_refs", [])) - ALLOWED_ZT_REFS
            assert not unknown, f"{task['id']}: {sorted(unknown)}"


def test_checks_are_well_formed(pillars: dict[str, dict[str, Any]]) -> None:
    pattern = re.compile(r"^RA-[A-Z]\d{2}$")
    for data in pillars.values():
        for task in data["tasks"]:
            for check in task.get("checks", []):
                assert pattern.match(check), f"{task['id']}: {check}"


def test_prose_style(pillars: dict[str, dict[str, Any]]) -> None:
    banned = re.compile(r"Azure AI Foundry|\bproduction\b|[–—]")
    for data in pillars.values():
        for task in data["tasks"]:
            for field in ("title", "overview", "fsi_angle"):
                text = task.get(field, "")
                assert not banned.search(text), f"{task['id']} {field}"
