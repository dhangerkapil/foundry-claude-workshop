# Accessibility baseline

This document defines the accessibility commitments for the `foundry-claude-workshop` repository and for live delivery of the workshop.

---

## Commitments

### No colour-only signalling

Colour is never the sole indicator of meaning. Any place that uses colour also uses a word or symbol.

The preflight CLI uses six-character-wide word glyphs for all status output, so they align in a monochrome terminal:

```
[ ok ]   - check passed
[fail]   - check failed, lab cannot proceed
[warn]   - check passed with a caveat worth reading
[man ]   - requires manual verification, cannot be automated
[skip]   - check was skipped (e.g. optional component not configured)
```

All five glyphs are exactly six characters wide, including brackets and the trailing space on `[man ]`, so columns align regardless of colour support. When a terminal wraps the table badly, run preflight with `--json` to get machine-readable output that is also usable by screen readers and logging pipelines.

### Diagrams

Every diagram in the repository satisfies both of the following:

- An `alt` attribute (in HTML) or bracketed description (in Markdown image syntax) that briefly identifies the subject.
- A prose paragraph immediately following the diagram that fully describes the data flow or architecture shown. A reader who cannot see the diagram must be able to understand the content from the prose alone.

### Tables

Every table has a header row. Tables are never used for layout purposes - only for tabular data with a natural row/column structure.

### No hover-only information

No content in the repository or in the live-delivery slides is accessible only by hovering. Tooltips may supplement text but must never replace it.

### Keyboard-only operation

Every lab can be completed using only a keyboard. No step requires mouse interaction. Where a step involves a web portal (e.g. Azure portal), the relevant action must be achievable with keyboard navigation, and the step notes say so.

### Code blocks

All code blocks are plain text, copy-pasteable without modification. Line numbers are never baked into code blocks - they are displayed by the renderer, not embedded in the content. A learner who copies a block must be able to paste and run it without editing out artefacts.

---

## Target standard

WCAG 2.2 AA is the aim for all workshop content. This has not been formally audited. It is a stated target, not a certified status. Known gaps are listed below.

---

## Notebook-specific guidance

Jupyter notebooks have specific considerations:

- Cell outputs must be meaningful as text. Avoid image-only output such as a matplotlib figure with no accompanying text summary.
- If a cell produces a visualisation, the cell immediately below it must contain a text description of what the visualisation shows.
- Do not use ANSI colour codes in notebook output as the primary way to distinguish categories - use labels.

---

## Live-delivery guidance for facilitators

When delivering this workshop in person or online:

- Enable captions (auto or live) for all online sessions.
- Describe what is on screen before interacting with it. Do not say "click the red button" - say "click the Submit button in the top-right of the form".
- Do not rely on "the green one" or "the highlighted item" to refer to content.
- Allow keyboard-only learners extra time. Not every learner uses a mouse.
- Share the facilitator deck in advance so learners can read it on their own device at their own pace.
- Avoid timed exercises as the only path to completing a section. If a time limit is used for pacing, provide a pre-completed state that learners can restore.
- Announce URLs verbally and post them in the chat.

---

## Reporting an accessibility barrier

If you encounter an accessibility barrier in any part of this repository or in lab content, open a GitHub Issue with the label `accessibility`. Describe:

- Where you encountered the barrier (file path or lab ID).
- What assistive technology or access need is affected.
- What you expected to happen.

Do not open a security advisory for an accessibility issue. Use a regular issue.

---

## Accessibility status and backlog

These are stated plainly, not hidden:

- **Rendered Mermaid diagrams.** Mermaid diagram rendering depends on the viewer's renderer (GitHub, VS Code, Jupyter). Rendered output is not guaranteed to be accessible, and alt text is not supported in all renderers. Mitigation: every Mermaid diagram is accompanied by a prose description, but the diagram itself may not be accessible.
- **Terminal colour themes.** The preflight glyphs are colour-neutral by design, but lab instructions that show terminal output may include ANSI colour codes. The meaning is always conveyed by text as well, but the visual experience varies with the learner's terminal theme.
- **Screen-reader testing.** Accessibility testing has been informal - using browser accessibility tools and manual review. No assistive-technology user has formally tested the content. This is a gap and contributions are welcome.
- **Jupyter notebook keyboard navigation.** Some notebook interactions (e.g. running all cells, navigating between kernels) have varying keyboard support across Jupyter frontends. Steps note where this applies, but the gap exists.
