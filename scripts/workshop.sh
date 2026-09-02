#!/usr/bin/env bash
#
# workshop.sh - single entry point for workshop operations on Linux / macOS.
#
# A thin wrapper around the `fsi-workshop` Python CLI and the repository's
# validation scripts. It exists so that a facilitator has one command to
# remember, and so that the documented Linux path and the documented Windows
# path stay behaviourally identical.
#
# This wrapper deliberately does NOT reimplement any logic. Every verb below
# shells out to the same Python code that CI runs. If this file and
# scripts/workshop.ps1 ever disagree, the Python CLI is the source of truth and
# both wrappers are wrong.
#
# Verbs that call the live service are marked LIVE. They cost money and consume
# TPM budget. Everything else is offline.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Prefer the repo virtualenv if it exists, because the pinned dependency set is
# the only one we have actually tested against. Fall back to python3 and say so,
# rather than silently using an untested interpreter.
if [[ -x ".venv/bin/python" ]]; then
  PYTHON=".venv/bin/python"
else
  echo "warning: no .venv/bin/python - falling back to python3 on PATH. This is not the project-managed environment." >&2
  PYTHON="python3"
fi

step() {
  local label="$1"; shift
  echo
  echo "==> ${label}"
  "$PYTHON" "$@"
}

usage() {
  cat <<'EOF'
workshop.sh - one entry point for the Claude on Microsoft Foundry workshop.

Offline:
  validate     Config and hygiene checks (no network).
  data         Regenerate the synthetic workshop datasets.
  notebooks    Rebuild .ipynb files from notebooks_src/ specs.
  audit        Audit previously executed notebooks in .artifacts/executed/.
  gates        Run every offline gate: lint, tests, notebooks, matrix, links.
  cleanup      Remove local run artifacts.

LIVE (costs money, consumes TPM budget):
  preflight    Full environment gate, ends with one real model call.
  smoke        One real Claude call and nothing else.

Anything after the verb is passed through, e.g.:
  ./scripts/workshop.sh audit --match agent-sdk
EOF
}

COMMAND="${1:-help}"
shift || true

case "$COMMAND" in
  help|-h|--help) usage ;;

  preflight) step "preflight (LIVE)"       -m fsi_workshop.cli preflight "$@" ;;
  validate)  step "validate-config"        -m fsi_workshop.cli validate-config "$@" ;;
  smoke)     step "run-live-smoke (LIVE)"  -m fsi_workshop.cli run-live-smoke "$@" ;;
  data)      step "generate-data"          -m fsi_workshop.cli generate-data "$@" ;;
  cleanup)   step "cleanup"                -m fsi_workshop.cli cleanup "$@" ;;
  notebooks) step "build notebooks"        scripts/build_notebooks.py "$@" ;;
  audit)     step "audit executed notebooks" scripts/check_executed.py "$@" ;;

  gates)
    # Same ordering as validation_report.py so a green run here means a green
    # report. Cheapest and most-likely-to-fail checks run first.
    step "ruff"                          -m ruff check .
    step "pytest (unit + contract)"      -m pytest tests/unit tests/contract -q
    step "notebooks up to date"          scripts/build_notebooks.py --check
    step "notebook code cells lint"      scripts/build_notebooks.py --lint
    step "compatibility matrix up to date" scripts/render_matrix.py --check
  step "concept capability tables up to date" scripts/render_concepts.py --check
  step "README navigation blocks up to date" scripts/render_readme.py --check
    step "capability coverage"           scripts/check_coverage.py
    step "internal links"                scripts/check_links.py
    echo
    echo "All offline gates passed."
    echo "Offline gates cannot tell you the notebooks still work against the live service."
    echo "For that, run: ./scripts/workshop.sh preflight"
    ;;

  *)
    echo "unknown command: ${COMMAND}" >&2
    echo >&2
    usage >&2
    exit 2
    ;;
esac
