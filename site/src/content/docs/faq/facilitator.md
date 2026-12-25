---
title: Facilitator FAQ
description: Questions from people who deliver the Claude on Microsoft Foundry Workshop.
audience: customer
---

## How long does a full delivery take?

A 30-minute scoping call, one to two weeks for the readiness assessment, then three to six hours per pillar group and a one-hour closeout. Most customers pick two or three pillar groups. Calibrate the time boxes in your dry run.

## Can we run a subset of pillars?

Yes. The [workshop guide](../../guide/) proposes five pillar groups. Foundations and readiness comes first in every delivery.

## What must be in place before the first session?

For the browser opener, a modern browser and a synthetic case are enough. For the live track, confirm Marketplace terms, deployment quota and each learner's access. Aim for preflight success for at least 90% of learners. Running `preflight --offline` checks configuration and Azure metadata, not inference. See the [delivery guide](../../guide/delivery-guide/#8-tenancy-and-prerequisites).

## What if a lab fails in the room?

Stop at the last confirmed step. Keep the receipt, identify any partial effects and assign the unresolved decision to a human. A rate limit is not evidence that a control passed. For example, if Lab 48 returns HTTP 429, keep the case on hold. Do not replay paid calls or tool actions automatically. Use a labelled previous example or a [browser exercise](../../challenge/) until a fresh attempt is approved. See the [dated rehearsal register](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/docs/delivery/customer-rehearsal.md).

## How do I handle a feature whose status sources disagree?

Say so. [What's new](../../whats-new/) lists the known status conflicts (for example, agent optimizer and multi-turn evaluation). Never upgrade a preview to GA in conversation.

## Where are the run sheets and the runbook?

In the facilitator edition of this site, which is never published to Pages: download the `facilitator-edition` artifact from the latest site workflow run or build it locally with `npm run build:facilitator`. The runbook is also in `docs/facilitator/` in the repository. The sources of both are public in the repository, so they hold no confidential material.
