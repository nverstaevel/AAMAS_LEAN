import AMAS.Couplage
import AMAS.Conforme

/-!
# Surveiller le couplage à l'exécution

`Couplage` suppose que la criticité locale `l` approche la vraie perte globale `L` à `ε`
près, pour **toute** option (`Proches ε`), et en tire ses garanties. Rien ne dit comment
connaître `ε`. Ce module remplace cette hypothèse par ce qu'un système peut **observer** :
le long de la trace `f` des options choisies, il compare à chaque pas la baisse **prévue**
par sa criticité locale à la baisse **observée** de la perte (un retour de
l'environnement). L'écart de ce pas est `ecart L l f t`.

1. **Alarme sûre** (`ecart_borne`, `alarme_sure`). Si `Proches ε` tient, l'écart de chaque
   pas reste entre `−2ε` et `2ε`. Un écart plus grand réfute donc l'hypothèse : l'alarme
   n'est jamais fausse, sans aucune statistique.
2. **Ce qu'il faut vraiment** (`pas_locaux_finis_trace`). Les garanties de `Couplage`
   n'ont besoin de la proximité que sur les options **visitées** (`ProchesSur`), pas sur
   toutes : c'est exactement ce qu'un moniteur peut voir.
3. **Ce qu'on ne peut pas savoir** (`silence_ne_prouve_rien`). Une trace sans alarme ne
   prouve pas `Proches ε` : la criticité peut être fausse, de n'importe quel écart, sur
   une option jamais visitée. Le plus grand écart observé n'est qu'une borne inférieure
   sur `ε` (`ecart_minore_epsilon`).
4. **Marge adaptative** (`hausses_au_plus_rates`, `hausses_bornees`). L'agent ne change
   d'option que si la baisse prévue dépasse une marge conforme `q t` (`Conforme.borneC`),
   qui monte après un pas où la perte observée a dépassé la prévision et descend sinon.
   Alors, **sur toute suite**, les pas où la vraie perte ne baisse pas sont au plus les
   ratés de la marge, et leur nombre reste à une constante près de `α n`
   (`α = b / (a + b)`). Aucun `ε` à connaître : l'hypothèse de `Couplage` devient une
   garantie surveillée.
5. **La marge comme criticité du couplage** (`marge_plafonnee`, `marge_haute_alarme`).
   La marge ne monte au-dessus de `ρ + a` que si un écart a dépassé `ρ`. Une marge qui
   dépasse `2ε + a` réfute donc la proximité à `ε` sur la trace : son niveau dit à quel
   point le couplage s'est dégradé, et quand élargir la vue ou partager une information
   (`Emergence`).

Le taux de ratés lui-même ne mesure pas la qualité du couplage : la marge conforme rate
au taux `α` quel que soit `ε` (elle descend tant qu'elle ne rate pas). C'est son
**niveau** qui le mesure.
-/

namespace AMAS
namespace Moniteur

open Couplage Conforme

variable {O : Type} (L l : O → Nat)

/-! ## 1. Alarme sûre -/

/-- Écart du pas `t` : variation observée de la perte moins variation prévue par la
criticité locale. Nul si le couplage est exact. -/
def ecart (f : Nat → O) (t : Nat) : Int :=
  ((L (f (t + 1)) : Int) - L (f t)) - ((l (f (t + 1)) : Int) - l (f t))

/-- La proximité à `ε` sur les options visitées jusqu'au pas `n`. -/
def ProchesSur (ε : Nat) (f : Nat → O) (n : Nat) : Prop :=
  ∀ k, k ≤ n → l (f k) ≤ L (f k) + ε ∧ L (f k) ≤ l (f k) + ε

theorem proches_sur {ε : Nat} (h : Proches L l ε) (f : Nat → O) (n : Nat) :
    ProchesSur L l ε f n :=
  fun k _ => h (f k)

/-- **L'écart d'un pas est borné par `2ε`** dès que les deux options du pas sont proches
à `ε`. -/
theorem ecart_borne {ε : Nat} (f : Nat → O) (t : Nat)
    (h₀ : l (f t) ≤ L (f t) + ε ∧ L (f t) ≤ l (f t) + ε)
    (h₁ : l (f (t + 1)) ≤ L (f (t + 1)) + ε ∧ L (f (t + 1)) ≤ l (f (t + 1)) + ε) :
    -(2 * (ε : Int)) ≤ ecart L l f t ∧ ecart L l f t ≤ 2 * (ε : Int) := by
  unfold ecart
  omega

/-- **Alarme sûre** : un écart de plus de `2ε` en valeur absolue réfute la proximité à
`ε`. L'alarme n'est jamais fausse. -/
theorem alarme_sure {ε : Nat} (f : Nat → O) (t : Nat)
    (ha : 2 * (ε : Int) < ecart L l f t ∨ ecart L l f t < -(2 * (ε : Int))) :
    ¬ Proches L l ε := by
  intro h
  have := ecart_borne L l f t (h (f t)) (h (f (t + 1)))
  omega

/-- Le plus grand écart observé minore `2ε` : on ne peut estimer `ε` que par en
dessous. -/
theorem ecart_minore_epsilon {ε : Nat} (h : Proches L l ε) (f : Nat → O) (t : Nat) :
    ecart L l f t ≤ 2 * (ε : Int) ∧ -(ecart L l f t) ≤ 2 * (ε : Int) := by
  have := ecart_borne L l f t (h (f t)) (h (f (t + 1)))
  omega

/-! ## 2. Ce qu'il faut vraiment : la proximité sur la trace -/

/-- **Les pas locaux s'arrêtent, avec la proximité sur la seule trace.** Même conclusion
que `Couplage.pas_locaux_finis`, sous une hypothèse que l'on peut surveiller. -/
theorem pas_locaux_finis_trace {ε m : Nat} (f : Nat → O) (n : Nat)
    (h : ProchesSur L l ε f n) (hm : 2 * ε < m)
    (hs : ∀ k, k < n → l (f (k + 1)) + m ≤ l (f k)) :
    L (f n) + n * (m - 2 * ε) ≤ L (f 0) := by
  induction n with
  | zero => simp
  | succ n ih =>
    have h₁ := ih (fun k hk => h k (by omega)) fun k hk => hs k (by omega)
    have h₂ := h n (by omega)
    have h₃ := h (n + 1) (Nat.le_refl _)
    have h₄ := hs n (by omega)
    rw [Nat.succ_mul]
    generalize n * (m - 2 * ε) = s at *
    omega

/-! ## 3. Ce qu'on ne peut pas savoir -/

/-- **Le silence ne prouve rien** : une trace qui ne visite que des options exactement
couplées, sans aucune alarme, est compatible avec une criticité fausse d'autant qu'on
veut ailleurs. -/
theorem silence_ne_prouve_rien (ε : Nat) :
    ∃ (L l : Bool → Nat) (f : Nat → Bool),
      (∀ n, ProchesSur L l 0 f n) ∧ (∀ t, ecart L l f t = 0) ∧ ¬ Proches L l ε := by
  refine ⟨fun b => if b then ε + 1 else 0, fun _ => 0, fun _ => false, ?_, ?_, ?_⟩
  · intro n k _; simp
  · intro t; simp [ecart]
  · intro h
    have := (h true).2
    simp at this
    omega

/-! ## 4. Marge adaptative -/

/-- Baisse prévue par la criticité locale au pas `t`. -/
def baissePrevue (f : Nat → O) (t : Nat) : Int :=
  (l (f t) : Int) - l (f (t + 1))

/-- Ce que la marge doit couvrir : la part de l'écart qui va contre l'agent (la perte a
moins baissé que prévu), rognée à zéro. -/
def depassement (f : Nat → O) (t : Nat) : Int :=
  max 0 (ecart L l f t)

/-- **Les hausses sont au plus les ratés.** Si l'agent ne change d'option que lorsque la
baisse prévue dépasse la marge conforme, tout pas où la vraie perte ne baisse pas est un
pas où la marge a été ratée. -/
theorem hausses_au_plus_rates (a b q₀ : Int) (f : Nat → O)
    (hm : ∀ t, borneC a b q₀ (depassement L l f) t < baissePrevue l f t) (n : Nat) :
    compte (fun t => L (f t) ≤ L (f (t + 1))) n ≤ rates a b q₀ (depassement L l f) n := by
  have hv := violations_au_plus_rates a b q₀ (-1) (depassement L l f)
    (fun t => -(baissePrevue l f t)) (fun t => (L (f (t + 1)) : Int) - L (f t))
    (fun t => by have := hm t; omega)
    (fun t => by
      have : ecart L l f t ≤ depassement L l f t := by unfold depassement; omega
      simp only [ecart, baissePrevue] at this ⊢
      omega) n
  refine Nat.le_trans (compte_mono _ _ (fun t ht => ?_) n) hv
  show (-1 : Int) < (L (f (t + 1)) : Int) - L (f t)
  omega

/-- **En taux, sur toute suite** : si l'écart reste sous `R`, sur `n` pas il y a au plus
`(b n + R + a + b) / (a + b)` pas où la vraie perte ne baisse pas, sans connaître `ε`. -/
theorem hausses_bornees (a b q₀ R : Int) (f : Nat → O) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hR0 : 0 ≤ R) (hR : ∀ t, ecart L l f t ≤ R) (h₀ : -b ≤ q₀ ∧ q₀ ≤ R + a)
    (hm : ∀ t, borneC a b q₀ (depassement L l f) t < baissePrevue l f t) (n : Nat) :
    (a + b) * (compte (fun t => L (f t) ≤ L (f (t + 1))) n : Int) ≤ b * (n : Int) + R + a + b := by
  have hr : ∀ t, 0 ≤ depassement L l f t ∧ depassement L l f t ≤ R :=
    fun t => by have := hR t; unfold depassement; omega
  have hc := hausses_au_plus_rates L l a b q₀ f hm n
  have hp := (rates_proches a b q₀ R (depassement L l f) ha hb hr h₀ n).1
  have hab : 0 ≤ a + b := by omega
  have : (a + b) * (compte (fun t => L (f t) ≤ L (f (t + 1))) n : Int) ≤
      (a + b) * (rates a b q₀ (depassement L l f) n : Int) :=
    Int.mul_le_mul_of_nonneg_left (by exact_mod_cast hc) hab
  omega

/-! ## 5. La marge comme criticité du couplage -/

/-- **La marge reste plafonnée tant que le couplage tient** : si aucun dépassement
n'excède `ρ`, la marge ne dépasse jamais `max q₀ (ρ + a)`. -/
theorem marge_plafonnee (a b q₀ ρ : Int) (r : Nat → Int) (hb : 0 ≤ b)
    (hr : ∀ t, r t ≤ ρ) (n : Nat) : borneC a b q₀ r n ≤ max q₀ (ρ + a) := by
  induction n with
  | zero => show q₀ ≤ max q₀ (ρ + a); omega
  | succ n ih =>
    simp only [borneC]
    by_cases h : borneC a b q₀ r n < r n
    · simp only [h, ite_true]
      have := hr n
      omega
    · simp only [h, ite_false]; omega

/-- **Une marge haute est une alarme sûre** : si la marge dépasse `2ε + a` (et qu'elle
est partie en dessous), la proximité à `ε` est fausse sur la trace. -/
theorem marge_haute_alarme (a b q₀ : Int) {ε : Nat} (f : Nat → O) (n : Nat)
    (hb : 0 ≤ b) (hq₀ : q₀ ≤ 2 * (ε : Int) + a)
    (hh : 2 * (ε : Int) + a < borneC a b q₀ (depassement L l f) n) :
    ¬ ProchesSur L l ε f n := by
  intro hp
  -- Avant le pas `n`, chaque dépassement est sous `2ε`.
  have key : ∀ k, k ≤ n → borneC a b q₀ (depassement L l f) k ≤ 2 * (ε : Int) + a := by
    intro k
    induction k with
    | zero => intro _; simpa [borneC] using hq₀
    | succ k ih =>
      intro hk
      have ihk := ih (by omega)
      have he := ecart_borne L l f k (hp k (by omega)) (hp (k + 1) hk)
      have hd : depassement L l f k ≤ 2 * (ε : Int) := by
        have := he.2; unfold depassement; omega
      simp only [borneC]
      by_cases h : borneC a b q₀ (depassement L l f) k < depassement L l f k
      · simp only [h, ite_true]; omega
      · simp only [h, ite_false]; omega
  have := key n (Nat.le_refl _)
  omega

end Moniteur
end AMAS
