# Reproduce the workshop behind a package mirror

The authoritative dependency graph is the root `uv.lock`. These exports contain
exact versions, environment markers and SHA-256 hashes, without a package index
or local project path:

- `core.txt`: runtime dependencies only.
- `workshop.txt`: every lab extra and the development dependency group. The red
  team dependencies are omitted automatically on Python 3.14.
- `governance.txt`: the isolated governance project, installed only in its own
  environment.

Use Python 3.13 for the complete workshop. Create and activate a fresh `.venv`, set
your organization's pip index in its normal configuration, then run:

```bash
python -m pip install --require-hashes -r requirements/workshop.txt
python -S scripts/check_pth.py --venv .venv
python -m pip install --no-deps -e .
python -S scripts/check_pth.py --venv .venv
```

The editable install adds only this checkout. Run the `-S` hook check before
invoking Python again after each install. Never remove `--require-hashes`
to work around a mirror that lacks a locked artifact: ask the mirror owner to
make that artifact available or use the configured upstream route. A hash
checks artifact identity; it does not establish that a package is trustworthy.

Maintainers regenerate all three files with uv 0.13.13 (enforced by both projects):

```bash
uv export --locked --no-dev --no-emit-project --no-header --no-annotate --output-file requirements/core.txt
uv export --locked --all-extras --no-emit-project --no-header --no-annotate --output-file requirements/workshop.txt
uv export --locked --project governance --no-dev --no-emit-project --no-header --no-annotate --output-file requirements/governance.txt
```

Review the lock and exports together. CI checks that these files match the lock,
audits the workshop export using the OSV advisory service, and checks installed
`.pth` files against the explicit allow-list before importing installed code.
See [the toolchain notes](../docs/toolchain.md) for the bootstrap cutoff and
validation evidence. Governance tools have a separate [project](../governance/README.md).
