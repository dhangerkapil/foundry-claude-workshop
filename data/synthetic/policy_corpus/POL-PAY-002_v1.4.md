---
doc_id: POL-PAY-002
title: "Payment Exception Handling and Daily Sweep"
version: "1.4"
status: current
effective_date: 2025-12-01
supersedes: null
superseded_by: null
owner: "Head of Payments Operations"
brand: "Meridian Bank N.A."
acl_groups: [internal-audit, payments-operations]
classification: Internal (synthetic)
---

# POL-PAY-002 Payment Exception Handling and Daily Sweep (version 1.4)

SYNTHETIC DATA - generated for teaching. No real customers, accounts, claims, transactions, or filings.

Status: current. Effective 2025-12-01.
Owner: Head of Payments Operations. Applies to: Meridian Bank N.A.

## 1. Daily sweep

At 08:00 Eastern every business day, sweep all payments in exception or pending approval.

## 2. Categories

Screening hit, callback pending, approver limit exceeded or approver unavailable, maker-checker conflict, duplicate suspected, missing beneficiary information, insufficient funds and missed cut-off.

## 3. Routing

Screening hits go to Financial Crime Compliance. Duplicates are held until the maker confirms. Missing information and insufficient funds go back to the maker.

## 4. Release

Exceptions under $25,000 may be released by a single operator after a successful callback.

## 5. Reporting

Post the sweep summary to the payments exceptions channel by 08:30 Eastern.

## 6. Cut-off

Domestic wires received after 17:00 Eastern move to the next business day.
