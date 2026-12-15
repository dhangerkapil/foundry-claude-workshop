"""Run the T17 live probes (p15, p16, p17) in one interpreter.

On a CPU-starved host, importing ``anthropic`` and ``agent_framework`` can
take tens of minutes per process, so the probes share one import. Each probe
still writes its own receipt under ``.artifacts/t17/``. Usage::

    .venv\\Scripts\\python.exe -u scripts/probes/run_t17_probes.py [role] [p15 p16 p17]
"""

from __future__ import annotations

import faulthandler
import runpy
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBES = {
    "p15": "p15_agent_framework_claude.py",
    "p16": "p16_aml_workflow_claude.py",
    "p17": "p17_harness_research_claude.py",
}


def main() -> int:
    role = sys.argv[1] if len(sys.argv) > 1 else "small"
    chosen = sys.argv[2:] or list(PROBES)
    faulthandler.dump_traceback_later(900, repeat=True)
    started = time.perf_counter()
    sys.path.insert(0, str(HERE.parents[1] / "src"))
    import agent_framework.foundry  # noqa: F401 - warm the shared import once

    print(f"imports ready after {time.perf_counter() - started:.0f}s", flush=True)
    failures = 0
    for key in chosen:
        print(f"=== {key} ===", flush=True)
        sys.argv = [PROBES[key], role]
        try:
            runpy.run_path(str(HERE / PROBES[key]), run_name="__main__")
        except Exception:  # noqa: BLE001 - report and continue with the next probe
            traceback.print_exc()
            failures += 1
    print(f"failures={failures}", flush=True)
    return failures


if __name__ == "__main__":
    raise SystemExit(main())
