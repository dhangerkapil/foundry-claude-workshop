---
lab: 11
notebook: 03-structured-outputs/11-tool-schema-enforcement.ipynb
mode: live-all
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic KYC dataset and kyc_customer_risk schema]
capacity: {rpm_per_learner: 1, itpm_per_learner: 2048, cold_start: false}
tasks: [CLD-005]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 11: Tool schema enforcement for KYC extraction

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 11-tool-schema-enforcement --timeout 300` once. Pass condition: setup prints the deployment, `schema title: ...` and `required fields: ...`; the call cell prints `stop_reason=...`, a `[i] type=tool_use` block and the extracted record as JSON; the validation cell prints `schema validation: PASS` (a `FAIL` with listed errors is a real finding to discuss, not a broken run); the bad-object cell prints the modified record and validator errors for the invalid `risk_rating` and the missing `evidence`.

## Talk track (under two minutes)

Say: "Instead of asking for JSON, we give Claude one tool whose input schema is the contract, and force it with `tool_choice`. Then we validate `tool_use.input` against the same schema the dataset ships with. Schema-valid is a shape guarantee, not a correctness guarantee."

Avoid saying: "forced tool use guarantees a correct risk rating" or "we no longer need a validator".

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Section 1. Setup | `import json` | Removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, loads the dataset and the `kyc_customer_risk` schema, picks record index 2 | `load_schema("kyc_customer_risk")` | One copy of the schema, read from the dataset folder | Deployment line, `schema title: ...`, `required fields: ...` | Re-run preflight; regenerate data with `python -m fsi_workshop.cli generate-data` |
| 1 | Section 1, second code cell | `with timed() as t:` | One Messages API call (`max_tokens=700`) with `tools=[kyc_tool()]` and `tool_choice` forcing `record_kyc_risk` | `tool_choice={"type": "tool", "name": "record_kyc_risk"}` | The model must answer through the tool | `stop_reason=...`, content block types including `tool_use`, the record as indented JSON | 429: wait and re-run once. No `tool_use` block: the record is `{}` and validation fails; show it as a finding |
| 2 | Section 1, third code cell | `errors = validate_against_schema(record, "kyc_customer_risk")` | Local JSON Schema validation | The PASS or FAIL line | The validator is the enforcement; the schema is the contract | `schema validation: PASS` or `FAIL` plus each error | None needed: local only |
| 3 | Section 2. What a schema violation looks like | `bad = dict(record)` | Sets `risk_rating` to `severe`, drops `evidence`, validates locally | The validator errors | Unit-test your validator; do not wait for the model to make every mistake | The bad object, then `validator errors:` and the list | If no errors appear, stop: the schema or validator is wrong |

## Room risks and fallback ladder

- 429 if the room fires step 1 together; one call per learner keeps this low.
- Entra token expiry on idle kernels: re-run setup.
- If step 1 returned no tool block, step 3 copies an empty record; the errors still demonstrate the validator.

Ladder: re-run after diagnosing; recorded output pending T24, so use the facilitator's own T-15 run; then demo-only; then skip the live call and tell the room the model call was not shown and only the local validator ran.

## Questions for the room and evidence

- Where does your schema live today, and how many copies of it exist?
- Which fields would you reject outright, and which would you send to a human, when validation fails?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md) and the [compatibility matrix](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created.
