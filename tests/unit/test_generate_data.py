import json
import random

from fsi_workshop.generate_data import gen_complaints, gen_fraud_alerts, gen_kyc


def seeded(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - deterministic synthetic fixture generation.


def stable_json(rows: list[dict]) -> str:
    return json.dumps(rows, ensure_ascii=False, sort_keys=True)


def test_generate_data_is_deterministic_for_fixed_seed() -> None:
    first = {
        "complaints": gen_complaints(seeded(20260101)),
        "kyc": gen_kyc(seeded(20260102)),
        "fraud": gen_fraud_alerts(seeded(20260103)),
    }
    second = {
        "complaints": gen_complaints(seeded(20260101)),
        "kyc": gen_kyc(seeded(20260102)),
        "fraud": gen_fraud_alerts(seeded(20260103)),
    }

    assert stable_json(first["complaints"]) == stable_json(second["complaints"])
    assert stable_json(first["kyc"]) == stable_json(second["kyc"])
    assert stable_json(first["fraud"]) == stable_json(second["fraud"])


def test_generate_data_expected_row_counts() -> None:
    complaints = gen_complaints(seeded(20260101))
    kyc = gen_kyc(seeded(20260102))
    fraud = gen_fraud_alerts(seeded(20260103))

    assert len(complaints) == 44
    assert sum(1 for row in complaints if row.get("adversarial")) == 4
    assert len(kyc) == 24
    assert len(fraud) == 30
