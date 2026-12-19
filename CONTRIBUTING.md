# Contributing

Thank you for your interest in improving this workshop. This document explains how the project is maintained and what we expect from contributors.

---

## Table of contents

1. [Who should contribute](#who-should-contribute)
2. [Proposing a new notebook](#proposing-a-new-notebook)
3. [Adding a folder, module, area or notebook](#adding-a-folder-module-area-or-notebook)
4. [The 20-point lab contract](#the-20-point-lab-contract)
5. [Development environment setup](#development-environment-setup)
6. [Running checks](#running-checks)
7. [Compatibility matrix changes](#compatibility-matrix-changes)
8. [Generated files](#generated-files)
9. [Secret hygiene](#secret-hygiene)
10. [Commit and PR expectations](#commit-and-pr-expectations)
11. [Reporting a stale lab](#reporting-a-stale-lab)

---

## Who should contribute

Anyone may open an issue or discussion. To submit a pull request you need a GitHub account and the ability to sign a Contributor License Agreement if the repo requires one.

---

## How the repository is laid out

Read this before proposing anything, because the numbering trips people up.

- **Notebooks are numbered globally and numbering is append-only.** They live in capability
  folders, but the number is unique across
  the whole repository - `01-messages-api/` holds notebooks 01-05, `02-prompting-and-context/`
  holds 06-09, and so on. There is no per-folder restart.
- **A notebook is authored as a Python spec**, not as `.ipynb`. Source lives in
  `notebooks_src/<folder>/NN-name.py`; `scripts/build_notebooks.py` renders the `.ipynb`.
  **Never hand-edit a checked-in notebook** - the next build overwrites it.
- **Concept material lives in the deep dives listed by the compatibility areas**, starting
  with `docs/01-models-and-hosting.md`, not in per-notebook READMEs. Each folder README and each deep
  dive contains generated blocks between `BEGIN GENERATED` / `END GENERATED` markers.
- **`config/lab-catalog.yaml` module IDs are a separate numbering scheme**
  kept for catalog continuity. Do not conflate a module ID with a notebook number.

## Proposing a new notebook

1. Open a GitHub Issue using the "Lab proposal" template.
2. State: which capability folder it belongs in and the next unused global notebook number
   (including numbers reserved by designed modules), the catalog module it maps to in
   `config/lab-catalog.yaml`, the example
   scenario, the Claude capability being taught, the estimated cost per learner run, and
   which section of `config/compatibility.yaml` it depends on.
3. Wait for a maintainer to acknowledge before writing code. This avoids duplicate effort.
4. If your proposal is accepted, fork the repo, create a branch named `lab/NN-short-name`,
   and submit a pull request when all 20 contract items below are satisfied.

## Adding a folder, module, area or notebook

Navigation comes from `config/lab-catalog.yaml` and the `meta.areas` list in
`config/compatibility.yaml`. Add data and the content files below; no folder or module
maps need to be added to the renderers. The shared `scripts/workshop_catalog.py` helpers
give the builder and tests the same published notebook order.

### Add a capability folder

Create the next numbered folder and its README. Include an SDK row (`| SDK |`), explain
where the code runs, and add an empty `track-index` block:

```html
<!-- BEGIN GENERATED: track-index -->
<!-- END GENERATED: track-index -->
```

Add the folder path, including its trailing slash, to the catalog's `folders` mapping.
Supply `blurb` for the repository tree, `sdk` for the SDK name and `runs_where` for the
execution location. Its `overview` mapping selects one of the existing table layouts:

- `group: core` requires `title` and `scenario`.
- `group: agents` requires `description` describing what the learner builds.

Notebook counts and minutes come from the folder's built modules; do not type them into
these descriptions. Keep folder entries in teaching order. A folder containing only
designed modules stays out of the published tables until it has built notebooks.

### Add a catalog module

Add a lab entry with a unique two-digit string `id`, an existing `track`, and the folder
`path`. Fill in the normal lab fields: `title`, `tier`, `duration_min`, `live_priority`,
`state`, `fsi_scenario` and `deliverable`. Add a track to `tracks` first if needed.
Module IDs identify catalog records; notebook numbers identify notebooks. Never reuse
or renumber either one to make the two schemes match.

List notebook basenames under `notebooks`, in global number order. Place the module in
the catalog's `labs` list at its teaching position. Add its ID to one `phases[].modules`
list at the same position; a new phase needs `title`, `intro` and `modules`. Phase entries
control the learning-path grouping, while catalog lab order controls the notebook chain.

For a published module, set `concept_doc` to its concept document's repository-relative
path, matching that module's compatibility area. `requires_extras` is optional: when
present it is a list of optional-dependency names from `pyproject.toml`, such as `foundry`
or `agent-sdk`. An empty list means no additional lab-specific extras; it does not remove
the notebook tooling required by the workshop environment.

Use the existing `state` field as the single publication authority:

- `built` publishes the module's notebooks and includes them in the generated continuation
  chain. Commit this state only after the required live validation and the lab contract
  are complete. Its `duration_min` must equal the sum of its notebook duration headers.
- `designed` can reserve notebook filenames and own work-in-progress specs. Those specs
  are ignored by the notebook build and do not enter the published chain.
- `drafted` and `gated` retain their catalog meanings; they are not substitutes for the
  designed-module reservation mechanism.

Numbering must be gap-free across built notebooks plus designed reservations. The
published chain may skip a reserved number until its module is built. Every spec must
be claimed by a catalog module, and every published notebook must have its matching spec.

### Add a compatibility area

Add an entry under `meta.areas` in `config/compatibility.yaml` with a unique `id`, a
`title`, a repository-relative `doc`, a `summary` and the module IDs in `labs`. Set each
associated published module's `concept_doc` consistently. Add capability rows referencing
the area with the evidence and review dates required below.

Create the concept document named by `doc`. Its opening header links to the matching
notebook folder README; when an area spans several published folders, link to each one.
Use an existing deep dive as a structural reference for the practical sections and add
both generated blocks:

```html
<!-- BEGIN GENERATED: capability-table -->
<!-- END GENERATED: capability-table -->

<!-- BEGIN GENERATED: notebooks -->
<!-- END GENERATED: notebooks -->
```

The concept renderer discovers the new area from this data. The practical guidance,
source evidence, diagrams and accessibility descriptions still need to be authored.

### Add and publish a notebook

Reserve the next unused global number in the module's `notebooks` list, including
reservations made by other designed modules. Add the plain-text Python spec under
`notebooks_src/` in the matching capability folder, using the same basename with a `.py`
suffix. Use `#%% md` and `#%% code` cells. The first H1 supplies the generated table title;
the duration header supplies the checked timing. Follow all 20 contract items below.

Do not add resource deletion calls. Record every created resource and its cleanup owner
in `docs/delivery/cleanup.md`. The pattern-based guard checks Python code in source,
scripts, notebook code cells and tests for destructive SDK calls and REST DELETE.
Its local-file cleanup exceptions are exact `(relative file, function, resolved API)`
entries in `LOCAL_FILE_CLEANUP` in `scripts/check_no_delete.py`, each with a rationale;
they do not permit cloud cleanup. Add no broad file or directory exemption.

When the module is ready to publish, set `state: built`, generate the notebook and tables,
and review the diffs:

```text
python scripts/build_notebooks.py
python scripts/render_matrix.py
python scripts/render_concepts.py
python scripts/render_readme.py
```

These commands update notebook navigation, folder indexes, learning paths, completeness
counts and overview timings. Do not hand-edit those generated blocks. Run every gate in
[Running checks](#running-checks) before committing the new content.

---

## The 20-point lab contract

Every notebook must satisfy all 20 of these items before it ships. Most items live in the
notebook's own markdown cells; the capability, cost and scenario framing live in the deep dive
for that folder (`docs/NN-*.md`). A pull request that skips any item will not be merged.

| # | Item | What is required |
|---|------|-----------------|
| 1 | Learning objectives | A bulleted list of 2-5 specific, testable learning objectives in the notebook's opening markdown cell. Objectives must name the Claude capability and the domain context. |
| 2 | Example scenario and business role | One paragraph naming the scenario (e.g. fraud triage, AML alert review, credit memo drafting) and the business role the learner plays (e.g. fraud analyst, compliance officer). |
| 3 | Architecture diagram with alt text and text-equivalent description | A diagram showing data flow among the learner's machine, the Foundry endpoint, and any external services, in the notebook or in the folder's deep dive. The image tag must have alt text, and a prose paragraph must fully describe the diagram - do not rely on the image alone. Mermaid diagrams need the same prose equivalent. |
| 4 | Capability-status badge and last-verified date | A badge linking to `docs/compatibility.md` for the relevant capability, plus the date on which the lab was last successfully run end-to-end. |
| 5 | Prerequisites and numeric per-run/per-learner cost ceiling | A list of technical prerequisites. A stated ceiling in USD (or equivalent) for what a single learner will spend running the lab once, based on the token counts in the lab's own validation run. If the ceiling cannot be calculated, state why. |
| 6 | Data classification and synthetic-data statement | A statement that all data used is synthetic, generated by `src/fsi_workshop/generate_data.py`, and classified as Public. Confirm that no real customer data is used or required. |
| 7 | Environment variables and authentication path | A table of every environment variable the lab reads, its purpose, and whether it is required or optional. Confirm that the lab uses Entra ID authentication only, with no API keys. |
| 8 | Step-by-step exercise | Numbered, reproducible steps. Each step must have an observable output so the learner knows it succeeded. Do not skip steps on the assumption that the learner will infer them. |
| 9 | "Why this works" explanation | A prose section explaining the Claude capability in use, why the prompt or code is structured as it is, and what would happen if a key design choice were changed. |
| 10 | Failure injection or troubleshooting task | At least one task where the learner deliberately causes a failure (e.g. removes a required field, exceeds a budget limit) and diagnoses it. State the expected error. |
| 11 | Security and responsible-AI checkpoint | A section calling out the security and RAI considerations specific to this lab's scenario. Reference `docs/governance/responsible-ai.md`. |
| 12 | Knowledge check | 2-5 questions (with answers in a collapsed `<details>` block) that test comprehension of the lab's learning objectives. |
| 13 | Stretch challenge | At least one extension task for learners who finish early. It must be clearly marked as optional and must not require resources beyond those already provisioned. |
| 14 | Expected output without exposing secrets | A sample of the expected terminal or notebook output. Tokens, subscription IDs, and resource names must be redacted or replaced with placeholders. |
| 15 | Automated validation command | The notebook must execute end-to-end under `python scripts/run_notebooks.py`, which exits non-zero on failure and is what CI runs. There is no `fsi-workshop validate-lab` verb. |
| 16 | Cleanup | An accurate entry in the artefact inventory in `docs/delivery/cleanup.md`: every agent, toolbox, skill, thread or file the notebook creates, under its exact name. **Do not add deletion code to the notebook.** This workshop deliberately never self-deletes - the artefact is the evidence the lab worked, the project is shared, and a prefix-matching teardown loop is one typo away from removing someone else's agents. `tests/contract/test_no_delete_policy.py` fails the build if deletion code is committed as live code. Local files must go under `.artifacts/`, which is gitignored. |
| 17 | Direct primary sources | A "References" section linking only to primary sources listed in `docs/references.md`. No links to third-party tutorials, blog posts, or unofficial documentation. |
| 18 | Accessibility notes | A note on any accessibility considerations specific to this lab, such as non-text output, colour use in visualisations, or keyboard-navigation issues. Where a known gap exists, name it plainly. |
| 19 | Minimum-live-path status and a safe skip/stop point | A sentence stating what the minimum viable path through the lab is (e.g. steps 1-5 only), and a clearly marked point where a learner can stop and still have a coherent result. |
| 20 | Model-specific negative tests where a parameter or feature returns 400 | At least one test or exercise demonstrating what happens when the learner uses a parameter or requests a feature that is not supported in the reference environment (Hosted on Azure with `claude-sonnet-5-5`, `claude-opus-5-5` or `claude-haiku-5-5`). The expected HTTP 400 or equivalent error must be shown. |

---

## Development environment setup

Use Python 3.13 for the full workshop. The supported range is 3.11–3.14;
red teaming is available only below 3.14. Install
[uv 0.13.13](https://docs.astral.sh/uv/getting-started/installation/) first, then sync the
checked-in lock:

```
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS / Linux
```

The `dev` dependency group is included by default and supplies linting, testing
and audit tools. `--all-extras` includes the notebook kernel and every lab SDK
supported by the selected Python version. Select `.venv` as the VS Code
interpreter and notebook kernel. The `notebooks` extra supplies `nbclient` for
`scripts/run_notebooks.py`; it does not install the Jupyter meta-package.
Use the [hashed pip fallback](requirements/README.md) behind a package mirror,
and keep the [governance environment](governance/README.md) separate from this one.
After installation, run:

```
fsi-workshop preflight
```

to verify that your environment is configured correctly before working on any lab.

---

## Running checks

Run these before opening a pull request:

```
ruff check .
python -m pytest tests/unit tests/contract -q
fsi-workshop validate-config
python scripts/render_matrix.py --check
python scripts/render_concepts.py --check
python scripts/render_readme.py --check
python scripts/build_notebooks.py --check
python scripts/build_notebooks.py --lint
python scripts/check_links.py
```

All checks must pass with no errors. The no-delete guard runs in the contract suite;
`python scripts/check_no_delete.py` also runs it on its own. Warnings from `ruff` that
have been suppressed with an inline comment must include a justification in the comment.

Contract tests (`tests/contract`) are mostly offline. The ones that make live calls to the Foundry endpoint skip automatically when no Foundry locator is configured - that is `ANTHROPIC_FOUNDRY_BASE_URL` or, as an alternative, `ANTHROPIC_FOUNDRY_RESOURCE`; the two are mutually exclusive and setting both raises `ValueError`. They must pass in CI.

Note `tests/contract/test_documented_commands.py`: it parses every backticked
`python scripts/*.py --flag` and `scripts/workshop.sh <verb>` in the documentation against the
real argparse parsers, and asserts that every backticked `data/`, `config/`, `scripts/`,
`src/fsi_workshop/` or `validation/` path exists on disk. Documenting a command or a file that
does not exist fails the build.

---

## Compatibility matrix changes

The compatibility matrix is at `config/compatibility.yaml`. Its rendered form is `docs/compatibility.md` (see [Generated files](#generated-files) below).

Statuses are **Native**, **Partial**, **Preview**, **Conflicting sources**, **Not documented** and **Missing**. `Not documented` means current first-party documentation does not establish support - it is not a synonym for `Missing`. Every status change - adding a capability, moving a row between statuses, or adding a qualifier - requires one of the following as evidence:

- A URL to the relevant primary-source documentation (from `docs/references.md`), with the date you accessed it and a quoted excerpt of the relevant claim.
- A reproducible probe: the exact Python or CLI snippet you ran, the exact error string returned (verbatim, not paraphrased), the date, and the model and endpoint used.

Supply this evidence in the pull request description. A status change without evidence will not be merged.

**Freshness rule.** A row is overdue when today's date is later than `next_review`.
The contract test fails for overdue rows whose treatment has `release_blocking: true`
in `meta.freshness_policy` (currently `core` and `gated`). Other overdue rows produce
a warning during ordinary development. Set `FSI_WORKSHOP_RELEASE=1` before running
the tests for a release or delivery to make **every** overdue row fail. The weekly
`link-and-source-watch.yml` workflow sets this variable and reports overdue rows
and broken source URLs in its issue.

Use the treatment's `max_age_days` cadence when scheduling the next review. A
review-scheduling change does not verify a capability: retain `last_verified`,
`evidence` and `source_pin` unless the listed sources were actually checked, and
advance `meta.last_full_review` only after a full verification. The generated
matrix displays the recorded dates without computing a current stale-row list,
so `render_matrix.py --check` is independent of the calendar.

---

## Generated files

`docs/compatibility.md` is generated from `config/compatibility.yaml` by the build. **Never edit this file by hand.** Changes to the rendered file will be overwritten on the next build. Edit `config/compatibility.yaml` instead and run the generator:

```
python scripts/render_matrix.py
```

The deep dives, capability-folder READMEs, root README and overview folder/time tables also
contain generated blocks, delimited by `<!-- BEGIN GENERATED: ... -->` and
`<!-- END GENERATED: ... -->`. Those are rendered from `config/compatibility.yaml`,
`config/lab-catalog.yaml` and each notebook's own H1:

```
python scripts/render_concepts.py
python scripts/render_readme.py
```

Edit the sources, not the blocks. If you add a new section to the YAML schema, update the
generator and its tests at the same time.

---

## Secret hygiene

- Never commit a `.env` file. The `.gitignore` already excludes `.env` and `.env.*`.
- Never paste tokens, subscription IDs, or resource names into GitHub Issues or pull request descriptions. Use placeholders such as `<subscription-id>`.
- If you accidentally commit a credential, follow the runbook in `.github/SECURITY.md` immediately. Revoke first, then rewrite history, then rotate.
- The reference environment uses Entra ID only (`disableLocalAuth: true`). There are no long-lived API keys to commit - but short-lived tokens from `az account get-access-token` are still sensitive and must not be committed.

---

## Commit and PR expectations

- Commits: use the imperative mood in the subject line (e.g. `Add notebooks 14-17 structured outputs`). Keep the subject to 72 characters. Add a body if the change is non-obvious.
- Pull requests: fill in the PR template. Reference the issue number. Describe what you changed and why. List the items from the 20-point lab contract that you satisfied, if relevant.
- Do not squash a contributor's history without asking. Maintainers may squash on merge for housekeeping purposes.
- CI must pass before a PR is merged.

---

## Reporting a stale lab

A lab goes stale when a capability it depends on changes in Foundry or in the Anthropic SDK, and the lab no longer runs correctly. This is expected to happen - the compatibility matrix tracks known issues.

To report a stale lab:

1. Run `fsi-workshop preflight` and include the output in the issue (it already redacts tokens).
2. Open a GitHub Issue with the label `stale-lab`. Include the notebook number and filename, the exact error, and the date.
3. Check `docs/compatibility.md` and `config/known-issues.yaml` first. If the capability the notebook depends on is already **Missing**, **Conflicting sources** or **Not documented**, or there is an open entry in `known-issues.yaml`, note that in the issue - the fix may already be known.

Do not open a security advisory for a stale lab. Use a regular issue.
