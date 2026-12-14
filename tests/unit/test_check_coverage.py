"""Coverage counts published notebook content, excluding reserved work in progress."""

from pathlib import Path

import pytest
import yaml
from scripts import check_coverage


@pytest.mark.parametrize("corpus_name", ["_corpus", "_notebook_corpus"])
def test_coverage_ignores_designed_notebook_specs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, corpus_name: str
) -> None:
    catalog = {
        "labs": [
            {"id": "01", "state": "built", "path": "01-live/", "notebooks": ["01-live.ipynb"]},
            {"id": "02", "state": "designed", "path": "02-next/", "notebooks": ["02-next.ipynb"]},
        ]
    }
    (tmp_path / "config").mkdir()
    (tmp_path / "config/lab-catalog.yaml").write_text(yaml.safe_dump(catalog), encoding="utf-8")
    files = {
        "notebooks_src/01-live/01-live.py": "#%% md\nPublished notebook capability\n",
        "notebooks_src/02-next/02-next.py": "#%% md\nReserved future capability\n",
        "notebooks_src/03-unclaimed.py": "#%% md\nUnclaimed unpublished capability\n",
        "docs/concept.md": "# Documented capability\n",
        "docs/agentbus-planning.md": "# Internal planning capability\n",
    }
    for relative, text in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(check_coverage, "ROOT", tmp_path)
    monkeypatch.setattr(check_coverage, "SEARCH_ROOTS", [tmp_path / "notebooks_src", tmp_path / "docs"])

    corpus = getattr(check_coverage, corpus_name)()

    assert "published notebook capability" in corpus
    assert "reserved future capability" not in corpus
    assert "unclaimed unpublished capability" not in corpus
    assert "internal planning capability" not in corpus
    assert ("documented capability" in corpus) == (corpus_name == "_corpus")
