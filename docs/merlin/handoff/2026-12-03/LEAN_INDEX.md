# Lean sources and theorem index

| Evidence source | Exact location | How to continue |
| --- | --- | --- |
| Expert Robot mainline geometry and trust seed | [`formal/MathAI.lean` at the starting commit](https://github.com/Mannyspiro/expert-robot/blob/4c8491d23410c956779c76c6d733501df66e7f95/formal/MathAI.lean), [axiom audit](../../../../formal/MathAI/Audit.lean), [held-out witnesses](../../../../tests/lean/hard_math_v2_witnesses.lean) | Mainline pins Lean and Mathlib `v4.34.0`. Run `cd formal && lake build`, then `lake env lean MathAI/Audit.lean`. The witnesses can be checked from that same folder with `lake env lean ../tests/lean/hard_math_v2_witnesses.lean`. |
| Standalone machine and geometry | [Machine.lean](proofs/Machine.lean), [modeling proof receipt](proofs/Modeling_Lean_Check.txt) | The archived Lean 4.19.0 run recorded the reversible world model, closure, observations and a minimal mixed-trail counterexample. |
| Standalone quantum phase | [QuantumPhase.lean](proofs/QuantumPhase.lean), [modeling proof receipt](proofs/Modeling_Lean_Check.txt) | The archived check covers the stated complex norm product and phase rotation results. |
| Standalone simulated computer scheduler | [Schedule.lean](proofs/Schedule.lean), [scheduling proof receipt](proofs/Schedule_Lean_Check.txt) | The archived check covers the finite scheduler under the declared durations and predecessors. |
| CACE formal core | [CACE proof tree](https://github.com/morganaspim/Cace-app/tree/66b22a71ff52b3110269f5994a5fd0716a2054c1/formal/cace_formal), [claim registry](https://github.com/morganaspim/Cace-app/blob/66b22a71ff52b3110269f5994a5fd0716a2054c1/docs/CLAIMS.md), [proof ledger](https://github.com/morganaspim/Cace-app/blob/66b22a71ff52b3110269f5994a5fd0716a2054c1/cace_studio/data/proof_ledger.json) | In the pinned CACE checkout run `cd formal/cace_formal && lake build` with Lean `v4.32.1`. Consult CACE’s qualification and drift rules before making claim-level attestations. |

## Useful declarations

- Expert Robot mainline includes `MathAI.Trust.add_zero_verified`, `MathAI.Trust.square_nonnegative`, and exact geometry theorems such as `MathAI.Geometry.dot_comm`, `MathAI.Geometry.squaredDistance_nonnegative`, `MathAI.Geometry.origin_on_xy_plane`, and `MathAI.Geometry.unit_x_on_unit_sphere`. See [all mainline Lean source files](../../../../formal/MathAI) and the audit for the checked names and dependencies.
- `MachineWorld.orbit_closed`, `orbit_quiet`, `pure_same_from`, `either_touch_alone`, `equalThrough_sound`, `witness_length`, `mixed_trail_separates`, `every_shorter_trail_agrees`, `command_is_its_inverse`, `walk_append`, and `rollback` describe the finite modeling machine. `MeshAlgebra.shear_preserves_determinant` concerns the shear model in the same file.
- `QuantumPhase.complex_product_norm` and `QuantumPhase.unit_phase_preserves_norm` give the scoped norm identities.
- `Merlin.Schedule.edgeMax_le`, `edge_le_max`, `earliest_optimal`, `select_optimal`, `defaultBell`, `defaultGhz`, and `defaultGrover` belong to the scheduling model.

Replay the three copied standalone proof sources with Lean `v4.19.0` using `lean proofs/Machine.lean`, `lean proofs/QuantumPhase.lean`, and `lean proofs/Schedule.lean` from this handoff folder. Use the matching toolchain before replaying. The receipts name audited axioms. This handoff did not rerun Lean.

## Draft research branches

| PR | Where to resume |
| --- | --- |
| [#54 · Transfer-walk reachability](https://github.com/Mannyspiro/expert-robot/pull/54) | [Pinned `research/lean-transfer-core/`](https://github.com/Mannyspiro/expert-robot/tree/387b75d6052ea78d2bb791449102ae728399442d/research/lean-transfer-core) |
| [#55 · CACE component conservation](https://github.com/Mannyspiro/expert-robot/pull/55) | Compare the proof assumptions with the CACE CSR interface and qualification evidence for the head. |
| [#71 · Conditional theorem qualification](https://github.com/Mannyspiro/expert-robot/pull/71) | Page-curve and beta-system theorem scope, with conditional assumptions retained. |
| [#72 · Equation atlas](https://github.com/Mannyspiro/expert-robot/pull/72), [#75 · Proof optimization atlas](https://github.com/Mannyspiro/expert-robot/pull/75) | Start with the attached equation and tactic-profile evidence before comparing claims or performance. |
| [#93 · Characteristic polynomials](https://github.com/Mannyspiro/expert-robot/pull/93), [#97 · Generalized eigenspaces](https://github.com/Mannyspiro/expert-robot/pull/97) | [Pinned frame invariants](https://github.com/Mannyspiro/expert-robot/blob/77fbcd141b710a1ddb21fa155104c769614df274/formal/MathAI/RepresentationInvariants.lean), rotation lesson and representation graph. |
| [#143 · Paired-state continuum simplex](https://github.com/Mannyspiro/expert-robot/pull/143) | [Pinned model and evidence scope](https://github.com/Mannyspiro/expert-robot/blob/a55865e120346a37e8d8545ccf90154b5ad583ae/docs/paired-state-continuum-simplex.md) |
| [#232 · Xenomaths USB and Studio](https://github.com/Mannyspiro/expert-robot/pull/232) | Inspect the PR’s proof and simulation files alongside the corresponding USB recovery manifest. |
| [#233 · Lean verification in Studio](https://github.com/Mannyspiro/expert-robot/pull/233) | Check the exact head, `portable/merlin_studio/lean_check.py`, bundled `merlin_claim.lean`, and workflow evidence. The PR targets the Parallax branch associated with [#224](https://github.com/Mannyspiro/expert-robot/pull/224). |

Confirm the current PR heads and evidence before advancing a claim. A formal source listing, a report on an older head, and a new accepted Lean check carry different evidence.
