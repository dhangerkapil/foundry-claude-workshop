from __future__ import annotations

import os
import re
import runpy
import warnings
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

COMPATIBILITY_PATH = Path("config") / "compatibility.yaml"
REQUIRED_ROW_KEYS = {
    "area",
    "capability",
    "evidence",
    "last_verified",
    "next_review",
    "owner",
    "qualifier",
    "scope",
    "source_pin",
    "source_urls",
    "status",
    "verification_method",
    "workshop_treatment",
}
REQUIRED_STATUS_KEYS = {"hosted_on_azure", "hosted_on_anthropic"}
STATUS_ENUM = {"native", "partial", "custom", "missing", "not_documented", "preview", "conflict"}
SCOPE_ENUM = {"claude-model-api", "foundry-platform", "claude-agent-sdk", "agent-framework"}


def compatibility_rows() -> list[dict[str, Any]]:
    raw = yaml.safe_load(COMPATIBILITY_PATH.read_text(encoding="utf-8"))
    return raw["capabilities"]


def compatibility_meta() -> dict[str, Any]:
    raw = yaml.safe_load(COMPATIBILITY_PATH.read_text(encoding="utf-8"))
    return raw["meta"]


def as_date(value: object) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def test_compatibility_rows_have_required_schema_keys() -> None:
    for row in compatibility_rows():
        missing = REQUIRED_ROW_KEYS - set(row)
        assert not missing, f"{row.get('capability', '<unknown>')} missing keys: {sorted(missing)}"


def test_compatibility_status_shape_and_enums() -> None:
    for row in compatibility_rows():
        capability = row["capability"]
        status = row["status"]
        assert isinstance(status, dict), f"{capability} status must be a dict"
        assert set(status) == REQUIRED_STATUS_KEYS, f"{capability} status keys are wrong"
        invalid = {value for value in status.values() if value not in STATUS_ENUM}
        assert not invalid, f"{capability} has invalid status values: {sorted(invalid)}"


def test_compatibility_scopes_and_capability_ids_are_valid() -> None:
    rows = compatibility_rows()
    ids = [row["capability"] for row in rows]
    duplicates = sorted({capability for capability in ids if ids.count(capability) > 1})

    assert not duplicates, f"Duplicate capability ids: {duplicates}"
    for row in rows:
        assert row["scope"] in SCOPE_ENUM, f"{row['capability']} has invalid scope {row['scope']!r}"


def test_every_capability_area_is_declared_in_meta() -> None:
    declared = {area["id"] for area in compatibility_meta()["areas"]}
    for row in compatibility_rows():
        assert row["area"] in declared, (
            f"{row['capability']} has area {row['area']!r} which is not in meta.areas"
        )


def test_every_declared_area_is_used_and_has_a_concept_doc() -> None:
    used = {row["area"] for row in compatibility_rows()}
    for area in compatibility_meta()["areas"]:
        assert area["id"] in used, f"meta.areas declares {area['id']!r} but no capability uses it"
        for key in ("title", "doc", "summary"):
            assert area.get(key), f"area {area['id']} is missing {key}"
        assert Path(area["doc"]).exists(), f"area {area['id']} points at missing doc {area['doc']}"


def test_area_ids_are_unique_and_kebab_case() -> None:
    ids = [area["id"] for area in compatibility_meta()["areas"]]
    assert len(ids) == len(set(ids)), f"duplicate area ids: {ids}"
    for area_id in ids:
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", area_id), f"{area_id} is not kebab-case"


def test_every_area_maps_to_labs_that_exist_in_the_catalog() -> None:
    """The notebook index in each concept doc is generated from these ids.

    A typo here would not fail the renderer - it would silently produce a deep
    dive with no notebooks, which is exactly the "docs claim something the repo
    does not have" failure this layer exists to prevent.
    """
    catalog = yaml.safe_load(
        (Path("config") / "lab-catalog.yaml").read_text(encoding="utf-8")
    )
    rows = catalog["labs"] if isinstance(catalog, dict) else catalog
    known = {int(lab["id"]) for lab in rows}

    for area in compatibility_meta()["areas"]:
        labs = area.get("labs")
        assert isinstance(labs, list) and labs, f"{area['id']} must declare a non-empty labs list"
        unknown = [i for i in labs if int(i) not in known]
        assert not unknown, f"{area['id']} references labs not in the catalog: {unknown}"


def test_concept_docs_have_both_generated_block_markers() -> None:
    """Both markers must be present or the renderer raises SystemExit in CI."""
    for area in compatibility_meta()["areas"]:
        text = Path(area["doc"]).read_text(encoding="utf-8")
        for marker in (
            "<!-- BEGIN GENERATED: capability-table -->",
            "<!-- END GENERATED: capability-table -->",
            "<!-- BEGIN GENERATED: notebooks -->",
            "<!-- END GENERATED: notebooks -->",
        ):
            assert marker in text, f"{area['doc']} is missing {marker}"


def test_compatibility_source_urls_are_https_lists() -> None:
    for row in compatibility_rows():
        urls = row["source_urls"]
        assert isinstance(urls, list), f"{row['capability']} source_urls must be a list"
        assert urls, f"{row['capability']} source_urls must not be empty"
        non_https = [url for url in urls if not isinstance(url, str) or not url.startswith("https://")]
        assert not non_https, f"{row['capability']} has non-https source URLs: {non_https}"


def test_compatibility_review_dates_are_ordered_and_not_future_verified() -> None:
    today = date.today()
    for row in compatibility_rows():
        last_verified = as_date(row["last_verified"])
        next_review = as_date(row["next_review"])
        assert last_verified <= today, f"{row['capability']} last_verified is in the future"
        assert next_review > last_verified, (
            f"{row['capability']} next_review is not after last_verified"
        )


def test_compatibility_rows_are_not_past_next_review() -> None:
    today = date.today()
    stale = [
        row for row in compatibility_rows() if as_date(row["next_review"]) < today
    ]
    if not stale:
        return

    policy = compatibility_meta()["freshness_policy"]
    release = os.environ.get("FSI_WORKSHOP_RELEASE") == "1"
    blocking = [
        row for row in stale
        if release or policy[row["workshop_treatment"]]["release_blocking"]
    ]
    details = "\n- ".join(
        f"{row['capability']} "
        f"(next_review={as_date(row['next_review']).isoformat()}, owner={row['owner']})"
        for row in stale
    )
    message = (
        "Compatibility matrix rows are past next_review; verify sources and update "
        "evidence, last_verified, next_review, and source_pin:\n- " + details
    )
    assert not blocking, (
        message + "\nBlocking under FSI_WORKSHOP_RELEASE=1 or "
        "meta.freshness_policy.release_blocking: "
        + ", ".join(row["capability"] for row in blocking)
    )
    warnings.warn(message, UserWarning, stacklevel=2)


@pytest.mark.parametrize("release", [None, "0", "1"])
@pytest.mark.parametrize("release_blocking", [False, True])
@pytest.mark.parametrize("days_overdue", [0, 1])
def test_freshness_policy_handles_deadlines_and_release_mode(
    monkeypatch: pytest.MonkeyPatch,
    release: str | None,
    release_blocking: bool,
    days_overdue: int,
) -> None:
    """Exercise both failure paths and the warning path without aging repo data."""
    row = {
        "capability": "policy-probe",
        "next_review": (date.today() - timedelta(days=days_overdue)).isoformat(),
        "owner": "workshop-maintainer",
        "workshop_treatment": "demo",
    }
    monkeypatch.setitem(globals(), "compatibility_rows", lambda: [row])
    monkeypatch.setitem(globals(), "compatibility_meta", lambda: {
        "freshness_policy": {"demo": {"release_blocking": release_blocking}},
    })
    if release is None:
        monkeypatch.delenv("FSI_WORKSHOP_RELEASE", raising=False)
    else:
        monkeypatch.setenv("FSI_WORKSHOP_RELEASE", release)

    if days_overdue and (release == "1" or release_blocking):
        with pytest.raises(AssertionError, match="policy-probe"):
            test_compatibility_rows_are_not_past_next_review()
    elif days_overdue:
        with pytest.warns(UserWarning, match="policy-probe"):
            test_compatibility_rows_are_not_past_next_review()
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            test_compatibility_rows_are_not_past_next_review()


def test_matrix_rendering_is_calendar_independent(monkeypatch: pytest.MonkeyPatch) -> None:
    render = runpy.run_path("scripts/render_matrix.py")["render"]
    data = yaml.safe_load(COMPATIBILITY_PATH.read_text(encoding="utf-8"))
    expected = render(data)

    class FutureDate(date):
        @classmethod
        def today(cls) -> date:
            return cls(2100, 1, 1)

    monkeypatch.setattr("datetime.date", FutureDate)
    future_render = runpy.run_path("scripts/render_matrix.py")["render"]
    assert future_render(data) == expected
