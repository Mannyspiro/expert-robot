import Lean

namespace Merlin.Schedule

/-- Every operation is indexed after its predecessors. An edge `(j, d)`
    means operation `i` must finish at least `d` ticks after operation `j`. -/
def edgeMax (edges : List (Nat × Nat)) (finish : Nat → Nat) : Nat :=
  (edges.map fun (j, d) => finish j + d).foldr max 0

theorem edgeMax_le (edges : List (Nat × Nat)) (finish : Nat → Nat) (cap : Nat)
    (h : ∀ e ∈ edges, finish e.1 + e.2 ≤ cap) : edgeMax edges finish ≤ cap := by
  induction edges with
  | nil => simp [edgeMax]
  | cons e es ih =>
    have hx := h e (by simp)
    have ht := ih (by intro f hf; exact h f (by simp [hf]))
    simpa [edgeMax] using (Nat.max_le.mpr ⟨hx, ht⟩)

theorem edge_le_max (edges : List (Nat × Nat)) (finish : Nat → Nat)
    (e : Nat × Nat) (h : e ∈ edges) : finish e.1 + e.2 ≤ edgeMax edges finish := by
  induction edges with
  | nil => simp at h
  | cons f fs ih =>
    rcases List.mem_cons.mp h with he | ht
    · subst e
      simpa [edgeMax] using (Nat.le_max_left (finish f.1 + f.2) (edgeMax fs finish))
    · have step := ih ht
      exact Nat.le_trans step (by
        simpa [edgeMax] using (Nat.le_max_right (finish f.1 + f.2) (edgeMax fs finish)))

/-- The recurrence is feasible and finishes every operation as early as any
    other schedule obeying the same source bounds and precedence graph. -/
theorem earliest_optimal (pred : Nat → List (Nat × Nat)) (source best other : Nat → Nat)
    (topological : ∀ i e, e ∈ pred i → e.1 < i)
    (recurrence : ∀ i, best i = max (source i) (edgeMax (pred i) best))
    (sourceBound : ∀ i, source i ≤ other i)
    (precedence : ∀ i e, e ∈ pred i → other e.1 + e.2 ≤ other i) :
    (∀ i, source i ≤ best i) ∧ (∀ i e, e ∈ pred i → best e.1 + e.2 ≤ best i) ∧
      (∀ i, best i ≤ other i) := by
  refine ⟨?_, ?_, ?_⟩
  · intro i
    rw [recurrence i]
    exact Nat.le_max_left _ _
  · intro i e he
    rw [recurrence i]
    exact Nat.le_trans (edge_le_max (pred i) best e he) (Nat.le_max_right _ _)
  · intro i
    induction i using Nat.strongRecOn with
    | ind i ih =>
      rw [recurrence i]
      apply Nat.max_le.mpr
      refine ⟨sourceBound i, ?_⟩
      apply edgeMax_le
      intro e he
      exact Nat.le_trans (Nat.add_le_add_right (ih e.1 (topological i e he)) e.2) (precedence i e he)

/-- A winner below every candidate in a finite covering set is a lower bound
    for every feasible configuration represented by the set. -/
theorem select_optimal (candidates : List Nat) (winner : Nat)
    (minimum : ∀ value ∈ candidates, winner ≤ value)
    (feasible : Nat → Prop) (covered : ∀ n, feasible n → n ∈ candidates) :
    ∀ n, feasible n → winner ≤ n := by
  intro n hn
  exact minimum n (covered n hn)

#print axioms earliest_optimal
end Merlin.Schedule

namespace Merlin.Schedule

private structure Finish where
  read : Nat := 0
  upload : Nat := 0
  gpu : Nat := 0
  deriving Inhabited

private def ceilDiv (n d : Nat) : Nat := (n + d - 1) / d
private def mib : Nat := 1048576
private def menu : List Nat := [1, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256]

private def endTime (batch chunkSize slots ssd pcie gpuNs : Nat) : Nat := Id.run do
  let chunk := chunkSize * mib
  let chunks := ceilDiv batch chunk
  let mut finished : Array Finish := #[]
  for i in [0:chunks] do
    let bytes := min chunk (batch - i * chunk)
    let prev : Finish := if i > 0 then finished[i - 1]! else {}
    let release := if slots ≤ i then (finished[i - slots]!).gpu else 0
    let r := max prev.read release + ceilDiv (bytes * 1000) ssd + 120000
    let u := max prev.upload r + ceilDiv (bytes * 1000) pcie + 60000
    let g := max prev.gpu u + ceilDiv (gpuNs * bytes) batch + 80000
    finished := finished.push ⟨r, u, g⟩
  return (finished[chunks - 1]!).gpu

private def optionTimes (batch output reserve budget ssd pcie gpuNs : Nat) : List Nat :=
  menu.flatMap fun chunk =>
    (List.range 8).filterMap fun s =>
      let buffers := s + 1
      if buffers ≤ ceilDiv batch (chunk * mib) &&
         reserve + output + min batch (chunk * mib * buffers) ≤ budget then
        some (endTime batch chunk buffers ssd pcie gpuNs)
      else none

private def test (batch output extra gpuNs winningChunk winningSlots winner : Nat) : Bool :=
  let times := optionTimes (batch*mib) (output*mib) (16*mib + extra) (512*mib) 3200 12000 gpuNs
  menu.contains winningChunk && decide (0 < winningSlots ∧ winningSlots ≤ 8 ∧
    winningSlots ≤ ceilDiv (batch*mib) (winningChunk*mib) ∧
    16*mib + extra + output*mib + min (batch*mib) (winningChunk*mib*winningSlots) ≤ 512*mib) &&
    times.contains winner && times.all (fun time => winner ≤ time) &&
    endTime (batch*mib) winningChunk winningSlots 3200 12000 gpuNs == winner

set_option maxRecDepth 4000
set_option maxHeartbeats 2000000

theorem defaultBell : test 128 14 1099 3000000 24 2 43689591 = true := by native_decide

theorem defaultGhz : test 160 16 1151 5000000 12 2 54723326 = true := by native_decide

theorem defaultGrover : test 144 15 1201 9000000 32 2 50324022 = true := by native_decide

#print axioms defaultBell
#print axioms defaultGhz
#print axioms defaultGrover
end Merlin.Schedule
