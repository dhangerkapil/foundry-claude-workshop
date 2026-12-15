# Governance lab environment

ASSERT's analysis dependencies and Agent Control Specification (ACS) use OpenAI
2.x. The main workshop uses OpenAI 3.x through Microsoft Foundry, so this folder
is a separate uv project with its own lock and virtual environment. Do not add
these packages to the root environment.

Use Python 3.13 in the Linux x86_64 workshop devcontainer:

```bash
uv sync --locked --project governance --python 3.13
python -S scripts/check_pth.py --venv governance/.venv
uv run --locked --project governance python -c "import importlib.metadata as m; print(m.version('assert-ai')); print(m.version('agent-control-specification'))"
```

ACS only publishes a Linux x86_64 wheel. Its dependency marker deliberately
omits it on Windows, macOS and Linux ARM64; the ACS exercise must run in the
Linux x86_64 devcontainer. ASSERT may be used on the other supported platforms.
Python 3.14 is outside this isolated project's supported range.

Run governance examples through `uv run --project governance` so the root
workshop environment is not accidentally used. Upgrade this project's lock
separately, then audit it before running any governance exercise. The same
known-bad version constraints and fixed bootstrap cutoff apply to both projects.

## Notebook 57: payment controls with ACS

`payment_controls/` holds the ACS manifest, the Rego bundle and
`run_acs.py`, which notebook 57 calls to evaluate its case table. The native
ACS runtime evaluates Rego by running the Open Policy Agent `opa` executable,
so install it as well (on `PATH`, or named by `ACS_OPA_PATH`). The reference
validation used OPA 1.4.2 (`opa_linux_amd64_static`). Without a usable `opa`
the ACS runtime denies every call with `runtime_error:policy_invocation_failed`;
`run_acs.py` exits 3 when no executable is found, and the notebook helper
reports any `runtime_error:` result as `skipped` (engine unavailable), never as
a policy verdict.

On Windows, the notebook runs ACS through WSL (Ubuntu x86_64). A working
reference setup, run inside WSL:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.fsiws-governance-venv"
uv sync --locked --project governance --python 3.13
opa version
```

Then set `FSIWS_GOVERNANCE_PYTHON='$HOME/.fsiws-governance-venv/bin/python'`
in the Windows environment that starts the notebook kernel. If WSL is not
available, notebook 57 says so and falls back to its Python reference
evaluator; that result is labelled as a fallback, not as an ACS result.
