from .models import Declaration, Finding, RuleId, Severity


def compare_spec(spec: list[Declaration], proofs: list[Declaration]) -> list[Finding]:
    required = [d for d in spec if d.theorem]
    if not required:
        raise ValueError("spec contains no theorems")
    actual = {}
    for d in proofs:
        if d.theorem:
            if d.name in actual:
                raise ValueError(f"ambiguous theorem: {d.name}")
            actual[d.name] = d
    findings = []
    for expected in required:
        proof = actual.get(expected.name)
        if proof and proof.signature == expected.signature:
            continue
        where = proof or expected
        reason = "changed statement" if proof else "missing theorem"
        findings.append(Finding(
            RuleId.SPEC_DRIFT, Severity.ERROR, where.path, where.line, where.column,
            where.name, f"{reason}: {expected.name}",
        ))
    return findings
