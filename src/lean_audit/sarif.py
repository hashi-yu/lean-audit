from pathlib import Path
from urllib.parse import quote

from .models import RULES, AuditReport, Severity


def _level(severity: Severity) -> str:
    return "note" if severity == Severity.INFO else severity.value


def _uri(path: str) -> str:
    file = Path(path)
    return file.as_uri() if file.is_absolute() else quote(file.as_posix())


def to_sarif(report: AuditReport) -> dict:
    rules = [
        {
            "id": rule,
            "shortDescription": {"text": spec.description},
            "helpUri": spec.help_uri,
            "defaultConfiguration": {"level": _level(spec.severity)},
        }
        for rule, spec in RULES.items()
    ]
    results = []
    for finding in report.findings:
        location = {
            "artifactLocation": {"uri": _uri(finding.path)},
            "region": {
                "startLine": finding.line,
                "startColumn": finding.column,
                "snippet": {"text": finding.snippet},
            },
        }
        results.append(
            {
                "ruleId": finding.rule_id,
                "level": _level(finding.severity),
                "message": {"text": finding.message},
                "locations": [{"physicalLocation": location}],
            }
        )
    run = {
        "tool": {"driver": {"name": "lean-audit", "rules": rules}},
        "columnKind": "unicodeCodePoints",
        "results": results,
    }
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [run],
    }
