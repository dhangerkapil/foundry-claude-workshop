# Expand the Microsoft Foundry workshop to 62 notebooks

## What changes for learners

The [workshop hub](https://dhangerkapil.github.io/foundry-claude-workshop/)
connects a guided learning path, a local planning board and a readiness
assessment. Learners can export a roadmap and return to their plan. The 26
new labs use synthetic Meridian data to teach tools, knowledge retrieval,
workflows, hosted agents, evaluation, governance and cost controls. A capstone
follows a case from intake to examiner review. Each lab has a facilitator run sheet.

## What changes for facilitators

- Use Claude 5.5 or later and GPT-5.5 or later for control and judge roles.
  Hosting detection now resolves deployment aliases to their actual model,
  version and SKU. An unknown deployment prevents a positive match.
- Install from the locked Python environments. Governance exercises use a
  separate environment. The startup check verifies the reviewed setuptools hook.
- Review [resource retention](delivery/cleanup.md) and the limits for each
  notebook. Direct Messages reservations cannot bound every remote agent loop.
  If the final charge exceeds a reservation, reconciliation raises an error
  after the paid response and stops further spending.

## Validation and release decision

Version 0.2.0 is an unreleased candidate. The [validation report](../WORKSHOP-VALIDATION-REPORT.md)
records the dated checks and their limits. Live validation is **pending T101**.
Before release, reconcile the 62 execution receipts with the published sources,
check network output, refresh affected probes and cost estimates, and update
the run sheets and resource inventory. Keep browser acceptance separate from
the site builds and unit tests.
