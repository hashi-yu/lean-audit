import json
import subprocess
from pathlib import Path

import pytest

from lean_audit.models import RuleId

FIXTURES = Path(__file__).parent / "fixtures"


def run(*args):
    return subprocess.run(
        ["lean-audit", "scan", *args], check=False, capture_output=True, text=True
    )


def test_text_and_policy():
    assert run(FIXTURES / "clean.lean").returncode == 0
    runtime = FIXTURES / "runtime.lean"
    assert run(runtime).returncode == 0
    assert run(runtime, "--fail-on", "warning").returncode == 1
    result = run(FIXTURES / "gaps.lean")
    assert result.returncode == 1
    assert "gaps.lean:1:22: error [SORRY]" in result.stdout


@pytest.mark.parametrize(
    "args",
    [
        [],
        [FIXTURES / "missing.lean"],
        [__file__],
        [FIXTURES, "--disable", "BAD"],
        [FIXTURES, "--format", "bad"],
        [FIXTURES, "--fail-on", "info"],
    ],
)
def test_invalid_input(args):
    result = run(*args)
    assert result.returncode == 2
    assert result.stderr and not result.stdout


def test_json():
    result = run(
        FIXTURES / "gaps.lean",
        "--format",
        "json",
        "--disable",
        "SORRY",
        "--disable",
        "ADMIT",
    )
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert report["scanned_files"] == 1 and not report["passed"]
    assert report["duration_ms"] >= 0
    (finding,) = report["findings"]
    assert finding["rule_id"] == "CUSTOM_AXIOM"


def test_sarif(tmp_path):
    path = tmp_path / "a #π.lean"
    path.write_text("α sorry")
    result = run(path, "--format", "sarif")
    assert result.returncode == 1
    log = json.loads(result.stdout)
    assert log["version"] == "2.1.0"
    assert "sarif-2.1.0" in log["$schema"]
    (sarif_run,) = log["runs"]
    driver = sarif_run["tool"]["driver"]
    assert driver["name"] == "lean-audit"
    assert {rule["id"] for rule in driver["rules"]} == set(RuleId)
    (alert,) = sarif_run["results"]
    assert (alert["ruleId"], alert["level"]) == ("SORRY", "error")
    assert alert["message"]["text"]
    location = alert["locations"][0]["physicalLocation"]
    assert location["artifactLocation"]["uri"] == path.as_uri()
    assert location["region"] == {
        "startLine": 1,
        "startColumn": 3,
        "snippet": {"text": "α sorry"},
    }
