/-!
# Cota inferior de costo para banda vacía: definiciones y enunciados

Este es el archivo que una persona lee contra el trabajo de grado (capítulo 4),
contra `solver/asignacion.mzn` y contra la sección *Cota inferior para banda
vacía* de `docs/validacion.md`. Lean comprueba las demostraciones de
`Solution.lean`; nada comprueba que este archivo diga lo mismo que esos textos.

Alcance de la abstracción. Banda vacía: `CP = BI = CI = CR = 0` y `AP = 0`;
los `n` operadores son solicitantes nuevos (`enOPi` verdadero, `enOPp` falso);
`R = 1` y `Sep = 1`. Con esos datos las restricciones (4.1), (4.2) y (4.4) del
modelo no restringen nada y se omiten. Los pesos son los de la sección 9.2:
`peso1 = peso2 = peso3 = 33`.

Índices como en el modelo: operadores `o ∈ 1..n` (`OPT = 1..nOp`), canales
`c ∈ 1..C` (`CANALES = 1..C`). Una asignación es `BO : Nat → Nat → Bool`,
`BO o c` verdadero si el canal `c` va al operador `o` (`BO[o, c] = 1`); los
valores fuera de esos rangos no intervienen en ninguna definición. El modelo no
exige que los canales de un operador sean contiguos, y la abstracción tampoco.
Las líneas citadas son las de `solver/asignacion.mzn`.
-/

namespace Statement

/-- `suma m f = f 1 + ... + f m`: la `sum(i in 1..m)` del modelo. -/
def suma : Nat → (Nat → Nat) → Nat
  | 0, _ => 0
  | m + 1, f => suma m f + f (m + 1)

/-- `algun m p`: existe `i ∈ 1..m` con `p i` (el `exists(o in OPT)` del modelo). -/
def algun : Nat → (Nat → Bool) → Bool
  | 0, _ => false
  | m + 1, p => algun m p || p (m + 1)

/-- `maximo m f`: el mayor de `f 1, ..., f m` (0 si `m = 0`); `max(CLM)`, línea 106. -/
def maximo : Nat → (Nat → Nat) → Nat
  | 0, _ => 0
  | m + 1, f => max (maximo m f) (f (m + 1))

/-- Operadores en el canal `c`: `sum(o in OPT)(BO[o, c])`, líneas 57 y 87. -/
def ocupacion (n : Nat) (BO : Nat → Nat → Bool) (c : Nat) : Nat :=
  suma n (fun o => (BO o c).toNat)

/-- Canales asignados al operador `o`: `sum(c in CANALES)(BO[o, c])`. -/
def canalesDe (C : Nat) (BO : Nat → Nat → Bool) (o : Nat) : Nat :=
  suma C (fun c => (BO o c).toNat)

/-- Asignación factible en banda vacía con `R = 1`, `Sep = 1`, `AP = 0`.
`k o` es `Req[o]`, el número de canales que pide el operador `o`. -/
structure Factible (C n : Nat) (k : Nat → Nat) (tope : Nat)
    (BO : Nat → Nat → Bool) : Prop where
  /-- (4.3), línea 57, con `CP = 0` y `R = 1`. -/
  capacidad : ∀ c, 1 ≤ c → c ≤ C → ocupacion n BO c ≤ 1
  /-- Restricción implícita de demanda, línea 63: `sum(Req) ≤ sum(R - CP) = C`. -/
  demanda : suma n k ≤ C
  /-- Restricción implícita de tope, línea 66, con `BI = 0` y `AP = 0`. -/
  topeImplicito : ∀ o, 1 ≤ o → o ≤ n → k o ≤ tope
  /-- (4.5), línea 74: cada solicitante nuevo recibe exactamente `Req[o]` canales. -/
  exacta : ∀ o, 1 ≤ o → o ≤ n → canalesDe C BO o = k o
  /-- (4.7), línea 79, con `Sep = 1` (único valor `s = 1`). -/
  separacion : ∀ o p, 1 ≤ o → o ≤ n → 1 ≤ p → p ≤ n → p ≠ o →
    ∀ c, 1 ≤ c → c ≤ C →
      (c - 1 ≥ 1 → (BO o c).toNat + (BO p (c - 1)).toNat ≤ 1) ∧
      (c + 1 ≤ C → (BO o c).toNat + (BO p (c + 1)).toNat ≤ 1)
  /-- (4.8), línea 84, con `AP = 0`. -/
  tope : ∀ o, 1 ≤ o → o ≤ n → canalesDe C BO o ≤ tope

/-- `CAO[o, c]`, líneas 89 a 91: cambio entre `c` y `c + 1`; en `c = C`, `BO[o, C]`. -/
def cao (C : Nat) (BO : Nat → Nat → Bool) (o c : Nat) : Nat :=
  if c < C then (BO o c != BO o (c + 1)).toNat else (BO o C).toNat

/-- (4.9), línea 105: `cost1 = (sum(o, c)(CAO[o, c]) + 1) div 2`. -/
def cost1 (C n : Nat) (BO : Nat → Nat → Bool) : Nat :=
  (suma n (fun o => suma C (fun c => cao C BO o c)) + 1) / 2

/-- `EC[c]`, línea 87, con `CP = 0`: el canal `c` está libre. -/
def EC (n : Nat) (BO : Nat → Nat → Bool) (c : Nat) : Bool :=
  decide (ocupacion n BO c < 1)

/-- `CLM[c]`, líneas 93 a 95: largo del bloque libre que termina en `c`.
`CLM[1] = EC[1]` es el caso `c = 1` con `clm 0 = 0`. -/
def clm (n : Nat) (BO : Nat → Nat → Bool) : Nat → Nat
  | 0 => 0
  | c + 1 => if EC n BO (c + 1) then clm n BO c + 1 else 0

/-- (4.10), línea 106: `cost2 = C - max(CLM)`. -/
def cost2 (C n : Nat) (BO : Nat → Nat → Bool) : Nat :=
  C - maximo C (clm n BO)

/-- `CAI[c]`, líneas 97 a 103, con `Sep = 1`: algún operador tiene el canal
vecino `c - 1` (o `c + 1`) y no tiene `c`. -/
def CAI (C n : Nat) (BO : Nat → Nat → Bool) (c : Nat) : Bool :=
  algun n (fun o =>
    (decide (c - 1 ≥ 1) && BO o (c - 1) && !BO o c) ||
    (decide (c + 1 ≤ C) && BO o (c + 1) && !BO o c))

/-- (4.11), línea 107: `cost3 = sum(c)(CAI[c])`. -/
def cost3 (C n : Nat) (BO : Nat → Nat → Bool) : Nat :=
  suma C (fun c => (CAI C n BO c).toNat)

/-- (4.12), línea 108, con los pesos de la sección 9.2: 33, 33 y 33. -/
def costoT (C n : Nat) (BO : Nat → Nat → Bool) : Nat :=
  33 * cost1 C n BO + 33 * cost2 C n BO + 33 * cost3 C n BO

/-- La cota de `docs/validacion.md`: `33 (sum k + 3n - 2)`. -/
def cota (n : Nat) (k : Nat → Nat) : Nat :=
  33 * (suma n k + 3 * n - 2)

/-- Enunciado tal como está en `docs/validacion.md`, sección *Cota inferior
para banda vacía*: banda vacía, `R = 1`, `Sep = 1`, `n ≥ 2` y pesos 33, sin
hipótesis sobre `C`. Se agrega `k o ≥ 1`, que el documento da por supuesto.
`Solution.cota_documento_falsa` prueba que es falso. -/
def CotaComoEnDocumento : Prop :=
  ∀ (C n tope : Nat) (k : Nat → Nat) (BO : Nat → Nat → Bool),
    2 ≤ n → (∀ o, 1 ≤ o → o ≤ n → 1 ≤ k o) →
    Factible C n k tope BO → cota n k ≤ costoT C n BO

/-- Cota inferior con la hipótesis que le falta al documento: `C ≥ sum k + n`,
es decir, al menos un canal más que el empaquetamiento sin holgura
`C = sum k + n - 1`. Vale desde `n ≥ 1`. -/
def CotaInferior : Prop :=
  ∀ (C n tope : Nat) (k : Nat → Nat) (BO : Nat → Nat → Bool),
    1 ≤ n → (∀ o, 1 ≤ o → o ≤ n → 1 ≤ k o) → suma n k + n ≤ C →
    Factible C n k tope BO → cota n k ≤ costoT C n BO

/-- La cota se alcanza (dos cadenas de bloques, una desde el canal 1 y otra
que termina en el canal `C`), con `n ≥ 2`, `1 ≤ k o ≤ tope` y `C ≥ sum k + n`. -/
def CotaAlcanzable : Prop :=
  ∀ (C n tope : Nat) (k : Nat → Nat),
    2 ≤ n → (∀ o, 1 ≤ o → o ≤ n → 1 ≤ k o ∧ k o ≤ tope) → suma n k + n ≤ C →
    ∃ BO, Factible C n k tope BO ∧ costoT C n BO = cota n k

/-- E10 (tabla 9.1, `solver/data/tg-e10.dzn`): 480 canales, 8 operadores con
8 canales cada uno, tope 10. -/
def FactibleE10 (BO : Nat → Nat → Bool) : Prop :=
  Factible 480 8 (fun _ => 8) 10 BO

/-- La tabla 9.15 da 2508 para E10. La cota de E10 es 2838, toda asignación
factible cuesta al menos eso, ninguna cuesta 2508 y alguna cuesta 2838. -/
def E10Imposible : Prop :=
  cota 8 (fun _ => 8) = 2838 ∧
  (∀ BO, FactibleE10 BO → 2838 ≤ costoT 480 8 BO ∧ costoT 480 8 BO ≠ 2508) ∧
  (∃ BO, FactibleE10 BO ∧ costoT 480 8 BO = 2838)

end Statement
