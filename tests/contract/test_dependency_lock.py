"""Check the package trust boundary independently of dependency resolution."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

NPM_REGISTRY = "https://registry.npmjs.org/"
BAD_VERSIONS = {
    "agent-framework": ("1.26.1", "1.26.2"),
    "durabletask": ("1.4.1", "1.4.2", "1.4.3"),
    "litellm": ("1.82.7", "1.82.8", "1.107.0"),
    "claude-agent-sdk": ("0.1.0", "0.2.120"),
    "mcp": ("1.8.0", "1.29.9", "2.0.0", "2.1.9"),
}


def _toml(path: str) -> dict:
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def test_python_support_and_development_group() -> None:
    project = _toml("pyproject.toml")
    supported = SpecifierSet(project["project"]["requires-python"])
    assert all(f"3.{minor}" in supported for minor in (11, 12, 13, 14))
    assert "3.10" not in supported and "3.15" not in supported
    assert project["tool"]["ruff"]["target-version"] == "py311"
    assert project["tool"]["mypy"]["python_version"] == "3.11"
    assert "dev" in project["dependency-groups"]
    assert "dev" not in project["project"]["optional-dependencies"]


@pytest.mark.parametrize("manifest", ["pyproject.toml", "governance/pyproject.toml"])
def test_constraints_reject_known_compromised_versions(manifest: str) -> None:
    uv = _toml(manifest)["tool"]["uv"]
    requirements = [Requirement(value) for value in uv["constraint-dependencies"]]
    constraints = {canonicalize_name(req.name): req.specifier for req in requirements}
    for package, versions in BAD_VERSIONS.items():
        assert package in constraints, f"{manifest} omits {package} protection"
        assert all(version not in constraints[package] for version in versions), package
    # A fixed UTC cutoff is reviewable and cannot drift on each install.
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", uv["exclude-newer"])


def test_framework_subpackages_are_exactly_pinned_without_meta_package() -> None:
    project = _toml("pyproject.toml")["project"]
    values = [*project["dependencies"]]
    for group in project["optional-dependencies"].values():
        values.extend(group)
    requirements = [Requirement(value) for value in values]
    assert not any(canonicalize_name(req.name) == "agent-framework" for req in requirements)
    packages = [req for req in requirements if req.name.startswith("agent-framework-")]
    assert packages
    for package in packages:
        pins = list(package.specifier)
        assert len(pins) == 1 and pins[0].operator == "==" and "*" not in pins[0].version


def test_redteam_does_not_install_on_python_314() -> None:
    redteam = _toml("pyproject.toml")["project"]["optional-dependencies"]["redteam"]
    for value in redteam:
        requirement = Requirement(value)
        assert requirement.marker is not None
        assert requirement.marker.evaluate({"python_version": "3.13", "extra": "redteam"})
        assert not requirement.marker.evaluate({"python_version": "3.14", "extra": "redteam"})


@pytest.mark.parametrize("lock_path", ["uv.lock", "governance/uv.lock"])
def test_locked_archives_have_sha256_and_no_compromised_packages(lock_path: str) -> None:
    lock = _toml(lock_path)
    manifest = str(Path(lock_path).with_name("pyproject.toml"))
    requirements = map(Requirement, _toml(manifest)["tool"]["uv"]["constraint-dependencies"])
    constraints = {
        canonicalize_name(req.name): req.specifier
        for req in requirements
    }
    packages = lock["package"]
    assert packages
    for package in packages:
        name, version = canonicalize_name(package["name"]), package["version"]
        assert version not in BAD_VERSIONS.get(name, ()), f"{lock_path}: {name}=={version}"
        if name in constraints:
            assert version in constraints[name], f"{lock_path}: {name}=={version} violates constraint"
        assert name != "agent-framework", f"{lock_path} installs the meta-package"
        if "registry" not in package["source"]:
            continue
        archives = [*package.get("wheels", [])]
        if "sdist" in package:
            archives.append(package["sdist"])
        assert archives, f"{name}=={version} has no locked distribution"
        for archive in archives:
            assert re.fullmatch(r"sha256:[a-f0-9]{64}", archive.get("hash", "")), name


@pytest.mark.parametrize("export", ["requirements/core.txt", "requirements/workshop.txt"])
def test_pip_exports_are_index_agnostic_and_match_lock_hashes(export: str) -> None:
    locked = {}
    for package in _toml("uv.lock")["package"]:
        archives = [*package.get("wheels", [])]
        if "sdist" in package:
            archives.append(package["sdist"])
        locked[(canonicalize_name(package["name"]), package["version"])] = {
            archive["hash"].removeprefix("sha256:") for archive in archives
        }
    records = Path(export).read_text(encoding="utf-8").replace("\\\n", "").splitlines()
    names = set()
    for line in records:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        assert not line.startswith("-"), f"{export} embeds an index, include, or editable: {line}"
        requirement = Requirement(line.split("--hash=", 1)[0].strip())
        assert requirement.url is None, f"{export} bypasses the user's package mirror"
        pins = list(requirement.specifier)
        assert len(pins) == 1 and pins[0].operator == "==" and "*" not in pins[0].version
        name = canonicalize_name(requirement.name)
        names.add(name)
        hashes = set(re.findall(r"--hash=sha256:([a-f0-9]{64})\b", line))
        assert hashes, f"{export}: {name} has no SHA256 hash"
        assert hashes <= locked[(name, pins[0].version)], f"{export}: {name} hashes drifted"
    assert {"anthropic", "azure-identity", "pydantic"} <= names
    if export.endswith("workshop.txt"):
        assert {"ipykernel", "nbclient", "nbformat", "azure-ai-projects", "pytest"} <= names


def test_site_lockfile_resolves_from_the_public_npm_registry() -> None:
    # npm maps registry.npmjs.org URLs to each user's configured registry at install
    # time, so the lock stays usable behind a mirror without publishing its address.
    packages = json.loads(Path("site/package-lock.json").read_text(encoding="utf-8"))["packages"]
    resolved = {path: entry["resolved"] for path, entry in packages.items()
                if entry.get("resolved") and not entry.get("link")}
    assert resolved
    elsewhere = sorted(path for path, url in resolved.items() if not url.startswith(NPM_REGISTRY))
    assert not elsewhere, (
        f"{len(elsewhere)} site packages resolve outside {NPM_REGISTRY}, e.g. {elsewhere[:3]}. "
        f"Regenerate the lock with --registry={NPM_REGISTRY}"
    )
