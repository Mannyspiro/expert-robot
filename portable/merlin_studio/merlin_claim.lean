import Lean
open Lean Elab Command
set_option maxHeartbeats 60000
set_option warningAsError true

elab "merlin_verify " input:str : command => do
  let prop ← match Parser.runParserCategory (← getEnv) `term input.getString with
    | .ok stx => pure (⟨stx⟩ : TSyntax `term)
    | .error error => throwError "{error}"
  let name := mkIdent `merlin_claim
  elabCommand (← `(theorem $name : ($prop : Prop) := by
    first | decide | omega | rfl | (simp; done)))
