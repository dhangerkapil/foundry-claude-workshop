# Customer pitch deck

[Claude on Microsoft Foundry Workshop customer deck](agentic-ai-immersion-workshop.pptx) is the customer briefing for the Claude on Microsoft Foundry Workshop: hands-on labs for financial services teams. It has 18 widescreen slides, and the speaker notes on each slide are the talk track. The tracked file name predates the workshop's current name and is kept so existing links keep working; it is the only tracked copy. The published site also offers the same file under the branded name `downloads/claude-on-microsoft-foundry-workshop.pptx`, an alias generated at build time.

The deck covers the product and the demo scenario: Microsoft Foundry, Claude and Microsoft Agent Framework for financial services, the Meridian story, the nine pillars, the engagement model, the hub, the payment release challenge, the board and the readiness assessment. Test results, caveats and build details aren't in the slides. Facilitators find them in the per-lab run sheets and the [facilitator materials](../facilitator/README.md). The readiness assessment is presented as it ships today: the `fsi-workshop assess` command, run after a dry run. The payment release challenge is optional practice later in the deck: slide 11 shows the request and asks for a prediction, and slide 12 reveals the rule and the four outcomes, which the deck reads from [payment_challenge.json](../../data/synthetic/payment_challenge.json), the same file the site and `python -m fsi_workshop.challenge` use.

**Start with what learners build.** The cover says what teams build with Anthropic Claude on Microsoft Foundry, and in slide show mode its link opens the [labs](https://dhangerkapil.github.io/foundry-claude-workshop/labs/). The optional [payment release practice](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/) is on slides 11–12. The screenshots on 10, 11, 14 and 15 open the hub, challenge, practice board and report. On the public site use only the synthetic handoff, never a real readiness export.

## Slides

| # | Slide | Visual |
|---|---|---|
| 1 | Claude on Microsoft Foundry Workshop | what learners build and a Start the labs link |
| 2 | Agents are moving from pilots into regulated work | six control patterns to test |
| 3 | Learn, assess, plan, build | the four steps |
| 4 | One platform for agents in financial services | Microsoft Foundry, Claude 5.5, Microsoft Agent Framework |
| 5 | Reference architecture | native, simplified view of the reference architecture |
| 6 | Meridian Financial Group: one bank, one story | brands and the five anchor customers |
| 7 | From front door to examiner | native, simplified story spine: eight acts and the capstone |
| 8 | Nine pillars, picked to fit your priorities | pillar grid with each pillar's session and board task prefix |
| 9 | The engagement, from first call to teardown | native, simplified engagement model: six phases and their handovers |
| 10 | The workshop hub | hub home screenshot: Start the labs, the workshop guide and the first lab cards |
| 11 | Optional practice: may this payment be released? | the challenge's first step (request and prediction, no answer) and its four steps |
| 12 | The reveal: what moves the decision | the four outcomes from the fixture, the rule and the assumption |
| 13 | Readiness assessment: what it checks | the eight check groups and how to run it |
| 14 | The workshop board | two board swimlanes from the Foundations pillar |
| 15 | From board to roadmap | the P0 Immediate table of the roadmap report |
| 16 | Hands-on labs that build a real PoC | six scenarios and the capstone |
| 17 | Who should be in the room, and what success looks like | stakeholders and success criteria |
| 18 | Next steps | the engagement steps and pillar groups |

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

The screenshots are cropped to the part of the page that tells the story and captured at 2x, so their text stays legible at presentation size. To refresh them after the site changes:
1. Build and serve the site: in `site/`, run `npm run build`, then `npx astro preview`.
2. In `site/`, run `node ../docs/deck/capture.mjs http://localhost:4321/foundry-claude-workshop/`. Playwright uses installed Edge by default, bundled Chromium in CI, or the channel set in `PW_CHANNEL`. It writes height-limited, light-theme captures at 1280 CSS pixels wide (the hub at 1024, so its hero and first lab cards fit one legible crop) and 2x to `site/screenshots/deck/` (not committed): `hub.png`, `board.png` and `report.png`, plus `challenge.png`, the first step before any prediction, used uncropped. The board and report use a throwaway workshop ID, so they show no entries.
3. Run `python docs/deck/deck.py --refresh-screenshots`. It re-crops the assets with the boxes in `CROPS` in `deck.py` (in CSS pixels, scaled by 2), then rebuilds the deck. If the page layout moved, adjust the boxes first.
4. Check the new crops before you commit.

Open the deck in PowerPoint after a rebuild and check every slide at full screen before you commit. On slides 10, 11, 14 and 15, the screenshot's body text should read comfortably when the slide is exported at 1280x720.
