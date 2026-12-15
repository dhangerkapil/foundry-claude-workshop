---
name: mandate-review
description: Check a client portfolio against its investment mandate (IPS) and Meridian's suitability procedure, and prepare a rebalancing proposal for the advisor. Use when the advisor asks whether the account is within mandate, what breaches exist, or how to bring it back within limits.
---

## Usage

Synthetic teaching skill for the Meridian Wealth & Markets research assistant (notebook 47).

1. Read `references/review-steps.md`.
2. Call `check_mandate`. List every breach with its clause id ([IPS-1], [IPS-2], [IPS-3]), the actual
   weight and the limit. Do not compute weights yourself.
3. Call `get_suitability_rule` for WLT-4 and WLT-5 and cite them: AI prepares the analysis, the advisor
   decides and documents the basis and the alternatives considered.
4. If one change would cure the breaches, call `propose_rebalance` once with the ticker, the action,
   the target weight and a one-sentence rationale that cites the clause ids. It needs the advisor's
   approval and only records a proposal. Never say an order was placed.
5. Name at least one alternative the advisor could consider (WLT-5).
