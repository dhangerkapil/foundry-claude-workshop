"""Build the customer pitch deck for the Agentic AI Immersion Workshop.

Run from the repository root:

    python docs/deck/deck.py

It writes ``docs/deck/agentic-ai-immersion-workshop.pptx`` and the cropped
screenshots it uses under ``docs/deck/assets/``. Inputs are the site
screenshots in ``site/screenshots/`` and the workshop diagrams in
``docs/diagrams/``. The speaker notes on every slide are the talk track.

Deck rules: white backgrounds, a light palette of steel blue and muted violet,
no red or green, and the focus on the product and the scenario. Test results,
caveats and build details stay in the facilitator run sheets.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
DECK_DIR = ROOT / "docs" / "deck"
ASSETS = DECK_DIR / "assets"
SHOTS = ROOT / "site" / "screenshots"
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT = DECK_DIR / "agentic-ai-immersion-workshop.pptx"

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
    "reference-architecture.png": (
        "Reference architecture for Claude 5.5 on Microsoft Foundry: workshop "
        "notebooks and apps call Claude through a harness, directly or through "
        "an optional AI gateway, into a Foundry project with models, Foundry "
        "Agent Service, tools and knowledge services, with security, "
        "governance, evaluation and observability bands underneath."
    ),
    "story-spine.png": (
        "Story spine of the Meridian bank in eight acts, from opening the door "
        "to operations, showing where anchor customers A1 to A5 appear, which "
        "datasets each act uses and which pillars and lab folders it maps to."
    ),
    "pillar-map.png": (
        "Pillar map of the nine workshop pillars plus the capstone, with each "
        "pillar's session, board task prefix and lab folders."
    ),
    "engagement-model.png": (
        "Engagement model in six phases, from scoping call to teardown, each "
        "handing over an artifact, with the readiness export imported into the "
        "board and a reassessment every six months."
    ),
    "hub-hero.png": (
        "Workshop hub home page: the title, a one-line mission and buttons to "
        "launch the workshop board, run the readiness assessment, learn how "
        "to deliver and start the labs."
    ),
    "hub-steps.png": ("How it works on the hub: 1 Learn, 2 Assess, 3 Plan, 4 Build."),
    "board-pillar.png": (
        "Workshop board for the Foundations pillar: pillar tabs, and task "
        "cards in First, Then and Next columns, each with priority, effort, "
        "impact and status."
    ),
    "report-roadmap.png": (
        "Roadmap report: the P0 Immediate table listing tasks with pillar, "
        "priority, phase, status, owner and target date."
    ),
}

# Screenshot crops (left, top, right, bottom) in source pixels. They keep the
# product surfaces and leave out the browser-storage notice and sample data.
CROPS = {
    "hub-hero.png": ("hub-desktop.png", (0, 0, 1366, 800)),
    "hub-steps.png": ("hub-desktop.png", (130, 1840, 1236, 2100)),
    "board-pillar.png": ("board-desktop.png", (130, 560, 1236, 1500)),
    "report-roadmap.png": ("report-desktop.png", (440, 300, 1230, 1090)),
}


def make_crops() -> dict[str, Path]:
    ASSETS.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, (src, box) in CROPS.items():
        target = ASSETS / name
        with Image.open(SHOTS / src) as im:
            im.crop(box).save(target, optimize=True)
        out[name] = target
    return out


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
        self.layout = self.prs.slide_layouts[6]  # blank
        self.count = 0

    def slide(self, title, kicker=None, notes=""):
        s = self.prs.slides.add_slide(self.layout)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = WHITE
        self.count += 1
        if title:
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
            text(
                s,
                MARGIN,
                Inches(0.65),
                SLIDE_W - 2 * MARGIN,
                Inches(0.8),
                title,
                size=30,
                color=STEEL,
                bold=True,
            )
            rule = s.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, MARGIN, Inches(1.42), Inches(1.2), Inches(0.05)
            )
            rule.fill.solid()
            rule.fill.fore_color.rgb = VIOLET
            rule.line.fill.background()
            rule.shadow.inherit = False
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
            "Agentic AI Immersion Workshop for Financial Services",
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
        props.title = "Agentic AI Immersion Workshop for Financial Services"
        props.subject = "Customer briefing"
        props.author = props.last_modified_by = "Agentic AI Immersion Workshop"
        props.description = "Generated by docs/deck/deck.py"
        self.prs.save(str(path))


# ----------------------------------------------------------------- slides


def diagram_with_points(slide, path, points, pic_w=Inches(7.6)):
    """A diagram on the left at the largest size that fits, with the points
    to notice on the right."""
    pic = picture(
        slide,
        path,
        MARGIN,
        Inches(1.6),
        pic_w,
        SLIDE_H - Inches(1.6) - Inches(0.55),
        border=False,
        center=False,
    )
    right = pic.left + pic.width + Inches(0.4)
    text(
        slide,
        right,
        Inches(1.75),
        Inches(0.1) + SLIDE_W - MARGIN - right,
        Inches(0.4),
        "What to notice",
        size=15,
        color=VIOLET,
        bold=True,
    )
    bullets(slide, right, Inches(2.2), SLIDE_W - MARGIN - right, Inches(4.5), points, size=15)


BODY_TOP = Inches(1.75)
CONTENT_W = SLIDE_W - 2 * MARGIN


def build() -> Deck:
    shots = make_crops()
    d = Deck()

    # 1. Title
    s = d.slide(
        None,
        notes="""
Welcome. This is the Agentic AI Immersion Workshop for Financial Services.
In one sentence: we help your teams turn agentic AI ambition into a prioritized,
owned roadmap, by learning the platform hands-on, assessing readiness and
planning pillar by pillar, all on a synthetic bank so no customer data is
involved.
The platform is Microsoft Foundry with Anthropic's Claude models and Microsoft
Agent Framework. Over the next few minutes I'll show you the story we build on,
the nine pillars, how an engagement runs, and the three tools your team keeps
afterwards: the hub, the workshop board and the readiness assessment.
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
        "MICROSOFT FOUNDRY  ·  CLAUDE  ·  MICROSOFT AGENT FRAMEWORK",
        size=14,
        color=VIOLET,
        bold=True,
    )
    text(
        s,
        Inches(1.2),
        Inches(2.2),
        Inches(11),
        Inches(2.0),
        ["Agentic AI Immersion Workshop", "for Financial Services"],
        size=44,
        color=STEEL,
        bold=True,
        spacing=0,
    )
    text(
        s,
        Inches(1.2),
        Inches(4.35),
        Inches(10),
        Inches(1.2),
        "Turn agentic AI ambition into a prioritized, owned roadmap: learn "
        "the platform hands-on, assess your readiness, plan pillar by pillar "
        "and build a PoC on synthetic financial-services data.",
        size=20,
        color=INK,
    )
    text(
        s,
        Inches(1.2),
        Inches(6.2),
        Inches(10),
        Inches(0.4),
        "Customer briefing",
        size=14,
        color=MUTED,
    )

    # 2. Why now
    s = d.slide(
        "Agents are moving from pilots into regulated work",
        "Why now",
        notes="""
Across financial services, agentic AI is past the demo stage. What separates
the teams that get it into real work from those that stall is not the model;
it's the controls around it.
At Ignite 2026, financial-services customers described the same few patterns.
A human validates the output before it leaves the building. Every number links
back to its source, and when accuracy is low the agent withholds the answer.
Agents act under the user's identity and nothing is sent without confirmation.
Policy is code: a transfer over ten thousand dollars needs an approval, a
hardship case goes to a person. And telemetry is complete, because examiners
will ask.
Those patterns are exactly what this workshop teaches, on a platform your
security and model-risk teams can sign off.
""",
    )
    patterns = [
        (
            "A human stays accountable",
            "Agents prepare, people approve. Maker-checker on anything that moves "
            "money or changes a record.",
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
            "Rules such as “transfers over $10K need approval” are "
            "enforced in the runtime, not in the prompt.",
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
picture of the platform. Assess: before the sessions you run a read-only
readiness check of your own Azure and Foundry setup. Plan: in each pillar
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
            "A read-only readiness assessment of your Azure and "
            "Foundry setup, run under your identity. You hold the export.",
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

    # 5. Reference architecture
    s = d.slide(
        "Reference architecture",
        "How it fits together",
        notes="""
This is the architecture every lab builds on.
Learners work in notebooks with the workshop CLI, the Meridian agents and
synthetic data. Their code reaches Claude through one of three harnesses: the
Messages API, the Claude Agent SDK or Microsoft Agent Framework, either
directly with an Entra ID token or through an AI gateway in API Management.
Inside the Foundry project, the Claude deployments do the reasoning. Foundry
Agent Service runs hosted agents. Tools come from the Foundry Toolbox, skills
and MCP servers, and knowledge from Foundry IQ and Content Understanding.
Underneath sit the two cross-cutting bands: secure and govern, and evaluate,
observe and operate. Those bands are where most of the board tasks live.
""",
    )
    diagram_with_points(
        s,
        DIAGRAMS / "reference-architecture.png",
        [
            "Three harnesses: Messages API, Claude Agent SDK and Microsoft Agent Framework",
            "Entra ID sign-in, directly or through an AI gateway",
            "Claude Opus, Sonnet and Haiku 5.5 in one Foundry project",
            "Hosted agents, tools, skills, MCP and Foundry IQ knowledge",
            "Secure and govern; evaluate, observe and operate",
        ],
    )

    # 6. Meridian
    s = d.slide(
        "Meridian Financial Group: one bank, one story",
        "The demo scenario",
        notes="""
Every lab runs on one fictional bank, Meridian Financial Group, with its bank,
insurance and wealth sub-brands. All of the data is synthetic and generated
deterministically, so you can rerun any lab and get the same answer key.
Five anchor customers thread through every dataset: Tidewater Provisions, a
small business; Devin Okafor, a retail customer; Kestrel Freight, a
cross-border corporate; Mei Lindqvist, a sole proprietor; and the Harborview
household, a policyholder. Because they share keys, the agent that onboards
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
        "Five anchor customers across every dataset",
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

    # 7. Story spine
    s = d.slide(
        "From front door to examiner",
        "The Meridian story",
        notes="""
The story runs in eight acts, and every lab is a scene in it.
Act one, open the door: onboard customers, extract their documents, screen
them and route the hard cases to enhanced due diligence. Act two, extend
credit: a loan packet becomes a policy check, a credit memo and covenants.
Act three, serve: a complaint, then a call to the contact centre. Act four,
move money: disputes, treasury and the ten-thousand-dollar approval rule. Act
five, catch bad actors: card fraud and an AML alert that becomes a draft SAR.
Act six, face the examiner: regulatory change, an evidence pack and
surveillance. Then side tracks for wealth, insurance and markets, and finally
operations: cost per case, routing and quotas.
The capstone replays one customer, Tidewater, from the front door all the way
to the examiner.
""",
    )
    diagram_with_points(
        s,
        DIAGRAMS / "story-spine.png",
        [
            "Eight acts: open the door, extend credit, serve, move money, catch "
            "bad actors, face the examiner, grow, operate",
            "Five anchor customers appear across the acts",
            "Shared synthetic datasets tie every act together",
            "The capstone replays Tidewater end to end",
        ],
    )

    # 8. Nine pillars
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
You don't need all nine. Most customers start with two or three, chosen in the
scoping call, and come back for the rest.
""",
    )
    pillars = [
        ("1", "Foundations and readiness"),
        ("2", "Claude on Foundry: model fundamentals"),
        ("3", "Tools, MCP and skills"),
        ("4", "Knowledge and IQ"),
        ("5", "Agent frameworks and orchestration"),
        ("6", "Foundry Agent Service and hosted agents"),
        ("7", "Evaluate, observe and improve"),
        ("8", "Secure and govern"),
        ("9", "Operate and cost"),
    ]
    cw, ch = Inches(3.85), Inches(1.3)
    for i, (n, t) in enumerate(pillars):
        col, row = i % 3, i // 3
        left = MARGIN + col * (cw + Inches(0.2))
        top = BODY_TOP + Inches(0.1) + row * (ch + Inches(0.2))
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
            top,
            cw - Inches(1.05),
            ch,
            t,
            size=17,
            color=INK,
            bold=True,
            anchor=MSO_ANCHOR.MIDDLE,
        )
    text(
        s,
        MARGIN,
        BODY_TOP + Inches(4.6),
        CONTENT_W,
        Inches(0.5),
        "Plus a capstone that runs the whole Meridian story end to end.",
        size=16,
        color=MUTED,
    )

    # 9. Pillar map
    s = d.slide(
        "How the pillars map to labs and tasks",
        "Pillar map",
        notes="""
This map shows how each pillar connects its hands-on labs to the tasks on the
board. Each pillar card gives its proposed session, A to E, its task prefix on
the board, such as FND for foundations or SEC for secure and govern, and the
lab folders that teach it. The capstone band at the bottom runs with the
closeout session.
The point to land: what people practise in the lab is exactly what they then
plan on the board. A task like "require human approval for tools that move
money" has a lab behind it that shows how.
""",
    )
    diagram_with_points(
        s,
        DIAGRAMS / "pillar-map.png",
        [
            "Each pillar has its lab folders and a task prefix on the board",
            "Pillars group into sessions A to E",
            "What the room practises in a lab, it plans on the board",
            "The capstone runs with the closeout session",
        ],
        pic_w=Inches(7.3),
    )

    # 10. Engagement model
    s = d.slide(
        "The engagement, from first call to teardown",
        "Immersion engagement model",
        notes="""
Here's how an engagement runs, in six phases.
A thirty-minute scoping call: which pillars, which tenant, and agreement that
only synthetic data is used. Then the readiness assessment, one to two weeks
before, run by your team under your own identity. Then the environment:
quota, access and a preflight every learner passes, plus a dry run.
The immersion sessions are the heart of it: three to six hours per pillar
group, hands-on labs followed by a board session for that pillar. The
readiness export is imported into the board, where it suggests statuses that
the room confirms.
A one-hour closeout walks the roadmap report with your sponsor, and a
teardown releases everything we created. Customers reassess every six months.
""",
    )
    picture(
        s,
        DIAGRAMS / "engagement-model.png",
        MARGIN,
        Inches(1.6),
        CONTENT_W,
        SLIDE_H - Inches(1.6) - Inches(0.55),
        border=False,
    )

    # 11. Hub
    s = d.slide(
        "The workshop hub",
        "Your starting point",
        notes="""
Everything starts at the workshop hub, a static site you can run locally or on
your own domain. From here your team launches the board, runs the readiness
assessment, follows the workshop guide and starts the labs.
There is no backend, no third-party scripts and no telemetry. That matters for
a bank: you can host it inside your own boundary without a security review of
a new service.
""",
    )
    picture(s, shots["hub-hero.png"], MARGIN, BODY_TOP, Inches(6.6), Inches(4.9))
    bullets(
        s,
        MARGIN + Inches(6.85),
        BODY_TOP + Inches(0.1),
        Inches(5.3),
        Inches(2.6),
        [
            "Launch the workshop board",
            "Run the readiness assessment",
            "Follow the workshop and delivery guides",
            "Start the hands-on labs",
            "Static site: no backend, no telemetry",
        ],
        size=16,
    )
    picture(
        s,
        shots["hub-steps.png"],
        MARGIN + Inches(6.85),
        BODY_TOP + Inches(2.9),
        Inches(5.3),
        Inches(2.0),
    )

    # 12. Readiness assessment
    s = d.slide(
        "Readiness assessment",
        "Assess",
        notes="""
Before the sessions, your team runs a read-only assessment of your Azure and
Foundry setup under its own identity.
It looks at eight groups: the foundation of account, models, hosting and
quota; identity; network and agent egress; content safety; governance
policies and the AI gateway; observability; retrieval permissions; and the
rest of the estate, such as Key Vault, budgets and Defender for AI.
It reads configuration only and makes no billable model calls by default. It
sends nothing anywhere. Every API call it made is listed in the export, and
identifiers are hashed. You review and redact the export, and share it only if
you choose. In the sessions, importing it pre-fills the board so we spend the
time on decisions, not discovery.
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
        "You stay in control",
        "•  Read-only: configuration reads, no changes\n"
        "•  No billable model calls by default\n"
        "•  No telemetry; identifiers hashed\n"
        "•  Every API call listed in the export\n"
        "•  You review, redact and choose to share\n"
        "•  Imports into the board as suggested statuses",
        accent=VIOLET,
        fill=VIOLET_TINT,
        title_size=19,
        body_size=15,
    )

    # 13. Board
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
""",
    )
    picture(s, shots["board-pillar.png"], MARGIN, BODY_TOP, Inches(7.4), Inches(4.9))
    bullets(
        s,
        MARGIN + Inches(7.7),
        BODY_TOP + Inches(0.1),
        Inches(4.5),
        Inches(4.8),
        [
            "95 tasks across the nine pillars",
            "Phase First, Then or Next; priority P0 to P3; effort and user impact",
            "The room sets status, owner, target date and evidence",
            "Each task links to its guidance and the labs that teach it",
            "Export to JSON or CSV after every session",
        ],
        size=16,
    )

    # 14. Roadmap report
    s = d.slide(
        "From board to roadmap",
        "Closeout",
        notes="""
At closeout, the board becomes a roadmap report. The rules are simple and the
same as the Zero Trust Workshop: P0 is immediate, P1, P2 and P3 map to thirty,
sixty and ninety-plus days. The report also pulls out the top risks, next
steps, low-hanging fruit and follow-ups.
You can print it or save it as a PDF for the sponsor, and the CSV export loads
straight into your tracker. Six months later, rerun the assessment and the
board to see what moved.
""",
    )
    picture(s, shots["report-roadmap.png"], MARGIN, BODY_TOP, Inches(6.2), Inches(4.9))
    steps = [
        ("P0", "Immediate"),
        ("P1", "30 days"),
        ("P2", "60 days"),
        ("P3", "90+ days"),
    ]
    sx = MARGIN + Inches(6.7)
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

    # 15. Labs and capstone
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

    # 16. Who should attend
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

    # 17. Next steps
    s = d.slide(
        "Next steps",
        "Getting started",
        notes="""
Getting started takes thirty minutes. We book a scoping call, agree the
pillars and the tenant, and send you the readiness assessment. Your team runs
it one to two weeks before the first session, and we dry-run the environment
together.
Most customers start with session A, foundations and model fundamentals, plus
the one or two pillars closest to their first use case. Then we're in the room
with your teams, building.
What would you like to tackle first?
""",
    )
    nxt = [
        ("Book a 30-minute scoping call", "Pick the pillars, the tenant and the attendees."),
        (
            "Run the readiness assessment",
            "One to two weeks before the sessions, under your identity.",
        ),
        ("Prepare the environment", "Quota, access, a preflight for every learner and a dry run."),
        ("Run the immersion sessions", "Labs plus a board session for each pillar group."),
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
    deck = build()
    deck.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({deck.count} slides)")


if __name__ == "__main__":
    main()
