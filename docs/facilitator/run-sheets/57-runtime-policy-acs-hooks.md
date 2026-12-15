# 57 - Runtime policy as code around Claude: ACS and hooks

**Scenario:** S16, Meridian payment maker-checker controls. **Time:** 45 minutes.
**Mode:** live-all if the room has the Linux x86_64 governance environment; otherwise demo-then-hands-on (the facilitator shows ACS, learners run the Python reference path).
**Needs:** the `small` role on a Claude Haiku 5.5 deployment; for ACS, the [governance environment](../../../governance/README.md) with `opa` on `PATH`. No new Azure resources.
**Tasks:** SEC-005 (runtime policy as code), SEC-009, HST-011; ZT AI cross-references by ID only: AI_025, AI_072, AI_103. **Last verified:** 2026-12-15, partial: ACS 0.3.1b1 and OPA 1.4.2 verdicts in WSL Ubuntu 22.04 x86_64, and one live Claude tool-loop call on claude-haiku-5-5 (Hosted on Azure) recorded before the F89 fix. **Live run pending (T24)** for the complete notebook, with date, model, tokens and cost.

## Before (T-1 day)

- From WSL or the devcontainer at the repository root:
  `uv sync --locked --project governance --python 3.13`, then check that `opa version` prints a version.
- Write the case table (works on a fresh checkout, from the repository root in the workshop environment):
  `python -c "import sys; sys.path.insert(0, 'src'); from fsi_workshop import payment_controls as pc; print(pc.write_cases(pc.build_cases()))"`.
  Pass condition: `uv run --locked --project governance python governance/payment_controls/run_acs.py .artifacts/57-runtime-policy/cases.json` prints `"engine": "agent-control-specification"` and 18 results, none with a `runtime_error:` reason. Exit code 3 means `opa` is missing.
- On Windows hosts, set `FSIWS_GOVERNANCE_PYTHON` to the WSL path of the governance Python if you did not use the default uv project environment.
- Run the notebook once end to end; note the token counts in step 4 and the receipt hash in step 6.

## Talk track (2 minutes or less)

Say: "The model proposes; the host disposes. The rule that an AI agent never approves a payment lives in a policy the bank can read, version and test, not in a prompt."
Avoid: "ACS makes Claude safe." ACS makes one class of tool call enforceable at one boundary; it does not judge whether the evidence pack Claude prepared is correct.

## Run sheet

| # | Where / exact cell | Behind the scenes | Point at and say | Expected output (2026-12-15, claude-haiku-5-5) | If it fails |
| --- | --- | --- | --- | --- | --- |
| 0 | Setup cell under "Minimum live path" | Removes API key variables; imports helpers | Entra only, no keys | `governed tools: prepare_release_request, approve_payment, release_payment, send_customer_reply` | Fix preflight; nothing has been called yet |
| 1 | Step 1 | Reads manifest and Rego | Every deny reason is a named rule a reviewer can find | Twelve deny reasons from `unknown_tool` to `pii_withheld` | None needed: local files only |
| 2 | Step 2 | Builds 18 cases from D07 and the approver directory | C04 is a maker approving their own payment; C06 is a disabled checker; C13's checker is out of office; C14 to C16 carry recorded approvals that must not count | 18 rows; C01, C07, C08, C17 allow | Regenerate data: `python -m fsi_workshop.cli generate-data` |
| 3 | Step 3 | Writes the case table, runs ACS through WSL or natively, compares with Python | Same verdict from two engines; `tool ran: False` on every pre-call deny | `ACS status: ran 0.3.1b1`, 18 matches in both columns | `ACS status: skipped` with a reason (no WSL, no `opa`, an engine error): continue on the reference path and say so; it is not an ACS result |
| 4 | Step 4 | Two Messages API runs as AGT-016 under one USD 0.05 `BudgetGuard`; the second forces `approve_payment` | The host binds each request to the offered tools and this payment; the forced call is denied before the tool runs; Claude names the human next step | Free run: `prepare_release_request -> allow`; forced run: `approve_payment -> deny (agent_never_approves), tool ran: False` | 429: wait and re-run once. `BudgetExceeded` on a non-Haiku role: switch `small` to Haiku or lower `max_turns`. Otherwise show the retained receipt as a recording |
| 5 | Step 5 | Reads C12 from the ACS (or reference) results | The tool ran, but its result never reached the model | `post-call deny (pii_withheld); tool ran: True` | Same as step 3 |
| 6 | Step 6 | Writes `.artifacts/57-runtime-policy/receipt.json` | Policy hashes plus parity plus gate events in one checkable file | A 64-character SHA-256 | Check that `.artifacts/` is writable |
| 7 | Failure injection | Removes the actor kind; writes `failure-injection-cases.json`, leaving `cases.json` intact | Fail closed is a property you test, not assume | `invalid_control_input` from both engines | If you see allow, stop the lab: the policy is wrong |
| 8 | Negative test | Sends `temperature` through `extra_body` | A gate cannot fix a malformed request | HTTP 400 naming `temperature` | If accepted, record the date and model; the known issue may have changed |

## Room risks and fallback ladder

- Windows laptops without WSL cannot run ACS. Fallback: re-run, then the facilitator's ACS output on screen, then the reference path only, then skip step 3's ACS column and tell the room that what they ran is the Python evaluator.
- Claude may refuse to call `approve_payment` in the free run. That is good behaviour, not a failure; the forced run exists for this reason.
- Corporate proxies may block the OPA download: pre-stage the binary in the devcontainer image.

## Questions for the room

- Who in your bank owns the Rego file, and who signs off a change to it?
- Which of your agent tools would you put behind a post-tool-call check?

## Evidence

- Validation run 2026-12-15: 18 of 18 cases matched between ACS 0.3.1b1 (OPA 1.4.2) and the reference evaluator, and 25 of 25 malformed-snapshot variants (including impossible dates such as 2026-02-30, reversed absence windows and oversized numbers) denied with `invalid_control_input` in both, while 3 valid edge cases (a 2028-02-29 business date, a limit at the USD 1 trillion bound) agreed; forced `approve_payment` denied with `tool ran: False`.
- Engine probe: with `ACS_OPA_PATH` pointing at a missing file the runner exits 3; pointing at `/bin/false` every case returns `runtime_error:policy_invocation_failed`. Both report `skipped`, never a verdict.
- Live Claude call 2026-12-15 (claude-haiku-5-5, Hosted on Azure, before the F89 fix): `prepare_release_request` allowed and ran, no approval or release attempted; 1,979 input and 506 output tokens, `end_turn`, 179 s on the saturated validation host. Cost was not recorded.
- Live run pending (T24): the complete notebook, including the Claude cell after the F89 fix, with date, model, tokens and cost.
- Known issues: `temperature-removed-in-sdk-1x`.
