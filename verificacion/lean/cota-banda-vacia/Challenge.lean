import Statement

/-! Los teoremas de `Solution.lean` con `sorry` en lugar de la demostración,
para la herramienta Comparator. Importa solo `Statement.lean`; nada importa
este archivo. Los únicos `sorry` del proyecto están aquí. -/

namespace Solution

theorem cota_documento_falsa : ¬ Statement.CotaComoEnDocumento := by
  sorry

theorem cota_inferior : Statement.CotaInferior := by
  sorry

theorem cota_alcanzable : Statement.CotaAlcanzable := by
  sorry

theorem e10_2508_imposible : Statement.E10Imposible := by
  sorry

end Solution
