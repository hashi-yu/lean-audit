import Lean.CoreM
import Lean.DeclarationRange
import Lean.Util.CollectAxioms

open Lean

-- Bound variables use de Bruijn indices. Keep binder visibility and erase spelling.
private partial def normalize : Expr → Expr
  | .mdata _ e => normalize e
  | .forallE _ t b bi => .forallE .anonymous (normalize t) (normalize b) bi
  | .lam _ t b bi => .lam .anonymous (normalize t) (normalize b) bi
  | .letE _ t v b nd => .letE .anonymous (normalize t) (normalize v) (normalize b) nd
  | .app f a => .app (normalize f) (normalize a)
  | .proj n i e => .proj n i (normalize e)
  | e => e

private def audit (mod : Name) : CoreM Json := do
  let env ← getEnv
  let some idx := env.getModuleIdx? mod | throwError "module not found: {mod}"
  let mut rows := #[]
  for c in env.header.moduleData[idx.toNat]!.constants do
    unless c.isTheorem || c.isAxiom do continue
    let axs ← Lean.collectAxioms c.name
    let pos := (← findDeclarationRanges? c.name).map (·.selectionRange.pos)
    let levels := (List.range c.levelParams.length).map fun i => Level.param (.num .anonymous i)
    let ty := normalize (c.type.instantiateLevelParams c.levelParams levels)
    rows := rows.push <| Json.mkObj [
      ("name", toJson c.name.toString), ("theorem", toJson c.isTheorem),
      ("signature", toJson (reprStr ty)), ("axioms", toJson (axs.map (·.toString))),
      ("line", toJson (pos.map (·.line) |>.getD 1)),
      ("column", toJson ((pos.map (·.column) |>.getD 0) + 1))]
  return .arr rows

unsafe def main (args : List String) : IO Unit := do
  let [name, path] := args | throw <| IO.userError "expected module name and path"
  initSearchPath (← findSysroot)
  let resolved ← findOLean name.toName
  unless (← IO.FS.realPath resolved) == (← IO.FS.realPath path) do
    throw <| IO.userError s!"module {name} resolved to {resolved} instead of {path}"
  enableInitializersExecution
  let env ← importModules #[{module := name.toName}] {} (loadExts := true)
  let (result, _) ← (audit name.toName).toIO
    { fileName := name, fileMap := default } { env }
  IO.println result.compress
