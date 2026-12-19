"""Shared catalogue order and repository source discovery for offline tooling."""

from __future__ import annotations

import os
import re
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    "node_modules", ".venv", ".artifacts", ".archive", ".git", ".agents",
    ".pytest_cache", ".ruff_cache", "__pycache__",
}


def load_catalog(repo_root: Path = REPO_ROOT) -> dict:
    return yaml.safe_load((repo_root / "config/lab-catalog.yaml").read_text(encoding="utf-8"))


def built_labs(catalog: dict | None = None) -> list[dict]:
    """Published modules, in catalogue teaching order (setup has no notebooks)."""
    data = load_catalog() if catalog is None else catalog
    return [lab for lab in data["labs"] if lab.get("state") == "built" and lab.get("notebooks")]


def published_notebooks(catalog: dict | None = None, repo_root: Path = REPO_ROOT) -> list[Path]:
    """One ordered notebook list for builds, navigation and contract checks."""
    data = load_catalog(repo_root) if catalog is None else catalog
    return [repo_root / lab["path"] / name for lab in built_labs(data) for name in lab["notebooks"]]


def notebook_specs(catalog: dict | None = None, repo_root: Path = REPO_ROOT) -> list[Path]:
    """Validate ownership/reservations and return only published specs, in teaching order.

    A designed module can reserve a number before its author creates a spec.
    Its work in progress is deliberately not built or included in navigation.
    An unclaimed spec is always an error, including one outside numbered folders.
    """
    data = load_catalog(repo_root) if catalog is None else catalog
    source_root = repo_root / "notebooks_src"
    owners: dict[Path, dict] = {}
    problems: list[str] = []
    numbers: list[int] = []
    for lab in data["labs"]:
        folder = Path(lab["path"])
        if folder.is_absolute() or ".." in folder.parts:
            problems.append(f"module {lab['id']}: path must stay within the repository")
            continue
        for name in lab.get("notebooks") or []:
            match = re.fullmatch(r"(\d{2,})-[^/\\]+\.ipynb", name)
            if not match:
                problems.append(f"module {lab['id']}: invalid notebook filename {name!r}")
                continue
            relative = folder / Path(name).with_suffix(".py")
            if relative in owners:
                problems.append(f"{relative}: claimed by multiple modules")
            owners[relative] = lab
            if lab.get("state") in {"built", "designed"}:
                numbers.append(int(match.group(1)))
            if lab.get("state") == "built" and not (source_root / relative).is_file():
                problems.append(f"{relative}: built notebook has no spec")
    if sorted(numbers) != list(range(1, len(numbers) + 1)):
        problems.append("built and reserved notebook numbers must be unique and gap-free from 01")
    for spec in sorted(source_root.rglob("*.py")):
        relative = spec.relative_to(source_root)
        owner = owners.get(relative)
        if owner is None:
            problems.append(f"{relative}: unclaimed notebook spec")
        elif owner.get("state") not in {"built", "designed"}:
            problems.append(f"{relative}: spec owner must be built or a designed reservation")
    published = published_notebooks(data, repo_root)
    published_numbers = [int(path.stem.split("-", 1)[0]) for path in published]
    if published_numbers != sorted(published_numbers):
        problems.append("published notebook order in the catalogue must follow global number order")
    if problems:
        raise ValueError("notebook catalogue/spec mismatch:\n  " + "\n  ".join(problems))
    return [source_root / path.relative_to(repo_root).with_suffix(".py") for path in published]


def iter_markdown(repo_root: Path = REPO_ROOT) -> Iterator[Path]:
    """Walk maintained Markdown, pruning dependencies, generated sites and run state."""
    for root, dirs, files in os.walk(repo_root):
        current = Path(root)
        dirs[:] = sorted(
            name for name in dirs
            if name not in EXCLUDED_DIRS and not (current == repo_root and name == "site")
        )
        for name in sorted(files):
            if not name.endswith(".md"):
                continue
            path = current / name
            relative = path.relative_to(repo_root)
            if relative.parts[0] == "docs" and name.startswith("agentbus-"):
                continue
            yield path


def deep_dive_folders(catalog: dict | None = None, matrix: dict | None = None) -> dict[str, list[str]]:
    """Map each compatibility area doc to all of its published notebook folders."""
    data = load_catalog() if catalog is None else catalog
    if matrix is None:
        matrix = yaml.safe_load((REPO_ROOT / "config/compatibility.yaml").read_text(encoding="utf-8"))
    labs = {int(lab["id"]): lab for lab in built_labs(data)}
    folders: dict[str, list[str]] = defaultdict(list)
    for area in matrix["meta"]["areas"]:
        for lab_id in area.get("labs", []):
            lab = labs.get(int(lab_id))
            if lab:
                folder = lab["path"].rstrip("/")
                if folder not in folders[area["doc"]]:
                    folders[area["doc"]].append(folder)
    return dict(folders)
