import Statement
import Lemas.Construccion

/-! Demostraciones. Mismos nombres y mismos enunciados que `Challenge.lean`,
sin demostraciones pendientes. Los lemas están en `Lemas/`. -/

namespace Solution
open Statement Lemas

/-- Contraejemplo al enunciado del documento: `C = 3`, dos operadores de un
canal en los canales 1 y 3. Cuesta `33 (2 + 2 + 1) = 165` y la cota da 198. -/
def contraejemplo (o c : Nat) : Bool := (o == 1 && c == 1) || (o == 2 && c == 3)

theorem contraejemplo_factible : Factible 3 2 (fun _ => 1) 10 contraejemplo := by
  refine ⟨?_, by decide, ?_, ?_, ?_, ?_⟩
  · intro c h1 h2
    have : c = 1 ∨ c = 2 ∨ c = 3 := by omega
    rcases this with rfl | rfl | rfl <;> decide
  · intro o _ _; decide
  · intro o h1 h2
    have : o = 1 ∨ o = 2 := by omega
    rcases this with rfl | rfl <;> decide
  · intro o p h1 h2 h3 h4 hne c h5 h6
    have ho : o = 1 ∨ o = 2 := by omega
    have hp : p = 1 ∨ p = 2 := by omega
    have hc : c = 1 ∨ c = 2 ∨ c = 3 := by omega
    rcases ho with rfl | rfl <;> rcases hp with rfl | rfl <;>
      rcases hc with rfl | rfl | rfl <;> first | exact absurd rfl hne | decide
  · intro o h1 h2
    have : o = 1 ∨ o = 2 := by omega
    rcases this with rfl | rfl <;> decide

theorem contraejemplo_costo : costoT 3 2 contraejemplo = 165 := by decide

theorem cota_documento_falsa : ¬ Statement.CotaComoEnDocumento := by
  intro h
  have := h 3 2 10 (fun _ => 1) contraejemplo (by decide) (fun _ _ _ => by decide)
    contraejemplo_factible
  rw [contraejemplo_costo] at this
  exact absurd this (by decide)

theorem cota_inferior : Statement.CotaInferior := cota_inferior_prueba

theorem cota_alcanzable : Statement.CotaAlcanzable := cota_alcanzable_prueba

theorem e10_2508_imposible : Statement.E10Imposible := by
  have hc : cota 8 (fun _ => 8) = 2838 := by decide
  refine ⟨hc, ?_, ?_⟩
  · intro BO hF
    have := cota_inferior 480 8 10 (fun _ => 8) BO (by decide) (fun _ _ _ => by decide)
      (by decide) hF
    rw [hc] at this
    omega
  · obtain ⟨BO, hF, hcost⟩ := cota_alcanzable 480 8 10 (fun _ => 8) (by decide)
      (fun _ _ _ => ⟨by decide, by decide⟩) (by decide)
    exact ⟨BO, hF, by rw [hcost, hc]⟩

end Solution
