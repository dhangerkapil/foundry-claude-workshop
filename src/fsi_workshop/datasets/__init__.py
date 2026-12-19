"""Generators for the Meridian story datasets (D01-D08).

``fsi_workshop.generate_data`` is the entry point and CLI: it keeps the original
complaint, KYC, fraud and 10-K generators and calls ``build.build_meridian`` for these.

- ``common``: seeds, brand names, formatting and identifier helpers, file writers.
- ``d01_customers`` and ``d01_crosswalk``: customers, anchors A1-A5 and their crosswalk.
- ``d02_transactions``: accounts, postings, seeded typologies and the MCP tool checks.
- ``d03_aml``: AML alerts and cases, the look-alike watch list and screening key.
- ``d04_loan_packets``: loan packets, the credit policy and the extraction key.
- ``d05_policy_content`` and ``d05_policy_corpus``: the policy corpus and golden set.
- ``d06_contact_center``: call transcripts, the QA rubric and its answer key.
- ``d07_payments_ops``: payments, disputes, approvers and sweep logs.
- ``d08_agent_estate``: the agent estate, token usage and cost per case.
- ``schemas``: JSON Schemas and the schema writer.
- ``build`` and ``readme``: dataset assembly and the README inventory.

Submodules are imported explicitly; this package module imports nothing so that the
dependency order between datasets stays one-way.
"""
