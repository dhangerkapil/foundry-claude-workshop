"""O5: current workshop instructions and executable examples use models >= 5.5.

Old names are evidence, not defaults. Exceptions below identify a recorded
object, a rejecting test, or a labelled historical paragraph/section. They never
exempt a whole source file, all tests, all compatibility data, or notebook code.
Binary slide/image visual QA remains part of the release validation plan.
"""

from __future__ import annotations

import ast
import json
import os
import re
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
import yaml
from yaml.nodes import MappingNode, ScalarNode, SequenceNode

REPO = Path(__file__).resolve().parents[2]
FLOOR = (5, 5)
MODEL = re.compile(
    r"\b(?P<family>claude[- _]+(?:(?:opus|sonnet|haiku|fable|mythos)[- _]+)?"
    r"|(?:opus|sonnet|haiku|fable|mythos)[- _]+|gpt[- _]?)"
    r"(?P<major>\d+)(?:(?P<separator>[._-])(?P<minor>\d+))?",
    re.IGNORECASE,
)
OLD_REASONING_MODEL = re.compile(r"\bo(?:1|3|4)(?:-[a-z0-9]+)*\b")
DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
HISTORY = re.compile(r"\bhistor(?:y|ical)\b|\bearlier\b|\bretir(?:ed|ement|ing)\b", re.I)
HISTORICAL_EVIDENCE = re.compile(
    r"^Historical (?:evidence|probe|measurement): (?P<date>20\d{2}-\d{2}-\d{2})\b"
)
CURRENT_CHOICE = re.compile(
    r"\b(?:use|choose|select|deploy|set|configure)\s+(?:the\s+)?"
    r"|\b(?:current\s+)?default(?:\s+(?:model|deployment))?\s*(?:is|to|=|:)\s*"
    r"|(?:^|(?<=[.!?])[*_`]*\s+)model\s*=\s*", re.I | re.M,
)
CURRENT_STATEMENT = re.compile(
    r"(?:\bcurrent\s+(?:recommendation|default)\b|(?:^|(?<=[.!?])[*_`]*\s+)Run\b)"
    r"[^\n]*?(?=[.!?][*_`]*(?:\s|$)|$)", re.I | re.M,
)
TEXT_SUFFIXES = {
    ".py", ".md", ".mdx", ".yaml", ".yml", ".toml", ".json", ".jsonl",
    ".ipynb", ".drawio", ".svg", ".xml", ".csv", ".txt", ".ts", ".tsx",
    ".js", ".mjs", ".astro", ".html", ".sh", ".ps1", ".bicep",
}
EXCLUDED_DIRS = {
    "node_modules", "dist", "build", "__pycache__", ".git", ".agents",
    ".artifacts", ".archive", ".venv", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", ".astro", "htmlcov", ".next", ".claude", ".codex",
    ".azure", ".idea", ".vscode", ".ipynb_checkpoints", "venv", "runs",
    "dist-facilitator", "test-results", "playwright-report", "screenshots",
}
GENERATED_SITE_DIRS = {
    "site/src/content/docs/pillars", "site/src/content/docs/tasks",
    "site/src/content/docs/labs", "site/src/content/docs/facilitator/run-sheets",
    "site/src/content/docs/diagrams", "site/public/diagrams", "docs/planning",
}
HISTORICAL_PROSE_PATHS = {
    "README.md", "CHANGELOG.md", "docs/compatibility.md", "docs/architecture.md",
    "docs/01-models-and-hosting.md", "docs/02-messages-api.md", "docs/README.md",
    "docs/03-prompting-and-context.md", "docs/04-structured-outputs.md",
    "docs/05-documents-and-citations.md", "docs/06-model-behaviour.md",
    "docs/07-tool-use.md", "docs/08-safety-and-evaluation.md", "docs/09-agent-sdk.md",
    "docs/10-foundry-agent-service.md", "docs/11-agent-framework.md",
    "docs/delivery/cleanup.md", "docs/delivery/cost-model.md", "docs/delivery/lab-tenant.md",
    "docs/facilitator/README.md", "docs/facilitator/architecture-briefing.md",
    "docs/facilitator/objection-handling.md", "site/src/content/docs/whats-new.md",
    "docs/probes/claude-foundry-2026-12-14.md", "docs/probes/2026-12-15-api-versions-router.md",
    "docs/probes/knowledge-iq.md",
}

# Exact AST objects, not blanket exceptions for tests or files. Their provenance
# is documented in each module; subsequent model defaults still fail this guard.
RECORDED_OBJECTS = {
    "tests/unit/test_assess_live_recorded.py": {"RECORDING"},
    "tests/unit/test_assess_recorded.py": {"DEPLOYMENTS_RESPONSE"},
    "scripts/merge_live_evidence.py": {"DEPLOYMENTS", "LIVE"},
    # Scanner syntax examples, tested below for exact path/expression matching.
    "tests/contract/test_model_policy.py": {"SYNTAX_CONTEXTS"},
}
SYNTAX_CONTEXTS = {
    "src/fsi_workshop/release_gate_lab.py": [
        're.match(r"^gpt-5(?:[.\\-]|$)", judge.model_id)',
    ],
    "notebooks_src/15-evaluate-observe-improve/56-release-gate.py": [
        'judge_spec.model_id.startswith(("gpt-5.", "gpt-5-"))',
        'judge_spec.model_id != "gpt-5"',
    ],
    "docs/t17-agent-framework-plan.md": ["anthropic and claude 1.0.0b261112"],
}
NEGATIVE_TESTS = {
    "tests/unit/test_agent_governance.py": {
        "test_inventory_flags_older_claude_from_an_allowed_publisher",
    },
    "tests/unit/test_operate_cost.py": {
        "test_router_eligibility_requires_pool_version_sku_and_success",
    },
    "tests/unit/test_knowledge_iq_live.py": {
        "test_cu_rejects_retired_or_ambiguous_models_before_credentials",
        "test_provisioning_requires_explicit_valid_model_pin_before_any_action",
    },
    "tests/contract/test_model_policy.py": {
        "test_old_ids_and_prose_are_detected",
        "test_recording_exception_cannot_hide_a_default",
        "test_history_exception_is_dated_and_does_not_cover_code",
        "test_current_compatibility_fields_are_not_history",
        "test_model_like_ranges_and_partial_defaults_are_not_exempt",
        "test_sdk_and_matcher_exceptions_have_exact_context",
        "test_history_cannot_hide_current_model_choices",
        "test_compatibility_history_evidence_is_field_and_date_scoped",
        "test_mixed_rbac_history_masks_only_the_labelled_sentence",
        "test_notebook_cells_never_inherit_history_exemptions",
        "test_recorded_yaml_fields_do_not_hide_current_choices",
        "test_history_requires_valid_calendar_dates",
        "test_history_cannot_hide_current_default_rows_or_recommendations",
    },
}


def source_paths(root: Path) -> Iterator[Path]:
    """Include new publishable sources, but not dependencies or private evidence."""
    for directory, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS
                         and not d.startswith((".venv", "venv-"))
                         and (Path(directory) / d).relative_to(root).as_posix()
                         not in GENERATED_SITE_DIRS)
        for name in sorted(names):
            path = Path(directory) / name
            rel = path.relative_to(root).as_posix()
            if rel.startswith("docs/agentbus-") or name in {"AGENTS.md", "CLAUDE.md"}:
                continue  # Private coordination, excluded from the published workshop.
            if path.suffix in TEXT_SUFFIXES or name == ".env.example":
                if rel not in {"config/models.yaml", "site/src/data/board-catalog.json",
                               "site/src/data/diagrams.json"} and not name.endswith(".local.yaml"):
                    yield path


def old_models(text: str) -> list[tuple[int, str]]:
    found = []
    for match in MODEL.finditer(text):
        minor = match["minor"] or "0"
        # Release dates after a hyphen do not turn an obsolete major into a
        # high minor version. A real 5.10 (or 5.100) revision remains eligible.
        if match["separator"] == "-" and (
            re.fullmatch(r"20\d{6}", minor)
            or (re.fullmatch(r"20\d{2}", minor)
                and re.match(r"-\d{2}-\d{2}", text[match.end():]))
        ):
            minor = "0"
        version = (int(match["major"]), int(minor))
        if version == (35, 0) and match["family"].lower().startswith("gpt"):
            version = (3, 5)  # Azure's historical compact numeric alias.
        if version < FLOOR:
            found.append((match.start(), match.group()))
    found.extend((match.start(), match.group()) for match in OLD_REASONING_MODEL.finditer(text))
    return sorted(found)


def _mask(text: str, spans: list[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in spans:
        for index in range(start, end):
            if chars[index] != "\n":
                chars[index] = " "
    return "".join(chars)


def _has_current_model_choice(text: str) -> bool:
    """A history label cannot legalize an explicit current model selection."""
    for choice in CURRENT_CHOICE.finditer(text):
        suffix = text[choice.end():].lstrip("`\"'* ")
        if any(offset == 0 for offset, _ in old_models(suffix)):
            return True
    return any(old_models(statement.group()) for statement in CURRENT_STATEMENT.finditer(text))


def _is_date(value: str) -> bool:
    if not DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _has_date(text: str) -> bool:
    return any(_is_date(match.group()) for match in DATE.finditer(text))


def _python_spans(relative: str, text: str) -> list[tuple[int, int]]:
    if relative not in RECORDED_OBJECTS and relative not in NEGATIVE_TESTS:
        return []
    tree = ast.parse(text)
    if relative == "scripts/merge_live_evidence.py":
        dates = [node.value.value for node in tree.body if isinstance(node, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "RUN_DATE" for t in node.targets)
                 and isinstance(node.value, ast.Constant)]
        if dates != ["2026-08-30"]:
            return []  # This exception is the fixed historical importer, not future defaults.
    offsets = [0]
    for line in text.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    spans = []
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else (
            [node.target] if isinstance(node, ast.AnnAssign) else [])
        recorded = any(isinstance(target, ast.Name)
                       and target.id in RECORDED_OBJECTS.get(relative, set()) for target in targets)
        negative = isinstance(node, ast.FunctionDef) and node.name in NEGATIVE_TESTS.get(relative, set())
        if recorded or negative:
            first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
            spans.append((offsets[first - 1], offsets[node.end_lineno or node.lineno]))
    return spans


def _yaml_spans(relative: str, text: str) -> list[tuple[int, int]]:
    if relative not in {"config/compatibility.yaml", "config/eval-thresholds.yaml",
                        "config/known-issues.yaml"}:
        return []
    tree = yaml.compose(text)
    spans = []

    def walk(node: object) -> None:
        if isinstance(node, MappingNode):
            fields = {key.value: value for key, value in node.value}
            if relative == "config/compatibility.yaml":
                verified = fields.get("live_verified")
                if isinstance(verified, ScalarNode) and _is_date(verified.value):
                    for key in ("live_evidence", "live_deployments"):
                        value = fields.get(key)
                        if (isinstance(value, ScalarNode)
                                and not _has_current_model_choice(value.value)):
                            spans.append((value.start_mark.index, value.end_mark.index))
                evidence = fields.get("evidence")
                if isinstance(evidence, ScalarNode):
                    prefix = HISTORICAL_EVIDENCE.match(evidence.value)
                    if (prefix and _is_date(prefix["date"])
                            and not _has_current_model_choice(evidence.value)):
                        spans.append((evidence.start_mark.index, evidence.end_mark.index))
                    else:
                        # The RBAC record mixes current guidance with one dated
                        # observation. Only its explicit historical sentence is
                        # exempt; dates elsewhere in the scalar do not count.
                        raw = text[evidence.start_mark.index:evidence.end_mark.index]
                        for history in re.finditer(
                            r"Historical evidence: 20\d{2}-\d{2}-\d{2} source note only; "
                            r"[^\n]+? support Entra ID only\. "
                            r"Those models are not workshop choices\.", raw,
                        ):
                            if (_has_date(history.group())
                                    and not _has_current_model_choice(history.group())):
                                spans.append((evidence.start_mark.index + history.start(),
                                              evidence.start_mark.index + history.end()))
            elif relative == "config/known-issues.yaml":
                observed, value = fields.get("observed"), fields.get("evidence")
                if (isinstance(observed, ScalarNode) and _is_date(observed.value)
                        and isinstance(value, ScalarNode)
                        and re.match(r"Historical (?:evidence|probe|measurement)[: (]", value.value)
                        and not _has_current_model_choice(value.value)):
                    spans.append((value.start_mark.index, value.end_mark.index))
            elif isinstance(fields.get("measured_on"), ScalarNode):
                measured = fields["measured_on"]
                value = fields.get("measured_deployment_history")
                if (_is_date(measured.value) and isinstance(value, ScalarNode)
                        and not _has_current_model_choice(value.value)):
                    spans.append((value.start_mark.index, value.end_mark.index))
            for _, value in node.value:
                walk(value)
        elif isinstance(node, SequenceNode):
            for value in node.value:
                walk(value)

    walk(tree)
    # An adjacent comment explicitly explains the dated history-only key above.
    if relative == "config/eval-thresholds.yaml":
        spans.extend((m.start(), m.end()) for m in re.finditer(
            r"(?m)^  # Earlier line-up \(history\):[^\n]+$", text))
    return spans


def _markdown_spans(relative: str, text: str) -> list[tuple[int, int]]:
    if relative not in HISTORICAL_PROSE_PATHS:
        return []
    spans = []
    fences = []
    open_fence: tuple[int, str] | None = None
    for marker in re.finditer(r"(?m)^\s*(`{3,}|~{3,})[^\n]*", text):
        if open_fence is None:
            open_fence = (marker.start(), marker[1][0])
        elif marker[1][0] == open_fence[1]:
            fences.append((open_fence[0], marker.end()))
            open_fence = None
    if open_fence:
        fences.append((open_fence[0], len(text)))
    # Released changelog sections are immutable dated history, never Unreleased.
    if relative == "CHANGELOG.md":
        release = re.search(r"(?m)^## (?:\[\d|\d)[^\n]*20\d{2}-\d{2}-\d{2}", text)
        if release and _has_date(release.group()):
            spans.append((release.start(), len(text)))
    # Only prose paragraphs labelled as history and dated in that paragraph are
    # exempt. A neighbouring default, example, or paragraph is still checked.
    paragraphs = []
    for paragraph in re.finditer(r"(?m)(?:^.+(?:\n(?!\s*$).+)*)", text):
        if paragraph.group().lstrip().startswith("|"):
            start = paragraph.start()
            for row in paragraph.group().splitlines(keepends=True):
                paragraphs.append((start, start + len(row), row))
                start += len(row)
        else:
            paragraphs.append((paragraph.start(), paragraph.end(), paragraph.group()))
    for start, end, body in paragraphs:
        if any(start < stop and end > begin for begin, stop in fences):
            continue
        if (HISTORY.search(body) and _has_date(body)
                and not _has_current_model_choice(body)):
            spans.append((start, end))
        if (relative == "docs/compatibility.md"
                and re.match(r"\*Observed 20\d{2}-\d{2}-\d{2}\.\*", body)
                and _is_date(body.removeprefix("*Observed ")[:10])
                and not _has_current_model_choice(body)):
            spans.append((start, end))
        if (relative == "docs/probes/knowledge-iq.md"
                and re.search(r"Evidence dates: \*\*2026-12-15 UTC\*\*", text)
                and (body.startswith("**Retired configuration history:**")
                     or body.startswith("| Historical CU supported models and deployments,"))
                and not _has_current_model_choice(body)):
            spans.append((start, end))
    # A dated Historical heading may introduce a table (blank lines divide its
    # paragraphs). Bound it at the next heading; do not allow executable examples.
    for heading in re.finditer(r"(?m)^(#{2,6}) [^\n]+", text):
        if not HISTORY.search(heading.group()) or not _has_date(heading.group()):
            continue
        next_heading = re.search(r"(?m)^#{1,6} ", text[heading.end():])
        end = heading.end() + next_heading.start() if next_heading else len(text)
        body = text[heading.end():end]
        if ("```" not in body and "~~~" not in body
                and not _has_current_model_choice(body)):
            spans.append((heading.start(), end))
    return spans


def violations(relative: str, text: str) -> list[str]:
    if relative.endswith(".ipynb"):
        notebook = json.loads(text)
        findings = []
        spec = "notebooks_src/" + relative.removesuffix(".ipynb") + ".py"
        for index, cell in enumerate(notebook.get("cells", []), 1):
            source = cell.get("source", [])
            source = "".join(source) if isinstance(source, list) else source
            findings.extend(item.replace(spec + ":", f"{relative}:cell {index}:", 1)
                            for item in violations(spec, source))
        return findings
    spans = (_python_spans(relative, text) + _yaml_spans(relative, text)
             + _markdown_spans(relative, text))
    masked = _mask(text, spans)
    # Exact audited recognizers, not a generic exemption for model-looking
    # prefixes or version ranges. A default or argument with those strings fails.
    for expression in SYNTAX_CONTEXTS.get(relative, []):
        masked = masked.replace(expression, " " * len(expression))
    return [f"{relative}:{masked.count(chr(10), 0, offset) + 1}: {name}"
            for offset, name in old_models(masked)]


def test_current_workshop_uses_models_5_5_or_later() -> None:
    findings = []
    for path in source_paths(REPO):
        findings.extend(violations(path.relative_to(REPO).as_posix(), path.read_text(encoding="utf-8")))
    assert not findings, "Current sources violate O5 (5.5 or later):\n" + "\n".join(findings)


@pytest.mark.parametrize("name", [
    "claude-opus-5", "claude-sonnet-4-6", "claude-haiku-4-5", "Claude Sonnet 5",
    "Claude 3.5 Sonnet", "Fable 5.2", "Mythos 5.2", "gpt-5", "GPT-5.4",
    "gpt-4o", "GPT 4.1 mini", "gpt-35-turbo",
    "claude-sonnet-5-20260801", "gpt-5-2026-08-01", "claude-3-5-sonnet-20241022", "gpt-4.1.0",
    '"o1"', '`o3`', '"o4-mini"',
])
def test_old_ids_and_prose_are_detected(name: str) -> None:
    assert old_models(name)
    assert old_models("Use o3-mini")
    assert old_models("o1-preview")


@pytest.mark.parametrize("name", [
    "claude-opus-5-5-fast", "Sonnet 5.5", "Haiku 5.10", "Claude 6",
    "gpt-5.5", "gpt-5-5", "gpt-5.10-mini", "gpt-5.100", "gpt-6", "gpt-10",
])
def test_current_versions_are_not_retired(name: str) -> None:
    assert not old_models(name)


def test_model_like_ranges_and_partial_defaults_are_not_exempt() -> None:
    for value in ['"gpt-4."', '"gpt-4-"', "GPT-5.x", "Claude 5.x"]:
        assert violations("config/models.example.yaml", value)
    assert not old_models("Override O3 selects the mapped environment.")


def test_sdk_and_matcher_exceptions_have_exact_context() -> None:
    recognizer = 're.match(r"^gpt-5(?:[.\\-]|$)", judge.model_id)'
    assert not violations("src/fsi_workshop/release_gate_lab.py", recognizer)
    assert violations("src/new_default.py", recognizer)
    assert violations("src/fsi_workshop/release_gate_lab.py", 'model = "gpt-5"')
    package = "anthropic and claude 1.0.0b261112"
    assert not violations("docs/t17-agent-framework-plan.md", package)
    assert violations("docs/example.md", "claude 1.0.0")


def test_recording_exception_cannot_hide_a_default() -> None:
    body = 'RECORDING = {"model": "claude-sonnet-4-6"}\nDEFAULT = "claude-sonnet-4-6"\n'
    assert violations("tests/unit/test_assess_live_recorded.py", body) == [
        "tests/unit/test_assess_live_recorded.py:2: claude-sonnet-4-6",
    ]
    assert len(violations("tests/unit/new_fixture.py", body)) == 2


def test_history_exception_is_dated_and_does_not_cover_code() -> None:
    body = ('History: measured on 2026-08-30 with claude-sonnet-5.\n\n'
            'Use claude-sonnet-5 for the next request.\n\n'
            '```python\n# History 2026-08-30\nmodel = "claude-sonnet-5"\n```\n')
    assert len(violations("docs/delivery/cost-model.md", body)) == 2
    assert len(violations("docs/new-example.md", body)) == 3
    assert violations("docs/delivery/cost-model.md", "History: use claude-sonnet-5.")
    assert violations("notebooks_src/example.py", body)
    assert violations("docs/delivery/cost-model.md",
                      '```python\n\n# History 2026-08-30\nmodel = "claude-sonnet-5"\n```')
    table = ("| History 2026-08-30 | claude-sonnet-5 |\n"
             "| Current default | claude-sonnet-5 |\n")
    assert len(violations("docs/delivery/cost-model.md", table)) == 1


def test_current_compatibility_fields_are_not_history() -> None:
    body = ('capabilities:\n  - capability: test\n    live_verified: 2026-08-30\n'
            '    live_deployments: claude-sonnet-5\n'
            '    qualifier: {both: "Use claude-sonnet-5"}\n')
    assert violations("config/compatibility.yaml", body) == [
        "config/compatibility.yaml:5: claude-sonnet-5",
    ]
    assert len(violations("config/current-defaults.yaml", body)) == 2
    issue = ('issues:\n  - id: test\n    observed: "2026-08-30"\n'
             '    evidence: "Historical measurement: claude-sonnet-5"\n'
             '    workaround: "Use claude-sonnet-5"\n')
    assert len(violations("config/known-issues.yaml", issue)) == 1
    assert len(violations("config/known-issues.yaml",
                          issue.replace("Historical measurement:", "Use"))) == 2


@pytest.mark.parametrize("instruction", [
    "Use claude-sonnet-5 for the next request.",
    "Choose the gpt-5 model.",
    "The current default model is claude-opus-5.",
    'model = "claude-haiku-4-5"',
])
def test_history_cannot_hide_current_model_choices(instruction: str) -> None:
    prefix = "History: measured on 2026-08-30 with claude-sonnet-5."
    assert violations("docs/delivery/cost-model.md", prefix + " " + instruction)
    heading = "## Historical measurements (2026-08-30)\n\n"
    assert violations("docs/delivery/cost-model.md", heading + instruction)
    assert violations("docs/compatibility.md", "*Observed 2026-08-30.* " + instruction)


def test_compatibility_history_evidence_is_field_and_date_scoped() -> None:
    body = ('capabilities:\n  - capability: test\n    evidence: >-\n'
            '      Historical evidence: 2026-08-30; recorded model claude-sonnet-5.\n'
            '    qualifier: {both: "Use claude-sonnet-5"}\n'
            'meta:\n  azure_hosted_models: [claude-sonnet-5]\n')
    found = violations("config/compatibility.yaml", body)
    assert len(found) == 2
    assert all(":4:" not in finding for finding in found)
    assert len(violations("config/current-defaults.yaml", body)) == 3
    assert len(violations("config/compatibility.yaml",
                          body.replace("2026-08-30;", "undated;"))) == 3
    assert len(violations("config/compatibility.yaml",
                          body.replace("recorded model", "Use"))) == 3
    assert len(violations("config/compatibility.yaml",
                          body.replace("evidence:", "default:"))) == 3


def test_mixed_rbac_history_masks_only_the_labelled_sentence() -> None:
    body = ('capabilities:\n  - capability: auth-rbac-roles\n    evidence: >-\n'
            '      Use Entra ID.\n'
            '      Historical evidence: 2026-08-30 source note only; Claude Mythos 5 and '
            'Mythos Preview support Entra ID only. Those models are not workshop choices.\n'
            '      Use claude-sonnet-5 as the default.\n')
    assert violations("config/compatibility.yaml", body) == [
        "config/compatibility.yaml:6: claude-sonnet-5",
    ]
    assert len(violations("config/compatibility.yaml",
                          body.replace("source note only;", "current default;"))) == 2
    assert len(violations("config/compatibility.yaml",
                          body.replace("evidence:", "qualifier:"))) == 2


def test_notebook_cells_never_inherit_history_exemptions() -> None:
    notebook = json.dumps({"cells": [
        {"cell_type": "markdown", "source": [
            "## Historical evidence (2026-08-30)\n", "Use claude-sonnet-5.\n",
        ]},
        {"cell_type": "code", "source": [
            "# History 2026-08-30\n", 'model = "claude-sonnet-5"\n',
        ]},
    ]})
    found = violations("01-lab/example.ipynb", notebook)
    assert len(found) == 2
    assert ":cell 1:" in found[0] and ":cell 2:" in found[1]


@pytest.mark.parametrize("instruction", [
    "Use claude-sonnet-5", "Default model is claude-sonnet-5", 'model = "claude-sonnet-5"',
])
def test_recorded_yaml_fields_do_not_hide_current_choices(instruction: str) -> None:
    for field in ("live_evidence", "live_deployments"):
        body = ("capabilities:\n  - capability: test\n    live_verified: 2026-08-30\n"
                f"    {field}: '{instruction}'\n")
        assert violations("config/compatibility.yaml", body)
    issue = ("issues:\n  - id: test\n    observed: 2026-08-30\n"
             f"    evidence: 'Historical measurement: 2026-08-30. {instruction}'\n")
    assert violations("config/known-issues.yaml", issue)
    measured = ("measured_on: 2026-08-30\n"
                f"measured_deployment_history: '{instruction}'\n")
    assert violations("config/eval-thresholds.yaml", measured)


@pytest.mark.parametrize("invalid", ["2026-99-30", "2026-02-30", "2026-8-30", "2026-08-300"])
def test_history_requires_valid_calendar_dates(invalid: str) -> None:
    assert not _is_date(invalid)
    body = (f"capabilities:\n  - capability: test\n    live_verified: {invalid}\n"
            "    live_deployments: claude-sonnet-5\n")
    assert violations("config/compatibility.yaml", body)
    evidence = ("capabilities:\n  - capability: test\n    evidence: >-\n"
                f"      Historical evidence: {invalid}; measured claude-sonnet-5.\n")
    assert violations("config/compatibility.yaml", evidence)
    assert violations("docs/compatibility.md", f"*Observed {invalid}.* claude-sonnet-5")
    assert violations("docs/delivery/cost-model.md",
                      f"## Historical measurements ({invalid})\n\nclaude-sonnet-5\n")


@pytest.mark.parametrize("current", [
    "| Current default | claude-sonnet-5 |",
    "Current recommendation: run this request with claude-sonnet-5.",
    "Run this request with claude-sonnet-5.",
])
def test_history_cannot_hide_current_default_rows_or_recommendations(current: str) -> None:
    historical = "Historical receipt: 2026-08-30; measured claude-sonnet-5."
    assert violations("docs/delivery/cost-model.md", historical + " " + current)
    assert violations("docs/delivery/cost-model.md",
                      "## Historical measurements (2026-08-30)\n\n" + current)
    assert violations("docs/compatibility.md", "*Observed 2026-08-30.* " + current)
    assert not _has_current_model_choice("Current default: gpt-5.5.")
    assert not _has_current_model_choice("Run this request with claude-sonnet-5-5.")
    assert not _has_current_model_choice(historical + " Current default: gpt-5.5.")
    assert not _has_current_model_choice("Current default: gpt-5.5. " + historical)


def test_source_boundary_keeps_public_sources_and_ignores_private_evidence(tmp_path: Path) -> None:
    expected = {".env.example", "config/models.example.yaml", "notebooks_src/lab.py",
                "01-lab/lab.ipynb", "site/src/content/docs/index.mdx", "docs/diagrams/a.svg"}
    excluded = {".artifacts/raw.json", ".agents/prompt.md", ".venv/lib/example.py",
                "site/node_modules/package/index.js", "site/dist/index.html",
                "docs/agentbus-private-plan.md", "config/models.yaml"}
    for relative in expected | excluded:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("", encoding="utf-8")
    assert {p.relative_to(tmp_path).as_posix() for p in source_paths(tmp_path)} == expected
