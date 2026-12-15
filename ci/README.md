# CI and dependency checks

[Validate](../.github/workflows/validate.yml) installs the committed lock on
Ubuntu with Python 3.11, 3.13 and 3.14. The development dependency group and all
workshop extras are included; the red-team extra's Python marker excludes it
on 3.14. Existing lint, tests, generated-content checks, links and notebook
execution-evidence checks remain in place. An absent execution artifact is a
reported skip, not evidence of a live notebook run.

The audit job regenerates `requirements/core.txt`, `requirements/workshop.txt`
and `requirements/governance.txt`, then fails on export drift. It queries OSV
for both workshop and governance dependencies from those hashed exports.
Governance packages are not installed into the root environment. The
[mirror instructions](../requirements/README.md) describe the exports.

Windows and macOS smoke jobs require binary wheels for every workshop extra
except `redteam`, which has source-only dependencies. The editable checkout is
also excluded from that wheel-availability check. Ubuntu still installs and
tests the complete dependency set on Python 3.11 and 3.13.

## Startup hooks

Every Python workflow sets `PYTHONNOUSERSITE=1` and checks installed `.pth`
startup hooks before importing installed code:

```bash
python -S scripts/check_pth.py --venv .venv
```

The `-S` flag prevents Python from executing those hooks before inspection.
The checker rejects unknown filenames, symlinks and changed content under a
known filename. The editable project hook must contain only this checkout's
`src` path. An optional final newline and platform newline conventions do not
change the meaning of a reviewed hook.

When a dependency update adds a legitimate hook, inspect the locked wheel and
its contents before changing the explicit allow-list in
[check_pth.py](../scripts/check_pth.py). Never add a filename wildcard or accept
an unexpected executable line merely to make a check pass.

## Credentials and action pins

The Python workflows default to `contents: read`, and checkout does not retain
its token. The source-watch job additionally needs `issues: write` to maintain
its report. Only the Python `live-smoke` job requests `id-token: write`. It runs
on `main`, uses the `live-smoke` environment and checks startup hooks before
Azure sign-in. The environment was configured and read back from GitHub on
2026-12-14 with a custom deployment branch policy allowing only `main`.

All action references in these Python workflows are full commit SHAs. These
upstream tags were resolved on 2026-12-14; Dependabot proposes subsequent
updates with a seven-day cooldown.

| Action | Upstream tag | Commit |
|---|---|---|
| actions/checkout | v5 | `fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09` |
| actions/setup-python | v6 | `ece7cb06caefa5fff74198d8649806c4678c61a1` |
| astral-sh/setup-uv | v7 | `94527f2e458b27549849d47d273a16bec83a01e9` |
| azure/login | v2 | `8216e11d8cd9b42fe925c852af8e76311ff067ac` |
| actions/github-script | v7 | `f28e40c7f34bde8b3046d885e986cb6290c5673b` |
| lycheeverse/lychee-action | v2.9.0 | `e7477775783ea5526144ba13e8db5eec57747ce8` |

## Validation scope

On 2026-12-14, ten targeted startup-hook and CI security tests passed, as did
lint for the checker and those tests. The initial local environment contained
three approved hooks. This checks the guard and workflow policy; final locked
installation and advisory results belong in the [toolchain evidence](../docs/toolchain.md).

The local Docker daemon was unavailable, so no devcontainer build is claimed.
The devcontainer feature options were checked against upstream metadata,
including Azure CLI's `installBicep` and the Azure Developer CLI feature's
published major version `0`. GitHub-hosted OS smoke jobs are configured but
remain unverified until run. Live-smoke credentials and model configuration
were absent from the repository secrets at this check, so no live Azure test
is claimed.
