"""D08: agent estate inventory with owners, models, risk tier, tokens and cost per case,
plus the FinOps answer key.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from datetime import date

from fsi_workshop.datasets.common import BANK, GROUP_NAME, INSURER, STAFF_DOMAIN, WEALTH, cents

# ---------------------------------------------------------------------------
# D08. Agent estate inventory, monthly tokens and cost per case (53-62, S20)
# ---------------------------------------------------------------------------

D08_MONTH = "2026-11"
# Illustrative list prices in USD per million tokens (input, output). Only 5.5-or-later
# models appear (override O5). The Claude 5.5 rates are the list prices in
# docs/delivery/cost-model.md and the embedding rate is the one in
# config/models.example.yaml. The repo records no canonical gpt-5.5 price, so gpt-5.5 keeps
# D08's earlier illustrative GPT control-model rate as a placeholder. Verify current pricing
# before quoting any figure.
MODEL_PRICES = {
    "claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50), "gpt-5.5": (1.25, 10.00),
    "text-embedding-3-large": (0.13, 0.00),
}
GPT_PLACEHOLDER_PRICE_MODELS = ("gpt-5.5",)
# Embedding deployments read input only; they never generate output tokens.
EMBEDDING_MODELS = {"text-embedding-3-large"}
# The approved AI inventory (POL-GRP-002 section 4) lists one deployment per approved model,
# named after the model as in config/models.example.yaml.
APPROVED_DEPLOYMENTS = frozenset(MODEL_PRICES)
# Deployments that business teams created outside that inventory: the model behind each is
# approved, the deployment is not. Keyed by (agent id, model).
UNREGISTERED_DEPLOYMENTS = {("AGT-021", "claude-haiku-5-5"): "web-faq-haiku",
                            ("AGT-023", "claude-haiku-5-5"): "mkt-copy-haiku"}
UNREGISTERED_DEPLOYMENT_POLICY = "POL-GRP-002 section 4"
ESTATE_STAFF = ["Oriane Castell", "Bastian Rook", "Delphine Ashgrove", "Matthias Penhale",
                "Noor Halvorsen", "Callista Brennan", "Sabine Thackeray", "Ravi Montague",
                "Elodie Fairchild", "Tobin Wexley"]
SPONSORS = {BANK: "Head of Retail and Commercial Banking", INSURER: "Chief Underwriting Officer",
            WEALTH: "Head of Wealth & Markets", GROUP_NAME: "Chief Operating Officer"}
# (id, name, display name, unit, scenario, pattern, hosting, stage, tier, hitl, gateway,
#  models and call shares, cases a month, input and output tokens per case, budget USD,
#  case unit, deliberate gaps). The budgets of AGT-021, AGT-022 and AGT-023 moved with
#  their models' prices when they moved to 5.5 models, so their budget outcomes hold.
AGENT_ESTATE = [
    ("AGT-001", "complaint-triage", "Complaint triage assistant", BANK, "S01", "single_agent",
     "foundry_prompt_agent", "live", "tier_2", "required", "ai_gateway",
     [("claude-sonnet-5-5", 0.85), ("claude-haiku-5-5", 0.15)], 4200, 2400, 380, 300,
     "complaint", set()),
    ("AGT-002", "kyc-file-reviewer", "KYC file reviewer", BANK, "S02", "tool_using_agent",
     "hosted_agent", "live", "tier_1", "required", "ai_gateway", [("claude-opus-5-5", 1.0)],
     900, 9000, 1400, 80, "onboarding file", set()),
    ("AGT-003", "loan-packet-intake", "Loan packet intake reviewer", BANK, "S03", "workflow",
     "agent_framework_app", "pilot", "tier_1", "required", "ai_gateway",
     [("claude-sonnet-5-5", 0.8), ("gpt-5.5", 0.2)], 320, 30000, 2500, 120, "loan packet",
     set()),
    ("AGT-004", "credit-memo-drafter", "Credit memo drafter", BANK, "S04", "skills_agent",
     "hosted_agent", "pilot", "tier_1", "required", "ai_gateway", [("claude-opus-5-5", 1.0)],
     260, 60000, 6000, 120, "credit memo", {"eval_missing"}),
    ("AGT-005", "card-fraud-triage", "Card fraud triage", BANK, "S05", "tool_using_agent",
     "hosted_agent", "live", "tier_1", "required", "ai_gateway", [("claude-sonnet-5-5", 1.0)],
     6800, 3000, 450, 120, "fraud alert", set()),
    ("AGT-006", "aml-sar-drafter", "AML alert to SAR drafter", BANK, "S06", "workflow",
     "agent_framework_app", "pilot", "tier_1", "required", "ai_gateway",
     [("claude-opus-5-5", 1.0)], 140, 85000, 9000, 60, "AML alert", set()),
    ("AGT-007", "sanctions-wire-voice", "Sanctions-hit wire resolution (voice)", BANK, "S07",
     "voice_agent", "hosted_agent", "development", "tier_1", "required", "direct",
     [("claude-sonnet-5-5", 1.0)], 60, 12000, 1500, 5, "held wire", {"no_entra_id"}),
    ("AGT-008", "contact-centre-voice", "Contact-centre virtual agent", BANK, "S08",
     "voice_agent", "hosted_agent", "live", "tier_2", "sampled", "ai_gateway",
     [("claude-haiku-5-5", 0.7), ("claude-sonnet-5-5", 0.3)], 52000, 3500, 420, 250, "call",
     set()),
    ("AGT-009", "policy-qa", "Policy and procedure Q&A", GROUP_NAME, "S09", "knowledge_agent",
     "foundry_prompt_agent", "live", "tier_3", "none", "ai_gateway",
     [("claude-sonnet-5-5", 0.7), ("gpt-5.5", 0.1), ("text-embedding-3-large", 0.2)], 15000,
     6000, 500, 260, "question", set()),
    ("AGT-010", "reg-change-monitor", "Regulatory change monitor", GROUP_NAME, "S10",
     "routine", "hosted_agent", "pilot", "tier_2", "required", "ai_gateway",
     [("claude-sonnet-5-5", 1.0)], 90, 40000, 3000, 15, "regulatory update", set()),
    ("AGT-011", "claims-fnol", "Claims intake assistant (voice and digital)", INSURER, "S11",
     "workflow", "hosted_agent", "live", "tier_2", "sampled", "ai_gateway",
     [("claude-sonnet-5-5", 0.6), ("claude-haiku-5-5", 0.4)], 3100, 5200, 600, 90, "claim",
     set()),
    ("AGT-012", "underwriting-submissions", "Underwriting submission triage", INSURER, "S12",
     "single_agent", "foundry_prompt_agent", "pilot", "tier_2", "required", "direct",
     [("claude-haiku-5-5", 1.0)], 700, 14000, 900, 5, "submission", set()),
    ("AGT-013", "research-assistant", "Research and portfolio-risk assistant", WEALTH, "S13",
     "harness_agent", "agent_framework_app", "live", "tier_2", "sampled", "ai_gateway",
     [("claude-opus-5-5", 1.0)], 1100, 30000, 2500, 150, "research request", set()),
    ("AGT-014", "trade-surveillance", "Trade surveillance desk", WEALTH, "S14",
     "hosted_agent", "hosted_agent", "live", "tier_1", "required", "ai_gateway",
     [("claude-opus-5-5", 0.6), ("claude-sonnet-5-5", 0.4)], 2600, 16000, 1200, 200,
     "surveillance alert", set()),
    ("AGT-015", "bond-rfq-negotiator", "Bond RFQ negotiator (A2A)", WEALTH, "S15",
     "multi_agent_a2a", "hosted_agent", "development", "tier_1", "required", "ai_gateway",
     [("claude-sonnet-5-5", 1.0)], 40, 20000, 3000, 5, "RFQ", {"not_in_inventory"}),
    ("AGT-016", "payments-exception-sweep", "08:00 payment-exception sweep", BANK, "S16",
     "routine", "hosted_agent", "live", "tier_1", "required", "ai_gateway",
     [("claude-sonnet-5-5", 1.0)], 22, 45000, 4000, 5, "sweep run", set()),
    ("AGT-017", "commerce-mandate-guard", "Agentic commerce mandate guard", BANK, "S17",
     "single_agent", "foundry_prompt_agent", "development", "tier_2", "required", "direct",
     [("claude-haiku-5-5", 1.0)], 300, 2500, 300, 5, "mandate check", set()),
    ("AGT-018", "rm-meeting-prep", "Relationship manager meeting prep", WEALTH, "S18",
     "user_identity_agent", "foundry_prompt_agent", "live", "tier_3", "sampled", "ai_gateway",
     [("claude-sonnet-5-5", 1.0)], 1800, 12000, 1500, 100, "meeting", set()),
    ("AGT-019", "suitability-reviewer", "Suitability review assistant", WEALTH, "S19",
     "single_agent", "foundry_prompt_agent", "live", "tier_1", "required", "ai_gateway",
     [("claude-opus-5-5", 1.0)], 600, 18000, 1800, 70, "recommendation", set()),
    ("AGT-020", "evidence-pack-builder", "Model-risk evidence pack builder", GROUP_NAME, "S20",
     "workflow", "agent_framework_app", "pilot", "tier_2", "required", "ai_gateway",
     [("claude-sonnet-5-5", 1.0)], 12, 120000, 15000, 10, "evidence pack", set()),
    ("AGT-021", "legacy-faq-bot", "Legacy website FAQ bot", BANK, "S08", "single_agent",
     "external_agent", "live", "tier_3", "none", "direct", [("claude-haiku-5-5", 1.0)],
     30000, 1500, 200, 6, "chat", {"no_owner"}),
    ("AGT-022", "analyst-claude-code", "Analyst Claude Code workspace", GROUP_NAME, "S13",
     "coding_agent", "external_agent", "live", "tier_3", "required", "direct",
     [("claude-opus-5-5", 1.0)], 2400, 25000, 4000, 320, "session", {"no_entra_id"}),
    ("AGT-023", "marketing-copy-assistant", "Insurance marketing copy assistant", INSURER,
     "S12", "single_agent", "external_agent", "live", "tier_3", "required", "direct",
     [("claude-haiku-5-5", 1.0)], 800, 2000, 900, 1, "draft",
     {"no_owner", "not_in_inventory"}),
    ("AGT-024", "collections-outreach-drafter", "Collections outreach drafter", BANK, "S01",
     "single_agent", "foundry_prompt_agent", "live", "tier_1", "none", "ai_gateway",
     [("claude-sonnet-5-5", 1.0)], 5200, 2200, 600, 60, "outreach letter", {"eval_failed"}),
    ("AGT-025", "eval-judge", "Evaluation judge (control model)", GROUP_NAME, "S20",
     "control_model", "foundry_evaluation", "live", "tier_3", "none", "ai_gateway",
     [("gpt-5.5", 1.0)], 9000, 4000, 300, 90, "evaluation", set()),
    ("AGT-026", "kb-embeddings-indexer", "Knowledge base embeddings indexer", GROUP_NAME, "S09",
     "control_model", "foundry_iq", "live", "tier_3", "none", "ai_gateway",
     [("text-embedding-3-large", 1.0)], 24, 2_000_000, 0, 10, "index run", set()),
]


def gen_agent_estate(rng: random.Random) -> list[dict]:
    """D08: 26 agents with owners, models, risk tier and November tokens and cost."""
    rows = []
    for (agent_id, name, display, unit, scenario, pattern, hosting, stage, tier, hitl, gateway,
         models, cases, in_tok, out_tok, budget, unit_name, gaps) in AGENT_ESTATE:
        cases = round(cases * rng.uniform(0.92, 1.08)) if cases > 100 else cases
        in_case = round(in_tok * rng.uniform(0.9, 1.1))
        out_case = round(out_tok * rng.uniform(0.9, 1.1))
        lines, total_in, total_out, total_cost = [], 0, 0, 0
        for model, share in models:
            price_in, price_out = MODEL_PRICES[model]
            deployment = UNREGISTERED_DEPLOYMENTS.get((agent_id, model), model)
            tokens_in = round(cases * in_case * share)
            tokens_out = 0 if model in EMBEDDING_MODELS else round(cases * out_case * share)
            cost = cents(tokens_in / 1e6 * price_in + tokens_out / 1e6 * price_out)
            total_in += tokens_in
            total_out += tokens_out
            total_cost += cost
            claude = model.startswith("claude-")
            lines.append({
                "covered_by_foundry_cost_control": not claude, "cost_usd": cost / 100,
                "deployment": deployment,
                "in_approved_ai_inventory": deployment in APPROVED_DEPLOYMENTS,
                "input_tokens": tokens_in, "input_usd_per_mtok": price_in, "model": model,
                "output_tokens": tokens_out, "output_usd_per_mtok": price_out,
                "provider": ("Anthropic (Claude in Microsoft Foundry)" if claude
                             else "Azure OpenAI in Microsoft Foundry"),
                "share_of_calls": share,
            })
        owner_name = rng.choice(ESTATE_STAFF)
        eval_status = ("missing" if "eval_missing" in gaps
                       else "fail" if "eval_failed" in gaps else "pass")
        eval_day = date(2026, rng.randint(8, 11), rng.randint(1, 28)).isoformat()
        rows.append({
            "agent_id": agent_id,
            "budget": {"alert_threshold_pct": 80, "monthly_usd": float(budget)},
            "business_unit": unit, "case_unit": unit_name, "display_name": display,
            "entra_agent_id_registered": "no_entra_id" not in gaps, "gateway": gateway,
            "hitl": hitl, "hosting": hosting,
            "last_eval": {"date": None if eval_status == "missing" else eval_day,
                          "status": eval_status},
            "last_red_team": ({"date": date(2026, rng.randint(6, 11), rng.randint(1, 28))
                               .isoformat(), "status": "pass"} if tier == "tier_1"
                              and "eval_missing" not in gaps else None),
            "lifecycle_stage": stage,
            "model_inventory_id": (None if "not_in_inventory" in gaps
                                   else f"MRM-2026-{int(agent_id[-3:]) + 100:03d}"),
            "models": lines, "name": name,
            "owner": None if "no_owner" in gaps else {
                "email": f"{owner_name.lower().replace(' ', '.')}@{STAFF_DOMAIN}",
                "name": owner_name, "team": f"{unit} AI products"},
            "pattern": pattern, "risk_tier": tier, "scenario": scenario,
            "sponsor": None if "no_owner" in gaps else SPONSORS[unit],
            "synthetic": True,
            "usage": {"cases": cases, "cost_per_case_usd": round(total_cost / 100 / cases, 4),
                      "cost_usd": total_cost / 100, "input_tokens": total_in,
                      "month": D08_MONTH, "output_tokens": total_out},
        })
    return rows


def build_d08_answer_key(rows: list[dict]) -> dict:
    total = sum(cents(r["usage"]["cost_usd"]) for r in rows)
    claude = sum(cents(m["cost_usd"]) for r in rows for m in r["models"]
                 if not m["covered_by_foundry_cost_control"])
    by_unit: dict[str, int] = {}
    for row in rows:
        by_unit[row["business_unit"]] = by_unit.get(row["business_unit"], 0) + cents(
            row["usage"]["cost_usd"])
    ranked = sorted(rows, key=lambda r: (-r["usage"]["cost_per_case_usd"], r["agent_id"]))
    sonnet_in, sonnet_out = MODEL_PRICES["claude-sonnet-5-5"]
    router = []
    for row in rows:
        for line in row["models"]:
            if line["model"] == "claude-opus-5-5" and row["risk_tier"] != "tier_1":
                cheaper = cents(line["input_tokens"] / 1e6 * sonnet_in
                                 + line["output_tokens"] / 1e6 * sonnet_out)
                router.append({"agent_id": row["agent_id"], "estimated_monthly_saving_usd":
                               (cents(line["cost_usd"]) - cheaper) / 100,
                               "from": "claude-opus-5-5", "to": "claude-sonnet-5-5"})
    unregistered = [f"{row['agent_id']} ({line['deployment']}, {line['model']})"
                    for row in rows for line in row["models"]
                    if not line["in_approved_ai_inventory"]]
    unregistered_text = (", ".join(unregistered[:-1]) + " and " + unregistered[-1]
                         if len(unregistered) > 1 else "".join(unregistered))
    placeholder = "; ".join(f"{model} at USD {MODEL_PRICES[model][0]:.2f} input and USD "
                            f"{MODEL_PRICES[model][1]:.2f} output per million tokens"
                            for model in GPT_PLACEHOLDER_PRICE_MODELS)

    def ids(predicate: Callable[[dict], object]) -> list[str]:
        return [r["agent_id"] for r in rows if predicate(r)]

    complete = ids(lambda r: r["owner"] and r["sponsor"] and r["entra_agent_id_registered"]
                   and r["model_inventory_id"] and r["last_eval"]["status"] == "pass"
                   and (r["risk_tier"] != "tier_1" or r["hitl"] == "required"))
    return {
        "dataset": "D08", "month": D08_MONTH,
        "notes": ["Prices are illustrative list prices from the December 2026 research "
                  "snapshot; verify current pricing before quoting them.",
                  "The workshop records no canonical gpt-5.5 price, so D08 prices "
                  f"{placeholder} as a placeholder.",
                  "Foundry Cost Control budgets in preview do not cover Claude usage, so "
                  "Claude spend needs its own tracking (the cost-control gap).",
                  f"unapproved_deployment: {unregistered_text} "
                  f"{'call' if len(unregistered) > 1 else 'calls'} an approved model "
                  "through a deployment that is not in the approved AI inventory "
                  f"({UNREGISTERED_DEPLOYMENT_POLICY})."],
        "cost_by_business_unit": {k: v / 100 for k, v in sorted(by_unit.items())},
        "cost_control_gap": {"claude_spend_not_covered_usd": claude / 100,
                             "share_of_total_pct": round(claude / total * 100, 1)},
        "evidence_pack": {"complete_records": complete, "inventory_total": len(rows),
                          "tier_1_agents": ids(lambda r: r["risk_tier"] == "tier_1")},
        "governance_gaps": {
            "bypasses_ai_gateway": ids(lambda r: r["gateway"] == "direct"),
            "eval_missing_or_failed": ids(lambda r: r["last_eval"]["status"] != "pass"),
            "missing_entra_agent_id": ids(lambda r: not r["entra_agent_id_registered"]),
            "missing_owner": ids(lambda r: r["owner"] is None),
            "not_in_model_inventory": ids(lambda r: r["model_inventory_id"] is None),
            "tier_1_without_required_hitl": ids(lambda r: r["risk_tier"] == "tier_1"
                                                and r["hitl"] != "required"),
            "unapproved_deployment": ids(lambda r: any(
                not m["in_approved_ai_inventory"] for m in r["models"])),
        },
        "over_budget": ids(lambda r: r["usage"]["cost_usd"] > r["budget"]["monthly_usd"]),
        "router_candidates": router,
        "synthetic": True,
        "top_cost_per_case": [{"agent_id": r["agent_id"],
                               "cost_per_case_usd": r["usage"]["cost_per_case_usd"]}
                              for r in ranked[:3]],
        "totals": {"cases": sum(r["usage"]["cases"] for r in rows), "cost_usd": total / 100,
                   "claude_cost_usd": claude / 100, "non_claude_cost_usd": (total - claude) / 100},
    }
