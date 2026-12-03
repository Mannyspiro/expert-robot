import Lean
set_option maxHeartbeats 2000000

namespace QuantumPhase

def normSq (r i : Int) : Int := r * r + i * i

theorem complex_product_norm (r i a b : Int) :
    normSq (r * a - i * b) (r * b + i * a) = normSq r i * normSq a b := by
  simp only [normSq, Int.mul_add, Int.add_mul, Int.mul_sub, Int.sub_mul]
  simp only [Int.mul_assoc, Int.mul_left_comm, Int.mul_comm]
  omega

theorem unit_phase_preserves_norm (r i a b : Int) (unit : normSq a b = 1) :
    normSq (r * a - i * b) (r * b + i * a) = normSq r i := by
  rw [complex_product_norm, unit, Int.mul_one]

#print axioms complex_product_norm
#print axioms unit_phase_preserves_norm
end QuantumPhase
