# Take-home guide

What to do after the workshop.

---

## Keeping the repo working after the event

The workshop environment may have been a shared tenant. For self-paced work, you need your own setup.

1. Clone the repo: `git clone https://github.com/dhangerkapil/foundry-claude-workshop.git`
2. Install [uv 0.13.13](https://docs.astral.sh/uv/getting-started/installation/), sync the locked environment, then **activate** it:

   ```bash
   uv sync --locked --python 3.13 --all-extras
   python -S scripts/check_pth.py --venv .venv
   .venv\Scripts\activate       # Windows
   # source .venv/bin/activate  # macOS/Linux
   ```

   Python 3.13 runs the full workshop. Python 3.11–3.14 is supported, with red teaming omitted on 3.14. The default `dev` group supplies checks; `--all-extras` adds the notebook kernel and lab SDKs. Select `.venv` as the VS Code interpreter and notebook kernel. Package-mirror users can use the [hashed pip fallback](../requirements/README.md).
3. Configure your own Foundry resource. You need a Foundry resource with `claude-haiku-5-5`, `claude-sonnet-5-5` and (optionally) `claude-opus-5-5` deployed and an Entra role assignment (`Cognitive Services User` minimum) on your account.
4. Copy `.env.example` to `.env` and set **either** `ANTHROPIC_FOUNDRY_BASE_URL` to `https://<your-resource>.services.ai.azure.com/anthropic` **or** `ANTHROPIC_FOUNDRY_RESOURCE` to the bare resource name. They are mutually exclusive - setting both raises `ValueError: base_url and resource are mutually exclusive`. The Foundry Agent Service notebooks also need `FOUNDRY_PROJECT_ENDPOINT`.
5. Run `fsi-workshop preflight` to confirm everything works.

You do not need an Anthropic API key. Entra authentication is the only authentication method.

---

## The self-paced route: the notebooks you did not run

The core workshop is **36 notebooks, globally numbered 01-36**, across nine capability folders
(the advanced folders from 10 onward add more; `config/lab-catalog.yaml` shows which are built). A
half-day delivery runs the golden path - roughly notebooks 01-13 and 22-25 - and leaves the rest
for self-paced work. Everything in the table below is **in the repository today**; nothing here is
a promise.

| Notebooks | Folder | Topic |
|-----------|--------|-------|
| 01-05 | `01-messages-api/` | Hosting probe, first call, token counting, failure modes, improving the prompt |
| 06-09 | `02-prompting-and-context/` | Prompt contracts, cache ordering, long context, regression cases |
| 10-13 | `03-structured-outputs/` | JSON from a prompt, tool-schema enforcement, enums and validation, batch extraction |
| 14-17 | `04-documents-and-citations/` | Vision, PDF documents, native citations, search-result blocks |
| 18-21 | `05-model-behaviour/` | Thinking and effort, streaming, prompt caching measured, token counting and limits |
| 22-25 | `06-tool-use/` | Client tools, parallel and tool choice, approval before action, tool errors and limits |
| 26-29 | `07-safety-and-evaluation/` | Prompt injection, PII and redaction, grounding and citation eval, refusals |
| 30-33 | `08-claude-agent-sdk/` | Agent SDK on Foundry, custom tools and MCP, permissions and hooks, sessions and subagents |
| 34-36 | `09-foundry-agent-service/` | Claude agents in Foundry, Toolbox and Skills, hosted agents |

Notebook 36 invokes hosted agents that a facilitator normally deploys in advance.
Their CPU and memory are billed while a session is active, including its warm
timeout window; Foundry then deprovisions compute and documents no cost while the
agent is not serving. Read [`docs/delivery/cleanup.md`](delivery/cleanup.md) before
you run it so ownership and retention remain explicit.

### Roadmap modules not yet published

These are recorded in [`config/lab-catalog.yaml`](../config/lab-catalog.yaml) with
`state: designed`. There is no notebook for them:

| Catalog module | Topic | Why not yet |
|----------------|-------|-------------|
| 09, 10 | Microsoft Agent Framework basics and workflows | The Claude provider is prerelease-only - see [11 - Microsoft Agent Framework](11-agent-framework.md) |
| 11 | RAG with citations | Designed; the citation primitives it would build on ship in notebooks 14-17 |
| 15 | MCP and Foundry Toolbox as a standalone lab | Designed; the material appears inside notebooks 31 and 35 |
| 19, 20, 21 | Observability and cost, quota and resilience, capstone | Designed only |

Modules 12, 14, 16 and 17 also read `designed`, but their material **is** shipped - it is folded
into notebooks 30-33, which the catalog records with `covered_here`. Do not read those four rows
as missing content.

Use the repository state as the source of truth: a module without a notebook is not yet published.
Check the GitHub releases page and `CHANGELOG.md` for shipped content.

---

## Adapting the examples to your own use case

The labs use synthetic domain data. To adapt them:

1. Keep the synthetic data for development and testing. Never substitute real customer data into a shared or workshop environment.
2. Understand what each prompt is doing structurally, not just what it says. The system prompt role, the context injection pattern, and the output schema are the adaptable parts.
3. Replace the example scenario with your own, keeping the same structural pattern. Test with synthetic data that resembles your domain before introducing any real data.
4. Review `docs/governance/data-handling.md` before your PoC handles real data. The checklist at the end of that document is a starting point for your own data protection review.

REJECTED: copying prompts verbatim and changing only the domain words, because the prompts in these labs are written for specific Claude capabilities on a specific endpoint configuration. If your configuration or model version differs, the prompts may need structural changes.

---

## First 30 days: taking a PoC forward

These are suggestions, not a guaranteed path.

**Days 1-5: Understand your constraints**
- Check the compatibility matrix (`docs/compatibility.md`) for the capabilities your use case needs. Its statuses are **Native**, **Partial**, **Preview**, **Conflicting sources**, **Not documented** and **Missing**. Anything that is not Native needs investigation before an architecture commitment, and `Not documented` means current first-party documentation does not establish support.
- Confirm your organisation's data classification and handling requirements. Do not mix workshop synthetic data patterns with real data until you have a handling plan.
- Confirm all quota ceilings. If your use case needs more than the default 40 RPM / 40,000 ITPM / 8,000 OTPM per model (subscription-wide per model and version), initiate a quota increase request now.

**Days 6-14: Build the minimum path**
- Implement the one capability that is core to your use case (tool use, structured output, RAG, or agent orchestration).
- Keep the maker-checker pattern for any write action. Do not remove it for speed.
- Add the budget guard and the PII redaction helper from day one. They are easier to add early than to retrofit.

**Days 15-21: Evaluate with evidence**
- Run the happy path and the failure cases. The failure cases are more informative.
- Identify where the model's output is wrong or uncertain. Document those cases. They are the input to your evaluation harness.
- Share the draft PoC with a colleague who did not build it. Their confusion points are where the design needs work.

**Days 22-30: Decide what comes next**
- If the PoC works for your use case, list what you would need to add before it could be used in a real workflow (see the list below).
- If the PoC does not work, name the specific reason: a missing capability, a quality problem, a latency problem, or a cost problem. Each has a different path forward.

---

## The living compatibility matrix

`docs/compatibility.md` tracks which Claude capabilities work on Hosted on Azure.

Check it before designing. Foundry capabilities change. A capability that returned HTTP 400 today may work next month. One that works today may be deprecated. The matrix is updated with live probe results and dated evidence.

If you discover that a capability has changed, open a GitHub Issue or pull request. The evidence standard is in `CONTRIBUTING.md`: a primary-source URL or a reproducible probe with the exact error string and the date.

---

## Requirements before a production-bound review

This is a PoC workshop. The following are not included in the workshop material and must be built separately before a production-bound system can be considered ready for a serious review.

Name these explicitly to stakeholders. Do not let anyone assume the workshop output is production-ready.

| What is missing | Why it matters |
|----------------|---------------|
| Evaluation harness | Without a systematic way to measure output quality, you cannot know when the model regresses or when a prompt change breaks something. |
| Model risk management documentation | SR 26-2 in the US (it superseded SR 11-7 on 2026-04-17) expects documented evidence that the model was validated for its intended use. Ask your counsel which other frameworks apply to you (for example the EBA guidelines or DORA in Europe) and what they require. A PoC does not produce this. |
| Monitoring and alerting | You need to know when the model is producing unusual outputs, when error rates change, and when latency spikes. Application Insights integration is a starting point, but alert thresholds and runbooks must be defined. |
| Incident response plan | What do you do when the model produces harmful or wrong output that reaches a customer? Who is notified? What is the rollback? |
| Human oversight records | For regulated use cases, records of which decisions were informed by model output and which human reviewed them are likely required. The approval ledger in `src/fsi_workshop/approvals.py` is a PoC-level starting point, not a production record store. |
| Bias and fairness testing | The labs use synthetic data and do not include demographic analysis. Before a model assists in credit, underwriting, or fraud decisions, systematic bias testing is required. |
| Data protection review | The checklist in `docs/governance/data-handling.md` is a starting point, not a substitute for a formal review by your organisation's data protection team. |
| Security review | The guardrails in this repo are demonstrations. A production-bound system needs a threat model, penetration testing, and formal security review. |

Treat every row as required for a regulated workload unless your risk and legal teams decide otherwise. This list is not exhaustive.
