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
