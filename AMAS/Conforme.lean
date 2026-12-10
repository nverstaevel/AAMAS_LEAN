import AMAS.Tube

/-! # La borne conforme adaptative : un agent qui tient sa promesse, sur toute suite

Le bouclier (`CommandeApprise.bouclier`, `Tube.bouclier_tube`) suppose que l'erreur
qu'annonce chaque agent contexte couvre l'erreur réelle. Rien ne le garantit : un
agent peut se tromper sur sa propre erreur. On remplace l'erreur annoncée par une
**borne conforme adaptative** (Gibbs et Candès, 2021) : après chaque pas, l'agent
compare l'erreur réelle `r t` à sa borne `q t` ;

* s'il l'a ratée (`q t < r t`), il monte sa borne de `a` ;
* sinon, il la baisse de `b`.

Le taux visé de pas ratés est `α = b / (a + b)` (par exemple `a = 19`, `b = 1` : 5 %).
Tout est en entiers (en unités de l'erreur, par exemple le millimètre), comme le reste
de la chaîne de preuve.

1. **Télescopage.** Après `n` pas, `q n = q 0 + (a + b) · (ratés n) − b · n`
   (`borne_telescope`) : la borne garde la trace exacte de ses ratés.
2. **La borne reste bornée** si les erreurs réelles sont entre `0` et `R`
   (`borne_bornee`) : quand elle est trop haute, elle ne rate plus et descend ; trop
   basse, elle rate et monte.
3. **Garantie sur toute suite.** Le nombre de pas ratés reste à moins de `R + a + b`
   du nombre visé : `|(a + b) · ratés n − b · n| ≤ R + a + b` (`rates_proches`), donc le
   taux de ratés tend vers `α`, à `(R + a + b) / ((a + b) n)` près. Aucune hypothèse de
   probabilité, d'indépendance ou d'échangeabilité : la suite des erreurs peut être
   quelconque, adverse, ou changer avec la dynamique (le vent, une panne). C'est ce qui
   la rend utilisable en boucle fermée, où les données dépendent du contrôleur.
4. **Le lien avec le bouclier.** Un pas où la borne tient et où le plan garde la marge
   `q t` ne franchit pas la limite (`pas_sur`) ; donc les pas qui la franchissent sont
   au plus les pas ratés (`violations_au_plus_rates`), dont le nombre est borné par 3.
5. **La criticité.** Le taux de ratés récent comparé à `α` dit à quel point l'agent
   rate sa promesse ; la mise à jour de la borne est l'action qui le ramène vers `α`.
-/

namespace AMAS
namespace Conforme

/-- La borne conforme adaptative, pas à pas : `+a` après un raté, `−b` sinon. -/
def borneC (a b q₀ : Int) (r : Nat → Int) : Nat → Int
  | 0 => q₀
  | n + 1 => if borneC a b q₀ r n < r n then borneC a b q₀ r n + a else borneC a b q₀ r n - b

/-- Combien de pas, parmi les `n` premiers, vérifient `P`. -/
def compte (P : Nat → Prop) [DecidablePred P] : Nat → Nat
  | 0 => 0
  | n + 1 => compte P n + if P n then 1 else 0

/-- Les pas ratés : l'erreur réelle a dépassé la borne. -/
def rates (a b q₀ : Int) (r : Nat → Int) (n : Nat) : Nat :=
  compte (fun t => borneC a b q₀ r t < r t) n

/-- **Télescopage** : la borne garde la trace exacte de ses ratés. -/
theorem borne_telescope (a b q₀ : Int) (r : Nat → Int) (n : Nat) :
    borneC a b q₀ r n = q₀ + (a + b) * (rates a b q₀ r n : Int) - b * (n : Int) := by
  induction n with
  | zero => simp [borneC, rates, compte]
  | succ n ih =>
    simp only [borneC, rates, compte] at ih ⊢
    by_cases h : borneC a b q₀ r n < r n
    · simp only [h, ite_true]
      push_cast
      simp only [Int.mul_add, Int.mul_one]
      omega
    · simp only [h, ite_false]
      push_cast
      simp only [Int.mul_add, Int.mul_one, Int.mul_zero]
      omega

/-- **La borne reste dans `[−b, R + a]`** si les erreurs réelles sont dans `[0, R]`
et qu'elle y part. -/
theorem borne_bornee (a b q₀ R : Int) (r : Nat → Int) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hr : ∀ t, 0 ≤ r t ∧ r t ≤ R) (h₀ : -b ≤ q₀ ∧ q₀ ≤ R + a) (n : Nat) :
    -b ≤ borneC a b q₀ r n ∧ borneC a b q₀ r n ≤ R + a := by
  induction n with
  | zero => simpa [borneC] using h₀
  | succ n ih =>
    have hn := hr n
    simp only [borneC]
    by_cases h : borneC a b q₀ r n < r n
    · simp only [h, ite_true]; omega
    · simp only [h, ite_false]; omega

/-- **Garantie sur toute suite** : le nombre de pas ratés reste à moins de `R + a + b`
du nombre visé, `α n` avec `α = b / (a + b)`. -/
theorem rates_proches (a b q₀ R : Int) (r : Nat → Int) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hr : ∀ t, 0 ≤ r t ∧ r t ≤ R) (h₀ : -b ≤ q₀ ∧ q₀ ≤ R + a) (n : Nat) :
    (a + b) * (rates a b q₀ r n : Int) - b * (n : Int) ≤ R + a + b ∧
    -(R + a + b) ≤ (a + b) * (rates a b q₀ r n : Int) - b * (n : Int) := by
  have ht := borne_telescope a b q₀ r n
  have hb' := borne_bornee a b q₀ R r ha hb hr h₀ n
  omega

/-- Compter des pas plus rares en donne moins. -/
theorem compte_mono (P Q : Nat → Prop) [DecidablePred P] [DecidablePred Q]
    (h : ∀ t, P t → Q t) (n : Nat) : compte P n ≤ compte Q n := by
  induction n with
  | zero => simp [compte]
  | succ n ih =>
    simp only [compte]
    by_cases hp : P n
    · simp [hp, h n hp]; omega
    · by_cases hq : Q n <;> simp [hp, hq] <;> omega

/-- **Un pas sûr** : si le plan garde la marge `q` avant la limite, que la vraie valeur
s'écarte de la prévue d'au plus l'erreur réelle `r`, et que la borne la couvre, la
limite tient. C'est le bouclier sur un pas, avec la borne conforme pour marge. -/
theorem pas_sur {prevue vraie r q Lim : Int} (hm : prevue + q ≤ Lim)
    (he : vraie ≤ prevue + r) (hc : r ≤ q) : vraie ≤ Lim := by
  omega

/-- **Les violations sont au plus les ratés.** À chaque pas, le plan garde la marge de
la borne conforme ; alors les pas qui franchissent la limite sont des pas où la borne a
été ratée. Avec `rates_proches`, leur nombre est borné sur toute suite. -/
theorem violations_au_plus_rates (a b q₀ Lim : Int) (r : Nat → Int)
    (prevue vraie : Nat → Int)
    (hm : ∀ t, prevue t + borneC a b q₀ r t ≤ Lim)
    (he : ∀ t, vraie t ≤ prevue t + r t) (n : Nat) :
    compte (fun t => Lim < vraie t) n ≤ rates a b q₀ r n := by
  apply compte_mono
  intro t hv
  have h1 := hm t; have h2 := he t
  omega

/-- **En taux** : sur `n` pas, au plus `(b n + R + a + b) / (a + b)` violations, quelle
que soit la suite des erreurs. -/
theorem violations_bornees (a b q₀ R Lim : Int) (r : Nat → Int)
    (prevue vraie : Nat → Int) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hr : ∀ t, 0 ≤ r t ∧ r t ≤ R) (h₀ : -b ≤ q₀ ∧ q₀ ≤ R + a)
    (hm : ∀ t, prevue t + borneC a b q₀ r t ≤ Lim)
    (he : ∀ t, vraie t ≤ prevue t + r t) (n : Nat) :
    (a + b) * (compte (fun t => Lim < vraie t) n : Int) ≤ b * (n : Int) + R + a + b := by
  have hv := violations_au_plus_rates a b q₀ Lim r prevue vraie hm he n
  have hp := (rates_proches a b q₀ R r ha hb hr h₀ n).1
  have hab : 0 ≤ a + b := by omega
  have : (a + b) * (compte (fun t => Lim < vraie t) n : Int) ≤ (a + b) * (rates a b q₀ r n : Int) :=
    Int.mul_le_mul_of_nonneg_left (by exact_mod_cast hv) hab
  omega


/-! ## Un pas réglé par la criticité

La borne peut se rattraper plus vite si son pas grandit quand elle est critique (quand
son taux de ratés récent s'écarte de sa promesse). Au pas `t`, elle bouge de
`k t · a` ou de `k t · b`, avec un multiplicateur `1 ≤ k t ≤ K` choisi comme on veut,
par exemple selon sa criticité. Le télescopage reste exact, mais il porte sur les ratés
**pondérés** par `k` (`borneK_telescope`, `ratesK_proches`). Pour les ratés eux-mêmes, la
garantie se dégrade : leur taux visé passe de `b / (a + b)` à `K b / (a + K b)`
(`ratesK_taux`). Accélérer par la criticité se paie en promesse ; on le dit. -/

/-- La borne à pas variable : `+k t · a` après un raté, `−k t · b` sinon. -/
def borneK (a b q₀ : Int) (k : Nat → Int) (r : Nat → Int) : Nat → Int
  | 0 => q₀
  | n + 1 => if borneK a b q₀ k r n < r n then borneK a b q₀ k r n + k n * a
             else borneK a b q₀ k r n - k n * b

/-- Les ratés pondérés par le pas, et le poids total. -/
def rateK (a b q₀ : Int) (k r : Nat → Int) : Nat → Int
  | 0 => 0
  | n + 1 => rateK a b q₀ k r n + if borneK a b q₀ k r n < r n then k n else 0

def poids (k : Nat → Int) : Nat → Int
  | 0 => 0
  | n + 1 => poids k n + k n

/-- Les ratés non pondérés de la borne à pas variable. -/
def ratesK (a b q₀ : Int) (k r : Nat → Int) (n : Nat) : Nat :=
  compte (fun t => borneK a b q₀ k r t < r t) n

theorem borneK_telescope (a b q₀ : Int) (k r : Nat → Int) (n : Nat) :
    borneK a b q₀ k r n = q₀ + (a + b) * rateK a b q₀ k r n - b * poids k n := by
  induction n with
  | zero => simp [borneK, rateK, poids]
  | succ n ih =>
    simp only [borneK, rateK, poids] at ih ⊢
    by_cases h : borneK a b q₀ k r n < r n
    · simp only [h, ite_true, Int.mul_add]
      have e : (a + b) * k n = k n * a + k n * b := by
        rw [Int.add_mul, Int.mul_comm a, Int.mul_comm b]
      have e' : b * k n = k n * b := Int.mul_comm _ _
      omega
    · simp only [h, ite_false, Int.mul_add, Int.mul_zero]
      have e : b * k n = k n * b := Int.mul_comm _ _
      omega

theorem borneK_bornee (a b q₀ R K : Int) (k r : Nat → Int) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hk : ∀ t, 1 ≤ k t ∧ k t ≤ K) (hr : ∀ t, 0 ≤ r t ∧ r t ≤ R)
    (h₀ : -(K * b) ≤ q₀ ∧ q₀ ≤ R + K * a) (n : Nat) :
    -(K * b) ≤ borneK a b q₀ k r n ∧ borneK a b q₀ k r n ≤ R + K * a := by
  induction n with
  | zero => simpa [borneK] using h₀
  | succ n ih =>
    have hn := hr n; have hkn := hk n
    have h1 : k n * a ≤ K * a := Int.mul_le_mul_of_nonneg_right hkn.2 ha
    have h2 : k n * b ≤ K * b := Int.mul_le_mul_of_nonneg_right hkn.2 hb
    have h3 : 0 ≤ k n * a := Int.mul_nonneg (by omega) ha
    have h4 : 0 ≤ k n * b := Int.mul_nonneg (by omega) hb
    simp only [borneK]
    by_cases h : borneK a b q₀ k r n < r n
    · simp only [h, ite_true]; omega
    · simp only [h, ite_false]; omega

/-- **Garantie pondérée, sur toute suite** : les ratés pondérés par le pas restent à
moins de `R + K (a + b)` de la cible `b · poids`. -/
theorem ratesK_proches (a b q₀ R K : Int) (k r : Nat → Int) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hk : ∀ t, 1 ≤ k t ∧ k t ≤ K) (hr : ∀ t, 0 ≤ r t ∧ r t ≤ R)
    (h₀ : -(K * b) ≤ q₀ ∧ q₀ ≤ R + K * a) (n : Nat) :
    (a + b) * rateK a b q₀ k r n - b * poids k n ≤ R + K * a + K * b ∧
    -(R + K * a + K * b) ≤ (a + b) * rateK a b q₀ k r n - b * poids k n := by
  have ht := borneK_telescope a b q₀ k r n
  have hb' := borneK_bornee a b q₀ R K k r ha hb hk hr h₀ n
  omega

/-- Les ratés pondérés valent au moins les ratés, et le poids des pas tenus au plus
`K` fois leur nombre. -/
theorem rateK_encadre (a b q₀ K : Int) (k r : Nat → Int) (hk : ∀ t, 1 ≤ k t ∧ k t ≤ K) (n : Nat) :
    (ratesK a b q₀ k r n : Int) ≤ rateK a b q₀ k r n ∧
    poids k n - rateK a b q₀ k r n ≤ K * ((n : Int) - ratesK a b q₀ k r n) := by
  induction n with
  | zero => simp [ratesK, rateK, poids, compte]
  | succ n ih =>
    simp only [ratesK, rateK, poids, compte] at ih ⊢
    have hkn := hk n
    by_cases h : borneK a b q₀ k r n < r n
    · simp only [h, ite_true]; push_cast; simp only [Int.mul_sub, Int.mul_add, Int.mul_one] at *; omega
    · simp only [h, ite_false]; push_cast; simp only [Int.mul_sub, Int.mul_add, Int.mul_one, Int.add_zero] at *; omega

/-- **Le prix de l'accélération** : avec un pas jusqu'à `K` fois plus grand, le nombre de
ratés `M` sur `n` pas vérifie `(a + K b) M ≤ K b n + R + K (a + b)` : le taux visé passe
de `b / (a + b)` à `K b / (a + K b)`. -/
theorem ratesK_taux (a b q₀ R K : Int) (k r : Nat → Int) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hk : ∀ t, 1 ≤ k t ∧ k t ≤ K) (hr : ∀ t, 0 ≤ r t ∧ r t ≤ R)
    (h₀ : -(K * b) ≤ q₀ ∧ q₀ ≤ R + K * a) (n : Nat) :
    (a + K * b) * (ratesK a b q₀ k r n : Int) ≤ K * b * (n : Int) + R + K * a + K * b := by
  have hp := (ratesK_proches a b q₀ R K k r ha hb hk hr h₀ n).1
  have he := rateK_encadre a b q₀ K k r hk n
  have h1 : a * (ratesK a b q₀ k r n : Int) ≤ a * rateK a b q₀ k r n := Int.mul_le_mul_of_nonneg_left he.1 ha
  have h2 : b * (poids k n - rateK a b q₀ k r n) ≤ b * (K * ((n : Int) - ratesK a b q₀ k r n)) :=
    Int.mul_le_mul_of_nonneg_left he.2 hb
  have e1 : (a + K * b) * (ratesK a b q₀ k r n : Int) = a * ratesK a b q₀ k r n + K * (b * ratesK a b q₀ k r n) := by
    rw [Int.add_mul, Int.mul_assoc]
  have e2 : b * (K * ((n : Int) - ratesK a b q₀ k r n)) = K * (b * n) - K * (b * ratesK a b q₀ k r n) := by
    rw [Int.mul_left_comm, Int.mul_sub, Int.mul_sub]
  have e3 : b * (poids k n - rateK a b q₀ k r n) = b * poids k n - b * rateK a b q₀ k r n := Int.mul_sub _ _ _
  have e4 : (a + b) * rateK a b q₀ k r n = a * rateK a b q₀ k r n + b * rateK a b q₀ k r n := Int.add_mul _ _ _
  have e5 : K * b * (n : Int) = K * (b * n) := Int.mul_assoc _ _ _
  omega

end Conforme
end AMAS
