# Concentration score bands (illustrative, synthetic)

Adapted from the Microsoft Agent Framework `build_your_own_claw` sample (MIT).

The score measures **concentration**: how much the portfolio depends on its largest positions.

1. Each position's weight is `market value / total market value`.
2. The Herfindahl-Hirschman Index is `HHI = sum(weight^2)`. An even portfolio of *n* holdings has `HHI = 1/n`;
   a single holding has `HHI = 1`.
3. The score is `round(HHI * 100)`.

| Score | Band | Reading |
|---|---|---|
| 0-20 | Well diversified | No single holding dominates. |
| 21-40 | Moderately diversified | Some tilt, broadly spread. |
| 41-60 | Concentrated | A few positions carry most of the risk. |
| 61-100 | Highly concentrated | Depends on one or two positions. |

Whatever the score, flag any single issuer above **10%** of market value: that is the Meridian house
guideline and the limit in most balanced mandates (for account IPS-10016 it is clause IPS-1).

The score ignores volatility, correlation, sector exposure and leverage. Two holdings in the same sector
that fall together (see the research notes) are riskier than the score suggests.
