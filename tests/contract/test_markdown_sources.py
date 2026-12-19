"""All repository Markdown checks share the same source boundary."""

from pathlib import Path

from scripts.workshop_catalog import iter_markdown


def test_markdown_iterator_excludes_generated_and_separately_checked_sources(tmp_path: Path) -> None:
    included = {
        "README.md",
        "CONTRIBUTING.md",
        "docs/concept.md",
        "docs/delivery/cleanup.md",
        "docs/site/real-source.md",
        "01-example/README.md",
    }
    excluded = {
        "node_modules/package/README.md",
        "tools/node_modules/package/README.md",
        ".venv/lib/package/README.md",
        ".artifacts/run/README.md",
        ".archive/README.md",
        ".git/README.md",
        ".agents/coord/STATUS.md",
        ".pytest_cache/README.md",
        ".ruff_cache/README.md",
        "scripts/__pycache__/README.md",
        "site/src/content/docs/index.md",
        "docs/agentbus-plan.md",
        "docs/agentbus-research.md",
    }
    for relative in included | excluded:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Example\n", encoding="utf-8")
    (tmp_path / "docs" / "other.txt").write_text("not Markdown", encoding="utf-8")

    actual = [path.relative_to(tmp_path).as_posix() for path in iter_markdown(tmp_path)]
    assert set(actual) == included
    assert actual == [path.relative_to(tmp_path).as_posix() for path in iter_markdown(tmp_path)]
    assert len(actual) == len(set(actual))
