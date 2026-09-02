#!/usr/bin/env pwsh
<#
.SYNOPSIS
  Single entry point for workshop operations on Windows / PowerShell.

.DESCRIPTION
  A thin wrapper around the `fsi-workshop` Python CLI and the repository's
  validation scripts. It exists so that a facilitator standing in front of a
  room has one command to remember, and so that the documented Windows path and
  the documented Linux path stay behaviourally identical.

  This wrapper deliberately does NOT reimplement any logic. Every verb below
  shells out to the same Python code that CI runs. If this file and
  scripts/workshop.sh ever disagree, the Python CLI is the source of truth and
  both wrappers are wrong.

  Verbs that call the live service are marked LIVE. They cost money and consume
  TPM budget. Everything else is offline.

.PARAMETER Command
  One of: preflight, validate, smoke, data, cleanup, notebooks, audit, gates, help

.EXAMPLE
  ./scripts/workshop.ps1 gates
  Runs every offline gate. This is what to run before pushing.

.EXAMPLE
  ./scripts/workshop.ps1 preflight
  LIVE. Full environment check including one real model call.
#>

[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('preflight', 'validate', 'smoke', 'data', 'cleanup',
        'notebooks', 'audit', 'gates', 'help')]
    [string]$Command = 'help',

    [Parameter(Position = 1, ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot

# Prefer the repo virtualenv if it exists, because the pinned dependency set is
# the only one we have actually tested against. Fall back to whatever `python`
# resolves to and say so, rather than silently using an untested interpreter.
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (Test-Path $venvPython) {
    $python = $venvPython
}
else {
    Write-Warning "No .venv found at $venvPython - falling back to 'python' on PATH. This is not the project-managed environment."
    $python = 'python'
}

function Invoke-Step {
    # Do NOT name this parameter $Args. $Args is a PowerShell automatic
    # variable, and shadowing it in a function parameter makes the splat below
    # hang instead of failing, which is a genuinely unpleasant way to find out.
    param([string]$Label, [string[]]$StepArgs)
    Write-Host ""
    Write-Host "==> $Label" -ForegroundColor Cyan
    & $python @StepArgs
    if ($LASTEXITCODE -ne 0) {
        throw "$Label failed with exit code $LASTEXITCODE"
    }
}

Push-Location $repoRoot
try {
    switch ($Command) {
        'help' {
            Write-Host @"
workshop.ps1 - one entry point for the Claude on Microsoft Foundry workshop.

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
  ./scripts/workshop.ps1 audit --match agent-sdk
"@
        }

        'preflight' { Invoke-Step 'preflight (LIVE)' (@('-m', 'fsi_workshop.cli', 'preflight') + $Rest) }
        'validate' { Invoke-Step 'validate-config' (@('-m', 'fsi_workshop.cli', 'validate-config') + $Rest) }
        'smoke' { Invoke-Step 'run-live-smoke (LIVE)' (@('-m', 'fsi_workshop.cli', 'run-live-smoke') + $Rest) }
        'data' { Invoke-Step 'generate-data' (@('-m', 'fsi_workshop.cli', 'generate-data') + $Rest) }
        'cleanup' { Invoke-Step 'cleanup' (@('-m', 'fsi_workshop.cli', 'cleanup') + $Rest) }
        'notebooks' { Invoke-Step 'build notebooks' (@('scripts/build_notebooks.py') + $Rest) }
        'audit' { Invoke-Step 'audit executed notebooks' (@('scripts/check_executed.py') + $Rest) }

        'gates' {
            # Same ordering as validation_report.py so a green run here means a
            # green report. Cheapest and most-likely-to-fail checks run first.
            Invoke-Step 'ruff' @('-m', 'ruff', 'check', '.')
            Invoke-Step 'pytest (unit + contract)' @('-m', 'pytest', 'tests/unit', 'tests/contract', '-q')
            Invoke-Step 'notebooks up to date' @('scripts/build_notebooks.py', '--check')
            Invoke-Step 'notebook code cells lint' @('scripts/build_notebooks.py', '--lint')
            Invoke-Step 'compatibility matrix up to date' @('scripts/render_matrix.py', '--check')
            Invoke-Step 'concept capability tables up to date' @('scripts/render_concepts.py', '--check')
            Invoke-Step 'README navigation blocks up to date' @('scripts/render_readme.py', '--check')
            Invoke-Step 'capability coverage' @('scripts/check_coverage.py', '--strict')
            Invoke-Step 'internal links' @('scripts/check_links.py')
            Write-Host ""
            Write-Host "All offline gates passed." -ForegroundColor Green
            Write-Host "Offline gates cannot tell you the notebooks still work against the live service." -ForegroundColor Yellow
            Write-Host "For that, run: ./scripts/workshop.ps1 preflight" -ForegroundColor Yellow
        }
    }
}
finally {
    Pop-Location
}
