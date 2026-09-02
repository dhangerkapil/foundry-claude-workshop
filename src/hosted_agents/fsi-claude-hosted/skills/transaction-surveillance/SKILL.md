---
name: transaction-surveillance
description: Review a customer's transactions for structuring, rapid movement of funds and sanctions-adjacent patterns, and decide whether to escalate to a SAR. Use for any AML, fraud triage or suspicious activity question.
---

# Transaction surveillance triage

Follow these steps in order. Do not skip to a conclusion before step 4.

## 1. Establish the customer baseline

Call `lookup_customer` first. You need four things before any transaction means
anything:

- **Risk rating** - a pattern that is unremarkable for a `low` customer may be
  reportable for a `high` one.
- **KYC refresh date** - anything older than 24 months is itself a finding, and it
  weakens every other conclusion you draw, because the expected behaviour you are
  comparing against is stale.
- **PEP match** - changes the escalation path, not just the score.
- **Account age** - patterns in the first 180 days carry more weight. Established
  behaviour is evidence; new-account behaviour is not.

## 2. Pull the transactions

Call `get_transactions`. Report the actual count you received. Do not describe a
sample as if it were the full history.

## 3. Test each pattern explicitly

Work through all four. State the result for each one, including the ones that do
not fire - a clean negative is a finding and reviewers need to see you checked.

**Structuring.** Multiple payments sitting just below a round reporting threshold.
The common thresholds are 10,000 EUR/USD/GBP and 15,000. Two signals matter more
than the individual amounts: values clustered in a narrow band under the threshold,
and several of them inside a short window. Three or more within 72 hours, each
between 90% and 100% of a threshold, is a strong indicator.

**Rapid movement of funds.** Value in and out within a short window with no
apparent commercial purpose, especially where the amounts nearly match.

**Counterparty concentration.** A single counterparty taking most of the volume.
Legitimate for a business with one main supplier - which is why you check the
customer segment before calling it. Concentration alone is not a finding;
concentration plus a high-risk jurisdiction plus a new account is.

**Jurisdiction exposure.** Note transactions touching higher-risk jurisdictions.
Flag the exposure and let a human make the risk call - you do not have the
institution's current country risk matrix, so do not pretend to apply one.

## 4. Decide, and be explicit about confidence

Choose exactly one:

- **No action** - no pattern fired, baseline is current.
- **Monitor** - one weak indicator, or a strong indicator with an obvious
  commercial explanation.
- **Escalate to analyst** - one strong indicator, or two or more weak ones.
- **Escalate to MLRO** - structuring with a PEP match or sanctions adjacency.

## 5. Output format

```
CUSTOMER:    <id> - <name> (<segment>, risk <rating>)
BASELINE:    KYC <date>, PEP <yes/no>, account age <n> days
REVIEWED:    <n> transactions, <date range>
FINDINGS:
  - <pattern>: FIRED | not observed - <one line of evidence>
DECISION:    <no action | monitor | escalate to analyst | escalate to MLRO>
RATIONALE:   <two sentences maximum>
GAPS:        <what you could not check, or "none">
```

The `GAPS` line is mandatory and must not be left empty when something was
genuinely unavailable. An analyst acting on your output needs to know what you did
not see. Writing "none" when you were missing data is worse than writing nothing.

## What not to do

Do not name a specific regulation, article number or filing deadline. You do not
know which jurisdiction's rules bind this institution, and a confidently wrong
citation in a surveillance note is worse than no citation. Say "consistent with
structuring indicators" and let compliance attach the rule.
