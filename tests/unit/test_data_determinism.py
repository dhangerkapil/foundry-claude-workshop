"""Committed synthetic data must be byte-for-byte what the generator produces.

Lab answer keys, evaluation fixtures and the notebook 40 MCP checks are pinned to
these files, so a hand edit or a generator change without a regenerate would
silently move the ground truth. Regenerating into a temporary directory and
comparing bytes catches both, along with files the generator no longer writes.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from fsi_workshop import generate_data
from fsi_workshop.data import data_dir
from fsi_workshop.datasets.build import build_meridian
from fsi_workshop.generate_data import (
    DATASET_IDS,
    build_artifacts,
    check_committed,
    generate_all,
    main,
    stale_files,
)

DATA = data_dir()
FIX = "run `python -m fsi_workshop.generate_data` and commit the result"


def _files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


@pytest.fixture(scope="module")
def generated(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("data")
    generate_all(out_root=root)
    return root


def test_generated_files_match_the_committed_bytes(generated: Path) -> None:
    produced = _files(generated)
    assert len(produced) > 100, "the generator wrote far fewer files than expected"
    mismatched = [rel for rel in produced
                  if not (DATA / rel).is_file()
                  or (DATA / rel).read_bytes() != (generated / rel).read_bytes()]
    assert not mismatched, f"generated files differ from the committed copies ({FIX}):\n  " + (
        "\n  ".join(mismatched))


def test_every_committed_data_file_comes_from_the_generator(generated: Path) -> None:
    stale = stale_files(DATA, _files(generated))
    assert not stale, f"committed files the generator does not write ({FIX}):\n  " + (
        "\n  ".join(stale))


def test_only_rewrites_the_selected_dataset_and_the_readme(tmp_path: Path) -> None:
    generate_all(only=["D05"], out_root=tmp_path)
    written = _files(tmp_path)
    assert "synthetic/README.md" in written
    assert "synthetic/policy_corpus/golden_qa.jsonl" in written
    outside = [rel for rel in written if rel != "synthetic/README.md"
               and not rel.startswith(("synthetic/policy_corpus/", "schemas/policy_"))]
    assert not outside, f"--only D05 wrote files of other datasets: {outside}"


def test_unknown_dataset_ids_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="D99"):
        generate_all(only=["D99"], out_root=tmp_path)
    assert "D08" in DATASET_IDS


def test_another_seed_never_builds_anchors_for_the_wrong_people(tmp_path: Path) -> None:
    # A2 and A4 copy rows that only the default seed produces; seed 42 puts other people there.
    for build in (lambda: build_meridian(42), lambda: generate_all(seed=42, out_root=tmp_path),
                  lambda: check_committed(42)):
        with pytest.raises(ValueError, match="default seed"):
            build()
    assert not _files(tmp_path), "a refused run must not write anything"
    assert main(["--seed", "42", "--out", str(tmp_path)]) == 2

    groups, inventory = build_artifacts(42)
    assert set(groups) == {"core", "readme"} and not groups["readme"]
    assert {row.dataset for row in inventory} == {"core"}
    generate_all(seed=42, only=["core"], out_root=tmp_path)
    written = _files(tmp_path)
    assert "synthetic/complaints.jsonl" in written
    assert not [rel for rel in written if "crosswalk" in rel or rel.endswith("README.md")]


def test_the_console_command_refuses_another_seed_without_a_traceback(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from fsi_workshop import cli

    # A broken guard would write here instead of over the committed data.
    monkeypatch.setattr(generate_data, "data_dir", lambda: tmp_path)
    with pytest.raises(SystemExit, match="default seed") as stop:
        cli.main(["generate-data", "--seed", "42"])
    assert "default seed" in str(stop.value.code), "the exit message is the reason"
    assert not _files(tmp_path)
