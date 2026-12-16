"""A harness agent with skills: research and portfolio-risk assistant (notebook 47).

Pattern adapted from Microsoft Agent Framework ``build_your_own_claw`` step 3
(``python/samples/02-agents/harness/build_your_own_claw``, SHA
``b9385bb774ec1d3a19d736606c38618cc4c75f21``, MIT): ``create_harness_agent``
with file-based skills and an approval-required action tool. The workshop
version differs on purpose:

* Skills are know-how only (``SKILL.md`` plus references). No skill scripts are
  discovered (``script_extensions=()``), so ``run_skill_script`` can never run
  anything; every number comes from a deterministic function tool here.
* Web search, shell, file memory, todo, mode and background agents are all off.
  The assistant reads only the synthetic data below and the Meridian
  suitability procedure (D05 ``POL-WLT-001``).
* The action tool is ``propose_rebalance``. It requires approval, and even when
  approved it only records a proposal for the advisor: nothing is traded.
  POL-WLT-001 section 4: AI may prepare research; the advisor makes and
  documents every recommendation.

All data is synthetic. The portfolio belongs to D01 customer ``MFG-C-10016``
(private segment); the issuers, prices and research notes are invented.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal

from fsi_workshop.config import repo_root

CUSTOMER_ID = "MFG-C-10016"
CUSTOMERS_PATH = Path("data/synthetic/meridian_customers.jsonl")
SUITABILITY_POLICY = Path("data/synthetic/policy_corpus/POL-WLT-001_v2.0.md")
SKILLS_DIR = Path("13-agent-framework-and-workflows/skills")

# Investment policy statement for the account. Clause ids are what the
# assistant must cite.
MANDATE: dict[str, Any] = {
    "mandate_id": "IPS-10016",
    "objective": "Balanced income, moderate risk, 7-year horizon",
    "clauses": {
        "IPS-1": "Single issuer: no position above 10.0% of portfolio market value.",
        "IPS-2": "Sector: no sector above 30.0% of portfolio market value.",
        "IPS-3": "Liquidity: hold at least 3.0% in cash.",
        "IPS-4": "Any proposed change is reviewed and documented by the advisor before it is made (POL-WLT-001 s.4-5).",
    },
    "single_issuer_max_pct": 10.0,
    "sector_max_pct": 30.0,
    "cash_min_pct": 3.0,
}

# Fictional issuers; values in USD (total $862,000). Three deliberate breaches:
# NRVX is 20.9% (IPS-1 limit 10%), Technology is 30.6% (IPS-2 limit 30%) and
# cash is 2.8% (IPS-3 minimum 3%). Trimming NRVX to cash cures all three.
HOLDINGS: list[dict[str, Any]] = [
    {"ticker": "NRVX", "issuer": "Norvex Systems (fictional)", "sector": "Technology", "market_value": 180_000},
    {"ticker": "QLTA", "issuer": "Quillta Software (fictional)", "sector": "Technology", "market_value": 84_000},
    {"ticker": "HRBR", "issuer": "Harborline Utilities (fictional)", "sector": "Utilities", "market_value": 78_000},
    {"ticker": "CDRP", "issuer": "Cedar Peak Health (fictional)", "sector": "Healthcare", "market_value": 76_000},
    {"ticker": "TLGB", "issuer": "Tollgate Treasury Fund (fictional)", "sector": "Government bonds", "market_value": 74_000},
    {"ticker": "OKCR", "issuer": "Oakcrest Corporate Bond Fund (fictional)", "sector": "Corporate bonds", "market_value": 72_000},
    {"ticker": "BRMT", "issuer": "Bramblewood Materials (fictional)", "sector": "Materials", "market_value": 70_000},
    {"ticker": "PNWD", "issuer": "Pinewood Industrials (fictional)", "sector": "Industrials", "market_value": 70_000},
    {"ticker": "SLVR", "issuer": "Silverline Telecom (fictional)", "sector": "Communication", "market_value": 68_000},
    {"ticker": "LMRK", "issuer": "Lamark Consumer Brands (fictional)", "sector": "Consumer staples", "market_value": 66_000},
    {"ticker": "CASH", "issuer": "Meridian Bank deposit sweep", "sector": "Cash", "market_value": 24_000},
]


RESEARCH_NOTES: dict[str, dict[str, str]] = {
    "NRVX": {"note_id": "RN-101", "date": "2026-11-04",
             "text": "Norvex Systems: Q3 revenue grew 18% but guidance relies on one hyperscale customer "
                     "(about 40% of sales). Shares rose 46% this year, which is why the position has drifted "
                     "above its target weight."},
    "QLTA": {"note_id": "RN-102", "date": "2026-10-28",
             "text": "Quillta Software: subscription renewals steady at 92%; valuation in line with peers. "
                     "Correlated with Norvex in sell-offs (both sell to the same cloud buyers)."},
    "HRBR": {"note_id": "RN-103", "date": "2026-11-12",
             "text": "Harborline Utilities: regulated earnings, rate case settled; dividend covered 1.4x."},
    "CDRP": {"note_id": "RN-104", "date": "2026-09-30",
             "text": "Cedar Peak Health: two product approvals pending; balance sheet conservative."},
    "OKCR": {"note_id": "RN-105", "date": "2026-11-01",
             "text": "Oakcrest Corporate Bond Fund: investment-grade, duration 5.8 years, yield 5.1%."},
}

# ---------------------------------------------------------------------------
# Deterministic calculations (the tools call these; tests check them).
# ---------------------------------------------------------------------------


def total_value() -> float:
    return float(sum(h["market_value"] for h in HOLDINGS))


def weights() -> dict[str, float]:
    total = total_value()
    return {h["ticker"]: h["market_value"] / total * 100 for h in HOLDINGS}


def sector_weights() -> dict[str, float]:
    total = total_value()
    out: dict[str, float] = {}
    for h in HOLDINGS:
        out[h["sector"]] = out.get(h["sector"], 0.0) + h["market_value"] / total * 100
    return out


def hhi_score(values: list[float]) -> tuple[int, str, float]:
    """Concentration score 0-100 = round(HHI * 100), its band and the largest weight in percent.

    Same formula and bands as the ``concentration-risk`` skill's reference.
    """
    if not values or any(v <= 0 for v in values):
        raise ValueError("every position value must be positive")
    total = sum(values)
    w = [v / total for v in values]
    score = round(sum(x * x for x in w) * 100)
    band = ("Well diversified" if score <= 20 else "Moderately diversified" if score <= 40
            else "Concentrated" if score <= 60 else "Highly concentrated")
    return score, band, round(max(w) * 100, 1)


def mandate_breaches() -> list[dict[str, Any]]:
    """Every mandate limit the current portfolio breaks, with the clause id."""
    breaches: list[dict[str, Any]] = []
    for ticker, pct in weights().items():
        if ticker != "CASH" and pct > MANDATE["single_issuer_max_pct"]:
            breaches.append({"clause": "IPS-1", "subject": ticker, "actual_pct": round(pct, 1),
                             "limit_pct": MANDATE["single_issuer_max_pct"]})
    for sector, pct in sector_weights().items():
        if sector != "Cash" and pct > MANDATE["sector_max_pct"]:
            breaches.append({"clause": "IPS-2", "subject": sector, "actual_pct": round(pct, 1),
                             "limit_pct": MANDATE["sector_max_pct"]})
    cash = sector_weights().get("Cash", 0.0)
    if cash < MANDATE["cash_min_pct"]:
        breaches.append({"clause": "IPS-3", "subject": "Cash", "actual_pct": round(cash, 1),
                         "limit_pct": MANDATE["cash_min_pct"]})
    return breaches


def customer_name(customer_id: str = CUSTOMER_ID) -> str:
    with (repo_root() / CUSTOMERS_PATH).open(encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            if row["customer_id"] == customer_id:
                return row["display_name"]
    raise KeyError(customer_id)


def suitability_sections() -> dict[str, str]:
    """``{"WLT-1": "Care obligation\\n...", ...}`` parsed from POL-WLT-001."""
    text = (repo_root() / SUITABILITY_POLICY).read_text(encoding="utf-8")
    out: dict[str, str] = {}
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        heading, _, body = block.partition("\n")
        m = re.match(r"(\d+)\.\s+(.*)", heading.strip())
        if m:
            out[f"WLT-{m.group(1)}"] = f"{m.group(2)}: {body.strip()}"
    return out


# ---------------------------------------------------------------------------
# Function tools. Read-only tools never need approval; propose_rebalance does.
# ---------------------------------------------------------------------------


def get_portfolio() -> str:
    """List the account's holdings with sector, market value and weight, plus the mandate clauses."""
    w = weights()
    lines = [f"Account {CUSTOMER_ID} | mandate {MANDATE['mandate_id']} ({MANDATE['objective']}) | "
             f"total ${total_value():,.0f}"]
    lines += [f"{h['ticker']} | {h['issuer']} | {h['sector']} | ${h['market_value']:,} | {w[h['ticker']]:.1f}%"
              for h in HOLDINGS]
    lines += [f"[{cid}] {text}" for cid, text in MANDATE["clauses"].items()]
    return "\n".join(lines)


def score_concentration() -> str:
    """Score issuer concentration 0-100 (HHI x 100) and report the band and the largest position."""
    score, band, largest = hhi_score([h["market_value"] for h in HOLDINGS])
    top = max(weights().items(), key=lambda kv: kv[1])[0]
    return json.dumps({"score": score, "band": band, "largest_weight_pct": largest, "largest_ticker": top})


def check_mandate() -> str:
    """Compare issuer, sector and cash weights with mandate IPS-10016 and list every breach by clause id."""
    breaches = mandate_breaches()
    sectors = {k: round(v, 1) for k, v in sector_weights().items()}
    return json.dumps({"mandate_id": MANDATE["mandate_id"], "breaches": breaches, "sector_weights_pct": sectors})


def get_research_note(
    ticker: Annotated[str, "Ticker from the portfolio, for example NRVX."],
) -> str:
    """Return the latest internal research note for a holding, with its note id for citation."""
    note = RESEARCH_NOTES.get(ticker.strip().upper())
    if note is None:
        return f"No research note for {ticker!r}. Notes exist for: {', '.join(RESEARCH_NOTES)}."
    return f"[{note['note_id']}] {note['date']} {note['text']}"


def get_suitability_rule(
    section: Annotated[str, "Section id WLT-1 to WLT-5 of POL-WLT-001, or 'index'."],
) -> str:
    """Return a section of Meridian's suitability procedure POL-WLT-001, verbatim."""
    sections = suitability_sections()
    key = section.strip().upper()
    if key == "INDEX":
        return "\n".join(f"{k} {v.split(':', 1)[0]}" for k, v in sections.items())
    return f"[{key}] {sections[key]}" if key in sections else f"No section {section!r}; valid: {', '.join(sections)}."


@dataclass
class HarnessLedger:
    """Audit rows, proposals and the budget guard for one lab run."""

    guard: Any
    spec: Any
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    model_calls: list[dict[str, Any]] = field(default_factory=list)
    proposals: list[dict[str, Any]] = field(default_factory=list)


def make_propose_rebalance(ledger: HarnessLedger) -> Any:
    """The approval-required action tool, bound to ``ledger``. It records a proposal; it never trades."""
    from agent_framework import tool

    @tool(approval_mode="always_require")
    def propose_rebalance(
        ticker: Annotated[str, "Ticker to reduce or add to."],
        action: Annotated[Literal["reduce", "add"], "Either 'reduce' or 'add'."],
        target_weight_pct: Annotated[float, "Target weight in percent of portfolio value, 0-100."],
        rationale: Annotated[str, "One sentence citing the clause or note ids that justify it."],
    ) -> str:
        """Record a rebalancing proposal for the advisor's review. Requires human approval; no order is placed."""
        if not 0 <= target_weight_pct <= 100:
            return "target_weight_pct must be between 0 and 100; nothing recorded."
        row = {"proposal_id": f"PRP-{len(ledger.proposals) + 1:03d}", "ticker": ticker.upper(), "action": action,
               "target_weight_pct": target_weight_pct, "rationale": rationale, "status": "for_advisor_review"}
        ledger.proposals.append(row)
        return (f"{row['proposal_id']} recorded for advisor review: {action} {row['ticker']} to "
                f"{target_weight_pct:.1f}%. No order was placed [IPS-4].")

    return propose_rebalance


INSTRUCTIONS = """\
You are the Meridian Wealth & Markets research and portfolio-risk assistant for a private-banking advisor.
You prepare research and risk analysis; the advisor makes and documents every recommendation (POL-WLT-001 s.4).

- Use get_portfolio, score_concentration and check_mandate for every number. Never compute weights yourself.
- When a question is about concentration or diversification, load the concentration-risk skill and follow it.
  When it is about the investment mandate or suitability, load the mandate-review skill and follow it.
- Cite mandate clauses as [IPS-n], research notes as [RN-nnn] and the suitability procedure as [WLT-n].
- If a change would bring the account back within mandate, you may call propose_rebalance. It needs the
  advisor's approval and only records a proposal; never say a trade was placed.
- You are not giving personalised investment advice to the client. Keep answers under 180 words.
"""


def skills_provider(path: Path | None = None) -> Any:
    """Skills from ``SKILLS_DIR``: ``SKILL.md`` and references only; script discovery is switched off."""
    from agent_framework import FileSkillsSource, SkillsProvider

    source = FileSkillsSource(str(path or repo_root() / SKILLS_DIR), script_extensions=())
    return SkillsProvider(source)


def audit_middleware(ledger: HarnessLedger) -> Any:
    from agent_framework import function_middleware

    @function_middleware
    async def audit_tool_calls(context, call_next):
        row = {"tool": context.function.name, "arguments": dict(context.arguments or {})}
        started = time.perf_counter()
        await call_next()
        result = context.result
        text = result if isinstance(result, str) else " ".join(getattr(c, "text", "") or "" for c in (result or []))
        row["result_preview"] = str(text)[:80]
        row["seconds"] = round(time.perf_counter() - started, 3)
        ledger.tool_calls.append(row)

    return audit_tool_calls


def build_harness(client: Any, ledger: HarnessLedger, *, answer_tokens: int = 700) -> Any:
    """``create_harness_agent`` with two skills, five read-only tools and one approval-gated tool.

    Everything the harness would add by default that reaches outside this notebook
    is off: web search, shell (not passed), file memory, todo, mode and background agents.
    Skill reads (``load_skill``, ``read_skill_resource``) are auto-approved; every other
    approval-required tool is returned to the caller as an approval request.
    """
    from agent_framework import SkillsProvider, create_harness_agent, tool

    from fsi_workshop.af_claude import budget_chat_middleware, claude_chat_options

    # Thinking off where the model allows it, and a cap with room for any
    # thinking it can still emit; the budget middleware checks that same cap.
    options = claude_chat_options(ledger.spec, answer_tokens)

    read_only = [tool(f, approval_mode="never_require")
                 for f in (get_portfolio, score_concentration, check_mandate, get_research_note, get_suitability_rule)]
    return create_harness_agent(
        client,
        name="meridian-research-assistant",
        agent_instructions=INSTRUCTIONS,
        tools=[*read_only, make_propose_rebalance(ledger)],
        skills_provider=skills_provider(),
        disable_web_search=True,
        disable_file_memory=True,
        disable_todo=True,
        disable_mode=True,
        auto_approval_rules=[SkillsProvider.read_only_tools_auto_approval_rule],
        max_output_tokens=options["max_tokens"],
        default_options=options,
        middleware=[budget_chat_middleware(ledger, projected_output=options["max_tokens"]), audit_middleware(ledger)],
    )


def approval_requests(response: Any) -> list[Any]:
    """The function-approval requests in an agent response (what the advisor must decide)."""
    return [r for r in getattr(response, "user_input_requests", []) or []
            if getattr(r, "type", "") == "function_approval_request"]


def approval_message(request: Any, *, approved: bool) -> Any:
    """A user message carrying the advisor's decision on one approval request."""
    from agent_framework import Message

    return Message("user", [request.to_function_approval_response(approved)])
