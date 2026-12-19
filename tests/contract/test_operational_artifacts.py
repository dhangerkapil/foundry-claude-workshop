"""Contract tests for the operational artifacts: known issues, eval thresholds,
and the two facilitator wrapper scripts.

These three files are the ones most likely to rot, because nothing imports them.
`known-issues.yaml` is read by a human the morning of a delivery,
`eval-thresholds.yaml` records what "passing" means in notebooks 26-29, and the wrappers
are the only thing a facilitator types. Each therefore gets a test that fails
loudly when it stops being true.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import yaml
from scripts.workshop_catalog import iter_markdown, published_notebooks

KNOWN_ISSUES_PATH = Path("config") / "known-issues.yaml"
THRESHOLDS_PATH = Path("config") / "eval-thresholds.yaml"
CATALOG_PATH = Path("config") / "lab-catalog.yaml"
PS_WRAPPER = Path("scripts") / "workshop.ps1"
SH_WRAPPER = Path("scripts") / "workshop.sh"

REQUIRED_ISSUE_KEYS = {
    "id",
    "title",
    "severity",
    "affects",
    "observed",
    "expires",
    "evidence",
    "workaround",
    "owner",
}
VALID_SEVERITIES = {"blocking", "degraded", "cosmetic"}


def _load(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# known-issues.yaml
# ---------------------------------------------------------------------------


def test_every_known_issue_has_the_full_schema() -> None:
    issues = _load(KNOWN_ISSUES_PATH)["issues"]
    assert issues, (
        "known-issues.yaml has no entries; delete the file rather than "
        "shipping an empty promise"
    )

    for issue in issues:
        missing = REQUIRED_ISSUE_KEYS - set(issue)
        assert not missing, f"issue {issue.get('id')!r} is missing keys: {sorted(missing)}"
        assert issue["severity"] in VALID_SEVERITIES, (
            f"issue {issue['id']!r} has severity {issue['severity']!r}, "
            f"expected one of {sorted(VALID_SEVERITIES)}"
        )


def test_every_known_issue_expires_after_it_was_observed() -> None:
    # An issue with no expiry becomes permanent folklore, and an issue that
    # expires before it was observed is a typo that would silently mark the
    # entry stale on day one.
    for issue in _load(KNOWN_ISSUES_PATH)["issues"]:
        observed = dt.date.fromisoformat(str(issue["observed"]))
        expires = dt.date.fromisoformat(str(issue["expires"]))
        assert expires > observed, (
            f"issue {issue['id']!r} expires {expires} but was observed {observed}"
        )


def test_blocking_issues_carry_a_workaround() -> None:
    # A blocking issue with workaround: null means a core lab cannot run and
    # nobody has said what to do instead. That is not a record, it is a hole.
    for issue in _load(KNOWN_ISSUES_PATH)["issues"]:
        if issue["severity"] != "blocking":
            continue
        workaround = issue["workaround"]
        assert workaround and str(workaround).strip(), (
            f"issue {issue['id']!r} is blocking but has no workaround"
        )


def test_known_issues_reference_real_labs() -> None:
    catalog_ids = {str(lab["id"]) for lab in _load(CATALOG_PATH)["labs"]}
    for issue in _load(KNOWN_ISSUES_PATH)["issues"]:
        for lab_id in issue["affects"]:
            if lab_id == "all":
                continue
            assert str(lab_id) in catalog_ids, (
                f"issue {issue['id']!r} affects lab {lab_id!r}, which is not in the catalogue"
            )


def test_known_issue_ids_are_unique() -> None:
    ids = [issue["id"] for issue in _load(KNOWN_ISSUES_PATH)["issues"]]
    duplicates = {i for i in ids if ids.count(i) > 1}
    assert not duplicates, f"duplicate known-issue ids: {sorted(duplicates)}"


class _DuplicateKeyDetector(yaml.SafeLoader):
    """A SafeLoader that refuses to silently merge duplicate mapping keys."""


def _no_duplicate_keys(loader: yaml.SafeLoader, node: yaml.MappingNode) -> dict[str, Any]:
    seen: set[Any] = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise AssertionError(
                f"duplicate key {key!r} at line {key_node.start_mark.line + 1}. "
                "YAML silently keeps the last value, so the earlier entry is lost."
            )
        seen.add(key)
    return loader.construct_mapping(node, deep=True)


_DuplicateKeyDetector.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicate_keys
)


DUPLICATE_KEY_FILES = sorted([
    *Path("config").glob("*.yaml"),
    *Path("catalog").rglob("*.yaml"),
])


@pytest.mark.parametrize("path", DUPLICATE_KEY_FILES)
def test_yaml_has_no_duplicate_keys(path: Path) -> None:
    """A dropped list dash merges an entry into its predecessor, and nothing complains.

    This is not hypothetical. `deleted-account-holds-tpm-quota` lost its `- id:`
    line and YAML folded it into `version-create-does-not-promote`, overwriting
    that entry's title, severity, evidence and workaround. The register still
    parsed, still had every required key, and still had unique ids - so the
    schema test, the expiry test and the uniqueness test all passed while one
    documented defect had quietly ceased to exist.

    Duplicate keys are always a mistake in these files, so they are an error.
    """
    # noqa justified: _DuplicateKeyDetector subclasses SafeLoader and only overrides
    # the mapping constructor, so no arbitrary object instantiation is possible.
    yaml.load(path.read_text(encoding="utf-8"), Loader=_DuplicateKeyDetector)  # noqa: S506


# ---------------------------------------------------------------------------
# eval-thresholds.yaml
# ---------------------------------------------------------------------------


def test_eval_thresholds_do_not_claim_to_be_wired_in_while_they_are_not() -> None:
    # The file documents thresholds that guardrails.py does not yet read. That
    # is acceptable and stated. What is not acceptable is flipping the flag to
    # true without doing the wiring, so this test pins the claim to the code.
    thresholds = _load(THRESHOLDS_PATH)
    if not thresholds["adoption"]["wired_into_library"]:
        return

    guardrails = Path("src") / "fsi_workshop" / "guardrails.py"
    source = guardrails.read_text(encoding="utf-8")
    assert "eval-thresholds" in source, (
        "eval-thresholds.yaml claims wired_into_library: true, but guardrails.py "
        "never mentions the file. Either wire it in or set the flag back to false."
    )


def test_groundedness_calibration_warning_matches_the_measured_numbers() -> None:
    # The calibration warning says the checker warned on every measured run.
    # If somebody later lowers the threshold or re-measures, that prose becomes
    # false while still reading as authoritative. Check it against the data.
    grounded = _load(THRESHOLDS_PATH)["groundedness"]
    observed = grounded["measured"]["overlap_observed"]
    threshold = grounded["min_overlap"]
    warned = sum(1 for value in observed if value < threshold)

    assert warned == grounded["measured"]["warned"], (
        f"measured.warned says {grounded['measured']['warned']} but "
        f"{warned} of {len(observed)} observed values fall below min_overlap {threshold}"
    )
    assert grounded["measured"]["passed"] == len(observed) - warned


def test_thresholds_that_were_not_measured_say_so() -> None:
    # max_refusal_rate_on_benign is an intent, not a result. The comment in the
    # YAML says so; this test makes sure the refusals block never grows a
    # `measured` key claiming otherwise without someone touching this test.
    refusals = _load(THRESHOLDS_PATH)["refusals"]
    assert "max_refusal_rate_on_benign" in refusals["thresholds"]
    assert "refusal_rate" not in refusals.get("measured", {}), (
        "a measured refusal rate has appeared; update the YAML comment that "
        "currently says this number is an intent rather than a result"
    )


# ---------------------------------------------------------------------------
# workshop.ps1 / workshop.sh
# ---------------------------------------------------------------------------


def _powershell_verbs() -> set[str]:
    text = PS_WRAPPER.read_text(encoding="utf-8")
    match = re.search(r"\[ValidateSet\(([^)]*)\)\]", text, re.DOTALL)
    assert match, "could not find the ValidateSet of verbs in workshop.ps1"
    return set(re.findall(r"'([a-z-]+)'", match.group(1)))


def _bash_verbs() -> set[str]:
    text = SH_WRAPPER.read_text(encoding="utf-8")
    body = text.split('case "$COMMAND" in', 1)[1]
    verbs: set[str] = set()
    for line in body.splitlines():
        stripped = line.strip()
        match = re.match(r"^([a-z|_-]+)\)", stripped)
        if not match:
            continue
        for verb in match.group(1).split("|"):
            if verb not in {"*", "-h", "--help"}:
                verbs.add(verb)
    return verbs


def test_both_wrappers_expose_the_same_verbs() -> None:
    # The plan requires the PowerShell and bash paths to stay behaviourally
    # equivalent. Nothing else enforces that, and drift here means the Windows
    # and Linux instructions in the README quietly stop matching.
    ps_verbs = _powershell_verbs()
    sh_verbs = _bash_verbs()
    assert ps_verbs == sh_verbs, (
        f"wrapper verbs differ - only in workshop.ps1: {sorted(ps_verbs - sh_verbs)}, "
        f"only in workshop.sh: {sorted(sh_verbs - ps_verbs)}"
    )


def test_wrappers_only_call_cli_subcommands_that_exist() -> None:
    # A wrapper verb that shells out to a subcommand the CLI does not have fails
    # in front of the room. The plan text mentions `setup-permissions`, which
    # was never built; this test is what stops it being wrapped anyway.
    from fsi_workshop.cli import build_parser

    parser = build_parser()
    subcommands: set[str] = set()
    for action in parser._subparsers._group_actions:  # noqa: SLF001
        subcommands.update(action.choices)

    for wrapper in (PS_WRAPPER, SH_WRAPPER):
        text = wrapper.read_text(encoding="utf-8")
        # Two call shapes to cover: bash writes `-m fsi_workshop.cli preflight`
        # and PowerShell writes `@('-m', 'fsi_workshop.cli', 'preflight')`, so
        # the separator can be whitespace, quotes or a comma. Matching only the
        # bash shape made this test pass vacuously on the .ps1 file.
        referenced = set(re.findall(r"fsi_workshop\.cli['\",\s]+([a-z-]+)", text))
        assert referenced, f"{wrapper.name} appears to call no CLI subcommands at all"
        unknown = referenced - subcommands
        assert not unknown, (
            f"{wrapper.name} calls CLI subcommands that do not exist: {sorted(unknown)}"
        )


def test_shell_scripts_use_lf_line_endings() -> None:
    # A CRLF in a .sh file makes the Linux kernel look for an interpreter named
    # literally "/usr/bin/env\r". The error it produces - "bad interpreter: No
    # such file or directory" - names a file that plainly exists, which is a bad
    # half hour to debug. This repository is authored on Windows and runs in CI
    # on Linux, so the failure mode is not hypothetical: workshop.sh was written
    # with 97 CRLF pairs the first time.
    for script in Path("scripts").glob("*.sh"):
        raw = script.read_bytes()
        assert b"\r\n" not in raw, (
            f"{script} contains CRLF line endings and will not run on Linux. "
            "Rewrite it with newline='\\n'."
        )


def test_generated_notebooks_use_lf_line_endings() -> None:
    # build_notebooks.py writes LF explicitly and .gitattributes pins .ipynb to
    # LF. If either drifts, every notebook shows as modified in `git status`
    # straight after a clean build, and reviewers start ignoring notebook diffs.
    offenders = [
        str(nb) for nb in published_notebooks() if b"\r\n" in nb.read_bytes()
    ]
    assert not offenders, f"notebooks written with CRLF: {sorted(offenders)[:5]}"

COMPATIBILITY_PATH = Path("config") / "compatibility.yaml"


def test_matrix_evidence_only_cites_known_issues_that_exist() -> None:
    """The matrix and the known-issue register must not drift apart.

    `known-issues.yaml` tells facilitators to *delete* entries once they are
    fixed. Compatibility evidence cites those ids by name to justify a `probed`
    verdict. Nothing links the two files, so a legitimate deletion would leave
    the matrix citing an id that no longer exists - and the citation is the only
    thing backing the claim. This fails when that happens.
    """
    issues = yaml.safe_load(KNOWN_ISSUES_PATH.read_text(encoding="utf-8"))["issues"]
    known_ids = {issue["id"] for issue in issues}

    capabilities = yaml.safe_load(COMPATIBILITY_PATH.read_text(encoding="utf-8"))["capabilities"]
    # Only match ids we actually publish, so ordinary hyphenated prose is not
    # mistaken for a citation.
    pattern = re.compile("|".join(sorted(map(re.escape, known_ids))))

    dangling: list[str] = []
    cited: set[str] = set()
    for row in capabilities:
        evidence = str(row.get("evidence", ""))
        for phrase in re.findall(r"known issue[s]?\s+([a-z0-9-]+)", evidence):
            if phrase in known_ids:
                cited.add(phrase)
            else:
                dangling.append(f"{row['capability']} cites unknown issue id '{phrase}'")
        cited.update(pattern.findall(evidence))

    if dangling:
        joined = "\n".join(dangling)
        msg = f"compatibility.yaml cites known-issue ids that do not exist:\n{joined}"
        raise AssertionError(msg)
    assert cited, "no compatibility row cites a known issue; the probe evidence link has been lost"


README_PATH = Path("README.md")


def test_rate_limit_guidance_keeps_all_three_claude_dimensions() -> None:
    """RPM must not disappear when a large-input example happens to bind on ITPM."""
    paths = [
        Path("config") / "lab-catalog.yaml",
        *iter_markdown(),
        *Path("notebooks_src").rglob("*.py"),
    ]
    corpus = "\n".join(path.read_text(encoding="utf-8") for path in paths)
    forbidden = [
        r"tokens per minute,\s+not\s+requests per minute",
        r"\bTPM,\s+not\s+RPM\b",
    ]

    matches = [pattern for pattern in forbidden if re.search(pattern, corpus, re.IGNORECASE)]
    assert not matches, f"rate-limit guidance incorrectly excludes RPM: {matches}"

    readme = README_PATH.read_text(encoding="utf-8")
    for dimension in ("RPM", "ITPM", "OTPM"):
        assert dimension in readme, f"README capacity guidance omits {dimension}"


def test_readme_completeness_claims_match_the_data() -> None:
    """README completeness and issue counts are generated from their sources."""
    from scripts.render_readme import render_completeness, render_known_issues

    readme = README_PATH.read_text(encoding="utf-8")
    assert render_completeness(_load(CATALOG_PATH), _load(COMPATIBILITY_PATH)) in readme
    assert render_known_issues(_load(KNOWN_ISSUES_PATH)) in readme


_INSTALL_RE = re.compile(
    r"\b(?P<tool>pip(?:3)?\s+install|uv\s+sync)\b(?P<arguments>[^\n`;&|]*)"
)


@dataclass
class _InstallExtras:
    explicit: set[str]
    all_extras: bool = False
    excluded: set[str] | None = None
    groups: set[str] = field(default_factory=set)
    line: int = 1

    def includes(self, extra: str) -> bool:
        return extra not in (self.excluded or set()) and (
            self.all_extras or extra in self.explicit
        )


def _option_values(tokens: list[str], *options: str) -> set[str]:
    found: set[str] = set()
    for index, token in enumerate(tokens):
        option, _, value = token.partition("=")
        if option not in options:
            continue
        if not value:
            assert index + 1 < len(tokens), f"missing value after {option!r}"
            value = tokens[index + 1]
        found.add(value)
    return found


def _project_install_extras(text: str) -> list[_InstallExtras]:
    """Parse project install commands without executing any shell content."""
    installs: list[_InstallExtras] = []
    hashed_workshop = False
    previous_end = 0
    for match in _INSTALL_RE.finditer(text):
        # A fallback in one code block must not bless a broken example elsewhere.
        between = text[previous_end:match.start()]
        if "```" in between or "~~~" in between:
            hashed_workshop = False
        previous_end = match.end()
        tokens = shlex.split(match["arguments"])
        line = text.count("\n", 0, match.start()) + 1

        if match["tool"].startswith("pip"):
            exports = _option_values(tokens, "-r", "--requirement")
            if exports:
                hashed_workshop = (
                    "--require-hashes" in tokens
                    and exports == {"requirements/workshop.txt"}
                )
                if hashed_workshop:
                    installs.append(_InstallExtras(set(), True, groups={"dev"}, line=line))
            for token in tokens:
                project = re.fullmatch(r"\.(?:\[([a-z0-9,-]+)\])?", token)
                if project:
                    if "--no-deps" in tokens and hashed_workshop:
                        # The preceding export was already checked as a complete install.
                        continue
                    installs.append(_InstallExtras(
                        set() if "--no-deps" in tokens
                        else set(filter(None, (project[1] or "").split(","))), line=line
                    ))
            continue
        # Governance is a separate project, and CI's dependency-only sync does
        # not purport to install the root workshop for an attendee.
        if _option_values(tokens, "--project", "--directory") - {".", "./"} or "--no-install-project" in tokens:
            continue
        explicit = _option_values(tokens, "--extra")
        excluded = _option_values(tokens, "--no-extra")
        assert all(re.fullmatch(r"[a-z0-9-]+", value) for value in explicit | excluded)
        groups = _option_values(tokens, "--group", "--only-group")
        if not ({"--no-default-groups", "--no-dev"} & set(tokens)) and not _option_values(tokens, "--only-group"):
            groups.add("dev")
        if "--all-groups" in tokens:
            groups.add("dev")
        groups -= _option_values(tokens, "--no-group")
        installs.append(_InstallExtras(explicit, "--all-extras" in tokens, excluded, groups, line))
    return installs


@pytest.mark.parametrize("command", [
    'pip install -e ".[notebooks,agent-sdk,foundry]"',
    "python -m pip install --no-cache-dir -e '.[notebooks,agent-sdk,foundry]'",
    "uv pip install --editable .[notebooks,agent-sdk,foundry]",
    "uv sync --locked --group dev --extra notebooks --extra agent-sdk --extra foundry",
    "uv sync --group=dev --extra='notebooks' --extra=agent-sdk --extra=foundry",
    "uv sync --all-extras",
])
def test_install_parser_accepts_pip_and_uv_workshop_extras(command: str) -> None:
    installs = _project_install_extras(command)
    assert len(installs) == 1
    assert all(installs[0].includes(extra) for extra in ("notebooks", "agent-sdk", "foundry"))


@pytest.mark.parametrize("command", [
    "pip install -e '.[foundry]'",
    "pip install -e .",
    "pip install --no-deps -e .",
    "pip install --no-deps -e '.[notebooks,foundry]'",
    "uv sync",
    "uv sync --group dev --extra foundry",
    "uv sync --all-extras --no-extra notebooks",
    "uv sync --all-extras --no-extra=notebooks",
])
def test_install_parser_does_not_invent_missing_notebook_dependencies(command: str) -> None:
    installs = _project_install_extras(command)
    assert len(installs) == 1
    assert not installs[0].includes("notebooks")


def test_install_parser_keeps_chained_commands_separate() -> None:
    installs = _project_install_extras(
        "pip install --upgrade pip && uv sync --extra notebooks; uv sync --group dev"
    )
    assert len(installs) == 2
    assert installs[0].includes("notebooks") and not installs[0].includes("dev")
    assert "dev" in installs[1].groups and not installs[1].includes("notebooks")
    assert not _project_install_extras("pip install pytest; pip uninstall fsi-workshop")


@pytest.mark.parametrize("command, has_dev", [
    ("uv sync --all-extras", True),
    ("uv sync --all-extras --no-dev", False),
    ("uv sync --all-extras --no-default-groups", False),
    ("uv sync --all-extras --no-default-groups --group dev", True),
    ("uv sync --all-extras --no-group dev", False),
    ("pip install -e '.[notebooks,foundry]'", False),
])
def test_install_parser_distinguishes_dev_group_from_extras(command: str, has_dev: bool) -> None:
    install = _project_install_extras(command)[0]
    assert ("dev" in install.groups) is has_dev
    assert "dev" not in install.explicit


def test_install_parser_accepts_paired_hashed_workshop_fallback() -> None:
    installs = _project_install_extras(
        "```sh\npython -m pip install --require-hashes -r requirements/workshop.txt\n"
        "python -m pip install --no-deps -e .\n```"
    )
    assert len(installs) == 1
    assert installs[0].includes("notebooks") and installs[0].includes("foundry")
    assert "dev" in installs[0].groups


@pytest.mark.parametrize("first", [
    "pip install -r requirements/workshop.txt",
    "pip install --require-hashes -r requirements/core.txt",
    "pip install --require-hashes -r requirements/workshop.txt\n```\n```sh",
])
def test_install_parser_does_not_bless_incomplete_pip_fallback(first: str) -> None:
    installs = _project_install_extras(first + "\npip install --no-deps -e .")
    assert not installs[-1].includes("notebooks")


@pytest.mark.parametrize("command", [
    "uv sync --project governance --locked",
    "uv sync --project=governance --locked",
    "uv sync --directory governance --locked",
    "uv sync --locked --no-install-project",
])
def test_install_parser_does_not_confuse_isolated_projects_with_workshop(command: str) -> None:
    assert not _project_install_extras(command)


def test_devcontainer_installs_the_complete_workshop() -> None:
    """The supported default environment must not omit or mask dependencies."""
    config = json.loads(Path(".devcontainer/devcontainer.json").read_text(encoding="utf-8"))
    command = config["postCreateCommand"]
    installs = _project_install_extras(command)
    assert installs, "devcontainer postCreateCommand does not install the project"
    required = {"notebooks", "agent-sdk", "foundry"}
    assert any("dev" in extras.groups and all(extras.includes(extra) for extra in required)
               for extras in installs), (
        f"devcontainer must install dev group and required extras: {sorted(required)}"
    )
    assert "|| true" not in command, "devcontainer must not hide a failed dependency install"


def test_documented_install_commands_include_the_notebooks_extra() -> None:
    """Every documented install must be able to open a notebook.

    Development tools do not supply the notebook kernel. Check whole examples
    so the hashed export plus no-deps editable fallback is recognized together.
    """
    offenders: list[str] = []
    for path in iter_markdown():
        text = path.read_text(encoding="utf-8")
        for extras in _project_install_extras(text):
            if not extras.includes("notebooks"):
                offenders.append(f"{path.as_posix()}:{extras.line}")

    if offenders:
        joined = "\n".join(offenders)
        msg = (
            "these documented install commands omit the 'notebooks' extra, so a reader "
            "who follows them cannot open any lab:\n" + joined
        )
        raise AssertionError(msg)


def test_full_workshop_installs_include_the_foundry_extra() -> None:
    """A documented full install must support the Foundry Agent Service labs."""
    offenders: list[str] = []
    for path in iter_markdown():
        text = path.read_text(encoding="utf-8")
        for extras in _project_install_extras(text):
            if "dev" in extras.groups and not extras.includes("foundry"):
                offenders.append(f"{path.as_posix()}:{extras.line}")

    assert not offenders, (
        "these full-workshop installs include the dev group but omit the foundry extra, "
        "so the Foundry Agent Service labs fail on a clean environment:\n"
        + "\n".join(offenders)
    )


def test_agent_sdk_notebooks_tell_readers_to_install_the_extra() -> None:
    """The SDK notebooks import a package no base install provides.

    `claude-agent-sdk` is in the optional `agent-sdk` extra. Whichever folder
    those notebooks live in is where a learner will look. If its README does
    not say so, the failure surfaces as `ModuleNotFoundError` and reads like a
    broken notebook rather than a missing extra.

    The folder is found by searching rather than named, so moving the notebooks
    again cannot quietly disarm this test.
    """
    specs = sorted(Path("notebooks_src").rglob("*.py"))
    assert specs, "expected notebook specs under notebooks_src"

    importers = [
        spec
        for spec in specs
        if "import claude_agent_sdk" in spec.read_text(encoding="utf-8")
    ]
    if not importers:
        return

    folders = {spec.parent.name for spec in importers}
    missing: list[str] = []
    for folder in sorted(folders):
        readme = Path(folder, "README.md")
        if not readme.is_file() or "agent-sdk" not in readme.read_text(
            encoding="utf-8"
        ):
            missing.append(folder)

    assert not missing, (
        f"{len(importers)} notebook(s) import claude_agent_sdk "
        f"({', '.join(s.name for s in importers)}) but these folders' READMEs "
        f"never mention the 'agent-sdk' extra that provides it: {missing}"
    )


def test_every_capability_folder_names_its_sdk_and_explains_itself() -> None:
    """A folder name alone does not tell you which SDK it uses.

    A reviewer asked why Foundry Agent Service gets its own folder when the
    Claude Agent SDK does not, and then asked what the `anthropic` folders even
    contain. Both answers were real but written down nowhere, so every attendee
    would have had to ask the same questions.

    Every capability folder must therefore name its SDK, and the two that are
    genuinely different surfaces must say why. The folder list is discovered
    from disk rather than hard-coded, so adding a tenth folder without a README
    fails here.
    """
    folders = sorted(
        p for p in Path().iterdir()
        if p.is_dir() and re.match(r"^\d\d-", p.name) and p.name != "00-setup"
    )
    assert len(folders) >= 2, f"expected several capability folders, saw {folders}"

    problems: list[str] = []
    for folder in folders:
        readme = folder / "README.md"
        if not readme.is_file():
            problems.append(f"{folder.name}/ has no README.md")
            continue
        text = readme.read_text(encoding="utf-8")
        if "| SDK |" not in text:
            problems.append(f"{folder.name}/README.md does not name its SDK")

    # The two surfaces that are not just "another capability" owe an explanation.
    # A needle may be a tuple of alternatives. The Agent SDK folder must explain
    # its native Foundry mode (CLAUDE_CODE_USE_FOUNDRY). ANTHROPIC_BASE_URL is
    # accepted only until scripts/render_readme.py regenerates that README for
    # the native mode (T11); then drop the alternative.
    for folder, needles in (
        ("08-claude-agent-sdk", (("CLAUDE_CODE_USE_FOUNDRY", "ANTHROPIC_BASE_URL"), "harness")),
        ("09-foundry-agent-service", ("project", "cleanup")),
    ):
        readme = Path(folder, "README.md")
        if not readme.is_file():
            problems.append(f"{folder}/README.md is missing")
            continue
        text = readme.read_text(encoding="utf-8")
        for needle in needles:
            options = needle if isinstance(needle, tuple) else (needle,)
            if not any(option in text for option in options):
                problems.append(
                    f"{folder}/README.md does not mention '{' or '.join(options)}'"
                )

    root = Path("README.md").read_text(encoding="utf-8")
    for needle in ("inference", "project", "| Folder | SDK |"):
        if needle not in root:
            problems.append(f"README.md does not mention '{needle}'")

    assert not problems, (
        "the per-folder SDK rationale has gone missing: " + "; ".join(problems)
    )
