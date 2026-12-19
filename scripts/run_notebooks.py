"""Execute workshop notebooks and report what actually ran.

This is the validation gate for notebooks. A notebook that has never been
executed is not teaching material, it is an inference - and a workshop that hands
learners broken cells loses the room in the first ten minutes.

Executed notebooks are written to `.artifacts/executed/` rather than in place,
so committed notebooks stay free of outputs and execution counts. That keeps
diffs reviewable and stops a stale cached output from misleading a learner about
what the code currently does.

REJECTED: executing notebooks in place and committing the outputs, because the
outputs embed live account identifiers, request ids and costs, and because every
re-run then produces a large meaningless diff.

Usage::

    python scripts\\run_notebooks.py                      # all notebooks
    python scripts\\run_notebooks.py --match 02-messages  # a subset
    python scripts\\run_notebooks.py --timeout 300

A note on terminal noise, because it matters for a workshop audience. Jupyter's
kernel used to print, once per notebook, that it "is running over TCP without
encryption" and that traffic is "susceptible to eavesdropping". That describes
the loopback socket between this process and its own kernel - not the call to
Microsoft Foundry, which is TLS to `*.services.ai.azure.com`. It is suppressed
here because in a bank's room it reads as a data-protection finding and stops
the session.

What is NOT suppressed: on Windows you may still see native
`Assertion failed: Socket operation on non-socket (...signaler.cpp)` lines from
bundled libzmq during kernel teardown. That text is written by the C library
straight to stderr, so Python cannot filter it. It is harmless teardown noise
and does not affect results - if it appears, check the `[ ok ]` / `[fail]`
lines, which are the actual verdict.
"""

from __future__ import annotations

import argparse
import sys
import time
import warnings
from pathlib import Path

# pyzmq warns that Windows' Proactor loop lacks add_reader and that it is
# registering a selector thread instead. It then does exactly that and works.
# Printing it once per notebook obscures the run's real output.
warnings.filterwarnings(
    "ignore",
    message=r".*Proactor event loop does not implement add_reader.*",
    category=RuntimeWarning,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / ".artifacts" / "executed"

# Notebooks that must never run unattended: they cost real money at scale, need
# a resource this repo does not create, or deliberately block on human input.
SKIP_UNATTENDED = {
    # populated as such notebooks are added; kept explicit rather than inferred
}


def discover(match: str | None) -> list[Path]:
    found = sorted(
        p for p in REPO_ROOT.rglob("*.ipynb")
        if ".artifacts" not in p.parts
        and ".venv" not in p.parts
        and ".ipynb_checkpoints" not in p.parts
    )
    if match:
        found = [p for p in found if match in str(p.relative_to(REPO_ROOT))]
    return found


def run_one(path: Path, timeout: int, startup_timeout: int = 60) -> tuple[bool, str, float]:
    if isinstance(startup_timeout, bool) or not isinstance(startup_timeout, int) or not 1 <= startup_timeout <= 600:
        raise ValueError("startup_timeout must be an integer from 1 to 600 seconds")
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError

    nb = nbformat.read(path, as_version=4)
    client = NotebookClient(
        nb,
        timeout=timeout,
        startup_timeout=startup_timeout,
        kernel_name="python3",
        # Run with the repo root as cwd so the notebooks' repo-root discovery
        # loop and every relative data path behave the same as for a learner.
        resources={"metadata": {"path": str(REPO_ROOT)}},
        allow_errors=False,
        # Silence the kernel's own startup chatter. Without this, every
        # notebook prints "Kernel is running over TCP without encryption ...
        # susceptible to eavesdropping", which refers to the local loopback
        # connection between this process and its kernel, NOT to the Foundry
        # call. In a workshop that wording reliably derails the session, and
        # the real per-notebook [ ok ] lines get buried in the noise.
        extra_arguments=["--log-level=ERROR"],
    )
    started = time.perf_counter()
    try:
        client.execute()
    except CellExecutionError as exc:
        return False, _first_error(str(exc)), time.perf_counter() - started
    except Exception as exc:  # noqa: BLE001 - report, do not mask
        return False, f"{type(exc).__name__}: {exc}", time.perf_counter() - started
    finally:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        target = OUT_DIR / path.relative_to(REPO_ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        nbformat.write(nb, target)
    return True, "", time.perf_counter() - started


def _first_error(blob: str) -> str:
    """Pull the useful line out of nbclient's very long traceback dump."""
    for line in reversed(blob.splitlines()):
        line = line.strip()
        if line and not line.startswith(("-", "~", "^")) and "Traceback" not in line:
            return line[:220]
    return blob[:220]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--match", help="substring filter on the notebook path")
    ap.add_argument("--timeout", type=int, default=600,
                    help="per-cell timeout in seconds")
    ap.add_argument("--startup-timeout", type=int, default=60,
                    help="kernel startup timeout in seconds (1-600; default 60)")
    args = ap.parse_args(argv)
    if not 1 <= args.startup_timeout <= 600:
        ap.error("--startup-timeout must be an integer from 1 to 600 seconds")

    notebooks = discover(args.match)
    if not notebooks:
        print("no notebooks found")
        return 1

    print(f"executing {len(notebooks)} notebook(s) with cwd={REPO_ROOT}\n", flush=True)
    # Overwrite the in-progress line only on a real terminal. When output is
    # piped to a file or captured by CI, a carriage return does not erase
    # anything, so the "[ .. ]" line would be left stranded in every log.
    interactive = sys.stdout.isatty()
    failures: list[tuple[Path, str]] = []
    for index, path in enumerate(notebooks, 1):
        rel = path.relative_to(REPO_ROOT)
        if str(rel) in SKIP_UNATTENDED:
            print(f"[skip] {rel}", flush=True)
            continue
        # Announce before running, not after. A live notebook can take 40s;
        # without this the terminal looks hung and there is no way to tell
        # which notebook is slow or which one wedged.
        counter = f"{index}/{len(notebooks)}"
        if interactive:
            print(f"[ .. ] {counter} {rel}", end="", flush=True)
        ok, err, secs = run_one(path, args.timeout, args.startup_timeout)
        if interactive:
            print("\r\033[K", end="")
        if ok:
            print(f"[ ok ] {counter} {rel}  ({secs:.1f}s)", flush=True)
        else:
            print(f"[fail] {counter} {rel}  ({secs:.1f}s)", flush=True)
            print(f"       {err}", flush=True)
            failures.append((rel, err))

    print()
    if failures:
        print(f"{len(failures)} of {len(notebooks)} notebook(s) FAILED:")
        for rel, err in failures:
            print(f"  {rel}\n    {err}")
        return 1
    print(f"all {len(notebooks)} notebook(s) executed cleanly")
    print(f"outputs written to {OUT_DIR.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
