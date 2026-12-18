from pathlib import Path

import pytest

from lean_audit.models import Policy, RuleId, Severity
from lean_audit.static_scan import scan_paths, scan_source

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    ("file", "rules"),
    [
        ("gaps", ["SORRY", "ADMIT", "CUSTOM_AXIOM"]),
        ("runtime", ["UNSAFE_DECL", "IMPLEMENTED_BY", "EXTERN_ATTR", "NATIVE_DECIDE"]),
        ("options", ["OPTION_BYPASS"] * 4),
        ("clean", []),
    ],
)
def test_fixtures(file, rules):
    report = scan_paths([FIXTURES / f"{file}.lean"])
    assert [f.rule_id for f in report.findings] == rules
    assert report.passed == (file in {"clean", "runtime"})


def test_locations_and_multiline_comments():
    source = '/- outer\n/- admit -/ -/\nα "sorry" sorry -- admit'
    (finding,) = scan_source(source, "π.lean")
    assert finding.path == "π.lean"
    assert (finding.line, finding.column) == (3, 11)
    assert finding.snippet == source.splitlines()[2]


def test_multiline_attributes_and_modifiers():
    code = '@[inline, /- sorry -/\n extern "sorry"] unsafe /- hidden -/ def f := 0'
    assert [f.rule_id for f in scan_source(code)] == ["EXTERN_ATTR", "UNSAFE_DECL"]


@pytest.mark.parametrize(
    "code",
    [
        "foo.sorry sorryAx sorry? sorry! foo_admit admit' native_decide_more",
        "unsafe (fun x => x)",
        "extern implemented_by",
        "/- sorry /- -/ admit",
        '"sorry -- admit',
        "def quoteChar := '\"' -- sorry",
        "set_option maxHeartbeats 010",
        "set_option linter.unusedVariables false",
    ],
)
def test_no_matches(code):
    assert not scan_source(code)


def test_recursive_scan_with_overlapping_paths(tmp_path):
    child = tmp_path / "child"
    child.mkdir()
    (child / "test.lean").write_text("sorry\nadmit\nnative_decide")
    (child / "ignored.txt").write_text("sorry")
    policy = Policy(Severity.WARNING, frozenset({RuleId.SORRY, RuleId.ADMIT}))
    report = scan_paths([tmp_path, child], policy)
    assert report.scanned_files == 1
    assert [f.rule_id for f in report.findings] == ["NATIVE_DECIDE"]
    assert not report.passed
