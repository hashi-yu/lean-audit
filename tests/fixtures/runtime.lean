unsafe def fast : Nat := 1
@[implemented_by fast] def slow : Nat := 1
@[extern "sample"] opaque sample : Nat
example : 1 = 1 := by native_decide
