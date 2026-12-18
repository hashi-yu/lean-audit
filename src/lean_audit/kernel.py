import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter

from .models import Declaration, Finding, KernelAuditReport, RuleId, Severity
from .spec_diff import compare_spec

DEFAULT_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})
_SCRIPT = Path(__file__).with_name("LeanAuditKernel.lean")
if not _SCRIPT.exists():
    _SCRIPT = Path(__file__).resolve().parents[2] / "lean" / _SCRIPT.name


def _lean(args: list[str], roots: list[Path], target_root: Path | None = None) -> str:
    search = list(map(str, roots))
    # Prefer Lake's compiled dependencies over source directories of the same name.
    if os.getenv("LEAN_PATH"):
        search.insert(0, os.environ["LEAN_PATH"])
    if target_root:
        search.insert(0, str(target_root))
    # On case-insensitive filesystems a local lean/ can shadow Lean.CoreM.
    if any((root / "Lean").is_dir() for root in roots):
        prefix = subprocess.run(["lean", "--print-prefix"], capture_output=True, text=True)
        if prefix.returncode:
            raise ValueError(prefix.stderr)
        search.insert(0, str(Path(prefix.stdout.strip()) / "lib" / "lean"))
    result = subprocess.run(
        ["lean", *args], capture_output=True, text=True,
        env={**os.environ, "LEAN_PATH": os.pathsep.join(search)},
    )
    if result.returncode:
        raise ValueError((result.stdout + result.stderr).strip() or "Lean failed")
    return result.stdout


def declarations(path: Path) -> list[Declaration]:
    if not path.is_file() or path.suffix not in (".lean", ".olean"):
        raise ValueError(f"expected an existing .lean or .olean file: {path}")
    file = path.resolve()
    root = file.parent
    for parent in file.parents:
        if parent.parts[-3:] == ("build", "lib", "lean") or (
            parent == Path.cwd() and file.suffix == ".olean"
            and all("." not in part for part in file.relative_to(parent).parts[:-1])
        ):
            root = parent
            break
    relative = file.relative_to(root)
    module = ".".join(relative.with_suffix("").parts)
    with TemporaryDirectory() as tmp:
        roots = list(dict.fromkeys([root, file.parent]))
        target = file
        if file.suffix == ".lean":
            target = Path(tmp) / relative.with_suffix(".olean")
            target.parent.mkdir(parents=True, exist_ok=True)
            _lean(["-R", str(root), "-o", str(target), str(file)], roots)
            root = Path(tmp)
        output = _lean(["--run", str(_SCRIPT), module, str(target)], roots, root)
    return [Declaration(path=str(path), **row) for row in json.loads(output)]


def verify_paths(
    paths: list[str], spec: str | None = None,
    allowed_axioms: frozenset[str] = DEFAULT_AXIOMS,
) -> KernelAuditReport:
    start = perf_counter()
    files = set()
    for path in map(Path, paths):
        if path.is_dir():
            files.update(path.rglob("*.lean"))
        else:
            files.add(path)
    if spec:
        files = {p for p in files if p.resolve() != Path(spec).resolve()}
    if not files:
        raise ValueError("no proof files")
    proofs = [d for file in sorted(files) for d in declarations(file)]
    findings = [
        Finding(
            RuleId.DISALLOWED_AXIOM, Severity.ERROR, d.path, d.line, d.column,
            d.name, f"{d.name} depends on disallowed axiom {axiom}",
        )
        for d in proofs for axiom in sorted(set(d.axioms) - allowed_axioms)
    ]
    if spec:
        findings.extend(compare_spec(declarations(Path(spec)), proofs))
    return KernelAuditReport(
        len(files), tuple(findings), not findings, (perf_counter() - start) * 1000,
        sum(d.theorem for d in proofs),
    )
