# lean-audit

Find proof gaps and review trust assumptions in Lean 4 source before building a project.
The scanner runs on Python 3.11+ with no runtime dependencies. It reads UTF-8 source
without invoking Lean, Lake, or project code.

## Scan a project

Install from this checkout in a virtual environment.

```sh
python -m pip install .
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
