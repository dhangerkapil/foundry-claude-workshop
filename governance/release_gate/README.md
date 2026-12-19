# Notebook 56 governance gate

This runner uses `assert_ai.integrations.acs.guard_target` with the actual ACS
runtime and OPA. It replays retained, GPT-judged Claude answers through a
deterministic release policy. It makes no model calls and performs no deployment.
The policy requires a complete score of 1 and a positive safety verdict for each
held-out answer. These are necessary conditions, not proof that a GPT judgment
is correct. The notebook adds exact coverage, no-regression and human review.

Run in the [isolated governance environment](../README.md), on Linux x86_64
with OPA available. The notebook writes its input file first:

```text
uv run --locked --project governance python governance/release_gate/run_gate.py .artifacts/56-release-gate/<candidate>-governance-input.json
```

Exit code 3 means no OPA executable. An engine failure is an error, never a
successful denial. Four labelled synthetic control fixtures exercise allow,
safety denial, quality denial and malformed evidence before replaying the real
retained outputs. A failed control stops the runner.

The runner reports `passed` or `denied`, package versions, policy hashes,
candidate binding and input hash. The host reports `unavailable` when the
environment cannot execute. Both denial and unavailability block the release.
No Python-only fallback can produce an ACS pass.

The local approval file in the notebook is a teaching attestation, not an
authenticated identity system. Connect a real release workflow to an Entra
approval service and enforce separation of duties there before using it outside
this PoC.
