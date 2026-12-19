"""New catalogue rows must appear without renderer code changes."""

import copy

from scripts import render_readme as renderer
from scripts.workshop_catalog import built_labs, load_catalog, published_notebooks


def test_new_folder_module_and_phase_are_rendered_from_data() -> None:
    catalog = copy.deepcopy(load_catalog())
    next_notebook = len(published_notebooks(catalog)) + 1
    next_module = f"{max(int(lab['id']) for lab in catalog['labs']) + 1:02d}"
    folder = f"{max(int(path.split('-', 1)[0]) for path in catalog['folders']) + 1:02d}-next/"
    catalog["folders"][folder] = {
        "blurb": "another capability", "sdk": "example-sdk", "runs_where": "Your machine",
        "overview": {"group": "core", "title": "Next module", "scenario": "Next scenario"},
    }
    catalog["labs"].append({
        "id": next_module, "path": folder, "state": "built", "title": "Next module",
        "notebooks": [f"{next_notebook:02d}-next.ipynb"], "duration_min": 45, "fsi_scenario": "Next scenario",
        "concept_doc": "docs/12-next.md",
    })
    catalog["phases"].append({"title": "Next phase", "intro": "Next introduction.", "modules": [next_module]})
    labs = {lab["id"]: lab for lab in built_labs(catalog)}
    structure = renderer.render_structure(labs, catalog)
    assert "1 notebooks - another capability" in structure
    assert f"| `{folder}` | `example-sdk` | Your machine |" in structure
    path = renderer.render_learning_path(labs, catalog)
    assert "### Next phase" in path and f"{folder}{next_notebook:02d}-next.ipynb" in path
    assert f"**Total: {next_notebook} notebooks" in path
    assert "[12-next.md](../docs/12-next.md)" in renderer.render_track_index(labs, folder)
    assert "| Next module | Next scenario | 1 | 45 min |" in renderer.render_folder_times(catalog, "core")


def test_designed_reservations_do_not_inflate_readme_counts() -> None:
    catalog = copy.deepcopy(load_catalog())
    original = renderer.render_learning_path({lab["id"]: lab for lab in built_labs(catalog)}, catalog)
    # An id no real module uses, so the reservation cannot collide with a built lab.
    reserved = f"{max(int(lab['id']) for lab in catalog['labs']) + 1:02d}"
    catalog["labs"].append({"id": reserved, "state": "designed", "path": "99-next/",
                            "notebooks": ["99-next.ipynb"], "duration_min": 45})
    catalog["phases"].append({"title": "Future phase", "intro": "Not published", "modules": [reserved]})
    labs = {lab["id"]: lab for lab in built_labs(catalog)}
    learning = renderer.render_learning_path(labs, catalog)
    assert "Future phase" not in learning
    assert "99-next" not in learning
    assert learning == original


def test_completeness_counts_are_calculated_for_new_data(monkeypatch) -> None:
    monkeypatch.setattr(renderer.check_coverage, "_notebook_corpus", lambda: "feature-one")
    matrix = {"capabilities": [
        {"capability": "feature-one", "verification_method": "probed"},
        {"capability": "feature-two", "verification_method": "documented"},
    ]}
    catalog = {"labs": [{"state": "built"}, {"state": "designed"}, {"state": "gated"}]}
    block = renderer.render_completeness(catalog, matrix)
    assert "| Capabilities documented in the matrix | 2 of 2 |" in block
    assert "| Capabilities exercised in a runnable notebook | 1 of 2 |" in block
    assert "| Modules built, with notebooks you can run | 1 of 3 |" in block
    assert "| Modules specified but not yet built | 2 |" in block
    assert "rather than by reading docs | 1 |" in block


def test_completeness_separates_legacy_references_from_remaining_work(monkeypatch) -> None:
    monkeypatch.setattr(renderer.check_coverage, "_notebook_corpus", lambda: "")
    catalog = {"labs": [
        {"id": "01", "state": "built"},
        {"id": "02", "state": "designed"},
        {"id": "03", "state": "drafted"},
        {"id": "04", "state": "gated"},
        {"id": "05", "state": "designed", "planned_in": ["02", "03"]},
        {"id": "06", "state": "designed", "covered_by": "01"},
    ]}

    block = renderer.render_completeness(catalog, {"capabilities": []})

    assert "| Modules built, with notebooks you can run | 1 of 4 |" in block
    assert "| Modules specified but not yet built | 3 |" in block
    assert "| Legacy module IDs re-homed or covered elsewhere | 2 |" in block
