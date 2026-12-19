"""Keep each probe's environment attached to its own dated evidence."""

from scripts.render_matrix import render


def test_live_environments_are_dated_and_not_shared_between_observations():
    observations = [
        ("alpha", "2026-08-30", "deployment-a, SDK 1.0.0"),
        ("beta", "2026-12-15", "deployment-b, SDK 2.20.0"),
    ]
    rows = [
        {
            "capability": name,
            "scope": "claude-model-api",
            "status": {"hosted_on_azure": "native", "hosted_on_anthropic": "native"},
            "live_verified": when,
            "last_verified": "2026-12-16",
            "live_evidence": f"Recorded response for {name}.",
            "live_deployments": environment,
        }
        for name, when, environment in observations
    ]
    text = render({"capabilities": list(reversed(rows))})
    live = text.split("## What we actually observed against a live endpoint", 1)[1]
    preamble, alpha, beta = live.split("### ", 2)
    assert "deployment-a" not in preamble and "deployment-b" not in preamble
    for section, (name, when, environment) in zip((alpha, beta), observations, strict=True):
        assert section.startswith(f"`{name}`")
        assert f"*Observed {when}.* Recorded response for {name}." in section
        assert f"Historical probe environment ({when}): {environment}." in section
        assert "Historical probe environment (2026-12-16)" not in section
    assert "deployment-b" not in alpha
    assert "deployment-a" not in beta
