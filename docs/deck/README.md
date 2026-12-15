# Customer pitch deck

[agentic-ai-immersion-workshop.pptx](agentic-ai-immersion-workshop.pptx) is the customer deck for the Agentic AI Immersion Workshop for Financial Services. It has 17 widescreen slides, and the speaker notes on each slide are the talk track.

The deck covers the product and the demo scenario: Microsoft Foundry, Claude and Microsoft Agent Framework for financial services, the Meridian story, the nine pillars, the engagement model, and the hub, board and readiness assessment. Test results, caveats and build details aren't in the slides. Facilitators find them in the per-lab run sheets and the [facilitator materials](../facilitator/README.md).

## Slides

| # | Slide | Visual |
|---|---|---|
| 1 | Agentic AI Immersion Workshop for Financial Services | title |
| 2 | Agents are moving from pilots into regulated work | six patterns from financial-services customers |
| 3 | Learn, assess, plan, build | the four steps |
| 4 | One platform for agents in financial services | Microsoft Foundry, Claude 5.5, Microsoft Agent Framework |
| 5 | Reference architecture | [reference-architecture.png](../diagrams/reference-architecture.png) |
| 6 | Meridian Financial Group: one bank, one story | brands and the five anchor customers |
| 7 | From front door to examiner | [story-spine.png](../diagrams/story-spine.png) |
| 8 | Nine pillars, picked to fit your priorities | pillar grid |
| 9 | How the pillars map to labs and tasks | [pillar-map.png](../diagrams/pillar-map.png) |
| 10 | The engagement, from first call to teardown | [engagement-model.png](../diagrams/engagement-model.png) |
| 11 | The workshop hub | hub screenshots |
| 12 | Readiness assessment | the eight check groups |
| 13 | The workshop board | board screenshot |
| 14 | From board to roadmap | roadmap report screenshot |
| 15 | Hands-on labs that build a real PoC | six scenarios and the capstone |
| 16 | Who should be in the room, and what success looks like | stakeholders and success criteria |
| 17 | Next steps | the engagement steps and pillar groups |

## Look and feel

- White backgrounds, with steel-blue (`#2E5C8A`) and muted-violet (`#5E4B8B`) accents and light tints of each. There are no red or green colours.
- Body text is `#1F2933` and secondary text is `#4A5562`. Every text colour meets the WCAG 2.2 AA contrast ratio of 4.5:1 on white and on the tints.
- The font is Segoe UI.
- Every picture has alt text, taken from the [diagrams README](../diagrams/README.md) for the diagrams.

## Build

The deck is generated. Don't edit the `.pptx` by hand: change [deck.py](deck.py) and rebuild. It needs Python 3.11 or later with `python-pptx` (1.0 or later) and `pillow`, which aren't in the workshop's locked environments. From the repository root:

```bash
python -m pip install "python-pptx>=1.0" pillow
python docs/deck/deck.py
```

The script reads two sets of inputs:
- The four diagrams in [docs/diagrams/](../diagrams/), as PNGs. Rebuild the deck after the diagrams change.
- The site screenshots in `site/screenshots/`. The script crops them into [assets/](assets/) so the slides show the product surfaces without sample entries or the browser-storage notice. If the site layout changes, refresh the screenshots, check the crop boxes in `CROPS` in `deck.py`, and rebuild.

The script writes `agentic-ai-immersion-workshop.pptx` and the files in `assets/`. Open the deck in PowerPoint after a rebuild and check every slide at full screen before you commit.
