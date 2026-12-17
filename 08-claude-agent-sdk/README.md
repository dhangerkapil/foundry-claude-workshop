# Claude Agent SDK

The harness behind Claude Code, used as a library. It brings its own loop, tools, permissions and sessions.

| | |
| --- | --- |
| SDK | `claude-agent-sdk` |
| Runs where | Your machine, but through the Claude Code harness |
| Concept background | [09-agent-sdk.md](../docs/09-agent-sdk.md) |

**Read the deep dive first.** A notebook that runs is not the same as a notebook you understand.

**Workshop install.** These notebooks need the `agent-sdk` extra. The complete
setup command includes it and retains the dependencies for later labs:

```bash
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

Without it they fail with `ModuleNotFoundError: claude_agent_sdk`, which looks like a broken notebook but is a missing dependency.

**Why this is not folded into the earlier folders.** The SDK runs in native Foundry mode (`CLAUDE_CODE_USE_FOUNDRY=1` plus exactly one locator, `ANTHROPIC_FOUNDRY_RESOURCE` or `ANTHROPIC_FOUNDRY_BASE_URL`) against the same Foundry *inference* endpoint every notebook before it uses, and signs in with your Azure credential; `fsi_workshop.auth.agent_sdk_env()` removes `ANTHROPIC_BASE_URL` and static tokens so they cannot override it (see [docs/09-agent-sdk.md](../docs/09-agent-sdk.md)). It is a harness running on your laptop, not another service. It gets its own folder because the SDK is a different dependency and a different programming model, not because it talks to something else.

> **Validation on 16 and 17 December 2026.** Reviewers accepted notebooks 30 to 33. The Agent SDK reported usage for the Opus 5.5 sessions. The [validation report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) lists each run, model and cost. Published copies omit outputs.

## Before you start

Complete [00-setup](../00-setup/README.md) and get a green `python -m fsi_workshop.cli preflight`.

These notebooks assume the earlier folders. Numbering is global across the repository, so run in number order.

## Notebooks

<!-- BEGIN GENERATED: track-index -->
<!-- Regenerate with: python scripts/render_readme.py
     Source: config/lab-catalog.yaml + each notebook's own H1 -->

**Claude Agent SDK** - 4 notebooks, 125 min. Example scenario: KYC and fraud case review - concept: [09-agent-sdk.md](../docs/09-agent-sdk.md)

| Notebook | What it covers |
| --- | --- |
| [`30-agent-sdk-on-foundry.ipynb`](30-agent-sdk-on-foundry.ipynb) | Claude Agent SDK on Microsoft Foundry |
| [`31-custom-tools-and-mcp.ipynb`](31-custom-tools-and-mcp.ipynb) | Streaming client and in-process MCP tools |
| [`32-permissions-and-hooks.ipynb`](32-permissions-and-hooks.ipynb) | Permissions, hooks and sandbox boundaries |
| [`33-sessions-and-subagents.ipynb`](33-sessions-and-subagents.ipynb) | Sessions, plugins and subagents |

**4 notebooks, about 2.1 hours.**

<!-- END GENERATED: track-index -->

---

Next: see the [learning path](../README.md#learning-path). First notebook here is `30-agent-sdk-on-foundry.ipynb`.
