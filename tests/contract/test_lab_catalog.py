"""Contract tests for config/lab-catalog.yaml.

The catalogue drives navigation and scheduling. A typo in a `state` value or a
`path` that points nowhere produces a workshop plan that looks fine on paper and
falls apart in the room, so the shape is enforced rather than trusted.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml
from scripts.workshop_catalog import REPO_ROOT, notebook_specs, published_notebooks

CATALOG_PATH = Path("config") / "lab-catalog.yaml"

REQUIRED_LAB_KEYS = {
    "id",
    "title",
    "track",
    "path",
    "tier",
    "duration_min",
    "live_priority",
    "state",
    "fsi_scenario",
    "deliverable",
}
STATE_ENUM = {"built", "drafted", "designed", "gated"}
TIER_ENUM = {"core", "core-choice", "advanced", "advanced-gated"}
PRIORITY_ENUM = {
    "required",
    "optional-live",
    "self-paced",
    "extension",
    "choose-agent-framework",
    "choose-agent-sdk",
}


def catalog() -> dict[str, Any]:
    return yaml.safe_load(CATALOG_PATH.read_text(encoding="utf-8"))


def labs() -> list[dict[str, Any]]:
    return catalog()["labs"]


def test_lab_rows_have_required_keys() -> None:
    for lab in labs():
        missing = REQUIRED_LAB_KEYS - set(lab)
        assert not missing, f"lab {lab.get('id', '?')} missing keys: {sorted(missing)}"


def test_lab_enums_are_valid() -> None:
    for lab in labs():
        assert lab["state"] in STATE_ENUM, f"lab {lab['id']} bad state {lab['state']!r}"
        assert lab["tier"] in TIER_ENUM, f"lab {lab['id']} bad tier {lab['tier']!r}"
        assert lab["live_priority"] in PRIORITY_ENUM, (
            f"lab {lab['id']} bad live_priority {lab['live_priority']!r}"
        )
        assert isinstance(lab["duration_min"], int) and lab["duration_min"] > 0


def test_lab_ids_are_unique_and_zero_padded() -> None:
    ids = [lab["id"] for lab in labs()]
    assert len(ids) == len(set(ids)), "duplicate lab ids"
    for lab_id in ids:
        assert isinstance(lab_id, str) and len(lab_id) == 2 and lab_id.isdigit(), (
            f"lab id {lab_id!r} must be a two-digit string such as '04'"
        )


def test_lab_tracks_exist() -> None:
    data = catalog()
    track_ids = {track["id"] for track in data["tracks"]}
    for lab in data["labs"]:
        assert lab["track"] in track_ids, f"lab {lab['id']} references unknown track"


def test_built_labs_have_a_real_directory() -> None:
    """A lab may only claim `built` if its directory actually exists.

    `drafted` and `designed` labs are allowed to point at a path that does not
    exist yet - that is the point of the state. `built` is a claim about
    reality and is checked against reality.
    """
    for lab in labs():
        if lab["state"] != "built":
            continue
        path = Path(lab["path"])
        assert path.is_dir(), f"lab {lab['id']} is marked built but {path} does not exist"


def test_gated_and_blocked_labs_say_why() -> None:
    for lab in labs():
        if lab["state"] == "gated":
            assert lab.get("blocked_on"), (
                f"lab {lab['id']} is gated but does not say what it is blocked on"
            )


def test_every_directory_with_notebooks_is_claimed_by_the_catalogue() -> None:
    """A lab directory containing notebooks must be reachable from the catalogue.

    This is the check that `test_built_labs_have_a_real_directory` cannot make.
    That test walks catalogue -> disk, so a catalogue entry whose `path` has a
    typo simply looks like a lab that has not been built yet. This test walks
    disk -> catalogue and catches the opposite error: real lab content that the
    catalogue points past.

    It found `06-model-behaviour/` in the catalogue when the
    directory on disk was `06-model-behavior-and-caching/`.

    The track list is derived from the catalogue rather than hard-coded. It used
    to be a literal list of four, which silently excluded `foundry-agent-service`
    - so the three labs with the most Foundry-specific
    content were never checked by the test written to catch exactly this.
    """
    catalogued = {Path(lab["path"]).as_posix().rstrip("/") for lab in labs()}
    tracks = sorted({Path(lab["path"]).parts[0] for lab in labs()})

    unclaimed: list[str] = []
    for track in tracks:
        root = Path(track)
        if not root.is_dir():
            continue
        # Notebooks sitting directly in a track root are as much a real lab as
        # ones in a numbered subdirectory, and are easier to leave unclaimed.
        if any(root.glob("*.ipynb")) and root.as_posix().rstrip("/") not in catalogued:
            unclaimed.append(root.as_posix())
        for child in sorted(p for p in root.iterdir() if p.is_dir()):
            if not any(child.glob("*.ipynb")):
                continue
            if child.as_posix().rstrip("/") not in catalogued:
                unclaimed.append(child.as_posix())

    assert not unclaimed, (
        "these directories contain notebooks but no catalogue entry points at "
        f"them: {unclaimed}"
    )

# Sections that used to live in a per-lab README. The lab folders are gone, but
# these are the parts a facilitator and a risk reviewer ask for, so they now
# live in the matching deep dive and are pinned here so they cannot quietly
# disappear a second time.
PRACTICAL_SECTIONS = (
    "Prerequisites and cost ceiling",
    "Data classification",
    "Minimum live path and safe stop point",
    "Knowledge check",
    "Stretch challenge",
    "Accessibility notes",
)


def built_labs() -> list[dict[str, Any]]:
    return [lab for lab in labs() if lab["state"] == "built"]


def test_built_labs_have_a_readme() -> None:
    """A `built` lab is one a delegate can be pointed at, and pointing someone at
    a directory of notebooks with no README is pointing them at nothing.

    Notebooks are now flat within a track rather than in per-lab folders, so the
    README that has to exist is the track's.
    """
    missing = [
        lab["id"] for lab in built_labs() if not (Path(lab["path"]) / "README.md").is_file()
    ]
    assert not missing, f"labs marked built with no README.md: {missing}"


def test_built_labs_declare_notebooks_that_exist() -> None:
    """The catalogue names notebook files explicitly now that they are flat.

    A directory glob used to hide a rename: the file changed name, the glob
    still found four notebooks, and every generated table stayed plausible while
    pointing at nothing. Naming them means a rename fails here instead.
    """
    missing: list[str] = []
    for lab in built_labs():
        for name in lab.get("notebooks") or []:
            if not (Path(lab["path"]) / name).is_file():
                missing.append(f"{lab['id']}: {lab['path']}{name}")
    assert not missing, f"catalogue declares notebooks that do not exist: {missing}"


def test_specs_and_published_notebooks_have_catalogue_owners() -> None:
    """Built specs/outputs are bijective; designed specs are reserved WIP only."""
    data = catalog()
    specs = notebook_specs(data)
    published = published_notebooks(data)
    assert [REPO_ROOT / path.relative_to(REPO_ROOT / "notebooks_src").with_suffix(".ipynb")
            for path in specs] == published
    on_disk = {
        notebook for folder in REPO_ROOT.iterdir()
        if folder.is_dir() and re.match(r"^\d{2,}-", folder.name)
        for notebook in folder.rglob("*.ipynb")
    }
    assert set(published) == on_disk, (
        f"catalogue-only notebooks: {set(published) - on_disk}; "
        f"uncatalogued outputs: {on_disk - set(published)}"
    )


def test_catalogue_display_metadata_covers_every_published_module() -> None:
    data = catalog()
    matrix = yaml.safe_load(Path("config/compatibility.yaml").read_text(encoding="utf-8"))
    areas = matrix["meta"]["areas"]
    phase_ids = [lid for phase in data["phases"] for lid in phase["modules"]]
    assert len(phase_ids) == len(set(phase_ids)), "a module appears in multiple learning phases"
    assert set(phase_ids) <= {lab["id"] for lab in data["labs"]}
    published_ids = []
    for lab in built_labs():
        if not lab.get("notebooks"):
            continue
        published_ids.append(lab["id"])
        assert lab["path"] in data["folders"], f"module {lab['id']} has no folder metadata"
        metadata = data["folders"][lab["path"]]
        for field in ("blurb", "sdk", "runs_where", "overview"):
            assert metadata.get(field), f"{lab['path']} missing {field}"
        overview = metadata["overview"]
        assert overview["group"] in {"core", "agents"}
        required = ("title", "scenario") if overview["group"] == "core" else ("description",)
        assert all(overview.get(field) for field in required)
        docs = {area["doc"] for area in areas if int(lab["id"]) in area.get("labs", [])}
        assert lab.get("concept_doc") in docs, f"module {lab['id']} concept doc disagrees with its area"
        assert Path(lab["concept_doc"]).is_file()
    assert [lid for lid in phase_ids if lid in published_ids] == published_ids, (
        "learning phases must include every built notebook module in catalogue order"
    )


def test_optional_requires_extras_names_real_dependency_groups() -> None:
    # The current Python floor is 3.10 (before stdlib tomllib). Extra names in
    # this repository are unquoted packaging identifiers on assignment lines.
    project = Path("pyproject.toml").read_text(encoding="utf-8")
    section = project.split("[project.optional-dependencies]", 1)[1].split("\n[", 1)[0]
    available = set(re.findall(r"(?m)^([a-z0-9-]+)\s*=", section))
    assert available, "no optional dependency groups found in pyproject.toml"
    for lab in labs():
        extras = lab.get("requires_extras", [])
        assert isinstance(extras, list), f"module {lab['id']} requires_extras must be a list"
        assert all(isinstance(extra, str) for extra in extras)
        assert len(extras) == len(set(extras)), f"module {lab['id']} repeats an extra"
        assert set(extras) <= available, f"module {lab['id']} unknown extras: {set(extras) - available}"


def test_deep_dives_carry_the_practical_sections() -> None:
    """The practical guidance survived the move out of the per-lab READMEs.

    Sections 4, 5, 11, 12, 17 and 18 of the old lab template were the ones a
    bank's reviewers actually read: what it costs, what data it touches, where
    you can stop safely, and whether the learner understood any of it. When the
    lab folders were flattened these were the easiest thing to lose, because
    nothing else in the repository referenced them.
    """
    areas = yaml.safe_load(
        (Path("config") / "compatibility.yaml").read_text(encoding="utf-8")
    )["meta"]["areas"]

    problems: list[str] = []
    for area in areas:
        if not area.get("labs"):
            continue
        built_ids = {int(lab["id"]) for lab in built_labs()}
        if not set(area["labs"]) & built_ids:
            continue  # nothing built for this area yet, nothing to carry over

        doc = Path(area["doc"])
        text = doc.read_text(encoding="utf-8")
        if "## Running this in practice" not in text:
            problems.append(f"{doc}: no 'Running this in practice' section")
            continue
        for title in PRACTICAL_SECTIONS:
            if not re.search(rf"^#{{3,4}} {re.escape(title)}$", text, re.M):
                problems.append(f"{doc}: missing '{title}'")

    assert not problems, "practical guidance lost in the flattening:\n  " + "\n  ".join(
        problems
    )
