import argparse
import json
import sys
from dataclasses import asdict

from .kernel import DEFAULT_AXIOMS, verify_paths
from .models import Finding, Policy, RuleId, Severity
from .sarif import to_sarif
from .static_scan import scan_paths


def _annotation(f: Finding) -> str:
    def escape(value: str) -> str:
        return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    path = escape(f.path).replace(",", "%2C").replace(":", "%3A")
    level = "notice" if f.severity == Severity.INFO else f.severity
    return f"::{level} file={path},line={f.line},col={f.column}::{escape(f.message)}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lean-audit")
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan")
    verify = commands.add_parser("verify")
    for command in (scan, verify):
        command.add_argument("paths", nargs="+")
        command.add_argument("--format", choices=["text", "json", "sarif"], default="text")
        command.add_argument("--fail-on", choices=["error", "warning"], default="error")
        command.add_argument("--github-annotations", action="store_true")
    scan.add_argument("--disable", action="append", choices=list(RuleId), default=[])
    verify.add_argument("--spec")
    verify.add_argument("--allowed-axioms", default=",".join(sorted(DEFAULT_AXIOMS)))
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            allowed = frozenset(a.strip() for a in args.allowed_axioms.split(",") if a.strip())
            report = verify_paths(args.paths, args.spec, allowed)
        else:
            policy = Policy(Severity(args.fail_on), frozenset(map(RuleId, args.disable)))
            report = scan_paths(args.paths, policy)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    if args.github_annotations:
        for f in report.findings:
            print(_annotation(f), file=sys.stderr)
    if args.format == "text":
        for f in report.findings:
            print(
                f"{f.path}:{f.line}:{f.column}: {f.severity} [{f.rule_id}] {f.message}"
            )
        print(f"{report.scanned_files} files, {len(report.findings)} findings")
    else:
        data = to_sarif(report) if args.format == "sarif" else asdict(report)
        print(json.dumps(data, ensure_ascii=False))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
