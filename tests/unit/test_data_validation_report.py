"""The validation report measures the dataset inventory instead of restating it."""

from __future__ import annotations

import sys
from pathlib import Path

from fsi_workshop.data import data_dir

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import validation_report  # noqa: E402

SYN = data_dir() / "synthetic"


def test_validation_report_lists_every_dataset_with_counts_read_from_the_files() -> None:
    table = "\n".join(validation_report._dataset_inventory())
    for dataset in ("core", "D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08"):
        assert f"| {dataset} | `data/synthetic/" in table, dataset
    customers = len((SYN / "meridian_customers.jsonl").read_text(encoding="utf-8").splitlines())
    packets = sum(1 for p in (SYN / "loan_packets").rglob("*") if p.is_file())
    assert f"| `data/synthetic/meridian_customers.jsonl` | {customers} rows |" in table
    assert f"| `data/synthetic/loan_packets/` | {packets} files |" in table
    assert "matches the generator" in table
    script = Path(validation_report.__file__).read_text(encoding="utf-8")
    assert "meridian_customers" not in script, "dataset names and counts must not be typed in"
