---
name: concentration-risk
description: Score how concentrated a client portfolio is on a 0-100 scale and explain what drives it. Use when the advisor asks how risky or concentrated the portfolio is, or for a diversification check.
---

## Usage

Synthetic teaching skill for the Meridian Wealth & Markets research assistant (notebook 47).
Adapted from the Microsoft Agent Framework `build_your_own_claw` risk-scoring skill (MIT).

1. Read `references/risk-bands.md` for the score bands and their limits.
2. Call `score_concentration` for the score, band and largest position. Do not compute weights yourself,
   and do not look for a script: this skill has none.
3. Call `get_portfolio` if you need the individual weights, and `get_research_note` for the largest holding
   to explain why it is large. Cite the note id, for example [RN-101].
4. Report the score, the band and the largest single-position weight. Say whether the largest position is
   above the 10% single-issuer guideline in the reference, and cite [IPS-1] if so.

This is a crude concentration measure, not a complete risk model, and not advice to the client.
The advisor makes every recommendation (POL-WLT-001 section 4).
