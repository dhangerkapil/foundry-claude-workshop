---
doc_id: POL-PAY-001
title: "Payment Approval Limits and Four-Eyes Rule"
version: "2.0"
status: current
effective_date: 2026-06-01
supersedes: POL-PAY-001 v1.0
superseded_by: null
owner: "Head of Payments and Treasury"
brand: "Meridian Bank N.A."
acl_groups: [internal-audit, payments-operations]
classification: Internal (synthetic)
---

# POL-PAY-001 Payment Approval Limits and Four-Eyes Rule (version 2.0)

SYNTHETIC DATA - generated for teaching. No real customers, accounts, claims, transactions, or filings.

Status: current. Effective 2026-06-01. Supersedes version 1.0.
Owner: Head of Payments and Treasury. Applies to: Meridian Bank N.A.

## 1. Scope

Outbound payments on every rail: wire, ACH, RTP and book transfer.

## 2. Four-eyes

Any outbound payment of $10,000 or more needs approval by a checker who is not the maker. Payments of $1,000,000 or more need two different checkers.

## 3. Below the threshold

Below $10,000 the maker may release once the automated checks pass: screening clear, funds available and no duplicate flag.

## 4. Eligible approvers

An approver must be active, not out of office on the business date, hold an approval limit at least equal to the amount, and be a person. AI agents and service identities never approve.

## 5. AI agents

An AI agent may prepare release requests and evidence packs; it never approves or releases a payment.

## 6. Exceptions

Any departure from this policy needs written approval from the Head of Payments and Treasury.
