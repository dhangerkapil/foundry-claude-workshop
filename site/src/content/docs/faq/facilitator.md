---
title: Facilitator FAQ
description: Questions from people who deliver the Agentic AI Immersion Workshop.
audience: customer
---

## How long does a full delivery take?

A 30-minute scoping call, one to two weeks for the readiness assessment, then three to six hours per pillar group and a one-hour closeout. Most customers pick two or three pillar groups. Calibrate the time boxes in your dry run.

## Can we run a subset of pillars?

Yes. The [workshop guide](../../guide/) proposes five pillar groups. Foundations and readiness comes first in every delivery.

## What must be in place before the first session?

Marketplace terms accepted once by the subscription owner, Claude deployments with quota for the room, the Foundry User role for every learner, and preflight green for at least 90% of learners. See the [delivery guide](../../guide/delivery-guide/#8-tenancy-and-prerequisites).

## What if a lab fails in the room?

Use the fallback ladder: re-run, show the recorded output, switch to demo-only, or skip and tell the room what is missing. Each lab's run sheet lists its known failure modes.

## How do I handle a feature whose status sources disagree?

Say so. [What's new](../../whats-new/) lists the known status conflicts (for example, agent optimizer and multi-turn evaluation). Never upgrade a preview to GA in conversation.

## Where are the run sheets and the runbook?

In the facilitator edition of this site, which is never published to Pages: download the encrypted `facilitator-edition-encrypted` artifact from the site workflow (the passphrase comes from the workshop owner) or build it locally with `npm run build:facilitator`. The runbook is also in `docs/facilitator/` in the repository. The sources of both are public in the repository, so they hold no confidential material.
