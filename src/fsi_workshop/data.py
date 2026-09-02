"""Loaders for the synthetic workshop datasets under ``data/``.

All data is generated. No real customers, accounts, claims, transactions, or
filings. Identifiers are deliberately shaped like the real thing (card PANs pass
a Luhn check, SSNs match the US format) so that PII detection and redaction can
be demonstrated against realistic identifier shapes rather than obvious placeholders.

See ``docs/governance/data-handling.md``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fsi_workshop.config import repo_root

SYNTHETIC_BANNER = (
    "SYNTHETIC DATA - generated for teaching. No real customers, accounts, "
    "claims, transactions, or filings."
)


def data_dir() -> Path:
    return repo_root() / "data"


def synthetic_dir() -> Path:
    return data_dir() / "synthetic"


def schema_dir() -> Path:
    return data_dir() / "schemas"


@lru_cache(maxsize=32)
def load_dataset(name: str) -> list[dict[str, Any]]:
    """Load a JSON Lines dataset from ``data/synthetic``.

    ``name`` is the stem, e.g. ``"complaints"`` for ``complaints.jsonl``.
    """
    aliases = {"kyc": "kyc_onboarding"}
    path = synthetic_dir() / f"{aliases.get(name, name)}.jsonl"
    if not path.exists():
        available = ", ".join(sorted(p.stem for p in synthetic_dir().glob("*.jsonl"))) or "<none>"
        raise FileNotFoundError(
            f"Dataset {name!r} not found at {path}. Available: {available}. "
            "Run `python -m fsi_workshop.cli generate-data` to build the datasets."
        )
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


@lru_cache(maxsize=32)
def load_schema(name: str) -> dict[str, Any]:
    """Load a JSON Schema from ``data/schemas``."""
    path = schema_dir() / f"{name}.schema.json"
    if not path.exists():
        available = ", ".join(
            sorted(p.name.replace(".schema.json", "") for p in schema_dir().glob("*.schema.json"))
        ) or "<none>"
        raise FileNotFoundError(f"Schema {name!r} not found at {path}. Available: {available}.")
    return json.loads(path.read_text(encoding="utf-8"))


def load_text(name: str) -> str:
    """Load a long-form document from ``data/synthetic`` (e.g. a 10-K extract)."""
    path = synthetic_dir() / name
    if not path.exists():
        raise FileNotFoundError(f"Document {name!r} not found at {path}.")
    return path.read_text(encoding="utf-8")


def validate_against_schema(instance: Any, schema_name: str) -> list[str]:
    """Validate an object and return human-readable errors (empty list = valid).

    Returning errors instead of raising is deliberate: structured-output labs
    need to *show* the validation failures a model produced, not abort on the
    first one.
    """
    import jsonschema

    schema = load_schema(schema_name)
    validator = jsonschema.Draft202012Validator(schema)
    return [
        f"{'/'.join(str(p) for p in err.path) or '<root>'}: {err.message}"
        for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    ]
