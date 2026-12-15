# Customer pitch deck

[agentic-ai-immersion-workshop.pptx](agentic-ai-immersion-workshop.pptx) is the customer deck for the Agentic AI Immersion Workshop for Financial Services. It has 16 widescreen slides, and the speaker notes on each slide are the talk track.

The deck covers the product and the demo scenario: Microsoft Foundry, Claude and Microsoft Agent Framework for financial services, the Meridian story, the nine pillars, the engagement model, and the hub, board and readiness assessment. Test results, caveats and build details aren't in the slides. Facilitators find them in the per-lab run sheets and the [facilitator materials](../facilitator/README.md). The readiness assessment is presented as the next addition to the tooling, with the setup preflight as today's readiness check.

## Slides

| # | Slide | Visual |
|---|---|---|
| 1 | Agentic AI Immersion Workshop for Financial Services | title |
| 2 | Agents are moving from pilots into regulated work | six patterns from financial-services customers |
| 3 | Learn, assess, plan, build | the four steps |
| 4 | One platform for agents in financial services | Microsoft Foundry, Claude 5.5, Microsoft Agent Framework |
| 5 | Reference architecture | native, simplified view of the reference architecture |
| 6 | Meridian Financial Group: one bank, one story | brands and the five anchor customers |
| 7 | From front door to examiner | native, simplified story spine: eight acts and the capstone |
| 8 | Nine pillars, picked to fit your priorities | pillar grid with each pillar's session and board task prefix |
| 9 | The engagement, from first call to teardown | native, simplified engagement model: six phases and their handovers |
| 10 | The workshop hub | hub screenshots |
| 11 | Readiness assessment: what it will check | the eight check groups |
| 12 | The workshop board | board screenshot |
| 13 | From board to roadmap | roadmap report screenshot |
| 14 | Hands-on labs that build a real PoC | six scenarios and the capstone |
| 15 | Who should be in the room, and what success looks like | stakeholders and success criteria |
| 16 | Next steps | the engagement steps and pillar groups |

The diagrams on slides 5, 7, 8 and 9 are drawn as native slide shapes, simplified so they stay legible at presentation size. The detailed reference diagrams, with their caveats, are in [docs/diagrams/](../diagrams/README.md) for facilitators and technical follow-ups.

## Look and feel

- White backgrounds, with steel-blue (`#2E5C8A`) and muted-violet (`#5E4B8B`) accents and light tints of each. There are no red or green colours.
- Body text is `#1F2933` and secondary text is `#4A5562`. Every text colour meets the WCAG 2.2 AA contrast ratio of 4.5:1 on white and on the tints.
- The font is Segoe UI.
- Every slide has a native title, so screen readers and the outline can navigate by title, and every screenshot has alt text.

## Build

The deck is generated. Don't edit the `.pptx` by hand: change [deck.py](deck.py) and rebuild. It needs Python 3.11 or later with `python-pptx` (1.0 or later) and `pillow`, which aren't in the workshop's locked environments. From the repository root:

```bash
python -m pip install "python-pptx>=1.0" pillow
python docs/deck/deck.py
```

The default build uses only committed files: the screenshot crops in [assets/](assets/). It works from a clean checkout.

To refresh the crops after the site changes:
1. Capture fresh screenshots into `site/screenshots/` with the site's Playwright suite: `npm run build`, then `npm run test:e2e` in `site/` (the specs in `site/tests/e2e/` write the captures). That folder isn't committed. The script needs `hub-desktop.png`, `board-desktop.png` and `report-desktop.png`, taken at 1366 px wide in the light theme.
2. Run `python docs/deck/deck.py --refresh-screenshots`. It re-crops the assets with the boxes in `CROPS` in `deck.py`, then rebuilds the deck. The crops leave out sample entries and the browser-storage notice.
3. Check the new crops before you commit: a capture taken mid-scroll can miss the site header.

Open the deck in PowerPoint after a rebuild and check every slide at full screen before you commit.
