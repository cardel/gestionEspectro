import Statement

/-! Proofs. Same names and same statements as Challenge.lean, no `sorry`. -/

namespace Solution

theorem killMonotone : Statement.KillMonotone := by
  intro Test Mutant kills s s' m h hk
  obtain ⟨t, hs, hkt⟩ := hk
  exact ⟨t, h t hs, hkt⟩

end Solution
