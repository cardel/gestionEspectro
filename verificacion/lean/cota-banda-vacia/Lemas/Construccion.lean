import Lemas.Inferior

/-! Las dos cadenas de `docs/validacion.md` y su costo.

Los operadores `1..n-1` forman una cadena desde el canal 1: el operador `o`
ocupa `pre (o - 1) + 1 .. pre (o - 1) + k o` y deja libre el canal `pre o`.
El operador `n` ocupa los `k n` últimos canales. Es la construcción del
documento con la cadena derecha reducida a un operador; `tests/` usa la mitad
de los operadores en cada cadena, con el mismo costo. -/

namespace Lemas
open Statement

/-- `pre k o = (k 1 + 1) + ... + (k o + 1)`. -/
def pre (k : Nat → Nat) : Nat → Nat
  | 0 => 0
  | o + 1 => pre k o + k (o + 1) + 1

/-- La asignación en dos cadenas. -/
def cadenas (C n : Nat) (k : Nat → Nat) (o c : Nat) : Bool :=
  if o < n then decide (pre k (o - 1) < c ∧ c ≤ pre k (o - 1) + k o)
  else decide (C - k n < c ∧ c ≤ C)

theorem pre_eq (k : Nat → Nat) (m : Nat) : pre k m = suma m k + m := by
  induction m with
  | zero => rfl
  | succ m ih => simp only [pre, suma_succ, ih]; omega

theorem pre_mono (k : Nat → Nat) {a b : Nat} (h : a ≤ b) : pre k a ≤ pre k b := by
  induction b with
  | zero => have : a = 0 := by omega
            subst this; exact Nat.le_refl _
  | succ b ih =>
    rcases Nat.lt_or_ge a (b + 1) with h' | h'
    · have := ih (by omega); simp only [pre]; omega
    · have : a = b + 1 := by omega
      subst this; exact Nat.le_refl _

theorem pre_succ' (k : Nat → Nat) {o : Nat} (h : 1 ≤ o) : pre k o = pre k (o - 1) + k o + 1 := by
  obtain ⟨j, rfl⟩ : ∃ j, o = j + 1 := ⟨o - 1, by omega⟩
  rfl

theorem ubicar (k : Nat → Nat) (m c : Nat) (h1 : 1 ≤ c) (h2 : c ≤ pre k m) :
    ∃ o, 1 ≤ o ∧ o ≤ m ∧ pre k (o - 1) < c ∧ c ≤ pre k o := by
  induction m with
  | zero => simp [pre] at h2; omega
  | succ m ih =>
    by_cases h : c ≤ pre k m
    · obtain ⟨o, a, b, d, e⟩ := ih h; exact ⟨o, a, by omega, d, e⟩
    · exact ⟨m + 1, by omega, Nat.le_refl _, by simp only [Nat.add_sub_cancel]; omega, h2⟩

theorem racha_ge (x : Nat → Bool) {a b : Nat} (ha : 1 ≤ a) (hab : a ≤ b)
    (h : ∀ c, a ≤ c → c ≤ b → x c = false) : b - a + 1 ≤ racha x b := by
  induction b with
  | zero => omega
  | succ b ih =>
    simp only [racha, h (b + 1) hab (Nat.le_refl _)]
    simp only [Bool.false_eq_true, if_false]
    by_cases hb : a ≤ b
    · have := ih hb (fun c h1 h2 => h c h1 (by omega)); omega
    · omega

/-- Un intervalo `a + 1 .. b` con `a < b` tiene un solo inicio de bloque. -/
theorem ini_intervalo (C a b : Nat) (hab : a < b) (hb : b ≤ C) :
    suma C (ini (fun c => decide (a < c ∧ c ≤ b))) = 1 := by
  have : ∀ c, 1 ≤ c → c ≤ C →
      ini (fun c => decide (a < c ∧ c ≤ b)) c = (decide (a < c ∧ c ≤ a + 1)).toNat := by
    intro c h1 _
    show (decide (a < c ∧ c ≤ b) && (decide (c = 1) || !decide (a < c - 1 ∧ c - 1 ≤ b))).toNat = _
    by_cases hc : c = 1
    · subst hc; by_cases ha : a = 0 <;> simp [ha] <;> omega
    · rw [show decide (c = 1) = false from decide_eq_false hc]
      by_cases h : a < c ∧ c ≤ b
      · rw [show decide (a < c ∧ c ≤ b) = true from decide_eq_true h]
        by_cases h' : c = a + 1
        · rw [show decide (a < c - 1 ∧ c - 1 ≤ b) = false from decide_eq_false (by omega),
            show decide (a < c ∧ c ≤ a + 1) = true from decide_eq_true (by omega)]
          rfl
        · rw [show decide (a < c - 1 ∧ c - 1 ≤ b) = true from decide_eq_true (by omega),
            show decide (a < c ∧ c ≤ a + 1) = false from decide_eq_false (by omega)]
          rfl
      · rw [show decide (a < c ∧ c ≤ b) = false from decide_eq_false h,
          show decide (a < c ∧ c ≤ a + 1) = false from decide_eq_false (by omega)]
        rfl
  rw [suma_congr this, suma_intervalo C a (a + 1) (by omega) (by omega)]; omega

section
variable {C n tope : Nat} {k : Nat → Nat}

theorem cabe (hn : 2 ≤ n) (hC : suma n k + n ≤ C) : pre k (n - 1) + k n + 1 ≤ C := by
  rw [pre_eq]
  obtain ⟨j, rfl⟩ : ∃ j, n = j + 1 := ⟨n - 1, by omega⟩
  simp only [Nat.add_sub_cancel]
  rw [suma_succ] at hC; omega

theorem lejos (hn : 2 ≤ n) (hC : suma n k + n ≤ C) {o p c c' : Nat} (ho : 1 ≤ o) (hop : o < p) (hp : p ≤ n)
    (h1 : cadenas C n k o c = true) (h2 : cadenas C n k p c' = true) : c + 2 ≤ c' := by
  have hcabe := cabe hn hC
  have hpo := pre_succ' k ho
  have hon : o < n := by omega
  simp only [cadenas, hon, if_true, decide_eq_true_eq] at h1
  by_cases hpn : p < n
  · simp only [cadenas, hpn, if_true, decide_eq_true_eq] at h2
    have := pre_mono k (show o ≤ p - 1 by omega)
    omega
  · simp only [cadenas, hpn, if_false, decide_eq_true_eq] at h2
    have := pre_mono k (show o ≤ n - 1 by omega)
    omega

theorem cadenas_factible (hn : 2 ≤ n) (hk : ∀ o, 1 ≤ o → o ≤ n → 1 ≤ k o ∧ k o ≤ tope)
    (hC : suma n k + n ≤ C) : Factible C n k tope (cadenas C n k) := by
  have hcabe := cabe hn hC
  have hex : ∀ o, 1 ≤ o → o ≤ n → canalesDe C (cadenas C n k) o = k o := by
    intro o h1 h2
    unfold canalesDe
    by_cases hon : o < n
    · simp only [cadenas, hon, if_true]
      have := pre_mono k (show o ≤ n - 1 by omega)
      have := pre_succ' k h1
      rw [suma_intervalo C _ _ (by omega) (by omega)]; omega
    · have : o = n := by omega
      subst this
      simp only [cadenas, Nat.lt_irrefl, if_false]
      rw [suma_intervalo C _ _ (Nat.le_refl _) (by omega)]; omega
  -- dos operadores distintos nunca quedan a distancia menor que 2
  have dist : ∀ o p c c', 1 ≤ o → o ≤ n → 1 ≤ p → p ≤ n → o ≠ p →
      cadenas C n k o c = true → cadenas C n k p c' = true → c + 2 ≤ c' ∨ c' + 2 ≤ c := by
    intro o p c c' h1 h2 h3 h4 hne ho hp
    rcases Nat.lt_or_gt_of_ne hne with h | h
    · exact Or.inl (lejos hn hC h1 h h4 ho hp)
    · exact Or.inr (lejos hn hC h3 h h2 hp ho)
  refine ⟨?_, ?_, ?_, hex, ?_, ?_⟩
  · intro c _ _
    apply suma_le_one
    · intro i; cases cadenas C n k i c <;> decide
    · intro i j h1 h2 h3 h4 hij
      cases hi : cadenas C n k i c
      · cases cadenas C n k j c <;> decide
      · cases hj : cadenas C n k j c
        · decide
        · have := dist i j c c h1 h2 h3 h4 hij hi hj; omega
  · omega
  · intro o h1 h2; exact (hk o h1 h2).2
  · intro o p h1 h2 h3 h4 hne c _ _
    constructor
    · intro _
      cases ho : cadenas C n k o c
      · cases cadenas C n k p (c - 1) <;> decide
      · cases hp : cadenas C n k p (c - 1)
        · decide
        · have := dist o p c (c - 1) h1 h2 h3 h4 (Ne.symm hne) ho hp; omega
    · intro _
      cases ho : cadenas C n k o c
      · cases cadenas C n k p (c + 1) <;> decide
      · cases hp : cadenas C n k p (c + 1)
        · decide
        · have := dist o p c (c + 1) h1 h2 h3 h4 (Ne.symm hne) ho hp; omega
  · intro o h1 h2; rw [hex o h1 h2]; exact (hk o h1 h2).2

theorem cadenas_costo (hn : 2 ≤ n) (hk : ∀ o, 1 ≤ o → o ≤ n → 1 ≤ k o ∧ k o ≤ tope)
    (hC : suma n k + n ≤ C) : costoT C n (cadenas C n k) ≤ cota n k := by
  have hF := cadenas_factible hn hk hC
  have hcabe := cabe hn hC
  have hC1 : 1 ≤ C := by omega
  have hkn := hk n (by omega) (Nat.le_refl _)
  let P := pre k (n - 1)
  have hPn : pre k (n - 1) ≥ n - 1 := by rw [pre_eq]; omega
  -- bloques: uno por operador
  have hB : suma C (ini (ocupado n (cadenas C n k))) = n := by
    rw [← bloques_eq hF]
    have : ∀ o, 1 ≤ o → o ≤ n → suma C (ini (cadenas C n k o)) = 1 := by
      intro o h1 h2
      by_cases hon : o < n
      · have e : cadenas C n k o = fun c => decide (pre k (o - 1) < c ∧ c ≤ pre k (o - 1) + k o) := by
          funext c; simp [cadenas, hon]
        rw [e]
        have := pre_mono k (show o ≤ n - 1 by omega)
        have := pre_succ' k h1
        have := (hk o h1 h2).1
        exact ini_intervalo C _ _ (by omega) (by omega)
      · have e : cadenas C n k o = fun c => decide (C - k n < c ∧ c ≤ C) := by
          funext c; simp [cadenas, hon]
        rw [e]; exact ini_intervalo C _ _ (by omega) (Nat.le_refl _)
    rw [suma_congr (g := fun _ => 1) this, suma_const]; omega
  -- los extremos están ocupados
  have hx1 : ocupado n (cadenas C n k) 1 = true := by
    apply (ocupado_iff n (cadenas C n k) 1).mpr
    refine ⟨1, Nat.le_refl _, by omega, ?_⟩
    have := (hk 1 (Nat.le_refl _) (by omega)).1
    simp [cadenas, show 1 < n by omega, pre]; omega
  have hxC : ocupado n (cadenas C n k) C = true := by
    apply (ocupado_iff n (cadenas C n k) C).mpr
    refine ⟨n, by omega, Nat.le_refl _, ?_⟩
    simp [cadenas]; omega
  -- el hueco P .. C - k n está libre
  have hlibre : ∀ c, pre k (n - 1) ≤ c → c ≤ C - k n → ocupado n (cadenas C n k) c = false := by
    intro c h1 h2
    cases hx : ocupado n (cadenas C n k) c
    · rfl
    · obtain ⟨o, o1, o2, ho⟩ := (ocupado_iff n (cadenas C n k) c).mp hx
      by_cases hon : o < n
      · simp only [cadenas, hon, if_true, decide_eq_true_eq] at ho
        have := pre_mono k (show o ≤ n - 1 by omega)
        have := pre_succ' k o1
        omega
      · simp only [cadenas, hon, if_false, decide_eq_true_eq] at ho
        omega
  have hL : C - k n - pre k (n - 1) + 1 ≤ maximo C (racha (ocupado n (cadenas C n k))) := by
    have := racha_ge (ocupado n (cadenas C n k)) (a := pre k (n - 1)) (b := C - k n)
      (by have := pre_succ' k (show 1 ≤ 1 by omega); have := pre_mono k (show 1 ≤ n - 1 by omega)
          omega) (by omega) hlibre
    have := le_maximo (racha (ocupado n (cadenas C n k))) (show 1 ≤ C - k n by omega)
      (show C - k n ≤ C by omega)
    omega
  -- un canal libre con vecino libre está en el hueco
  have hcnt : suma C (conLibre C (ocupado n (cadenas C n k))) ≤ C - k n - pre k (n - 1) + 1 := by
    have : ∀ c, 1 ≤ c → c ≤ C → conLibre C (ocupado n (cadenas C n k)) c ≤
        (decide (pre k (n - 1) - 1 < c ∧ c ≤ C - k n)).toNat := by
      intro c h1 h2
      by_cases hin : pre k (n - 1) - 1 < c ∧ c ≤ C - k n
      · rw [show decide (pre k (n - 1) - 1 < c ∧ c ≤ C - k n) = true from decide_eq_true hin]
        exact Bool.toNat_le _
      · rw [show decide (pre k (n - 1) - 1 < c ∧ c ≤ C - k n) = false from decide_eq_false hin]
        unfold conLibre
        cases hx : ocupado n (cadenas C n k) c
        · -- c libre fuera del hueco: c < P y es un separador
          have hcn : c ≤ C - k n := by
            apply Classical.byContradiction; intro hh
            have := (ocupado_iff n (cadenas C n k) c).mpr ⟨n, by omega, Nat.le_refl _, by simp [cadenas]; omega⟩
            rw [hx] at this; exact absurd this (by decide)
          have hcP : c < pre k (n - 1) := by omega
          obtain ⟨o, o1, o2, ho1, ho2⟩ := ubicar k (n - 1) c h1 (by omega)
          have hpo := pre_succ' k o1
          have hko := (hk o o1 (by omega)).1
          have hc : c = pre k o := by
            apply Classical.byContradiction; intro hne
            have := (ocupado_iff n (cadenas C n k) c).mpr ⟨o, o1, by omega, by
              simp [cadenas, show o < n by omega]; omega⟩
            rw [hx] at this; exact absurd this (by decide)
          have ho' : o + 1 ≤ n - 1 := by
            apply Classical.byContradiction; intro hh
            have := pre_mono k (show n - 1 ≤ o by omega); omega
          have hko1 := (hk (o + 1) (by omega) (by omega)).1
          have hizq : ocupado n (cadenas C n k) (c - 1) = true :=
            (ocupado_iff n (cadenas C n k) _).mpr ⟨o, o1, by omega, by
              simp [cadenas, show o < n by omega]; omega⟩
          have hder : ocupado n (cadenas C n k) (c + 1) = true :=
            (ocupado_iff n (cadenas C n k) _).mpr ⟨o + 1, by omega, by omega, by
              simp [cadenas, show o + 1 < n by omega]; omega⟩
          simp [hizq, hder]
        · simp
    have := suma_le_suma this
    rw [suma_intervalo C _ _ (by omega) (by omega)] at this
    omega
  -- libres = dobles + con vecino libre, porque los extremos están ocupados
  have hFD : suma C (libre (ocupado n (cadenas C n k))) ≤
      suma C (doble C (ocupado n (cadenas C n k))) + suma C (conLibre C (ocupado n (cadenas C n k))) := by
    rw [← suma_add]
    apply suma_le_suma
    intro c h1 h2
    by_cases hc1 : c = 1
    · subst hc1; simp [libre, hx1]
    · by_cases hcC : c = C
      · subst hcC; simp [libre, hxC]
      · unfold libre doble conLibre
        have e1 : decide (2 ≤ c) = true := by simp; omega
        have e2 : decide (c + 1 ≤ C) = true := by simp; omega
        rw [e1, e2]
        generalize ocupado n (cadenas C n k) c = a, ocupado n (cadenas C n k) (c - 1) = l,
          ocupado n (cadenas C n k) (c + 1) = r
        revert a l r; decide
  have c1 := cost1_eq hF hC1
  have c2 := cost2_eq C n (cadenas C n k)
  have c3 := cost3_eq hF
  have hO := libres_mas_demanda hF
  have hfi := finales_inicios (ocupado n (cadenas C n k)) C hC1
  have hde := iniciosDer C (ocupado n (cadenas C n k)) hC1
  have hmd : suma C (marca C (ocupado n (cadenas C n k))) + suma C (doble C (ocupado n (cadenas C n k))) =
      suma C (mIzq (ocupado n (cadenas C n k))) + suma C (mDer C (ocupado n (cadenas C n k))) := by
    rw [← suma_add, ← suma_add]; exact suma_congr (fun c _ _ => marca_doble C _ c)
  have hLF := (maximo_racha C (ocupado n (cadenas C n k))).1
  rw [hx1] at hde; rw [hxC] at hfi
  unfold cota costoT
  rw [c1, c2, c3]
  simp only [Bool.toNat_true] at hde hfi
  have key : suma C (ini (ocupado n (cadenas C n k))) +
      (C - maximo C (racha (ocupado n (cadenas C n k)))) +
      suma C (marca C (ocupado n (cadenas C n k))) ≤ suma n k + 3 * n - 2 := by omega
  omega

end

theorem cota_alcanzable_prueba : CotaAlcanzable := by
  intro C n tope k hn hk hC
  refine ⟨cadenas C n k, cadenas_factible hn hk hC, ?_⟩
  apply Nat.le_antisymm (cadenas_costo hn hk hC)
  exact cota_inferior_prueba C n tope k _ (by omega) (fun o a b => (hk o a b).1) hC
    (cadenas_factible hn hk hC)

end Lemas
