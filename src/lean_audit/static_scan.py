import os
import re
from bisect import bisect_right
from collections.abc import Iterable, Iterator
from pathlib import Path
from time import perf_counter

from .lexer import mask_literals
from .models import RULES, AuditReport, Finding, Policy, RuleId, Severity

_DEFAULT_POLICY = Policy()
_IDENTIFIER = r"[\w'!?₀-₉]"
_KEYWORDS = {
    "sorry": RuleId.SORRY,
    "admit": RuleId.ADMIT,
    "native_decide": RuleId.NATIVE_DECIDE,
    "axiom": RuleId.CUSTOM_AXIOM,
    "unsafe": RuleId.UNSAFE_DECL,
    "set_option": RuleId.OPTION_BYPASS,
}
_TOKEN = re.compile(
    rf"(?<!{_IDENTIFIER})(?<!\.)(?:{'|'.join(_KEYWORDS)})(?!{_IDENTIFIER}|\.\w)"
)
_DECL = re.compile(
    r"\s+(?:(?:private|protected|noncomputable|partial|public|meta)\s+)*"
    r"(?:def|theorem|abbrev|opaque|instance|inductive|structure|class|axiom|example|initialize|builtin_initialize)\b"
)
_OPTION = re.compile(
    r"\s+(?:maxRecDepth\s+\d+|maxHeartbeats\s+0|sorryAsError\s+false|debug\.skipKernelTC\s+true)\b"
)
_ATTRIBUTES = {"implemented_by": RuleId.IMPLEMENTED_BY, "extern": RuleId.EXTERN_ATTR}
_ATTRIBUTE = re.compile(r"(?:^|,)\s*(?:(?:local|scoped)\s+)?(implemented_by|extern)\b")


def _matches(code: str) -> Iterator[tuple[int, RuleId]]:
    for match in _TOKEN.finditer(code):
        word = match[0]
        if word == "unsafe" and not _DECL.match(code, match.end()):
            continue
        if word == "set_option" and not _OPTION.match(code, match.end()):
            continue
        yield match.start(), _KEYWORDS[word]

    for group in re.finditer(r"@\[([^\]]*)\]", code):
        for attr in _ATTRIBUTE.finditer(group[1]):
            yield group.start(1) + attr.start(1), _ATTRIBUTES[attr[1]]


def scan_source(
    source: str, path: str = "<input>", policy: Policy = _DEFAULT_POLICY
) -> tuple[Finding, ...]:
    matches = sorted(_matches(mask_literals(source)))
    if not matches:
        return ()
    starts = [0, *(m.end() for m in re.finditer("\n", source))]
    lines = source.split("\n")
    findings = []
    for offset, rule in matches:
        if rule in policy.disabled_rules:
            continue
        spec = RULES[rule]
        line = bisect_right(starts, offset)
        findings.append(
            Finding(
                rule,
                spec.severity,
                str(path),
                line,
                offset - starts[line - 1] + 1,
                lines[line - 1],
                spec.description,
            )
        )
    return tuple(findings)


def _raise(error: OSError) -> None:
    raise error


def _files(path: Path) -> Iterator[Path]:
    if path.is_dir():
        for root, _, names in os.walk(path, onerror=_raise):
            for name in names:
                if name.endswith(".lean"):
                    yield Path(root) / name
    elif path.is_file() and path.suffix == ".lean":
        yield path
    else:
        raise ValueError(f"expected an existing .lean file or directory: {path}")


def scan_paths(
    paths: Iterable[str | Path], policy: Policy = _DEFAULT_POLICY
) -> AuditReport:
    start = perf_counter()
    files = sorted({file for path in paths for file in _files(Path(path))})
    findings = tuple(
        finding
        for file in files
        for finding in scan_source(file.read_text(encoding="utf-8"), str(file), policy)
    )
    levels = (Severity.INFO, Severity.WARNING, Severity.ERROR)
    failing = levels[levels.index(policy.fail_on) :]
    passed = all(f.severity not in failing for f in findings)
    return AuditReport(len(files), findings, passed, (perf_counter() - start) * 1000)
