from pathlib import Path
import shutil
import subprocess

import pytest

from lean_audit.kernel import verify_paths
from lean_audit.models import Declaration
from lean_audit.spec_diff import compare_spec


def test_missing_renamed_and_changed():
    def theorem(name, signature):
        return Declaration(name, True, signature, [], 1, 1, "Example.lean")

    spec = [theorem("x", "True"), theorem("y", "False"), theorem("z", "False")]
    proof = [theorem("newX", "True"), theorem("y", "True")]
    assert [f.message for f in compare_spec(spec, proof)] == [
        "missing theorem: x", "changed statement: y", "missing theorem: z",
    ]


@pytest.mark.skipif(not shutil.which("lean"), reason="needs Lean")
def test_compiled_statement_drift(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("Spec.lean").write_text(
        "theorem stable (n : Nat) : n = n := by sorry\n"
        "theorem required (n : Nat) : n = 0 := by sorry"
    )
    Path("Proof.lean").write_text(
        "theorem stable (k : Nat) : k = k := rfl\n"
        "theorem required (n : Nat) : n = n := rfl"
    )
    subprocess.run(["lean", "-o", "Proof.olean", "Proof.lean"], check=True)
    report = verify_paths(["Proof.olean"], "Spec.lean")
    assert not report.passed
    assert [f.message for f in report.findings] == ["changed statement: required"]
