import argparse
import json
from dataclasses import asdict

from .models import Policy, RuleId, Severity
from .sarif import to_sarif
from .static_scan import scan_paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lean-audit")
    scan = parser.add_subparsers(required=True).add_parser("scan")
    scan.add_argument("paths", nargs="+")
    scan.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    scan.add_argument("--fail-on", choices=["error", "warning"], default="error")
    scan.add_argument("--disable", action="append", choices=list(RuleId), default=[])
    args = parser.parse_args(argv)
    policy = Policy(Severity(args.fail_on), frozenset(map(RuleId, args.disable)))
    try:
        report = scan_paths(args.paths, policy)
    except (OSError, ValueError) as error:
        parser.error(str(error))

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
