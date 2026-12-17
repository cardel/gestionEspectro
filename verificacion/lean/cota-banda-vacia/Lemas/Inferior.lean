import Lemas.Secuencia

/-! Del modelo a la sucesión de canales ocupados, y la cota inferior. -/

namespace Lemas
open Statement

/-- Canal ocupado por algún operador (`EC[c]` falso). -/
def ocupado (n : Nat) (BO : Nat → Nat → Bool) (c : Nat) : Bool :=
  decide (1 ≤ ocupacion n BO c)

theorem ocupado_iff (n : Nat) (BO : Nat → Nat → Bool) (c : Nat) :
    ocupado n BO c = true ↔ ∃ o, 1 ≤ o ∧ o ≤ n ∧ BO o c = true := by
  unfold ocupado ocupacion
  rw [decide_eq_true_iff]
  constructor
  · intro h
    obtain ⟨o, h1, h2, h3⟩ := suma_pos h
    refine ⟨o, h1, h2, ?_⟩
    cases hb : BO o c
    · simp [hb] at h3
    · rfl
  · rintro ⟨o, h1, h2, h3⟩
    have := le_suma (fun o => (BO o c).toNat) h1 h2
    simp only [h3] at this
    simpa using this

section
variable {C n tope : Nat} {k : Nat → Nat} {BO : Nat → Nat → Bool}

theorem unico (hF : Factible C n k tope BO) {c o p : Nat} (hc1 : 1 ≤ c) (hc2 : c ≤ C)
    (ho1 : 1 ≤ o) (ho2 : o ≤ n) (hp1 : 1 ≤ p) (hp2 : p ≤ n)
    (hoc : BO o c = true) (hpc : BO p c = true) : o = p := by
  apply Classical.byContradiction
  intro hne
  have := dos_le_suma (fun o => (BO o c).toNat) ho1 ho2 hp1 hp2 hne
  have := hF.capacidad c hc1 hc2
  simp only [ocupacion, hoc, hpc] at *
  simp at *; omega

theorem vecino_der (hF : Factible C n k tope BO) {c o p : Nat} (hc1 : 1 ≤ c) (hc2 : c + 1 ≤ C)
    (ho1 : 1 ≤ o) (ho2 : o ≤ n) (hp1 : 1 ≤ p) (hp2 : p ≤ n)
    (hoc : BO o c = true) (hpc : BO p (c + 1) = true) : o = p := by
  apply Classical.byContradiction
  intro hne
  have := (hF.separacion o p ho1 ho2 hp1 hp2 (Ne.symm hne) c hc1 (by omega)).2 hc2
  simp [hoc, hpc] at this

theorem vecino_izq (hF : Factible C n k tope BO) {c o p : Nat} (hc1 : 2 ≤ c) (hc2 : c ≤ C)
    (ho1 : 1 ≤ o) (ho2 : o ≤ n) (hp1 : 1 ≤ p) (hp2 : p ≤ n)
    (hoc : BO o c = true) (hpc : BO p (c - 1) = true) : o = p := by
  apply Classical.byContradiction
  intro hne
  have := (hF.separacion o p ho1 ho2 hp1 hp2 (Ne.symm hne) c (by omega) hc2).1 (by omega)
  simp [hoc, hpc] at this

theorem clm_racha (n : Nat) (BO : Nat → Nat → Bool) (c : Nat) :
    clm n BO c = racha (ocupado n BO) c := by
  induction c with
  | zero => rfl
  | succ c ih =>
    simp only [clm, racha, EC, ocupado, ih]
    by_cases h : ocupacion n BO (c + 1) < 1
    · have : ¬ 1 ≤ ocupacion n BO (c + 1) := by omega
      simp [h, this]
    · have : 1 ≤ ocupacion n BO (c + 1) := by omega
      simp [h, this]

theorem cost2_eq (C n : Nat) (BO : Nat → Nat → Bool) :
    cost2 C n BO = C - maximo C (racha (ocupado n BO)) := by
  unfold cost2
  rw [show clm n BO = racha (ocupado n BO) from funext (clm_racha n BO)]

theorem cai_eq (hF : Factible C n k tope BO) {c : Nat} (hc1 : 1 ≤ c) (hc2 : c ≤ C) :
    (CAI C n BO c).toNat = marca C (ocupado n BO) c := by
  unfold marca
  have hdec : decide (c - 1 ≥ 1) = decide (2 ≤ c) := by
    by_cases h : 2 ≤ c
    · simp [h]; omega
    · simp [h]; omega
  congr 1
  apply Bool.eq_iff_iff.mpr
  simp only [CAI, hdec]
  rw [algun_iff]
  constructor
  · rintro ⟨o, h1, h2, h3⟩
    simp only [Bool.or_eq_true, Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq] at h3
    have hlib : ocupado n BO c = false := by
      cases hx : ocupado n BO c
      · rfl
      · obtain ⟨p, hp1, hp2, hp3⟩ := (ocupado_iff n BO c).mp hx
        rcases h3 with ⟨⟨h2c, ho⟩, hoc⟩ | ⟨⟨hcC, ho⟩, hoc⟩
        · have := vecino_izq hF h2c hc2 hp1 hp2 h1 h2 hp3 ho
          subst this; simp [hp3] at hoc
        · have := vecino_der hF hc1 hcC hp1 hp2 h1 h2 hp3 ho
          subst this; simp [hp3] at hoc
    simp only [hlib, Bool.not_false, Bool.true_and, Bool.or_eq_true, Bool.and_eq_true,
      decide_eq_true_eq]
    rcases h3 with ⟨⟨h2c, ho⟩, _⟩ | ⟨⟨hcC, ho⟩, _⟩
    · exact Or.inl ⟨h2c, (ocupado_iff n BO _).mpr ⟨o, h1, h2, ho⟩⟩
    · exact Or.inr ⟨hcC, (ocupado_iff n BO _).mpr ⟨o, h1, h2, ho⟩⟩
  · intro h
    simp only [Bool.and_eq_true, Bool.not_eq_true', Bool.or_eq_true, decide_eq_true_eq] at h
    obtain ⟨hlib, h⟩ := h
    have hno : ∀ o, 1 ≤ o → o ≤ n → BO o c = false := by
      intro o h1 h2
      cases hb : BO o c
      · rfl
      · have := (ocupado_iff n BO c).mpr ⟨o, h1, h2, hb⟩
        rw [hlib] at this; exact absurd this (by decide)
    rcases h with ⟨h2c, hx⟩ | ⟨hcC, hx⟩
    · obtain ⟨o, h1, h2, ho⟩ := (ocupado_iff n BO _).mp hx
      exact ⟨o, h1, h2, by simp [ho, hno o h1 h2, h2c]⟩
    · obtain ⟨o, h1, h2, ho⟩ := (ocupado_iff n BO _).mp hx
      exact ⟨o, h1, h2, by simp [ho, hno o h1 h2, hcC]⟩

theorem cost3_eq (hF : Factible C n k tope BO) :
    cost3 C n BO = suma C (marca C (ocupado n BO)) :=
  suma_congr (fun _ h1 h2 => cai_eq hF h1 h2)

/-- Libres más pedidos igual a `C`. -/
theorem libres_mas_demanda (hF : Factible C n k tope BO) :
    suma C (libre (ocupado n BO)) + suma n k = C := by
  have e1 : suma n k = suma C (fun c => ocupacion n BO c) := by
    unfold ocupacion
    rw [← suma_comm]
    exact suma_congr (fun o h1 h2 => (hF.exacta o h1 h2).symm)
  rw [e1, ← suma_add]
  have : ∀ c, 1 ≤ c → c ≤ C → libre (ocupado n BO) c + ocupacion n BO c = 1 := by
    intro c h1 h2
    have := hF.capacidad c h1 h2
    unfold libre ocupado
    by_cases h : 1 ≤ ocupacion n BO c
    · simp [h]; omega
    · simp [h]; omega
  rw [suma_congr this, suma_const]; simp

/-- Bloques por operador sumados igual a bloques de la sucesión de ocupados. -/
theorem bloques_eq (hF : Factible C n k tope BO) :
    suma n (fun o => suma C (ini (BO o))) = suma C (ini (ocupado n BO)) := by
  rw [suma_comm]
  apply suma_congr
  intro c hc1 hc2
  cases hx : ocupado n BO c
  · have hno : ∀ o, 1 ≤ o → o ≤ n → BO o c = false := by
      intro o h1 h2
      cases hb : BO o c
      · rfl
      · have := (ocupado_iff n BO c).mpr ⟨o, h1, h2, hb⟩
        rw [hx] at this; exact absurd this (by decide)
    rw [suma_eq_zero (fun o h1 h2 => by simp [ini, hno o h1 h2])]
    simp [ini, hx]
  · obtain ⟨o0, h1, h2, h0⟩ := (ocupado_iff n BO c).mp hx
    rw [suma_unico (f := fun o => ini (BO o) c) h1 h2 (fun j a b hj => by
      have : BO j c = false := by
        cases hb : BO j c
        · rfl
        · exact absurd (unico hF hc1 hc2 a b h1 h2 hb h0) hj
      simp [ini, this])]
    simp only [ini, h0, hx, Bool.true_and]
    by_cases hc : c = 1
    · simp [hc]
    · have : BO o0 (c - 1) = ocupado n BO (c - 1) := by
        cases hb : BO o0 (c - 1)
        · cases hy : ocupado n BO (c - 1)
          · rfl
          · obtain ⟨p, p1, p2, p3⟩ := (ocupado_iff n BO _).mp hy
            have := vecino_izq hF (show 2 ≤ c by omega) hc2 h1 h2 p1 p2 h0 p3
            subst this; rw [hb] at p3; exact absurd p3 (by decide)
        · exact ((ocupado_iff n BO _).mpr ⟨o0, h1, h2, hb⟩).symm
      rw [this]

theorem suma_dos (n : Nat) (g : Nat → Nat) : suma n (fun o => 2 * g o) = 2 * suma n g := by
  induction n with
  | zero => rfl
  | succ n ih => rw [suma_succ, suma_succ, ih]; omega

theorem cost1_eq (hF : Factible C n k tope BO) (hC : 1 ≤ C) :
    cost1 C n BO = suma C (ini (ocupado n BO)) := by
  rw [← bloques_eq hF]
  unfold cost1
  have per : ∀ o, suma C (fun c => cao C BO o c) + (BO o 1).toNat = 2 * suma C (ini (BO o)) :=
    fun o => cao_ini C (BO o) hC
  have hs : suma n (fun o => suma C (fun c => cao C BO o c)) + ocupacion n BO 1 =
      2 * suma n (fun o => suma C (ini (BO o))) := by
    unfold ocupacion
    rw [← suma_add, suma_congr (g := fun o => 2 * suma C (ini (BO o))) (fun o _ _ => per o)]
    exact suma_dos n _
  have := hF.capacidad 1 (Nat.le_refl 1) hC
  omega

theorem bloques_ge (hF : Factible C n k tope BO) (hk : ∀ o, 1 ≤ o → o ≤ n → 1 ≤ k o) :
    n ≤ suma C (ini (ocupado n BO)) := by
  rw [← bloques_eq hF]
  have := suma_le_suma (m := n) (f := fun _ => 1) (g := fun o => suma C (ini (BO o)))
    (fun o h1 h2 => ini_pos (BO o) C (by
      have := hF.exacta o h1 h2; have := hk o h1 h2; unfold canalesDe at *; omega))
  rw [suma_const] at this; omega

end

theorem cota_inferior_prueba : CotaInferior := by
  intro C n tope k BO hn hk hC hF
  have hC1 : 1 ≤ C := by have := suma_mono k (Nat.zero_le n); simp [suma] at this; omega
  have c1 := cost1_eq hF hC1
  have c2 := cost2_eq C n BO
  have c3 := cost3_eq hF
  have hO := libres_mas_demanda hF
  have hB := bloques_ge hF hk
  have hfi := finales_inicios (ocupado n BO) C hC1
  have hde := iniciosDer C (ocupado n BO) hC1
  have hmd : suma C (marca C (ocupado n BO)) + suma C (doble C (ocupado n BO)) = suma C (mIzq (ocupado n BO)) + suma C (mDer C (ocupado n BO)) := by
    rw [← suma_add, ← suma_add]; exact suma_congr (fun c _ _ => marca_doble C (ocupado n BO) c)
  have hdl : suma C (doble C (ocupado n BO)) + suma C (conLibre C (ocupado n BO)) ≤ suma C (libre (ocupado n BO)) := by
    rw [← suma_add]; exact suma_le_suma (fun c _ _ => doble_conLibre C (ocupado n BO) c)
  have hdr : suma C (doble C (ocupado n BO)) ≤ suma C (mDer C (ocupado n BO)) :=
    suma_le_suma (fun c _ _ => doble_le_mDer C (ocupado n BO) c)
  have hL := maximo_racha C (ocupado n BO)
  have h1 : ((ocupado n BO) 1).toNat ≤ 1 := by cases (ocupado n BO) 1 <;> decide
  have hCC : ((ocupado n BO) C).toNat ≤ 1 := by cases (ocupado n BO) C <;> decide
  unfold cota costoT
  rw [c1, c2, c3]
  have key : suma n k + 3 * n - 2 ≤ suma C (ini (ocupado n BO)) + (C - maximo C (racha (ocupado n BO))) + suma C (marca C (ocupado n BO)) := by
    omega
  omega

end Lemas
