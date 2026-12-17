import Lemas.Sumas

/-! Conteos sobre una sucesión de canales ocupados y libres `x : Nat → Bool`
(`x c` verdadero si el canal `c` está ocupado), sin mirar a los operadores. -/

namespace Lemas
open Statement

section
variable (C : Nat) (x : Nat → Bool)

/-- Inicio de un bloque ocupado en `c`. -/
def ini (c : Nat) : Nat := (x c && (decide (c = 1) || !x (c - 1))).toNat
/-- Canal libre con el vecino izquierdo ocupado. -/
def mIzq (c : Nat) : Nat := (!x c && decide (2 ≤ c) && x (c - 1)).toNat
/-- Canal libre con el vecino derecho ocupado. -/
def mDer (c : Nat) : Nat := (!x c && decide (c + 1 ≤ C) && x (c + 1)).toNat
/-- Canal libre marcado: algún vecino ocupado (lo que cuenta `CAI`). -/
def marca (c : Nat) : Nat :=
  (!x c && ((decide (2 ≤ c) && x (c - 1)) || (decide (c + 1 ≤ C) && x (c + 1)))).toNat
/-- Canal libre con los dos vecinos ocupados. -/
def doble (c : Nat) : Nat :=
  (!x c && (decide (2 ≤ c) && x (c - 1)) && (decide (c + 1 ≤ C) && x (c + 1))).toNat
/-- Canal libre con algún vecino libre. -/
def conLibre (c : Nat) : Nat :=
  (!x c && ((decide (2 ≤ c) && !x (c - 1)) || (decide (c + 1 ≤ C) && !x (c + 1)))).toNat
/-- Canal libre. -/
def libre (c : Nat) : Nat := (!x c).toNat
/-- Largo del bloque libre que termina en `c`. -/
def racha : Nat → Nat
  | 0 => 0
  | c + 1 => if x (c + 1) then 0 else racha c + 1

end

theorem marca_doble (C : Nat) (x : Nat → Bool) (c : Nat) :
    marca C x c + doble C x c = mIzq x c + mDer C x c := by
  unfold marca doble mIzq mDer
  generalize x c = a, x (c - 1) = l, x (c + 1) = r, decide (2 ≤ c) = p, decide (c + 1 ≤ C) = q
  revert a l r p q; decide

theorem doble_conLibre (C : Nat) (x : Nat → Bool) (c : Nat) :
    doble C x c + conLibre C x c ≤ libre x c := by
  unfold doble conLibre libre
  generalize x c = a, x (c - 1) = l, x (c + 1) = r, decide (2 ≤ c) = p, decide (c + 1 ≤ C) = q
  revert a l r p q; decide

theorem doble_le_mDer (C : Nat) (x : Nat → Bool) (c : Nat) : doble C x c ≤ mDer C x c := by
  unfold doble mDer
  generalize x c = a, x (c - 1) = l, x (c + 1) = r, decide (2 ≤ c) = p, decide (c + 1 ≤ C) = q
  revert a l r p q; decide

/-- Cada bloque termina: finales antes de `m` más `x m` igual a inicios hasta `m`. -/
theorem finales_inicios (x : Nat → Bool) (m : Nat) (hm : 1 ≤ m) :
    suma m (mIzq x) + (x m).toNat = suma m (ini x) := by
  induction m with
  | zero => omega
  | succ m ih =>
    rw [suma_succ, suma_succ]
    rcases Nat.eq_zero_or_pos m with h0 | h0
    · subst h0; simp [suma, mIzq, ini]
    · have := ih h0
      have e1 : mIzq x (m + 1) = (!x (m + 1) && x m).toNat := by
        simp only [mIzq, Nat.add_sub_cancel]
        have : decide (2 ≤ m + 1) = true := by simp; omega
        rw [this]; simp
      have e2 : ini x (m + 1) = (x (m + 1) && !x m).toNat := by
        simp only [ini, Nat.add_sub_cancel]
        have : decide (m + 1 = 1) = false := by simp; omega
        rw [this]; simp
      rw [e1, e2]
      generalize x m = a, x (m + 1) = b at *
      cases a <;> cases b <;> simp_all <;> omega

/-- Cada bloque empieza: inicios después del canal 1 más `x 1` igual a inicios. -/
theorem iniciosDer (C : Nat) (x : Nat → Bool) (hC : 1 ≤ C) :
    suma C (mDer C x) + (x 1).toNat = suma C (ini x) := by
  have pre : ∀ m, m + 1 ≤ C → suma m (mDer C x) + (x 1).toNat = suma (m + 1) (ini x) := by
    intro m
    induction m with
    | zero => intro _; simp [suma, ini]
    | succ m ih =>
      intro hm
      rw [suma_succ, suma_succ (m + 1)]
      have := ih (by omega)
      have e1 : mDer C x (m + 1) = (!x (m + 1) && x (m + 2)).toNat := by
        simp only [mDer]
        have : decide (m + 1 + 1 ≤ C) = true := by simp; omega
        rw [this]; simp
      have e2 : ini x (m + 1 + 1) = (x (m + 2) && !x (m + 1)).toNat := by
        simp only [ini, Nat.add_sub_cancel]
        have : decide (m + 1 + 1 = 1) = false := by simp
        rw [this]; simp
      rw [e1, e2]
      generalize x (m + 1) = a, x (m + 2) = b at *
      cases a <;> cases b <;> simp_all <;> omega
  obtain ⟨m, rfl⟩ : ∃ m, C = m + 1 := ⟨C - 1, by omega⟩
  rw [suma_succ, ← pre m (Nat.le_refl _)]
  have : mDer (m + 1) x (m + 1) = 0 := by
    unfold mDer
    have : decide (m + 1 + 1 ≤ m + 1) = false := by simp
    rw [this]; simp
  omega

theorem racha_le_libres (x : Nat → Bool) (m : Nat) : racha x m ≤ suma m (libre x) := by
  induction m with
  | zero => exact Nat.le_refl _
  | succ m ih =>
    simp only [racha, suma_succ, libre]
    cases x (m + 1) <;> simp <;> omega

/-- Una racha de dos o más canales libres solo tiene canales con vecino libre. -/
theorem racha_le_conLibre (C : Nat) (x : Nat → Bool) (m : Nat) (hm : m ≤ C) :
    (2 ≤ racha x m ∨ (m + 1 ≤ C ∧ x (m + 1) = false)) →
    racha x m ≤ suma m (conLibre C x) := by
  induction m with
  | zero => intro _; exact Nat.zero_le _
  | succ m ih =>
    intro h
    simp only [racha] at h ⊢
    rw [suma_succ]
    cases hx : x (m + 1)
    · simp only [hx, Bool.false_eq_true, if_false] at h ⊢
      rcases Nat.eq_zero_or_pos (racha x m) with h0 | h0
      · -- el bloque empieza en m + 1; h dice que m + 2 está libre
        rw [h0] at h
        rcases h with h | ⟨h1, h2⟩
        · omega
        · have : conLibre C x (m + 1) = 1 := by
            simp only [conLibre, hx, Nat.add_sub_cancel]
            have : decide (m + 1 + 1 ≤ C) = true := by simp; omega
            rw [this, h2]; simp
          omega
      · -- m está libre: racha x m ≥ 1 obliga a x m = false y m ≥ 1
        have hm1 : 1 ≤ m := by
          rcases Nat.eq_zero_or_pos m with e | e
          · subst e; simp [racha] at h0
          · exact e
        have hxm : x m = false := by
          obtain ⟨j, rfl⟩ : ∃ j, m = j + 1 := ⟨m - 1, by omega⟩
          simp only [racha] at h0
          cases hj : x (j + 1)
          · rfl
          · simp [hj] at h0
        have := ih (by omega) (Or.inr ⟨by omega, hx⟩)
        have : conLibre C x (m + 1) = 1 := by
          simp only [conLibre, hx, Nat.add_sub_cancel, hxm]
          have : decide (2 ≤ m + 1) = true := by simp; omega
          rw [this]; simp
        omega
    · simp

theorem maximo_racha (C : Nat) (x : Nat → Bool) :
    maximo C (racha x) ≤ suma C (libre x) ∧
    (maximo C (racha x) ≤ suma C (conLibre C x) ∨ maximo C (racha x) ≤ 1) := by
  constructor
  · exact maximo_le (fun i _ hi => Nat.le_trans (racha_le_libres x i) (suma_mono _ hi))
  · by_cases h : ∀ i, 1 ≤ i → i ≤ C → racha x i ≤ 1
    · exact Or.inr (maximo_le h)
    · left
      apply maximo_le
      intro i h1 h2
      by_cases hi : 2 ≤ racha x i
      · exact Nat.le_trans (racha_le_conLibre C x i h2 (Or.inl hi)) (suma_mono _ h2)
      · have hex : ∃ j, 1 ≤ j ∧ j ≤ C ∧ 2 ≤ racha x j := by
          apply Classical.byContradiction
          intro hn
          exact h (fun j a b => by
            have : ¬ 2 ≤ racha x j := fun hc => hn ⟨j, a, b, hc⟩
            omega)
        obtain ⟨j, hj1, hj2, hj⟩ := hex
        have := Nat.le_trans (racha_le_conLibre C x j hj2 (Or.inl hj)) (suma_mono _ hj2)
        omega

/-- Por operador: la suma de `CAO` más `BO[o, 1]` es el doble de los bloques. -/
theorem cao_ini (C : Nat) (b : Nat → Bool) (hC : 1 ≤ C) :
    suma C (fun c => if c < C then (b c != b (c + 1)).toNat else (b C).toNat) + (b 1).toNat =
      2 * suma C (ini b) := by
  have pre : ∀ m, suma m (fun c => (b c != b (c + 1)).toNat) + (b (m + 1)).toNat + (b 1).toNat =
      2 * suma (m + 1) (ini b) := by
    intro m
    induction m with
    | zero => simp [suma, ini]; cases b 1 <;> rfl
    | succ m ih =>
      rw [suma_succ, suma_succ (m + 1)]
      have e2 : ini b (m + 1 + 1) = (b (m + 2) && !b (m + 1)).toNat := by
        simp only [ini, Nat.add_sub_cancel]
        have : decide (m + 1 + 1 = 1) = false := by simp
        rw [this]; simp
      rw [e2]
      generalize b (m + 1) = a, b (m + 2) = d at *
      cases a <;> cases d <;> simp_all <;> omega
  obtain ⟨m, rfl⟩ : ∃ m, C = m + 1 := ⟨C - 1, by omega⟩
  rw [suma_succ]
  have e : suma m (fun c => if c < m + 1 then (b c != b (c + 1)).toNat else (b (m + 1)).toNat) =
      suma m (fun c => (b c != b (c + 1)).toNat) :=
    suma_congr (fun i _ hi => by simp only [show i < m + 1 from by omega, if_true])
  rw [e]
  have := pre m
  simp only [Nat.lt_irrefl, if_false]
  omega

/-- Quien tiene al menos un canal tiene al menos un bloque. -/
theorem ini_pos (b : Nat → Bool) (m : Nat) (h : 1 ≤ suma m (fun c => (b c).toNat)) :
    1 ≤ suma m (ini b) := by
  induction m with
  | zero => simp [suma] at h
  | succ m ih =>
    by_cases h' : 1 ≤ suma m (fun c => (b c).toNat)
    · have := ih h'
      have := suma_mono (ini b) (show m ≤ m + 1 by omega)
      omega
    · rw [suma_succ] at h
      have hb : b (m + 1) = true := by
        cases hb : b (m + 1)
        · simp [hb] at h; omega
        · rfl
      have : ini b (m + 1) = 1 := by
        simp only [ini, hb, Nat.add_sub_cancel, Bool.true_and]
        rcases Nat.eq_zero_or_pos m with e | e
        · subst e; rfl
        · have hbm : b m = false := by
            have := le_suma (fun c => (b c).toNat) e (Nat.le_refl m)
            cases hbm : b m
            · rfl
            · simp [hbm] at this; omega
          rw [hbm]; simp
      rw [suma_succ]; omega

end Lemas
