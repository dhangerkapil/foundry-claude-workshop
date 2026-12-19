"""Keep credential-bearing CI jobs isolated from ordinary validation."""

import json
import re
from pathlib import Path

import yaml

WORKFLOWS = Path(".github/workflows")
PYTHON_WORKFLOWS = ("validate.yml", "live-smoke.yml", "link-and-source-watch.yml")


def test_python_workflows_pin_every_action_and_do_not_persist_checkout_tokens() -> None:
    for filename in PYTHON_WORKFLOWS:
        workflow = yaml.safe_load((WORKFLOWS / filename).read_text(encoding="utf-8"))
        assert workflow["permissions"] == {"contents": "read"}
        for job in workflow["jobs"].values():
            for step in job["steps"]:
                if "uses" not in step:
                    continue
                assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", step["uses"]), filename
                if step["uses"].startswith("actions/checkout@"):
                    assert step["with"]["persist-credentials"] is False


def test_only_protected_live_smoke_python_job_requests_oidc() -> None:
    seen = []
    for filename in PYTHON_WORKFLOWS:
        workflow = yaml.safe_load((WORKFLOWS / filename).read_text(encoding="utf-8"))
        for name, job in workflow["jobs"].items():
            if job.get("permissions", {}).get("id-token") != "write":
                continue
            seen.append((filename, name))
            assert job["environment"] == "live-smoke"
            assert job["if"] == "github.ref == 'refs/heads/main'"
            steps = job["steps"]
            login = next(i for i, step in enumerate(steps) if step.get("uses", "").startswith("azure/login@"))
            guard = next(i for i, step in enumerate(steps) if "python -S scripts/check_pth.py" in step.get("run", ""))
            assert guard < login, "Startup hooks must be checked before Azure credentials exist"
    assert seen == [("live-smoke.yml", "live-smoke")]


def test_devcontainer_disables_user_startup_hooks() -> None:
    config = json.loads(Path(".devcontainer/devcontainer.json").read_text(encoding="utf-8"))
    assert config["containerEnv"]["PYTHONNOUSERSITE"] == "1"
    assert "python -S scripts/check_pth.py" in config["postCreateCommand"]
