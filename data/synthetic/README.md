# Synthetic example datasets

SYNTHETIC DATA - generated for teaching. No real customers, accounts, claims, transactions, or filings.

Regenerate with `python -m fsi_workshop.cli generate-data`. Output is
deterministic for a given `--seed`, so evaluation fixtures stay pinned.

| File | Used by | Records | Contains |
| --- | --- | ---: | --- |
| `complaints.jsonl` | notebooks 02-05 | 44 | Complaints with `expected` key, 4 adversarial rows |
| `kyc_onboarding.jsonl` | notebooks 10-13 | 24 | KYC narratives for structured extraction |
| `fraud_alerts.jsonl` | notebooks 22-25 | 30 | Card-fraud alerts for tool use and approval |
| `meridian_10k_risk_factors.md` | notebooks 06-09 | 8 sections | Long-context 10-K extract |

## The `expected` field is an answer key

Rows carry an `expected` object holding the ground-truth label. It exists for
scoring and must not be included in a prompt. Lab evaluation code reads it; lab
prompt-building code must not.

## Realistic identifier shapes, fictional values

Card numbers are Luhn-valid and drawn from ranges reserved for testing. SSNs
match the US format. Email domains use `.invalid`, which is reserved by RFC 2606
and can never resolve. This keeps the data fictional while preserving realistic
identifier shapes for PII detection and redaction exercises.

No record corresponds to a real person, account, transaction, claim, or filing.
"Meridian Federal Bancorp" is not a real company.

See `docs/governance/data-handling.md`.
