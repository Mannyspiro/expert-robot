import Lean
set_option maxRecDepth 2000
set_option maxHeartbeats 2000000
namespace MachineWorld
inductive Site where
  | p0 | p1 | p2 | p3 | p4 | p5 | p6
  deriving DecidableEq
inductive Touch where
  | a | b
  deriving DecidableEq

def a : Site → Site
  | .p0 => .p1
  | .p1 => .p0
  | .p2 => .p3
  | .p3 => .p2
  | .p4 => .p5
  | .p5 => .p4
  | .p6 => .p6

def b : Site → Site
  | .p0 => .p2
  | .p1 => .p1
  | .p2 => .p0
  | .p3 => .p4
  | .p4 => .p3
  | .p5 => .p6
  | .p6 => .p5

def mark : Site → Bool
  | .p0 => false
  | .p1 => false
  | .p2 => false
  | .p3 => false
  | .p4 => false
  | .p5 => false
  | .p6 => true

def move : Touch → Site → Site
  | .a => a
  | .b => b

def walk (s : Site) : List Touch → Site
  | [] => s
  | h :: t => walk (move h s) t

def orbitA : List (Site × Site) := [(.p0, .p1), (.p1, .p0)]
def orbitB : List (Site × Site) := [(.p0, .p1), (.p2, .p1)]

def belongs (m : Touch) (x y : Site) : Bool :=
  (match m with | .a => orbitA | .b => orbitB).contains (x,y)

theorem orbit_closed (m : Touch) (x y : Site) (h : belongs m x y = true) :
    belongs m (move m x) (move m y) = true := by
  cases m <;> cases x <;> cases y <;> revert h <;> decide

theorem orbit_quiet (m : Touch) (x y : Site) (h : belongs m x y = true) :
    mark x = mark y := by
  cases m <;> cases x <;> cases y <;> revert h <;> decide

theorem pure_same_from (m : Touch) (n : Nat) (x y : Site) (h : belongs m x y = true) :
    mark (walk x (List.replicate n m)) = mark (walk y (List.replicate n m)) := by
  induction n generalizing x y with
  | zero => exact orbit_quiet m x y h
  | succ n ih =>
    change mark (walk (move m x) (List.replicate n m)) =
      mark (walk (move m y) (List.replicate n m))
    exact ih (move m x) (move m y) (orbit_closed m x y h)

theorem either_touch_alone (m : Touch) (n : Nat) :
    mark (walk .p0 (List.replicate n m)) = mark (walk .p1 (List.replicate n m)) := by
  apply pure_same_from
  cases m <;> decide

def equalThrough : Nat → Site → Site → Bool
  | 0, x, y => decide (mark x = mark y)
  | n+1, x, y => decide (mark x = mark y) &&
      (equalThrough n (a x) (a y) && equalThrough n (b x) (b y))

theorem equalThrough_sound (n : Nat) (x y : Site) (w : List Touch)
    (takes : w.length ≤ n) (h : equalThrough n x y = true) :
    mark (walk x w) = mark (walk y w) := by
  induction n generalizing x y w with
  | zero =>
    cases w with
    | nil => exact of_decide_eq_true h
    | cons f t => simp at takes
  | succ n ih =>
    change (decide (mark x = mark y) &&
      (equalThrough n (a x) (a y) && equalThrough n (b x) (b y))) = true at h
    simp only [Bool.and_eq_true] at h
    cases w with
    | nil => exact of_decide_eq_true h.1
    | cons f t =>
      simp only [List.length_cons] at takes
      have shorter := Nat.le_of_succ_le_succ takes
      cases f with
      | a => exact ih (a x) (a y) t shorter h.2.1
      | b => exact ih (b x) (b y) t shorter h.2.2

def witness : List Touch := [.b, .a, .b, .a, .b]

theorem witness_length : witness.length = 5 := by decide

theorem mixed_trail_separates : mark (walk .p0 witness) ≠ mark (walk .p1 witness) := by decide

theorem every_shorter_trail_agrees (w : List Touch) (h : w.length < 5) :
    mark (walk .p0 w) = mark (walk .p1 w) := by
  apply equalThrough_sound 4 .p0 .p1 w
  · omega
  · decide

#print axioms either_touch_alone
#print axioms witness_length
#print axioms mixed_trail_separates
#print axioms every_shorter_trail_agrees

theorem command_is_its_inverse (m : Touch) (s : Site) :
    move m (move m s) = s := by
  cases m <;> cases s <;> rfl

theorem walk_append (w v : List Touch) (s : Site) :
    walk s (w ++ v) = walk (walk s w) v := by
  induction w generalizing s with
  | nil => rfl
  | cons head tail ih => exact ih (move head s)

theorem rollback (w : List Touch) (s : Site) :
    walk (walk s w) w.reverse = s := by
  induction w generalizing s with
  | nil => rfl
  | cons head tail ih =>
    rw [List.reverse_cons, walk_append]
    change move head (walk (walk (move head s) tail) tail.reverse) = s
    rw [ih, command_is_its_inverse]

#print axioms command_is_its_inverse
#print axioms rollback
end MachineWorld

namespace MeshAlgebra

structure Vector where
  x : Int
  y : Int
  z : Int

def shear (a b : Int) (v : Vector) : Vector :=
  ⟨v.x + a * v.z, v.y + b * v.z, v.z⟩

def determinant (p q r : Vector) : Int :=
  p.x * (q.y * r.z - q.z * r.y)
    - p.y * (q.x * r.z - q.z * r.x)
    + p.z * (q.x * r.y - q.y * r.x)

theorem shear_preserves_determinant (a b : Int) (p q r : Vector) :
    determinant (shear a b p) (shear a b q) (shear a b r) =
      determinant p q r := by
  simp only [determinant, shear, Int.mul_add, Int.add_mul, Int.mul_sub, Int.sub_mul]
  simp only [Int.mul_assoc, Int.mul_left_comm, Int.mul_comm]
  omega

#print axioms shear_preserves_determinant
end MeshAlgebra
