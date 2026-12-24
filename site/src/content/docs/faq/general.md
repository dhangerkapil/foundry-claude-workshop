---
title: General FAQ
description: Common questions about the Agentic AI Immersion Workshop for Financial Services.
audience: customer
---

## Who is the workshop for?

Banks, insurers and capital-markets firms that want to build agentic AI on Microsoft Foundry with Claude. The audience is the people who build the platform and the people who own the decisions: platform engineers, architects, model risk management, security, compliance and the business.

## Do we need to bring our own data?

No. Every lab uses synthetic data from a fictional bank, Meridian. Never paste customer data into a lab.

## Do we need our own Azure subscription?

Not by default. The facilitator provides a shared environment, and learners get a role on it through an Entra group. You can run in your own tenant if you have an eligible subscription, Claude deployments and quota.

## Can we try it without Azure?

Yes. The [payment release challenge](../../challenge/) runs in the browser with no account, no sign-in and no network calls, and the [board](../../board/) and [report](../../report/) work the same way. The [readiness assessment](../../assess/) is available now as the `fsi-workshop assess` command when you're ready to check your own setup.

## Is it only about Claude?

Claude is the main model. Some labs use additional deployments, for example a GPT judge. The browser challenge, its [Python counterpart](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/src/fsi_workshop/challenge.py) and Lab 27 do not call a model.

## Where is our board data stored?

The board stores entries in your browser. Workshop IDs separate entries, but other pages on the same origin can read that storage. Keep the public board synthetic. For real findings, work on a customer-controlled origin. Export JSON for restoration and CSV for your tracker, then clear shared devices.

## How does this relate to the Zero Trust Workshop?

It follows the same structure: pillars, a task catalog, an assessment, a board and a delivery guide. Security tasks cross-reference the Zero Trust Workshop AI pillar by task ID, so you can run both.

## How often should we come back?

Re-assess every six months. The platform changes quickly; see [what's new](../../whats-new/).
