---
name: credit-memo
description: Draft a commercial credit memo for a lending decision, covering borrower profile, facility request, risk factors and a recommendation. Use for credit, lending, underwriting or facility questions.
---

# Commercial credit memo

A credit memo is read by a credit committee that will not have the underlying data
in front of them. Everything they need to reach the same conclusion has to be on
the page.

## 1. Borrower profile

Call `lookup_customer`. Record segment, risk rating, KYC currency and account
tenure. Tenure matters here for a different reason than in surveillance: it is your
only evidence of repayment behaviour. A 141-day relationship gives you almost no
behavioural history, and the memo must say so rather than quietly proceeding.

## 2. Cash flow evidence

Call `get_transactions`. You are looking for three things:

- **Regularity** - are receipts predictable in size and timing?
- **Concentration** - what share of receipts comes from the largest counterparty?
  Above roughly 60% is a genuine dependency and belongs in the risk section.
- **Direction** - is this account receiving trading income, or is it a conduit?

State plainly that this is a transaction-level proxy for cash flow. It is not
audited financials, and a credit committee should not read it as such.

## 3. Risk factors

List every factor you can evidence. For each one give the observation, then the
implication. An observation without an implication is not a risk factor, it is
trivia.

Cover at minimum: counterparty concentration, jurisdiction exposure, relationship
tenure, KYC currency, and any surveillance flags visible in the transaction data.
If a surveillance pattern is present, it belongs in the credit memo too - a
borrower under AML review is a credit risk regardless of their numbers.

## 4. Recommendation

One of:

- **Approve** - risks identified are mitigated or immaterial.
- **Approve with conditions** - state each condition and what it mitigates.
- **Decline** - state the single decisive factor first.
- **Insufficient information** - state exactly what is missing and who holds it.

The fourth option is a legitimate outcome. On thin data it is usually the correct
one, and it is more useful to a committee than a hedged approval.

## 5. Output format

```
BORROWER:        <id> - <name> (<segment>)
FACILITY:        <as requested, or "not specified">
RELATIONSHIP:    <n> days, risk rating <rating>, KYC <date>
CASH FLOW:       <n> transactions reviewed, <observation>
CONCENTRATION:   <largest counterparty> at <share>% of reviewed volume
RISK FACTORS:
  - <observation> -> <implication>
RECOMMENDATION:  <approve | approve with conditions | decline | insufficient information>
CONDITIONS:      <each condition, or "n/a">
BASIS:           <what this memo is grounded in, and what it is not>
```

## Constraints

Do not produce a numeric credit score, a probability of default or a pricing
recommendation. You do not have the institution's scorecard, its risk appetite or
its funding cost, and a fabricated number will be transcribed into a system by
someone who assumes it was derived from something.

Do not state a facility amount the user did not ask for.
