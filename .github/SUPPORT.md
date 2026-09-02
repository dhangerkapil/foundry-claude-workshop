# Support

This repository is community-maintained training material. There is no SLA and no paid support contract. The guidance below helps you find the right channel for your question.

---

## Where to go for help

| What you need | Where to go |
|---------------|-------------|
| A bug in a lab, a broken step, or a code error in this repo | [GitHub Issues](https://github.com/dhangerkapil/foundry-claude-workshop/issues) - label `bug` or `stale-lab` |
| A question about the workshop content, a concept, or how to extend a lab | [GitHub Discussions](https://github.com/dhangerkapil/foundry-claude-workshop/discussions) |
| A bug or outage on the Microsoft Foundry platform | Microsoft support via the Azure portal, or https://learn.microsoft.com/azure/ai-foundry/ for documentation |
| A question about Claude model behaviour, safety, or API contracts | Anthropic support at https://support.anthropic.com |
| A security vulnerability in this repo | GitHub private security advisory - see `.github/SECURITY.md` - do not open a public issue |

---

## Before opening an issue

Check the compatibility matrix first: `docs/compatibility.md`.

A lab that fails to run is often caused by a capability change in Foundry or in the SDK, not by a bug in the lab's code. If the capability the lab depends on is marked **Missing**, **Partial**, **Conflicting sources**, or **Not documented**, read that row's qualifier and evidence before filing an issue. Add a comment to the relevant matrix tracking issue if one exists.

---

## What to include in a bug report

A report that includes the following gets resolved faster:

1. **Preflight output.** Run `fsi-workshop preflight` and paste the full output. The command already redacts tokens and subscription IDs, so the output is safe to share publicly. Do not redact it further or the diagnosis information is lost.
2. **Lab ID.** The two-digit number, e.g. `03`.
3. **Exact error.** Copy the full error message and traceback. Do not paraphrase. A paraphrased error hides information.
4. **Date.** The date you ran the lab. Foundry capabilities change; the date matters.
5. **Python and SDK versions.** Output of `python --version` and `pip show anthropic azure-ai-projects`.

---

## Triage expectations

| Priority | Description | Target first response |
|----------|-----------|-----------------------|
| High | Lab is completely broken and no workaround exists | Best effort within a few days |
| Medium | Lab works with a workaround, or one step is broken | Best effort within two weeks |
| Low | Enhancement, stretch challenge, or cosmetic issue | No commitment - may be picked up by a contributor |

These are targets, not guarantees. This repo is maintained voluntarily.

---

## Foundry platform issues

If the Foundry endpoint returns errors that are not related to the lab code - for example, 503s, unexpected 401s from a valid Entra token, or quota errors - that is a platform issue, not a lab bug. Open a support ticket via the Azure portal and reference the resource name and the error correlation ID from the response headers.

The compatibility matrix (`docs/compatibility.md`) tracks known platform limitations. Check it before opening a support ticket to confirm the behaviour is not already documented.
