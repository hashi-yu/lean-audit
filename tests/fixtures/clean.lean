-- sorry admit axiom unsafe def
/- /- sorry -/ -/
/-- @[implemented_by fast] /- native_decide -/ @[extern "test"] -/
def greeting := "sorry"
def escaped := "a \" admit /- sorry -/ \""
def raw := r#"a " sorry " --"#
def «sorry» := 1
def sorry' := 1
def admitMore := 1
set_option linter.unusedVariables false
set_option maxHeartbeats 200000
set_option debug.skipKernelTC false
set_option sorryAsError true
theorem clean : True := by trivial
