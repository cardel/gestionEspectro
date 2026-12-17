import Statement

/-! Hechos generales sobre `suma`, `algun` y `maximo`. -/

namespace Lemas
open Statement

theorem suma_succ (m : Nat) (f : Nat → Nat) : suma (m + 1) f = suma m f + f (m + 1) := rfl

theorem suma_zero_left (f : Nat → Nat) : suma 0 f = 0 := rfl

theorem suma_congr {m : Nat} {f g : Nat → Nat}
    (h : ∀ i, 1 ≤ i → i ≤ m → f i = g i) : suma m f = suma m g := by
  induction m with
  | zero => rfl
  | succ m ih =>
    rw [suma_succ, suma_succ, ih (fun i h1 h2 => h i h1 (by omega)), h (m + 1) (by omega) (by omega)]

theorem suma_le_suma {m : Nat} {f g : Nat → Nat}
    (h : ∀ i, 1 ≤ i → i ≤ m → f i ≤ g i) : suma m f ≤ suma m g := by
  induction m with
  | zero => exact Nat.le_refl _
  | succ m ih =>
    rw [suma_succ, suma_succ]
    have := ih (fun i h1 h2 => h i h1 (by omega))
    have := h (m + 1) (by omega) (by omega)
    omega

theorem suma_add (m : Nat) (f g : Nat → Nat) :
    suma m (fun i => f i + g i) = suma m f + suma m g := by
  induction m with
  | zero => rfl
  | succ m ih => rw [suma_succ, suma_succ, suma_succ, ih]; omega

theorem suma_comm (m l : Nat) (f : Nat → Nat → Nat) :
    suma m (fun i => suma l (fun j => f i j)) = suma l (fun j => suma m (fun i => f i j)) := by
  induction m with
  | zero =>
    show 0 = _
    induction l with
    | zero => rfl
    | succ l ih => rw [suma_succ, ← ih]; rfl
  | succ m ih =>
    rw [suma_succ, ih, ← suma_add]
    rfl

theorem suma_mono {m m' : Nat} (f : Nat → Nat) (h : m ≤ m') : suma m f ≤ suma m' f := by
  induction m' with
  | zero => have : m = 0 := by omega
            subst this; exact Nat.le_refl _
  | succ m' ih =>
    rcases Nat.lt_or_ge m (m' + 1) with h' | h'
    · have := ih (by omega); rw [suma_succ]; omega
    · have : m = m' + 1 := by omega
      subst this; exact Nat.le_refl _

theorem le_suma {m i : Nat} (f : Nat → Nat) (h1 : 1 ≤ i) (h2 : i ≤ m) : f i ≤ suma m f := by
  induction m with
  | zero => omega
  | succ m ih =>
    rw [suma_succ]
    rcases Nat.lt_or_ge i (m + 1) with h | h
    · have := ih (by omega); omega
    · have : i = m + 1 := by omega
      subst this; omega

theorem dos_le_suma {m i j : Nat} (f : Nat → Nat) (hi1 : 1 ≤ i) (hi2 : i ≤ m)
    (hj1 : 1 ≤ j) (hj2 : j ≤ m) (hij : i ≠ j) : f i + f j ≤ suma m f := by
  induction m with
  | zero => omega
  | succ m ih =>
    rw [suma_succ]
    by_cases hi : i = m + 1
    · subst hi
      have := le_suma f hj1 (show j ≤ m by omega); omega
    · by_cases hj : j = m + 1
      · subst hj
        have := le_suma f hi1 (show i ≤ m by omega); omega
      · have := ih (by omega) (by omega); omega

theorem suma_eq_zero {m : Nat} {f : Nat → Nat}
    (h : ∀ i, 1 ≤ i → i ≤ m → f i = 0) : suma m f = 0 := by
  rw [suma_congr (g := fun _ => 0) h]
  induction m with
  | zero => rfl
  | succ m ih => rw [suma_succ, ih (fun i h1 h2 => h i h1 (by omega))]

theorem suma_pos {m : Nat} {f : Nat → Nat} (h : 1 ≤ suma m f) :
    ∃ i, 1 ≤ i ∧ i ≤ m ∧ 1 ≤ f i := by
  induction m with
  | zero => simp [suma] at h
  | succ m ih =>
    rw [suma_succ] at h
    by_cases h' : 1 ≤ suma m f
    · obtain ⟨i, h1, h2, h3⟩ := ih h'; exact ⟨i, h1, by omega, h3⟩
    · exact ⟨m + 1, by omega, by omega, by omega⟩

theorem suma_const (m c : Nat) : suma m (fun _ => c) = m * c := by
  induction m with
  | zero => simp [suma]
  | succ m ih => rw [suma_succ, ih, Nat.succ_mul]

/-- Suma de una función 0/1 que vale 1 en a lo sumo un punto. -/
theorem suma_le_one {m : Nat} {f : Nat → Nat} (h1 : ∀ i, f i ≤ 1)
    (h : ∀ i j, 1 ≤ i → i ≤ m → 1 ≤ j → j ≤ m → i ≠ j → f i + f j ≤ 1) :
    suma m f ≤ 1 := by
  induction m with
  | zero => exact Nat.zero_le _
  | succ m ih =>
    rw [suma_succ]
    by_cases hz : f (m + 1) = 0
    · have := ih (fun i j a b c d e => h i j a (by omega) c (by omega) e); omega
    · have : suma m f = 0 := suma_eq_zero (fun i a b => by
        have := h i (m + 1) a (by omega) (by omega) (by omega) (by omega)
        omega)
      have := h1 (m + 1); omega

/-- Número de `c ∈ 1..C` con `a < c ≤ b`. -/
theorem suma_intervalo (C a b : Nat) (hb : b ≤ C) (hab : a ≤ b) :
    suma C (fun c => (decide (a < c ∧ c ≤ b)).toNat) = b - a := by
  induction C generalizing b with
  | zero => show 0 = b - a; omega
  | succ C ih =>
    rw [suma_succ]
    by_cases h : b ≤ C
    · rw [ih b h hab]
      have : decide (a < C + 1 ∧ C + 1 ≤ b) = false := by simp; omega
      rw [this]; rfl
    · have hb' : b = C + 1 := by omega
      subst hb'
      by_cases ha : a = C + 1
      · subst ha
        have : suma C (fun c => (decide (C + 1 < c ∧ c ≤ C + 1)).toNat) = 0 :=
          suma_eq_zero (fun i _ _ => by simp)
        rw [this]
        have : decide (C + 1 < C + 1 ∧ C + 1 ≤ C + 1) = false := by simp
        rw [this]; simp
      · have e : suma C (fun c => (decide (a < c ∧ c ≤ C + 1)).toNat) =
            suma C (fun c => (decide (a < c ∧ c ≤ C)).toNat) :=
          suma_congr (fun i _ hi => by
            have : (a < i ∧ i ≤ C + 1) ↔ (a < i ∧ i ≤ C) := by omega
            simp only [this])
        rw [e, ih C (Nat.le_refl _) (by omega)]
        have : decide (a < C + 1 ∧ C + 1 ≤ C + 1) = true := by simp; omega
        rw [this]; show C - a + 1 = C + 1 - a; omega

theorem algun_iff {m : Nat} {p : Nat → Bool} :
    algun m p = true ↔ ∃ i, 1 ≤ i ∧ i ≤ m ∧ p i = true := by
  induction m with
  | zero => simp only [algun]; constructor <;> (try intro h) <;> (try obtain ⟨i, h1, h2, _⟩ := h) <;> first | contradiction | omega
  | succ m ih =>
    simp only [algun, Bool.or_eq_true, ih]
    constructor
    · rintro (⟨i, h1, h2, h3⟩ | h)
      · exact ⟨i, h1, by omega, h3⟩
      · exact ⟨m + 1, by omega, by omega, h⟩
    · rintro ⟨i, h1, h2, h3⟩
      by_cases hi : i = m + 1
      · subst hi; exact Or.inr h3
      · exact Or.inl ⟨i, h1, by omega, h3⟩

theorem maximo_le {m K : Nat} {f : Nat → Nat} (h : ∀ i, 1 ≤ i → i ≤ m → f i ≤ K) :
    maximo m f ≤ K := by
  induction m with
  | zero => exact Nat.zero_le _
  | succ m ih =>
    simp only [maximo]
    have := ih (fun i a b => h i a (by omega))
    have := h (m + 1) (by omega) (by omega)
    omega

theorem le_maximo {m i : Nat} (f : Nat → Nat) (h1 : 1 ≤ i) (h2 : i ≤ m) :
    f i ≤ maximo m f := by
  induction m with
  | zero => omega
  | succ m ih =>
    simp only [maximo]
    rcases Nat.lt_or_ge i (m + 1) with h | h
    · have := ih (by omega); omega
    · have : i = m + 1 := by omega
      subst this; omega

end Lemas

namespace Lemas
open Statement

/-- Una suma con un solo término posiblemente no nulo. -/
theorem suma_unico {m i : Nat} {f : Nat → Nat} (h1 : 1 ≤ i) (h2 : i ≤ m)
    (h : ∀ j, 1 ≤ j → j ≤ m → j ≠ i → f j = 0) : suma m f = f i := by
  induction m with
  | zero => omega
  | succ m ih =>
    rw [suma_succ]
    by_cases hi : i = m + 1
    · subst hi
      rw [suma_eq_zero (fun j a b => h j a (by omega) (by omega))]; omega
    · rw [ih (by omega) (fun j a b c => h j a (by omega) c), h (m + 1) (by omega) (by omega) (by omega)]; rfl

end Lemas
