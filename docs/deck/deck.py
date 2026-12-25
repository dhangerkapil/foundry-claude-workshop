"""Build the customer pitch deck for the Claude on Microsoft Foundry Workshop.

Run from the repository root:

    python docs/deck/deck.py

It writes ``docs/deck/agentic-ai-immersion-workshop.pptx`` (the file name is
kept so existing links keep working) from the
committed screenshot crops in ``docs/deck/assets/``. The diagrams are drawn as
native, simplified slide shapes; the detailed reference diagrams stay in
``docs/diagrams/``. The speaker notes on every slide are the talk track.

To refresh the crops from a fresh 2x capture in ``site/screenshots/deck/``
(taken with ``capture.mjs``; not committed), run
``python docs/deck/deck.py --refresh-screenshots``.

Deck rules: white backgrounds, a light palette of steel blue and muted violet,
no red or green, and the focus on the product and the scenario. Test results,
caveats and build details stay in the facilitator run sheets.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
DECK_DIR = ROOT / "docs" / "deck"
ASSETS = DECK_DIR / "assets"
SHOTS = ROOT / "site" / "screenshots" / "deck"
# The file name predates the rename and is kept as a compatible URL.
OUT = DECK_DIR / "agentic-ai-immersion-workshop.pptx"
NAME = "Claude on Microsoft Foundry Workshop"
HUB = "https://dhangerkapil.github.io/foundry-claude-workshop/"
# The challenge outcomes: the same checked-in file the site and the Python
# version read. The deck shows them; it never restates them by hand.
CHALLENGE = ROOT / "data" / "synthetic" / "payment_challenge.json"

# Palette: steel blue and muted violet on white. All text colours pass
# WCAG 2.2 AA (4.5:1) on white and on the two tints.
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1F, 0x29, 0x33)  # body text
MUTED = RGBColor(0x4A, 0x55, 0x62)  # secondary text
STEEL = RGBColor(0x2E, 0x5C, 0x8A)  # primary accent
VIOLET = RGBColor(0x5E, 0x4B, 0x8B)  # secondary accent
STEEL_TINT = RGBColor(0xEE, 0xF3, 0xF8)
VIOLET_TINT = RGBColor(0xF2, 0xEF, 0xF8)
RULE = RGBColor(0xC9, 0xD6, 0xE3)
FONT = "Segoe UI"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
MARGIN = Inches(0.6)

# Alt text for every picture, read by screen readers in PowerPoint.
ALT = {
    "hub-hero.png": (
        "Workshop hub home page: the title Claude on Microsoft Foundry Workshop, "
        "a one-line description of the hands-on labs, a Start the labs button, "
        "a Read the workshop guide button, and the first What you will do cards "
        "linking to the first labs."
    ),
    "challenge-predict.png": (
        "Payment release challenge, step 1: a release request for $10,000, "
        "released by a human, with 0 eligible independent checkers, and the "
        "question whether the release is allowed under POL-PAY-001, with "
        "Allowed and Denied options and a Check my prediction button."
    ),
    "board-lane-1.png": (
        "Workshop board, Foundations and readiness pillar, Account and project "
        "swimlane: task cards FND-001 and FND-002 in the First column, each "
        "with priority P0, effort, impact and a Not Reviewed status."
    ),
    "board-lane-2.png": (
        "Workshop board, Hosting and residency swimlane: task cards FND-003 "
        "(P0) and FND-004 (P1), each with effort, impact and status."
    ),
    "report-roadmap.png": (
        "Roadmap report: the P0 Immediate table with its first three tasks, "
        "FND-005, FND-007 and FND-008, listing pillar, priority, phase, status, "
        "owner and target date."
    ),
}

# Screenshot crops (left, top, right, bottom) in CSS pixels of a 1280 px wide
# (the hub 1024 px wide), full-page capture taken at 2x by capture.mjs. They keep the product surface
# that tells the story, small enough to stay legible at presentation size.
CAPTURE_SCALE = 2
CAPTURE_WIDTH = {"hub.png": 1024}  # CSS width of each capture; 1280 unless listed
CROPS = {
    # The hub is captured 1024 px wide: header, hero and the first row of lab cards.
    "hub-hero.png": ("hub.png", (0, 0, 1024, 640)),
    "board-lane-1.png": ("board.png", (100, 741, 580, 1165)),
    "board-lane-2.png": ("board.png", (100, 1165, 580, 1541)),
    "report-roadmap.png": ("report.png", (420, 488, 1160, 1062)),
    # Captured as an element screenshot of the challenge's first step: no crop.
    "challenge-predict.png": ("challenge.png", None),
}


def refresh_crops() -> None:
    """Re-crop the committed assets from a fresh 2x capture. Optional: the
    default build uses the committed crops."""
    missing = [
        src for src in dict.fromkeys(v[0] for v in CROPS.values()) if not (SHOTS / src).exists()
    ]
    if missing:
        raise SystemExit(
            "missing captures in site/screenshots/deck/: "
            + ", ".join(missing)
            + ". Capture them with docs/deck/capture.mjs first (see docs/deck/README.md)."
        )
    Image.MAX_IMAGE_PIXELS = None  # full-page 2x captures are large, and ours
    ASSETS.mkdir(parents=True, exist_ok=True)
    for stale in ASSETS.glob("*.png"):
        if stale.name not in CROPS:
            stale.unlink()
    for name, (src, box) in CROPS.items():
        with Image.open(SHOTS / src) as im:
            if box is None:
                im.save(ASSETS / name, optimize=True)
                continue
            expected = CAPTURE_WIDTH.get(src, 1280)
            if im.width != expected * CAPTURE_SCALE:
                raise SystemExit(
                    f"{src} is {im.width} px wide; expected a {expected} px capture at 2x"
                )
            im.crop(tuple(v * CAPTURE_SCALE for v in box)).save(ASSETS / name, optimize=True)


def crops() -> dict[str, Path]:
    return {name: ASSETS / name for name in CROPS}


# ---------------------------------------------------------------- helpers


def _style(run, size, color=INK, bold=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def text(
    slide,
    left,
    top,
    width,
    height,
    paragraphs,
    size=18,
    color=INK,
    bold=False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    spacing=6,
):
    """Add a text box. ``paragraphs`` is a string or a list of strings or
    (string, dict) pairs with per-paragraph overrides."""
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    for i, item in enumerate(paragraphs):
        body, opts = (item, {}) if isinstance(item, str) else item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = opts.get("align", align)
        p.space_after = Pt(opts.get("spacing", spacing))
        run = p.add_run()
        run.text = body
        _style(run, opts.get("size", size), opts.get("color", color), opts.get("bold", bold))
    return box


def bullets(slide, left, top, width, height, items, size=18, color=INK):
    return text(
        slide,
        left,
        top,
        width,
        height,
        [f"•  {item}" for item in items],
        size=size,
        color=color,
        spacing=10,
    )


def card(
    slide,
    left,
    top,
    width,
    height,
    title,
    body,
    accent=STEEL,
    fill=STEEL_TINT,
    title_size=17,
    body_size=13,
    body_top=0.62,
):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = RULE
    shape.line.width = Pt(0.75)
    shape.shadow.inherit = False
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, Inches(0.08), height)
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    bar.shadow.inherit = False
    inner_l = left + Inches(0.25)
    inner_w = width - Inches(0.4)
    text(
        slide,
        inner_l,
        top + Inches(0.15),
        inner_w,
        Inches(0.5),
        title,
        size=title_size,
        color=accent,
        bold=True,
    )
    if body:
        text(
            slide,
            inner_l,
            top + Inches(body_top),
            inner_w,
            height - Inches(body_top + 0.13),
            body,
            size=body_size,
            color=INK,
            spacing=4,
        )
    return shape


def picture(slide, path, left, top, max_w, max_h, border=True, center=True, alt=""):
    """Place an image scaled to fit the box, centred horizontally unless
    ``center`` is false."""
    with Image.open(path) as im:
        w, h = im.size
    scale = min(max_w / w, max_h / h)
    pw, ph = int(w * scale), int(h * scale)
    x = left + (max_w - pw) // 2 if center else left
    pic = slide.shapes.add_picture(str(path), x, top, Emu(pw), Emu(ph))
    pic._element.nvPicPr.cNvPr.set("descr", alt or ALT.get(Path(path).name, ""))
    if border:
        pic.line.color.rgb = RULE
        pic.line.width = Pt(0.75)
    return pic


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = SLIDE_W
        self.prs.slide_height = SLIDE_H
        # Title Only: every slide gets a native title placeholder, so screen
        # readers and the outline can navigate by slide title.
        self.layout = self.prs.slide_layouts[5]
        self.count = 0

    def slide(self, title, kicker=None, notes="", cover=False):
        s = self.prs.slides.add_slide(self.layout)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = WHITE
        self.count += 1
        ph = s.shapes.title
        tf = ph.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.margin_top = tf.margin_bottom = Inches(0.03)
        lines = title if isinstance(title, list) else [title]
        for i, line in enumerate(lines):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = PP_ALIGN.LEFT
            run = para.add_run()
            run.text = line
            _style(run, 44 if cover else 30, STEEL, bold=True)
        if cover:
            ph.left, ph.top = Inches(1.2), Inches(2.2)
            ph.width, ph.height = Inches(11), Inches(2.0)
        else:
            ph.left, ph.top = MARGIN, Inches(0.65)
            ph.width, ph.height = SLIDE_W - 2 * MARGIN, Inches(0.8)
        if not cover:
            if kicker:
                text(
                    s,
                    MARGIN,
                    Inches(0.35),
                    Inches(10),
                    Inches(0.4),
                    kicker.upper(),
                    size=12,
                    color=VIOLET,
                    bold=True,
                )
            self._footer(s)
        s.notes_slide.notes_text_frame.text = notes.strip()
        return s

    def _footer(self, s):
        text(
            s,
            MARGIN,
            SLIDE_H - Inches(0.45),
            Inches(8),
            Inches(0.3),
            NAME,
            size=10,
            color=MUTED,
        )
        text(
            s,
            SLIDE_W - MARGIN - Inches(1),
            SLIDE_H - Inches(0.45),
            Inches(1),
            Inches(0.3),
            str(self.count),
            size=10,
            color=MUTED,
            align=PP_ALIGN.RIGHT,
        )

    def save(self, path):
        props = self.prs.core_properties
        props.title = NAME
        props.subject = "Customer briefing: hands-on labs for financial services"
        props.author = props.last_modified_by = NAME
        props.comments = "Generated by docs/deck/deck.py"
        self.prs.save(str(path))


# ----------------------------------------------------------------- slides


def box(
    slide,
    left,
    top,
    width,
    height,
    lines,
    fill=STEEL_TINT,
    color=INK,
    size=13,
    bold_first=True,
    line=RULE,
    dashed=False,
    align=PP_ALIGN.CENTER,
):
    """A filled rectangle with centred text: the building block of the native
    diagrams. ``lines`` is a string or a list; the first line is bold."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(1)
    if dashed:
        shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    lines = [lines] if isinstance(lines, str) else lines
    for i, item in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        run = para.add_run()
        run.text = item
        _style(run, size if i == 0 else size - 1, color, bold=bold_first and i == 0)
    return shape


def arrow_down(slide, left, top, width=Inches(0.3), height=Inches(0.22), color=STEEL):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


BODY_TOP = Inches(1.75)
CONTENT_W = SLIDE_W - 2 * MARGIN


def challenge_ask(s, shot_path, left, top, right, max_h=Inches(4.9), step_gap=Inches(0.62)):
    """The challenge's first view and its four steps, as optional practice: it
    shows the request and asks for a prediction; the rule and the outcomes
    stay for the reveal. Shared with the local presenter decks."""
    shot = picture(s, shot_path, left, top, Inches(5.6), max_h, center=False)
    col = shot.left + shot.width + Inches(0.45)
    cw = right - col
    steps = [
        ("1", "Predict", "Allowed or denied? Commit before the reveal"),
        ("2", "Change one input", "See why the decision moves, or doesn't"),
        ("3", "Name the human owner", "Who owns this decision?"),
        ("4", "Take it to the board", "Evidence in; the room sets the status"),
    ]
    for i, (n, t, b) in enumerate(steps):
        y = top + i * step_gap
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, col, y, Inches(0.46), Inches(0.46))
        circ.fill.solid()
        circ.fill.fore_color.rgb = STEEL if i % 2 == 0 else VIOLET
        circ.line.fill.background()
        circ.shadow.inherit = False
        tf = circ.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run = tf.paragraphs[0].add_run()
        run.text = n
        _style(run, 14, WHITE, bold=True)
        text(s, col + Inches(0.62), y - Inches(0.04), cw - Inches(0.62), Inches(0.28), t, size=15, color=INK, bold=True)
        text(s, col + Inches(0.62), y + Inches(0.24), cw - Inches(0.62), Inches(0.3), b, size=12, color=MUTED)
    qtop = top + 4 * step_gap + Inches(0.2)
    card(
        s,
        col,
        qtop,
        cw,
        min(Inches(1.5), top + max_h - qtop),
        "Predict first",
        "A $10,000 release, by a human, with no independent checker. "
        "Allowed or denied? Make a prediction before you click.",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=16,
        body_size=14,
    )
    return shot


def challenge_reveal(s, left, top, right, row_h=Inches(0.5), card_h=Inches(1.55)):
    """The reveal: the four outcomes read from the checked-in fixture, then
    the rule. Shared with the local presenter decks."""
    width = right - left
    cases = json.loads(CHALLENGE.read_text(encoding="utf-8"))["cases"]
    why = {
        "checker_required": "Denied: $10,000 or more needs an eligible independent checker",
        "agent_never_releases": "Denied: an AI agent never releases, even with a checker",
    }
    rows = len(cases) + 1
    tbl = s.shapes.add_table(rows, 4, left, top, width, row_h * rows).table
    widths = [Inches(1.6), Inches(1.9), Inches(1.6)]
    widths.append(width - sum(widths))
    for i, w in enumerate(widths):
        tbl.columns[i].width = w
    head = ["Amount", "Released by", "Checkers", "Decision"]
    body = []
    for c in cases:
        if c["decision"] == "allow":
            verdict = "Allowed: below the threshold" if c["amount"] < 10000 else "Allowed: an independent checker reviewed it"
        else:
            verdict = why[c["reason"]]
        body.append([f"${c['amount']:,}", "AI agent" if c["actor"] == "agent" else "Human", str(c["checkers"]), verdict])
    for r, vals in enumerate([head] + body):
        tbl.rows[r].height = row_h
        for ci, v in enumerate(vals):
            cell = tbl.cell(r, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = STEEL if r == 0 else (STEEL_TINT if r % 2 else VIOLET_TINT)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            run = tf.paragraphs[0].add_run()
            run.text = v
            color = WHITE if r == 0 else (VIOLET if ci == 3 and v.startswith("Denied") else INK)
            _style(run, 14, color, bold=(r == 0 or ci == 3))
    ctop = top + row_h * rows + Inches(0.3)
    cw = (width - Inches(0.3)) // 2
    card(
        s,
        left,
        ctop,
        cw,
        card_h,
        "The rule: POL-PAY-001 v2.0",
        "$10,000 or more needs an eligible independent human checker. "
        "An AI agent never releases a payment.",
        accent=STEEL,
        fill=STEEL_TINT,
        title_size=16,
        body_size=14,
    )
    card(
        s,
        left + cw + Inches(0.3),
        ctop,
        cw,
        card_h,
        "What the allowed case assumes",
        "Screening, funds and duplicate checks already passed. "
        "The challenge teaches only the four-eyes boundary.",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=16,
        body_size=14,
    )



def build() -> Deck:
    shots = crops()
    d = Deck()

    # 1. Title: what learners build, and the primary action (O23: no question to start)
    s = d.slide(
        ["Claude on Microsoft Foundry", "Workshop"],
        cover=True,
        notes="""
This is a hands-on workshop for banks and insurers. Teams build, secure and
evaluate applications and agents with Anthropic Claude on Microsoft Foundry,
using synthetic data from one fictional bank. No customer data is used.
Learners start with a first Claude call and validated JSON, then tools with a
person approving each action, then agents they evaluate, trace and govern.
Click the link on this slide to open the labs; the workshop guide is linked
from the hub. An optional ten-minute practice exercise in the browser comes
later, on slides 11 and 12.
""",
    )
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.35), SLIDE_H)
    band.fill.solid()
    band.fill.fore_color.rgb = STEEL
    band.line.fill.background()
    band2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.35), 0, Inches(0.12), SLIDE_H)
    band2.fill.solid()
    band2.fill.fore_color.rgb = VIOLET
    band2.line.fill.background()
    text(
        s,
        Inches(1.2),
        Inches(1.6),
        Inches(10.5),
        Inches(0.4),
        "HANDS-ON LABS FOR FINANCIAL SERVICES",
        size=14,
        color=VIOLET,
        bold=True,
    )
    text(
        s,
        Inches(1.2),
        Inches(4.35),
        Inches(10.5),
        Inches(1.2),
        "Build, secure and evaluate apps and agents with Anthropic Claude on "
        "Microsoft Foundry, from a first call to governed agents, on synthetic "
        "bank data.",
        size=22,
        color=INK,
    )
    opener = text(
        s,
        Inches(1.2),
        Inches(6.2),
        Inches(10.5),
        Inches(0.5),
        "Start the labs  →  dhangerkapil.github.io/foundry-claude-workshop",
        size=16,
        color=VIOLET,
        bold=True,
    )
    opener.click_action.hyperlink.address = HUB + "labs/"

    # 2. Why now
    s = d.slide(
        "Agents are moving from pilots into regulated work",
        "Why now",
        notes="""
Agents are moving into regulated work, so a proof of concept has to show more
than a good answer. Take one example: a borrower asks for a hardship exception.
The agent must see only the records it is allowed to see, cite the clause it
relies on, and stop for a specialist before anything changes. A useful PoC tests
those behaviours and measures the cost per resolved case. The labs build each
of the six patterns on this slide.
""",
    )
    patterns = [
        (
            "A human stays accountable",
            "Name the case owner and identify which steps need human judgment.",
        ),
        (
            "Every number has a source",
            "Answers cite the document and the clause; when confidence is low the "
            "agent says so instead of guessing.",
        ),
        (
            "Scoped to the user",
            "Agents act under an identity with least privilege; nothing is sent "
            "out without confirmation.",
        ),
        (
            "Policy as code",
            "Test that a hardship exception goes to a specialist before the loan record changes.",
        ),
        (
            "Evidence for the examiner",
            "Complete traces, evaluations and a model-risk evidence pack, ready "
            "before anyone asks.",
        ),
        (
            "Cost you can explain",
            "Cost per case, routing between models and quotas planned up front.",
        ),
    ]
    cw, ch = Inches(3.85), Inches(2.25)
    for i, (t, b) in enumerate(patterns):
        col, row = i % 3, i // 3
        card(
            s,
            MARGIN + col * (cw + Inches(0.2)),
            BODY_TOP + Inches(0.1) + row * (ch + Inches(0.25)),
            cw,
            ch,
            t,
            b,
            accent=STEEL if row == 0 else VIOLET,
            fill=STEEL_TINT if row == 0 else VIOLET_TINT,
            body_size=14,
        )

    # 3. What the workshop is
    s = d.slide(
        "Learn, assess, plan, build",
        "What the workshop is",
        notes="""
The workshop follows the structure of the Microsoft Zero Trust Workshop, which
many of you will know: a hub, a readiness assessment, a task board and a
delivery guide, run pillar by pillar.
Four steps. Learn: everyone runs the same hands-on labs, so the room shares one
picture of the platform. Assess: before the sessions your team checks its
own Azure and Foundry setup under its own identity, with the setup preflight
and the read-only readiness assessment. Plan: in each pillar
session we walk the board together and give every task a status, an owner and
a date. Build: you leave with a roadmap in your own tracker and PoC code built
on the patterns from the labs.
The outcome is not a slide deck; it's an owned backlog.
""",
    )
    steps = [
        (
            "1. Learn",
            "Hands-on Jupyter labs on Claude, Microsoft Foundry and "
            "Microsoft Agent Framework, so everyone shares the same picture of "
            "the platform.",
        ),
        (
            "2. Assess",
            "Check your Azure and Foundry setup under your own identity "
            "with the setup preflight and the read-only readiness "
            "assessment.",
        ),
        (
            "3. Plan",
            "A board session per pillar: every task gets a status, an "
            "owner and a target date, prioritized First, Then or Next.",
        ),
        (
            "4. Build",
            "A roadmap report you load into your tracker, and a PoC "
            "on the patterns and synthetic data from the labs.",
        ),
    ]
    cw, ch = Inches(2.88), Inches(3.4)
    for i, (t, b) in enumerate(steps):
        card(
            s,
            MARGIN + i * (cw + Inches(0.2)),
            BODY_TOP + Inches(0.2),
            cw,
            ch,
            t,
            b,
            accent=STEEL if i % 2 == 0 else VIOLET,
            fill=STEEL_TINT if i % 2 == 0 else VIOLET_TINT,
            title_size=20,
            body_size=15,
        )
    text(
        s,
        MARGIN,
        BODY_TOP + Inches(3.9),
        CONTENT_W,
        Inches(0.8),
        "Modelled on the Microsoft Zero Trust Workshop: a hub, an assessment, "
        "a task board and a delivery guide, run pillar by pillar.",
        size=16,
        color=MUTED,
    )

    # 4. The platform
    s = d.slide(
        "One platform for agents in financial services",
        "The product",
        notes="""
Three products, each doing what it does best.
Microsoft Foundry is the platform: one project for models, agents, tools,
knowledge, evaluation and governance, signed in with Entra ID and no API keys.
Claude is the reasoning: the Claude 5.5 family, Opus for the hardest analysis,
Sonnet as the everyday workhorse and Haiku for fast, high-volume steps, with
long context, citations, structured outputs, tool use and skills.
Microsoft Agent Framework is the orchestration: workflows with checkpoints,
human-in-the-loop approvals and multi-agent patterns, which you can run
yourself or host in Foundry Agent Service.
Together they give you agents your risk teams can reason about: identities,
policies, traces and evaluations around every step.
""",
    )
    cols = [
        (
            "Microsoft Foundry",
            STEEL,
            STEEL_TINT,
            [
                "Models, agents, tools and knowledge in one project",
                "Foundry Agent Service for hosted agents",
                "Foundry IQ knowledge bases and Foundry Toolbox",
                "Evaluations, tracing and governance built in",
                "Entra ID sign-in, no API keys",
            ],
        ),
        (
            "Claude 5.5 on Foundry",
            VIOLET,
            VIOLET_TINT,
            [
                "Opus for deep analysis, Sonnet for everyday work, Haiku for "
                "fast, high-volume steps",
                "Long context, citations and structured outputs",
                "Tool use, MCP and skills",
                "Claude Agent SDK for agentic loops",
            ],
        ),
        (
            "Microsoft Agent Framework",
            STEEL,
            STEEL_TINT,
            [
                "Workflows with checkpoints",
                "Human-in-the-loop approvals",
                "Multi-agent and agent-to-agent patterns",
                "Runs locally or hosted in Foundry",
            ],
        ),
    ]
    cw, ch = Inches(3.85), Inches(4.4)
    for i, (t, accent, fill, items) in enumerate(cols):
        card(
            s,
            MARGIN + i * (cw + Inches(0.2)),
            BODY_TOP + Inches(0.1),
            cw,
            ch,
            t,
            "\n".join(f"•  {x}" for x in items),
            accent=accent,
            fill=fill,
            title_size=19,
            body_size=15,
            body_top=1.05,
        )

    # 5. Reference architecture (native, simplified; the detailed
    # reference diagram stays in docs/diagrams/)
    s = d.slide(
        "Reference architecture",
        "How it fits together",
        notes="""
This is the architecture every lab builds on, simplified for this room; the
detailed version is in the workshop's diagrams.
From the top. Your teams work in notebooks with the workshop CLI and the
Meridian agents on synthetic data. Their code reaches Claude through one of
three harnesses: the Messages API, the Claude Agent SDK or Microsoft Agent
Framework. It signs in with Entra ID, with no API keys, and calls Foundry
directly or through an AI gateway in API Management.
Inside the Foundry project, the Claude 5.5 models do the reasoning. Foundry
Agent Service runs hosted agents. Tools come from the Foundry Toolbox, skills
and MCP servers, and knowledge from Foundry IQ and Content Understanding.
Underneath sit two cross-cutting bands: secure and govern, and evaluate,
observe and operate. Those are the bands your security, risk and operations
teams care about most, and three of the nine pillars cover them.
""",
    )
    lab_w = Inches(1.75)
    x0 = MARGIN + lab_w + Inches(0.15)
    full = SLIDE_W - MARGIN - x0

    def row_label(top, height, label):
        text(
            s,
            MARGIN,
            top,
            lab_w,
            height,
            label,
            size=14,
            color=VIOLET,
            bold=True,
            anchor=MSO_ANCHOR.MIDDLE,
        )

    def row(top, height, items, width, fill=STEEL_TINT):
        gap = Inches(0.15)
        w = (width - gap * (len(items) - 1)) // len(items)
        for i, item in enumerate(items):
            box(s, x0 + i * (w + gap), top, w, height, item, fill=fill, size=14)

    y = Inches(1.7)
    row_label(y, Inches(0.7), "Your teams")
    row(
        y,
        Inches(0.7),
        ["Lab notebooks", "fsi-workshop CLI", ["Meridian agents", "on synthetic data"]],
        full,
    )
    arrow_down(s, x0 + full // 2 - Inches(0.15), y + Inches(0.74))
    y = Inches(2.7)
    row_label(y, Inches(0.7), "Harness")
    harness_w = full - Inches(2.75)
    row(
        y,
        Inches(0.7),
        ["Messages API", "Claude Agent SDK", "Microsoft Agent Framework"],
        harness_w,
        fill=VIOLET_TINT,
    )
    box(
        s,
        x0 + harness_w + Inches(0.25),
        y,
        Inches(2.5),
        Inches(0.7),
        ["AI gateway", "API Management, optional"],
        fill=WHITE,
        size=14,
        dashed=True,
        line=VIOLET,
    )
    text(
        s,
        x0 + full // 2 + Inches(0.25),
        y + Inches(0.72),
        Inches(4),
        Inches(0.3),
        "Entra ID token, no API keys",
        size=12,
        color=MUTED,
    )
    arrow_down(s, x0 + full // 2 - Inches(0.15), y + Inches(0.74))
    y = Inches(3.7)
    row_label(y, Inches(1.85), "Microsoft Foundry")
    frame = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x0, y, full, Inches(1.85))
    frame.fill.background()
    frame.line.color.rgb = STEEL
    frame.line.width = Pt(1.5)
    frame.shadow.inherit = False
    inner = [
        ["Claude 5.5", "Opus, Sonnet and Haiku"],
        ["Foundry Agent Service", "hosted agents"],
        ["Tools", "Foundry Toolbox, skills, MCP"],
        ["Knowledge", "Foundry IQ, Content Understanding"],
    ]
    gap = Inches(0.15)
    iw = (full - Inches(0.3) - gap * 3) // 4
    for i, item in enumerate(inner):
        box(
            s,
            x0 + Inches(0.15) + i * (iw + gap),
            y + Inches(0.2),
            iw,
            Inches(1.45),
            item,
            fill=STEEL_TINT if i % 2 == 0 else VIOLET_TINT,
            size=15,
        )
    y = Inches(5.75)
    row_label(y, Inches(0.95), "Across it all")
    half = (full - Inches(0.15)) // 2
    box(
        s,
        x0,
        y,
        half,
        Inches(0.95),
        ["Secure and govern", "Entra ID, agent identities, Azure Policy, policy as code"],
        fill=VIOLET_TINT,
        size=15,
    )
    box(
        s,
        x0 + half + Inches(0.15),
        y,
        half,
        Inches(0.95),
        ["Evaluate, observe and operate", "Tracing, evaluations, red teaming, cost"],
        fill=STEEL_TINT,
        size=15,
    )

    # 6. Meridian
    s = d.slide(
        "Meridian Financial Group: one bank, one story",
        "The demo scenario",
        notes="""
Every lab runs on one fictional bank, Meridian Financial Group, with its bank,
insurance and wealth sub-brands. All of the data is synthetic and generated
deterministically, so you can rerun any lab and get the same answer key.
Five anchor customers carry shared IDs through the scenarios: Tidewater Provisions, a
small business; Devin Okafor, a retail customer; Kestrel Freight, a
cross-border corporate; Mei Lindqvist, a sole proprietor; and the Harborview
household, a policyholder. Because they share IDs, the agent that onboards
Tidewater in the morning is the same customer the credit agent sees in the
afternoon and the AML agent flags later.
That continuity is what makes the demo land: it looks like a bank, not a set of
disconnected samples.
""",
    )
    text(
        s,
        MARGIN,
        BODY_TOP,
        Inches(5.6),
        Inches(3.6),
        [
            ("Meridian Financial Group", {"bold": True, "color": STEEL, "size": 20}),
            "Meridian Bank N.A.",
            "Meridian Insurance Co.",
            "Meridian Wealth & Markets",
            (
                "Synthetic data only, generated deterministically, with an answer "
                "key in every dataset. No customer data enters the environment.",
                {"color": MUTED, "size": 15},
            ),
        ],
        size=18,
        spacing=10,
    )
    anchors = [
        ("A1  Tidewater Provisions LLC", "Small-business customer"),
        ("A2  Devin Okafor", "Retail customer"),
        ("A3  Kestrel Freight GmbH", "Cross-border corporate"),
        ("A4  Mei Lindqvist", "Sole proprietor"),
        ("A5  Harborview household", "Policyholder"),
    ]
    ax, aw, ah = Inches(6.6), Inches(6.1), Inches(0.82)
    text(
        s,
        ax,
        BODY_TOP - Inches(0.05),
        aw,
        Inches(0.4),
        "Five anchor customers connect the scenarios",
        size=15,
        color=VIOLET,
        bold=True,
    )
    for i, (n, p) in enumerate(anchors):
        top = BODY_TOP + Inches(0.45) + i * (ah + Inches(0.12))
        shape = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, ax, top, aw, ah)
        shape.fill.solid()
        shape.fill.fore_color.rgb = VIOLET_TINT if i % 2 else STEEL_TINT
        shape.line.color.rgb = RULE
        shape.shadow.inherit = False
        text(
            s,
            ax + Inches(0.2),
            top,
            Inches(3.9),
            ah,
            n,
            size=16,
            color=INK,
            bold=True,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        text(
            s,
            ax + Inches(4.0),
            top,
            Inches(2.0),
            ah,
            p,
            size=14,
            color=MUTED,
            anchor=MSO_ANCHOR.MIDDLE,
        )

    # 7. Story spine (native, simplified)
    s = d.slide(
        "From front door to examiner",
        "The Meridian story",
        notes="""
The story runs in eight acts, and every lab is a scene in it.
Act one, open the door: onboard customers, extract their documents, screen
them and route the hard cases to enhanced due diligence. Act two, extend
credit: a loan packet becomes a policy check, a credit memo and covenants.
Act three, serve: a complaint, then a call to the contact centre. Act four,
move money: disputes, treasury and Tidewater's pending wire. Act
five, catch bad actors: card fraud and an AML alert that becomes a draft SAR.
Act six, face the examiner: regulatory change, an evidence pack and
surveillance. Then side tracks for wealth, insurance and markets, and finally
operations: cost per case, routing and quotas.
The capstone replays one customer, Tidewater, from the front door all the way
to the examiner.
""",
    )
    acts = [
        ("Open the door", "Onboard Tidewater, Kestrel and Mei: extract, screen, route to EDD"),
        ("Extend credit", "Tidewater's loan packet: policy check, memo, covenants"),
        ("Serve", "Devin complains, then calls the contact centre"),
        ("Move money", "Disputes, treasury and Tidewater's pending wire"),
        ("Catch bad actors", "Card fraud triage; an AML alert becomes a SAR draft"),
        ("Face the examiner", "Regulatory change, evidence pack, surveillance"),
        ("Grow", "Side tracks: wealth, insurance and markets"),
        ("Operate", "Cost per case, model routing and quotas"),
    ]
    gap = Inches(0.08)
    aw = (CONTENT_W - gap * 7) // 8
    for i, (name, beat) in enumerate(acts):
        left = MARGIN + i * (aw + gap)
        accent = STEEL if i < 6 else VIOLET
        chev = s.shapes.add_shape(
            MSO_SHAPE.PENTAGON if i == 0 else MSO_SHAPE.CHEVRON,
            left,
            Inches(1.8),
            aw + (Inches(0.12) if i < 7 else 0),
            Inches(0.6),
        )
        chev.fill.solid()
        chev.fill.fore_color.rgb = accent
        chev.line.fill.background()
        chev.shadow.inherit = False
        ctf = chev.text_frame
        ctf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run = ctf.paragraphs[0].add_run()
        run.text = f"Act {i + 1}"
        _style(run, 14, WHITE, bold=True)
        box(
            s,
            left,
            Inches(2.55),
            aw,
            Inches(2.75),
            [name, beat],
            fill=STEEL_TINT if i < 6 else VIOLET_TINT,
            size=15,
            align=PP_ALIGN.LEFT,
        )
    text(
        s,
        MARGIN,
        Inches(5.4),
        CONTENT_W,
        Inches(0.35),
        "Acts 1 to 6 are the main line; acts 7 and 8 are side tracks and operations.",
        size=13,
        color=MUTED,
    )
    box(
        s,
        MARGIN,
        Inches(5.85),
        CONTENT_W,
        Inches(0.8),
        ["Capstone", "Tidewater Provisions replayed from the front door to the examiner"],
        fill=VIOLET_TINT,
        size=16,
        line=VIOLET,
    )

    # 8. Nine pillars, with each pillar's session and board task prefix
    s = d.slide(
        "Nine pillars, picked to fit your priorities",
        "Pillars",
        notes="""
The content is organized in nine pillars, the same way the Zero Trust Workshop
organizes identity, devices, data and so on.
Foundations and readiness gets the platform and access right. Model
fundamentals covers Claude itself: prompting, structured outputs, citations,
long-running work. Tools, MCP and skills connects agents to your systems
safely. Knowledge and IQ grounds answers in your policies with permissions
intact. Agent frameworks and orchestration builds workflows with approvals.
Foundry Agent Service and hosted agents runs them as managed services. Then
the three every risk committee asks about: evaluate, observe and improve;
secure and govern; operate and cost.
Each card shows the session the pillar runs in, A to E, and its task prefix on
the board, such as FND or SEC. What the room practises in a pillar's labs is
exactly what it then plans on the board.
You don't need all nine. We suggest starting with two or three, chosen in the
scoping call, and coming back for the rest.
""",
    )
    pillars = [
        ("1", "Foundations and readiness", "A", "FND"),
        ("2", "Claude on Foundry: model fundamentals", "A", "CLD"),
        ("3", "Tools, MCP and skills", "B", "TLS"),
        ("4", "Knowledge and IQ", "B", "KNW"),
        ("5", "Agent frameworks and orchestration", "C", "ORC"),
        ("6", "Foundry Agent Service and hosted agents", "C", "HST"),
        ("7", "Evaluate, observe and improve", "D", "EVL"),
        ("8", "Secure and govern", "D", "SEC"),
        ("9", "Operate and cost", "E", "OPS"),
    ]
    cw, ch = Inches(3.85), Inches(1.35)
    for i, (n, t, session, prefix) in enumerate(pillars):
        col, row = i % 3, i // 3
        left = MARGIN + col * (cw + Inches(0.2))
        top = BODY_TOP + Inches(0.05) + row * (ch + Inches(0.17))
        accent, fill = (STEEL, STEEL_TINT) if row != 1 else (VIOLET, VIOLET_TINT)
        shape = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, cw, ch)
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
        shape.line.color.rgb = RULE
        shape.shadow.inherit = False
        text(
            s,
            left + Inches(0.2),
            top,
            Inches(0.7),
            ch,
            n,
            size=34,
            color=accent,
            bold=True,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        text(
            s,
            left + Inches(0.9),
            top + Inches(0.12),
            cw - Inches(1.05),
            Inches(0.75),
            t,
            size=17,
            color=INK,
            bold=True,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        text(
            s,
            left + Inches(0.9),
            top + Inches(0.88),
            cw - Inches(1.05),
            Inches(0.35),
            f"Session {session}  ·  Board tasks {prefix}",
            size=13,
            color=MUTED,
        )
    text(
        s,
        MARGIN,
        BODY_TOP + Inches(4.6),
        CONTENT_W,
        Inches(0.5),
        "Plus a capstone that runs the whole Meridian story end to end, in session E.",
        size=16,
        color=MUTED,
    )

    # 10. Engagement model (native, simplified)
    s = d.slide(
        "The engagement, from first call to teardown",
        "Engagement model",
        notes="""
Here's how an engagement runs, in six phases.
A thirty-minute scoping call: which pillars, which tenant, and agreement that
only synthetic data is used. Then the readiness check, one to two weeks
before, run by your team under your own identity: the read-only readiness
assessment and the setup preflight. Then the environment: quota, access and a preflight every learner
passes, plus a dry run.
The hands-on sessions are the heart of it: three to six hours per pillar
group, hands-on labs followed by a board session for that pillar.
A one-hour closeout walks the roadmap report with your sponsor, and a
teardown releases everything we created. We suggest reassessing every six
months.
""",
    )
    phases = [
        (
            "Scoping call",
            "30 minutes",
            ["Pillars and tenant", "Synthetic data only", "Quota and licensing"],
            "Agreed scope and attendees",
        ),
        (
            "Readiness check",
            "1 to 2 weeks before",
            ["Your team, your identity", "Read-only assessment", "Setup preflight"],
            "Readiness results",
        ),
        (
            "Environment",
            "T-14 to T-1 days",
            ["Marketplace terms, quota, RBAC", "Preflight per learner", "Dry run"],
            "Preflight green",
        ),
        (
            "Hands-on sessions",
            "3 to 6 hours per pillar group",
            ["Hands-on labs", "Board session", "Status, owner, date"],
            "Board export every session",
        ),
        (
            "Closeout",
            "1 hour",
            ["Roadmap with the sponsor", "JSON and CSV export", "Next pillars"],
            "Backlog in your tracker",
        ),
        ("Teardown", "T+1 day", ["Inventory resources", "Release quota"], "Nothing left running"),
    ]
    gap = Inches(0.15)
    pw = (CONTENT_W - gap * 5) // 6
    for i, (name, when, items, handover) in enumerate(phases):
        left = MARGIN + i * (pw + gap)
        accent = STEEL if i != 3 else VIOLET
        fill = STEEL_TINT if i != 3 else VIOLET_TINT
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, left, Inches(1.75), Inches(0.55), Inches(0.55))
        circ.fill.solid()
        circ.fill.fore_color.rgb = accent
        circ.line.fill.background()
        circ.shadow.inherit = False
        ctf = circ.text_frame
        ctf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run = ctf.paragraphs[0].add_run()
        run.text = str(i)
        _style(run, 16, WHITE, bold=True)
        panel = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, Inches(2.45), pw, Inches(2.95))
        panel.fill.solid()
        panel.fill.fore_color.rgb = fill
        panel.line.color.rgb = RULE
        panel.shadow.inherit = False
        text(
            s,
            left + Inches(0.1),
            Inches(2.55),
            pw - Inches(0.2),
            Inches(0.75),
            name,
            size=16,
            color=accent,
            bold=True,
        )
        text(
            s,
            left + Inches(0.1),
            Inches(3.25),
            pw - Inches(0.2),
            Inches(0.55),
            when,
            size=12,
            color=MUTED,
            bold=True,
        )
        text(
            s,
            left + Inches(0.1),
            Inches(3.8),
            pw - Inches(0.2),
            Inches(1.6),
            [f"•  {x}" for x in items],
            size=13,
            spacing=4,
        )
        arrow_down(s, left + pw // 2 - Inches(0.15), Inches(5.47), color=VIOLET)
        box(
            s,
            left,
            Inches(5.75),
            pw,
            Inches(0.85),
            ["Hands over", handover],
            fill=WHITE,
            line=VIOLET,
            size=12,
            color=INK,
        )
    text(
        s,
        MARGIN,
        Inches(6.65),
        CONTENT_W,
        Inches(0.35),
        "Reassess every six months to see what moved.",
        size=13,
        color=MUTED,
    )

    # 11. Hub
    s = d.slide(
        "The workshop hub",
        "Your starting point",
        notes="""
Everything starts at the workshop hub, a static site you can run locally or on
your own domain. The home page says what the workshop is and lets people start
right away: Start the labs is the first button, and Read the workshop guide is
the second. Below them, the first lab cards go straight to a first Claude call,
validated JSON, tools with approval and agents. Board and Assess are in the
header. The optional practice exercise is linked from Before you start, the
labs and the guide, not from the header.
Click the screenshot to open the hub.
There is no backend, no third-party scripts and no telemetry. That matters for
a bank: you can host it inside your own boundary. Use the public site with
synthetic data only; for real data, use a board you host and control.
""",
    )
    hero = picture(
        s, shots["hub-hero.png"], MARGIN, BODY_TOP, Inches(7.7), Inches(5.0), center=False
    )
    hero.click_action.hyperlink.address = HUB
    col = hero.left + hero.width + Inches(0.4)
    bullets(
        s,
        col,
        BODY_TOP + Inches(0.2),
        SLIDE_W - MARGIN - col,
        Inches(3.6),
        [
            "Start the hands-on labs",
            "Follow the workshop guide",
            "Plan on the workshop board",
            "Run the readiness assessment",
        ],
        size=18,
    )
    card(
        s,
        col,
        BODY_TOP + Inches(3.45),
        SLIDE_W - MARGIN - col,
        Inches(1.5),
        "A static site you host",
        "No backend, no third-party scripts, no telemetry.",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=17,
        body_size=14,
    )

    # 12. Payment release challenge (customer case A1): the ask
    s = d.slide(
        "Optional practice: may this payment be released?",
        "Ten minutes in the browser, no Azure account",
        notes="""
This is an optional practice exercise, separate from the labs. The payment
release challenge takes ten minutes in a browser, with no Azure account and
nothing sent anywhere.
It's Meridian's case A1, Tidewater Provisions, on synthetic data. A credit
packet for this customer is already on hold for an open financial-crime case,
and now a payment release is waiting.
Here is the request: ten thousand dollars, released by a person, with no
independent checker. Don't give the rule yet. Ask each learner to predict,
allowed or denied, then reveal on the next slide or on the page.
After that, the learner changes one input, the amount, the checker or who
releases it, and predicts again, names the human role that owns the decision,
and downloads a handoff for the board.
""",
    )
    request = challenge_ask(s, shots["challenge-predict.png"], MARGIN, BODY_TOP, SLIDE_W - MARGIN)
    request.click_action.hyperlink.address = HUB + "challenge/"

    # 13. Payment release challenge: the reveal
    s = d.slide(
        "The reveal: what moves the decision",
        "After the prediction",
        notes="""
Only now, the rule: POL-PAY-001 says a release of ten thousand dollars or more
needs an eligible independent human checker, and an AI agent never releases a
payment. So the request the room just judged is denied: exactly ten thousand
is inside the rule, not over it.
Walk the changes. Drop the amount by one dollar and one person may release it,
assuming the screening, funds and duplicate checks already passed; the
challenge teaches only the four-eyes boundary. Add a checker and it's allowed.
Hand the same checked request to an AI agent and it's denied again: the agent
prepares the evidence, a named human decides.
On the board, the handoff arrives as evidence and a suggested follow-up, and
the task stays Not Reviewed: the room decides, not the import. If the room
already set an owner or a date, the board keeps it.
Teach-back: ask someone to say it in one line. Then bridge to Lab 57, where the
same rule runs live as runtime policy in front of the tools, and to Lab 62,
which brings Tidewater's own board import.
""",
    )
    challenge_reveal(s, MARGIN, BODY_TOP + Inches(0.1), SLIDE_W - MARGIN)

    # 14. Readiness assessment
    s = d.slide(
        "Readiness assessment: what it checks",
        "Assess",
        notes="""
The readiness assessment is a command in the workshop's Python package,
fsi-workshop assess. Your team runs it on its own machine, under its own Azure
sign-in, against the tenant and subscription it names, one to two weeks before
the sessions. A dry run first checks the command and the export format with
no sign-in and no network; a dry run is not evidence about your environment.
It looks at eight groups: the foundation of account, models, hosting and
quota; identity; network and agent egress; content safety; governance
policies and the AI gateway; observability; retrieval permissions; and the
rest of the estate, such as Key Vault, budgets and Defender for AI.
It reads configuration only and makes no model calls by default. Only the dry
run is offline. A live assessment sends authenticated HTTPS requests to the
selected Azure management and service APIs. There is no assessment telemetry
and no automatic upload, though Azure can record its normal service and
sign-in audit events. The export stays on your machine until its owner decides
to share it. Its audit trail lists the assessment's own API requests, not the
Azure CLI's internal sign-in exchanges, and identifiers are hashed. You review
and redact the export, and share it only if you choose. Import real exports
only into a board your organization controls; the public site is for synthetic
data only. In the sessions, importing it pre-fills the board with suggested
statuses, so we spend the time on decisions, not discovery. Every task stays
Not Reviewed until the room accepts or rejects the suggestion.
""",
    )
    groups = [
        ("Foundation", "Account, Claude deployments, hosting and data zone, quota"),
        ("Identity", "Entra-only auth, human roles, agent identities"),
        ("Network", "Private endpoints, outbound access, agent egress"),
        ("Safety", "Content-safety coverage"),
        ("Governance", "Approved models, policies, AI gateway, cost tags"),
        ("Observability", "Application Insights, GenAI traces, alerts"),
        ("Retrieval", "Search posture, permission filters"),
        ("Estate", "Key Vault, budgets, Defender for AI, SIEM"),
    ]
    gw, gh = Inches(3.65), Inches(1.0)
    for i, (t, b) in enumerate(groups):
        col, row = i % 2, i // 2
        left = MARGIN + col * (gw + Inches(0.15))
        top = BODY_TOP + row * (gh + Inches(0.12))
        shape = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, gw, gh)
        shape.fill.solid()
        shape.fill.fore_color.rgb = STEEL_TINT if row % 2 == 0 else VIOLET_TINT
        shape.line.color.rgb = RULE
        shape.shadow.inherit = False
        text(
            s,
            left + Inches(0.15),
            top + Inches(0.08),
            gw - Inches(0.3),
            Inches(0.35),
            t,
            size=15,
            color=STEEL if row % 2 == 0 else VIOLET,
            bold=True,
        )
        text(
            s,
            left + Inches(0.15),
            top + Inches(0.43),
            gw - Inches(0.3),
            Inches(0.55),
            b,
            size=12,
            color=INK,
        )
    card(
        s,
        MARGIN + Inches(7.75),
        BODY_TOP,
        Inches(4.4),
        Inches(4.4),
        "Designed so you stay in control",
        "•  Read-only: configuration reads, no changes\n"
        "•  No billable model calls by default\n"
        "•  No telemetry; identifiers hashed\n"
        "•  Every API call listed in the export\n"
        "•  You review, redact and choose to share\n"
        "•  Imports into the board as suggested statuses\n\n"
        "Run it: fsi-workshop assess, after a dry run that checks the "
        "command and the export format.",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=19,
        body_size=15,
    )

    # 15. Board
    s = d.slide(
        "The workshop board",
        "Plan",
        notes="""
This is where the room does the planning. Pick a pillar, open each task card
and agree on it together.
Every task carries a phase, First, Then or Next, a priority from P0 to P3, the
implementation effort and the user impact. The room sets a status, an owner, a
target date and the evidence, such as a ticket or a readiness check.
There are 95 tasks across the nine pillars, each with guidance and the labs
that teach it. Entries stay in your browser; you export JSON or CSV at the end
of every session, so nothing is held by us.
Imports from the challenge, a lab or the readiness assessment add evidence
and suggestions, labelled with their source. They never set a status, and
where the room already chose an owner, a date or a follow-up, the board keeps
the room's choice and lists the difference. Click either screenshot to open the
practice board. Only use the synthetic case there. Keep any real assessment
on a customer-controlled origin.
""",
    )
    lane_w = Inches(4.6)
    lane1 = picture(
        s, shots["board-lane-1.png"], MARGIN, BODY_TOP, lane_w, Inches(4.6), center=False
    )
    # The second swimlane sits beside the first, level with its first row
    # (below the column headers in the first crop).
    with Image.open(shots["board-lane-1.png"]) as im:
        header = int(lane1.height * 46 * CAPTURE_SCALE / im.height)
    lane2 = picture(
        s,
        shots["board-lane-2.png"],
        MARGIN + lane_w + Inches(0.25),
        BODY_TOP + header,
        lane_w,
        Inches(4.6),
        center=False,
    )
    for lane in (lane1, lane2):
        lane.click_action.hyperlink.address = HUB + "board/?workshop=challenge-a1"
    text(
        s,
        MARGIN,
        lane1.top + lane1.height + Inches(0.08),
        lane2.left + lane2.width - MARGIN,
        Inches(0.35),
        "Foundations and readiness pillar: its first two swimlanes",
        size=13,
        color=MUTED,
    )
    col = lane2.left + lane2.width + Inches(0.35)
    bullets(
        s,
        col,
        BODY_TOP + Inches(0.1),
        SLIDE_W - MARGIN - col,
        Inches(4.8),
        [
            "95 tasks, nine pillars",
            "Phase, priority, effort, impact",
            "The room sets status, owner and date",
            "Imports add evidence; the room decides",
            "Export JSON or CSV",
        ],
        size=15,
    )

    # 16. Roadmap report
    s = d.slide(
        "From board to roadmap",
        "Closeout",
        notes="""
At closeout, the board becomes a roadmap report. The rules are simple and the
same as the Zero Trust Workshop: P0 is immediate, P1, P2 and P3 map to thirty,
sixty and ninety-plus days. The report also pulls out the top risks, next
steps, low-hanging fruit and follow-ups.
Click the screenshot to open the report for the same practice board. Confirm
the owner and date survived, then restore the JSON in another practice board.
Print the roadmap for the sponsor and map CSV columns to your tracker.
""",
    )
    report = picture(
        s, shots["report-roadmap.png"], MARGIN, BODY_TOP, Inches(6.4), Inches(5.0), center=False
    )
    report.click_action.hyperlink.address = HUB + "report/?workshop=challenge-a1"
    steps = [
        ("P0", "Immediate"),
        ("P1", "30 days"),
        ("P2", "60 days"),
        ("P3", "90+ days"),
    ]
    sx = report.left + report.width + Inches(0.6)
    for i, (p, w) in enumerate(steps):
        top = BODY_TOP + i * Inches(0.72)
        shape = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, sx, top, Inches(1.0), Inches(0.55))
        shape.fill.solid()
        shape.fill.fore_color.rgb = STEEL if i < 2 else VIOLET
        shape.line.fill.background()
        shape.shadow.inherit = False
        tf = shape.text_frame
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run = tf.paragraphs[0].add_run()
        run.text = p
        _style(run, 16, WHITE, bold=True)
        text(
            s, sx + Inches(1.2), top + Inches(0.05), Inches(3.5), Inches(0.5), w, size=17, color=INK
        )
    bullets(
        s,
        sx,
        BODY_TOP + Inches(3.05),
        Inches(5.6),
        Inches(1.9),
        [
            "Top risks, next steps, low-hanging fruit and follow-ups",
            "Print or save as PDF for the sponsor",
            "CSV loads straight into your tracker",
        ],
        size=15,
    )

    # 17. Labs and capstone
    s = d.slide(
        "Hands-on labs that build a real PoC",
        "Build",
        notes="""
The labs are where people get their hands on it. They are Jupyter notebooks,
written so a mixed room of engineers, architects and risk partners can follow
them, and every lab is a scene from the Meridian story.
Your team leaves with patterns it can reuse: complaint triage with a human in
the loop, KYC review that routes to enhanced due diligence, a loan packet
turned into a credit memo with cited numbers, fraud triage with
maker-checker, an AML alert that becomes a draft SAR behind a release gate,
and a model-risk evidence pack for the examiner.
The capstone puts it together: one customer from the front door to the
examiner, with identity, policy, evaluation and cost in place.
""",
    )
    scenarios = [
        ("Complaint triage", "Structured triage and a response draft, with a human reviewer"),
        ("KYC and EDD routing", "Document extraction, screening and least-privilege tools"),
        ("Loan packet to credit memo", "Policy checks, citations and numbers computed in code"),
        ("Fraud triage", "Read-only tools and a maker-checker approval ledger"),
        ("AML alert to SAR draft", "A workflow with checkpoints and a release gate"),
        ("Examiner evidence pack", "Identity, registry, policy, evaluations and cost"),
    ]
    cw, ch = Inches(3.85), Inches(1.75)
    for i, (t, b) in enumerate(scenarios):
        col, row = i % 3, i // 3
        card(
            s,
            MARGIN + col * (cw + Inches(0.2)),
            BODY_TOP + Inches(0.1) + row * (ch + Inches(0.2)),
            cw,
            ch,
            t,
            b,
            accent=STEEL if col != 1 else VIOLET,
            fill=STEEL_TINT if col != 1 else VIOLET_TINT,
            title_size=17,
            body_size=14,
        )
    card(
        s,
        MARGIN,
        BODY_TOP + Inches(4.0),
        CONTENT_W,
        Inches(0.95),
        "Capstone: Tidewater Provisions from the front door to the examiner",
        None,
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=17,
    )

    # 18. Who should attend
    s = d.slide(
        "Who should be in the room, and what success looks like",
        "Stakeholders and outcomes",
        notes="""
Agentic AI in a bank is a team sport, so the room matters.
The sponsor is usually the CDO or CIO, with the head of the AI platform.
Model risk management, security architecture, compliance and the data
protection officer need to be there, because most P0 tasks are theirs. And the
business-line owners and platform engineers who will build the first agents.
Success is concrete: the readiness export arrives before the sessions;
preflight passes for nine in ten learners; every P0 secure-and-govern task is
reviewed; at least eighty percent of tasks have an owner and a date; hosting,
content safety and the quota plan are recorded with owners; no customer data
enters the environment; and the backlog is loaded into your tracker.
""",
    )
    card(
        s,
        MARGIN,
        BODY_TOP + Inches(0.1),
        Inches(5.6),
        Inches(4.8),
        "Who attends",
        "•  CDO or CIO (sponsor) and the head of the AI platform\n"
        "•  Model risk management\n"
        "•  CISO and security architecture\n"
        "•  Compliance, MLRO and the data protection officer\n"
        "•  Business-line owners and platform engineers\n"
        "•  Optional: third-party risk, IAM architect, SOC lead",
        accent=STEEL,
        fill=STEEL_TINT,
        title_size=19,
        body_size=15,
    )
    card(
        s,
        MARGIN + Inches(5.85),
        BODY_TOP + Inches(0.1),
        Inches(6.3),
        Inches(4.8),
        "What success looks like",
        "•  Readiness export shared before the sessions\n"
        "•  Preflight passes for at least 90% of learners\n"
        "•  Every P0 secure-and-govern task reviewed\n"
        "•  At least 80% of tasks have an owner and a date\n"
        "•  Hosting, content safety and quota plan recorded with owners\n"
        "•  No customer data in the environment\n"
        "•  Backlog loaded into your tracker",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=19,
        body_size=15,
    )

    # 19. Next steps
    s = d.slide(
        "Next steps",
        "Getting started",
        notes="""
Getting started takes thirty minutes. Before the call, anyone on your team can
open the labs on the hub and read the setup lab; the optional practice exercise
needs no Azure account. We book a scoping call and agree the pillars and the tenant. One to
two weeks before the first session your team runs the read-only readiness
assessment, and we dry-run the environment together.
We recommend starting with session A, foundations and model fundamentals, plus
the one or two pillars closest to your first use case. Then we're in the room
with your teams, building.
What would you like to tackle first?
""",
    )
    nxt = [
        (
            "Book a 30-minute scoping call",
            "Open the labs first; pick the pillars, tenant and attendees.",
        ),
        (
            "Check your readiness",
            "Run the readiness assessment one to two weeks before.",
        ),
        ("Prepare the environment", "Quota, access, a preflight for every learner and a dry run."),
        ("Run the hands-on sessions", "Labs plus a board session for each pillar group."),
        ("Close out with your roadmap", "Report for the sponsor, backlog in your tracker."),
    ]
    for i, (t, b) in enumerate(nxt):
        top = BODY_TOP + Inches(0.1) + i * Inches(0.95)
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, MARGIN, top, Inches(0.7), Inches(0.7))
        circ.fill.solid()
        circ.fill.fore_color.rgb = STEEL if i % 2 == 0 else VIOLET
        circ.line.fill.background()
        circ.shadow.inherit = False
        tf = circ.text_frame
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run = tf.paragraphs[0].add_run()
        run.text = str(i + 1)
        _style(run, 18, WHITE, bold=True)
        text(
            s,
            MARGIN + Inches(0.95),
            top - Inches(0.02),
            Inches(5.5),
            Inches(0.4),
            t,
            size=18,
            color=INK,
            bold=True,
        )
        text(
            s,
            MARGIN + Inches(0.95),
            top + Inches(0.37),
            Inches(5.5),
            Inches(0.4),
            b,
            size=14,
            color=MUTED,
        )
    card(
        s,
        MARGIN + Inches(7.1),
        BODY_TOP + Inches(0.1),
        Inches(5.05),
        Inches(4.6),
        "Suggested pillar groups",
        "A  Foundations and model fundamentals\n"
        "B  Tools, MCP and skills; knowledge and IQ\n"
        "C  Frameworks and hosted agents\n"
        "D  Evaluate; secure and govern\n"
        "E  Operate, capstone and closeout\n\n"
        "Pick the groups that match your first use case.",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=19,
        body_size=15,
    )

    return d


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--refresh-screenshots",
        action="store_true",
        help="re-crop docs/deck/assets/ from a fresh 2x capture in site/screenshots/deck/",
    )
    if parser.parse_args().refresh_screenshots:
        refresh_crops()
    deck = build()
    deck.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({deck.count} slides)")


if __name__ == "__main__":
    main()
