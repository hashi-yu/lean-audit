from dataclasses import dataclass
from enum import StrEnum


class RuleId(StrEnum):
    DISALLOWED_AXIOM = "DISALLOWED_AXIOM"
    SPEC_DRIFT = "SPEC_DRIFT"
    SORRY = "SORRY"
    ADMIT = "ADMIT"
    CUSTOM_AXIOM = "CUSTOM_AXIOM"
    UNSAFE_DECL = "UNSAFE_DECL"
    IMPLEMENTED_BY = "IMPLEMENTED_BY"
    EXTERN_ATTR = "EXTERN_ATTR"
    NATIVE_DECIDE = "NATIVE_DECIDE"
    OPTION_BYPASS = "OPTION_BYPASS"


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class RuleSpec:
    severity: Severity
    description: str
    help_uri: str


REFERENCE = "https://lean-lang.org/doc/reference/latest/"
RULES = {
    RuleId.DISALLOWED_AXIOM: RuleSpec(
        Severity.ERROR, "Declaration depends on an unapproved axiom", REFERENCE
    ),
    RuleId.SPEC_DRIFT: RuleSpec(
        Severity.ERROR, "Required theorem is missing or has a changed type", REFERENCE
    ),
    RuleId.SORRY: RuleSpec(
        Severity.ERROR, "sorry leaves a proof gap", REFERENCE + "Terms/"
    ),
    RuleId.ADMIT: RuleSpec(
        Severity.ERROR, "admit leaves a proof gap", REFERENCE + "Tactic-Proofs/"
    ),
    RuleId.CUSTOM_AXIOM: RuleSpec(
        Severity.ERROR,
        "An axiom adds an unproved assumption",
        REFERENCE + "Definitions/",
    ),
    RuleId.UNSAFE_DECL: RuleSpec(
        Severity.WARNING, "Review this unsafe declaration", REFERENCE + "Definitions/"
    ),
    RuleId.IMPLEMENTED_BY: RuleSpec(
        Severity.WARNING,
        "Compiled code uses a replacement implementation",
        REFERENCE + "Run-Time-Code/",
    ),
    RuleId.EXTERN_ATTR: RuleSpec(
        Severity.WARNING,
        "Review this external implementation",
        REFERENCE + "Run-Time-Code/",
    ),
    RuleId.NATIVE_DECIDE: RuleSpec(
        Severity.WARNING,
        "native_decide trusts Lean.ofReduceBool",
        REFERENCE + "Tactic-Proofs/",
    ),
    RuleId.OPTION_BYPASS: RuleSpec(
        Severity.ERROR,
        "Review this change to checking or resource limits",
        REFERENCE + "Interacting-with-Lean/",
    ),
}


@dataclass(frozen=True)
class Finding:
    rule_id: RuleId
    severity: Severity
    path: str
    line: int
    column: int
    snippet: str
    message: str


@dataclass(frozen=True)
class Policy:
    fail_on: Severity = Severity.ERROR
    disabled_rules: frozenset[RuleId] = frozenset()


@dataclass(frozen=True)
class AuditReport:
    scanned_files: int
    findings: tuple[Finding, ...]
    passed: bool
    duration_ms: float


@dataclass(frozen=True)
class Declaration:
    name: str
    theorem: bool
    signature: str
    axioms: list[str]
    line: int
    column: int
    path: str


@dataclass(frozen=True)
class KernelAuditReport(AuditReport):
    checked_theorems: int
