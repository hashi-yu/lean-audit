import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from lean_audit.kernel import verify_paths

pytestmark = pytest.mark.skipif(not shutil.which("lean"), reason="needs Lean")


def build(name, source):
    Path(f"{name}.lean").write_text(source)
    subprocess.run(["lean", "-o", f"{name}.olean", f"{name}.lean"], check=True)
    return f"{name}.olean"


@pytest.fixture(autouse=True)
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LEAN_PATH", os.getcwd())


def test_clean():
    path = build("Clean", "theorem clean (p q : Prop) (h : p ↔ q) : p = q := propext h")
    report = verify_paths([path])
    assert report.passed and report.checked_theorems == 1
    assert not verify_paths([path], allowed_axioms=frozenset()).passed


def test_sorry():
    path = build("Gap", "theorem gap : False := by sorry\ntheorem indirect : False := gap")
    report = verify_paths([path])
    assert not report.passed
    for name in ("gap", "indirect"):
        assert any(f.snippet == name and "sorryAx" in f.message for f in report.findings)


def test_imported_axiom():
    helper = build("Helper", "axiom forged : False\ntheorem helper : False := forged")
    path = build("Proof", "import Helper\ntheorem unsound : False := helper")
    assert not verify_paths([helper]).passed
    result = subprocess.run(
        ["lean-audit", "verify", path, "--format", "json", "--github-annotations"],
        capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert "::error file=Proof.olean,line=2" in result.stderr
    assert "forged" in json.loads(result.stdout)["findings"][0]["message"]


def test_native_decide():
    path = build("Native", "theorem nativeProof : 2 + 2 = 4 := by native_decide")
    report = verify_paths([path])
    assert not report.passed
    assert any(
        f.snippet == "nativeProof" and any(
            name in f.message for name in ("Lean.ofReduceBool", "Lean.trustCompiler", "native_decide")
        ) for f in report.findings
    )
