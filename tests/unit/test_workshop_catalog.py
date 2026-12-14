"""Mutation checks for catalogue additions and parallel notebook reservations."""

from pathlib import Path

import pytest
from scripts import build_notebooks
from scripts.workshop_catalog import deep_dive_folders, notebook_specs, published_notebooks


def module(number: int, state: str = "built", folder: str = "01-labs/") -> dict:
    return {"id": f"{number:02d}", "path": folder, "state": state,
            "notebooks": [f"{number:02d}-example.ipynb"]}


def write_spec(root: Path, lab: dict) -> Path:
    path = root / "notebooks_src" / lab["path"] / Path(lab["notebooks"][0]).with_suffix(".py")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#%% md\n# Example\n#%% code\nprint('example')\n", encoding="utf-8")
    return path


def test_designed_wip_spec_is_owned_but_not_published(tmp_path: Path) -> None:
    built, designed = module(1), module(2, "designed")
    expected = write_spec(tmp_path, built)
    write_spec(tmp_path, designed).write_text("WIP is deliberately not parseable Python", encoding="utf-8")
    catalog = {"labs": [built, designed]}
    assert notebook_specs(catalog, tmp_path) == [expected]
    assert published_notebooks(catalog, tmp_path) == [tmp_path / "01-labs/01-example.ipynb"]


def test_reserved_gap_passes_and_navigation_skips_it(tmp_path: Path, monkeypatch) -> None:
    labs = [module(1), module(2, "designed"), module(3)]
    first, last = write_spec(tmp_path, labs[0]), write_spec(tmp_path, labs[2])
    specs = notebook_specs({"labs": labs}, tmp_path)
    assert specs == [first, last]
    monkeypatch.setattr(build_notebooks, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(build_notebooks, "SRC_DIR", tmp_path / "notebooks_src")
    assert "03-example.ipynb" in "".join(build_notebooks.continuation_cell(first, specs)["source"])
    assert "all 2 notebooks" in "".join(build_notebooks.continuation_cell(last, specs)["source"])


@pytest.mark.parametrize("labs, message", [
    ([module(1), module(3)], "gap-free"),
    ([module(1), module(1, folder="02-other/")], "unique"),
    ([module(2), module(1)], "global number order"),
])
def test_invalid_number_sequences_fail(tmp_path: Path, labs: list[dict], message: str) -> None:
    for lab in labs:
        write_spec(tmp_path, lab)
    with pytest.raises(ValueError, match=message):
        notebook_specs({"labs": labs}, tmp_path)


def test_unclaimed_spec_fails(tmp_path: Path) -> None:
    first = module(1)
    write_spec(tmp_path, first)
    write_spec(tmp_path, module(2, folder="99-unclaimed/"))
    with pytest.raises(ValueError, match="unclaimed notebook spec"):
        notebook_specs({"labs": [first]}, tmp_path)


def test_built_module_requires_every_spec(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="built notebook has no spec"):
        notebook_specs({"labs": [module(1)]}, tmp_path)


def test_duplicate_spec_ownership_fails(tmp_path: Path) -> None:
    first = module(1)
    write_spec(tmp_path, first)
    with pytest.raises(ValueError, match="claimed by multiple modules"):
        notebook_specs({"labs": [first, dict(first, id="02")]}, tmp_path)


@pytest.mark.parametrize("state", ["drafted", "gated"])
def test_other_states_do_not_publish_or_reserve_specs(tmp_path: Path, state: str) -> None:
    lab = module(1, state)
    write_spec(tmp_path, lab)
    assert published_notebooks({"labs": [lab]}, tmp_path) == []
    with pytest.raises(ValueError, match="owner must be built or a designed reservation"):
        notebook_specs({"labs": [lab]}, tmp_path)


def test_new_compatibility_area_can_link_multiple_folders() -> None:
    catalog = {"labs": [module(1), module(2, folder="10-new/"), module(3, "designed")]}
    matrix = {"meta": {"areas": [{"doc": "docs/12-new.md", "labs": [1, 2, 3]}]}}
    assert deep_dive_folders(catalog, matrix) == {"docs/12-new.md": ["01-labs", "10-new"]}
