# Security policy

This repository is community-maintained training material. It is not a supported Microsoft product and has no service-level agreement.

---

## Reporting a vulnerability

**Please do not open a public GitHub Issue for a security vulnerability.**

Report vulnerabilities via [GitHub private security advisories](https://github.com/dhangerkapil/foundry-claude-workshop/security/advisories/new) on this repository. If you are unsure whether something is a vulnerability, err on the side of reporting privately.

We will acknowledge your report as quickly as we can. There is no guaranteed response time - this is a best-effort process with no SLA.

---

## Scope

### In scope

The following are in scope for vulnerability reports:

- Code in `src/` - the `fsi_workshop` package, helpers, guardrails, and utilities.
- The preflight CLI (`fsi-workshop preflight` and related commands).
- Sample code in the lab directories (`labs/`).
- Dependency pinning - if a pinned dependency has a known CVE, that is in scope.

### Out of scope

The following are out of scope for this repository. Please report them to the appropriate vendor instead.

| Component | Where to report |
|-----------|----------------|
| Microsoft Foundry platform | Microsoft Security Response Center at https://msrc.microsoft.com/report |
| Anthropic SDK or Claude models | Anthropic responsible disclosure at https://www.anthropic.com/responsible-disclosure-policy |
| Azure infrastructure | Microsoft Security Response Center at https://msrc.microsoft.com/report |

---

## Data in this repository

All data in this repository is synthetic and generated deterministically by `src/fsi_workshop/generate_data.py` using a fixed seed. Card numbers are Luhn-valid but fictitious. Email addresses use the `.invalid` top-level domain. No real customer data, no real PII, and no real financial records are present.

A data leak from this repository is not a customer data incident. It remains a security issue if the leaked file contains credentials, keys, or configuration that could be used to access real infrastructure.

---

## If you accidentally commit a credential

Follow this runbook in order. Do not skip steps.

1. **Revoke first.** Go to the relevant portal and revoke or invalidate the credential immediately, before anything else. Do not wait.
2. **Rewrite history.** Use `git filter-repo` or BFG Repo Cleaner to remove the credential from git history. Force-push. If the repository is public, assume the credential has already been scraped; revoke regardless.
3. **Rotate.** After the credential is revoked and history is clean, issue a fresh credential and update any legitimate uses.
4. Then open a private security advisory if the credential could have been used to access real resources.

Note: the reference environment for this workshop uses Microsoft Entra ID with `disableLocalAuth: true` on the Foundry resource, which means no long-lived API keys exist for the workshop endpoint. This is one reason that design was chosen - there is no API key to accidentally commit. Short-lived tokens obtained via `az account get-access-token` are still sensitive and must not be committed.

---

## Security-relevant design decisions

The following decisions were made deliberately for security reasons:

| Decision | Rationale |
|----------|-----------|
| Entra-only authentication (`disableLocalAuth: true`) | Eliminates the class of API-key leakage entirely for the reference environment. No long-lived static credential exists. |
| No API-key environment variables anywhere in the repo | Prevents the pattern of copying a key from a portal and pasting it into `.env`. |
| Maker-checker approval ledger for any write action | Ensures no lab autonomously makes a consequential action without a human confirming it in the same session. |
| Read-only tools by default in tool-use labs | Reduces the blast radius of a prompt-injection attack or a mistaken tool call. |
| Prompt-injection and PII detection helpers in `src/fsi_workshop/guardrails.py` | Provides a starting point for input validation; not a guarantee, but a visible layer. |
| Bounded working directory for Agent SDK labs | Prevents an agent from reading or writing outside the lab's own directory. |
