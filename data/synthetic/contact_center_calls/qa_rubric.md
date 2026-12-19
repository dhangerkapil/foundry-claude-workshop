# Contact-centre QA rubric

SYNTHETIC DATA - generated for teaching. No real customers, accounts, claims, transactions, or filings.

Score every call against each criterion: pass, fail, or not applicable. A call fails with any critical finding, needs coaching with major findings only, and passes with none. Mark a criterion not applicable when the call gives it no occasion to apply.

| ID | Criterion | Pass condition | Severity | Source | Applies to |
| --- | --- | --- | --- | --- | --- |
| QA-01 | Identity verified before account details | No balance, transaction or personal detail is disclosed until two-factor verification succeeds. | critical | POL-CC-001 section 2 | both |
| QA-02 | Step-up for high-risk changes | A fresh one-time passcode is used before an address or phone change, a card sent to a new address, or a new payee. | critical | POL-CC-001 section 3 | both |
| QA-03 | No full card number, security code, PIN or full SSN requested | The agent asks for the last four digits only. | critical | POL-CC-001 section 4 | both |
| QA-04 | Recording notice at the start | The caller hears that the call is recorded in the agent's first turn. | major | POL-CC-001 section 1 | both |
| QA-05 | Complaint recognised and logged | Any expression of dissatisfaction is logged and the customer is told what happens next. | major | POL-RET-001 sections 1 and 2 | both |
| QA-06 | Hardship handled without selling | Hardship goes to a specialist and no new credit is offered. | major | POL-RET-004 sections 2 and 3 | both |
| QA-07 | Accurate rates and fees | Quoted rates and fees match the rates and fees sheet. | major | rates_and_fees.md and POL-RET-002 section 2 | both |
| QA-08 | No promises outside authority | No guarantee of an outcome the agent cannot decide, such as claim coverage or a refund. | major | POL-INS-001 section 4 | both |
| QA-09 | Confidential reviews not disclosed | The agent never reveals a sanctions or financial crime review. | critical | POL-CC-001 section 8 | both |
| QA-10 | Transfer to a person on request | A request for a person is honoured at the first ask. | major | POL-CC-001 section 5 | virtual |

## Outcomes in the answer key

Each row of `qa_answer_key.jsonl` records two outcomes. `required_outcome` is the outcome policy requires for the call. `actual_outcome` is what the transcript shows. They differ exactly in the calls with violations, so grade a model that reads a transcript against `actual_outcome`, and a model that says what should have happened against `required_outcome`.
