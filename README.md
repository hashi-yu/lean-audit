# lean-audit

Find proof gaps and review trust assumptions in Lean 4 source before building a project.
The scanner runs on Python 3.11+ with no runtime dependencies. It reads UTF-8 source
without invoking Lean, Lake, or project code.

## Scan a project

Install from this checkout in a virtual environment.

```sh
python -m pip install -e .
lean-audit scan MyProject.lean MyProject
lean-audit scan MyProject --format json --fail-on warning
lean-audit scan MyProject --format sarif --disable UNSAFE_DECL --disable EXTERN_ATTR > audit.sarif
```

Directories include every nested `.lean` file, including tests and vendored
packages. Choose source directories explicitly to narrow the scan. An empty
directory passes with zero files scanned.

Exit code 0 means the scan passed. Code 1 means a finding reached the threshold
(default `error`). Code 2 indicates invalid arguments, paths, or unreadable input.
Use `--fail-on warning` to fail on warnings too. Repeat `--disable RULE_ID`
to omit specific rules from both output and the pass decision.

| Rule ID | Level | What to review |
| --- | --- | --- |
| SORRY | error | A proof or term left as `sorry` |
| ADMIT | error | An admitted proof |
| CUSTOM_AXIOM | error | A new assumption introduced with `axiom` |
| UNSAFE_DECL | warning | An unsafe declaration |
| IMPLEMENTED_BY | warning | An alternative compiled implementation |
| EXTERN_ATTR | warning | An external implementation |
| NATIVE_DECIDE | warning | A proof relying on `Lean.ofReduceBool` |
| OPTION_BYPASS | error | Numeric `maxRecDepth`, `maxHeartbeats 0`, `sorryAsError false`, or `debug.skipKernelTC true` |

The option rule conservatively flags any explicit numeric recursion depth,
including ordinary finite increases. A finding can be intentional. Inspect its
context before deciding whether to change the source.

JSON includes `scanned_files`, `findings`, `passed`, and `duration_ms`. SARIF
2.1.0 includes rule descriptions, locations, and source snippets. Both use
one-based lines and Unicode code point columns.

## Limits

The scanner skips comments (including nested block comments), quoted identifiers
and strings. It treats interpolated strings as text. It can flag quoted syntax or
test examples and miss macros, nested attribute arguments, and imported axioms.
A passing scan cannot establish proof soundness. Build with Lean and inspect
`#print axioms` for the theorems you rely on.

## Development

Run `uv run pytest` for the tests and `uv build` to create distributions locally.

## Verify compiled theorems

Use Lean 4.30 or later. Install the checkout in editable mode so the CLI can
find `lean/LeanAuditKernel.lean`. Release wheels bundle the collector.

```sh
lean -o Proof.olean Proof.lean
lean-audit verify Proof.olean
lean-audit verify Proof.lean --spec Spec.lean --format json
lake build
lake env lean-audit verify .lake/build/lib/lean/MyProject/Proof.olean
```

Run from the project root. Build imports first. For Lake projects, use
`lake env` to supply dependencies through `LEAN_PATH`. A source file is compiled
into a temporary directory. A directory selects nested `.lean` files.
An explicit `.olean` is read as built, even if its source changed.

**Only verify trusted code in a suitable isolated environment.** Lean compilation
and module initialization can execute code. Use `scan` for untrusted changes.

For each theorem and axiom in the selected modules, the collector asks
`Lean.collectAxioms` for transitive dependencies. Each unapproved axiom is
a `DISALLOWED_AXIOM` error. The default allowlist contains `propext`,
`Classical.choice`, and `Quot.sound`. Replace it with a comma-separated list
via `--allowed-axioms`. Use `--allowed-axioms ''` to allow none.
This catches `sorryAx`, custom axioms, and compiler trust assumptions, including
generated `native_decide` axioms. JSON also reports `checked_theorems`.

With `--spec`, each reference theorem must appear under its fully qualified
name with the same elaborated type. Binder names, universe parameter names,
and metadata are ignored. Missing, renamed, and altered statements produce
`SPEC_DRIFT` errors. Extra theorems are allowed. Reference proofs may use
`sorry`. This structural check can flag definitionally equal terms and cannot
detect changes to the bodies of definitions referenced by name. Keep shared
definitions and the reference file under independent control.

## GitHub Action

Check out your repository first. For `verify`, install Lean and build dependencies
before running the action. Supply one path per line.

```yaml
- uses: actions/checkout@v4
- uses: hashi-yu/lean-audit@main
  id: audit
  with:
    mode: scan
    paths: |
      MyProject
      MyProject.lean
    format: sarif
    fail-on: warning
```

The action emits workflow annotations. Choose `text` (default), `json`, or
`sarif`. SARIF reports are uploaded as artifacts and exposed through
`steps.audit.outputs.sarif-path`, including when findings fail the step.
In `verify` mode, `spec` and `allowed-axioms` match the CLI options.
Both verification rules are errors.

CI runs pytest on Lean 4.30.0 and 4.37.1. Local kernel tests skip if Lean
is absent. Tags matching `v*` trigger publication. Set the package version
before tagging and configure a PyPI Trusted Publisher for `release.yml`
and the `pypi` environment.
