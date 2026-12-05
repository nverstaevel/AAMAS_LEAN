import AMAS.Criticite
import AMAS.Couplage

/-! # Apprendre une criticité : ce qu'il faut garder

Écrire la fonction de criticité est la partie la plus difficile de la méthode
AMAS. Ce module dit ce qu'une criticité **apprise** doit respecter pour que les
garanties restent vraies, et ce qu'aucun apprentissage ne peut corriger.

1. **L'ordre et le zéro suffisent.** La règle d'aide au plus critique ne lit la
   criticité que par comparaisons. Une criticité apprise qui range les situations
   dans le même ordre que la vraie, et qui s'annule aux mêmes endroits, donne les
   mêmes décisions et les mêmes garanties (`aide_meme_ordre`,
   `apprise_suffit`, `apprise_converge`). Toute transformation croissante qui
   garde zéro convient (`croissante_meme_ordre`).
2. **Une criticité proche à ε range juste au-delà de 2ε.** Deux situations dont
   les vraies pertes diffèrent de plus de `2ε` sont rangées dans le bon ordre
   (`ordre_juste`). Celle que l'agent juge la plus critique l'est vraiment, à
   `2ε` près (`plus_critique_approche`).
3. **Ce qu'aucun apprentissage ne corrige.** Une criticité locale ne dépend que
   de ce que l'agent perçoit. Deux situations qu'il ne distingue pas, mais dont
   les vraies pertes diffèrent de `d`, imposent `2ε ≥ d`, quelle que soit la
   fonction apprise (`indiscernable`), et cette borne est atteinte
   (`indiscernable_serre`).
4. **Quoi apprendre.** Connaître sans erreur le danger de chaque difficulté peut
   faire perdre autant qu'on veut (`danger_pas_gain`) ; ranger juste le gain de
   chaque option suffit (`gain_range_juste`). Mesuré dans BRASIER : une perte de
   foyer simulée presque exactement n'aide pas, un gain appris aide
   (`docs/brasier.html`). -/

namespace AMAS

/-! ## 1. L'ordre et le zéro suffisent -/

section Ordre

variable {Etat Agent : Type}

/-- Deux criticités rangent toutes les paires (état, agent) dans le même ordre. -/
def MemeOrdre (cr cr' : Etat → Agent → Nat) : Prop :=
  ∀ x a y b, cr x a < cr y b ↔ cr' x a < cr' y b

/-- La règle d'aide au plus critique, pour un pas de `x` à `y` (forme globale de
`Criticite.AideCritique`). -/
def AidePas (cr : Etat → Agent → Nat) (x y : Etat) : Prop :=
  ∃ a, cr y a < cr x a ∧ ∀ b, cr y b ≤ cr x b ∨ cr y b < cr x a

/-- **Mêmes comparaisons, mêmes décisions** : la règle est vraie pour l'une des
deux criticités exactement quand elle l'est pour l'autre. -/
theorem aide_meme_ordre {cr cr' : Etat → Agent → Nat} (h : MemeOrdre cr cr') (x y : Etat) :
    AidePas cr x y ↔ AidePas cr' x y := by
  have le : ∀ u a v b, cr u a ≤ cr v b ↔ cr' u a ≤ cr' v b := fun u a v b => by
    have := h v b u a
    constructor
    · intro h1; exact Nat.le_of_not_lt fun h2 => Nat.not_le_of_lt (this.mpr h2) h1
    · intro h1; exact Nat.le_of_not_lt fun h2 => Nat.not_le_of_lt (this.mp h2) h1
  constructor
  · rintro ⟨a, ha, hb⟩
    refine ⟨a, (h y a x a).mp ha, fun b => ?_⟩
    rcases hb b with h1 | h1
    · exact Or.inl ((le y b x b).mp h1)
    · exact Or.inr ((h y b x a).mp h1)
  · rintro ⟨a, ha, hb⟩
    refine ⟨a, (h y a x a).mpr ha, fun b => ?_⟩
    rcases hb b with h1 | h1
    · exact Or.inl ((le y b x b).mpr h1)
    · exact Or.inr ((h y b x a).mpr h1)

/-- Une transformation strictement croissante range comme l'original. -/
theorem croissante_meme_ordre (cr : Etat → Agent → Nat) {φ : Nat → Nat}
    (hφ : ∀ m n, m < n ↔ φ m < φ n) : MemeOrdre cr (fun x a => φ (cr x a)) :=
  fun x a y b => hφ (cr x a) (cr y b)

/-- … et, si elle garde zéro, elle s'annule aux mêmes endroits. -/
theorem croissante_meme_zero {φ : Nat → Nat} (hφ : ∀ m n, m < n ↔ φ m < φ n)
    (h0 : φ 0 = 0) (c : Nat) : φ c = 0 ↔ c = 0 := by
  constructor
  · intro h; apply Nat.eq_zero_of_not_pos; intro hc
    have := (hφ 0 c).mp hc; omega
  · intro h; rw [h, h0]

end Ordre

namespace Dynamique

variable {E : Environnement} {D : Dynamique E}

/-- Une criticité apprise `cr'`, qui range comme la vraie et s'annule aux mêmes
endroits, est elle-même une criticité au sens du cadre. -/
def Criticite.apprise (C : Criticite D) (cr' : D.Etat → D.Agent → Nat)
    (hz : ∀ x a, cr' x a = 0 ↔ C.cr x a = 0) : Criticite D where
  cr := cr'
  agents := C.agents
  complet := C.complet
  nul_ssi_coop := fun x a => (hz x a).trans (C.nul_ssi_coop x a)

/-- **Ce qui est conservé** : si les agents suivent la règle d'aide au plus
critique avec la criticité apprise, ils la suivent aussi avec la vraie. Le
potentiel de la vraie criticité baisse donc, et la priorité au plus critique
est conservée. -/
theorem apprise_suffit (C : Criticite D) (cr' : D.Etat → D.Agent → Nat)
    (ho : MemeOrdre C.cr cr') (hz : ∀ x a, cr' x a = 0 ↔ C.cr x a = 0)
    (h : (C.apprise cr' hz).AideCritique) : C.AideCritique :=
  fun x y hxy => (aide_meme_ordre ho x y).mpr (h x y hxy)

/-- **Convergence avec une criticité apprise** : avec le progrès, l'auto-organisation
guidée par la criticité apprise atteint un état où la vraie criticité est nulle
partout. -/
theorem apprise_converge (C : Criticite D) (cr' : D.Etat → D.Agent → Nat)
    (ho : MemeOrdre C.cr cr') (hz : ∀ x a, cr' x a = 0 ↔ C.cr x a = 0)
    (hp : D.Progres) (h : (C.apprise cr' hz).AideCritique) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ ∀ a, C.cr y a = 0 :=
  C.convergence hp (apprise_suffit C cr' ho hz h) x

end Dynamique

/-! ## 2. Une criticité proche range juste au-delà de 2ε -/

section Proche

open Couplage

variable {O : Type} (L l : O → Nat)

/-- **L'ordre est juste quand l'écart dépasse 2ε.** -/
theorem ordre_juste {ε : Nat} (h : Proches L l ε) {o o' : O} (hd : L o + 2 * ε < L o') :
    l o < l o' := by
  have h₀ := h o
  have h₁ := h o'
  omega

/-- **Le plus critique, à 2ε près** : l'option que la criticité apprise juge la
plus critique l'est vraiment, à `2ε` près. -/
theorem plus_critique_approche {ε : Nat} (h : Proches L l ε) {o₀ : O}
    (hmax : ∀ o, l o ≤ l o₀) : ∀ o, L o ≤ L o₀ + 2 * ε := by
  intro o
  have h₀ := h o₀
  have h₁ := h o
  have h₂ := hmax o
  omega

/-! ## 3. Ce qu'aucun apprentissage ne corrige -/

/-- **Indiscernable, donc imprécis.** Si la criticité ne dépend que de ce que
l'agent perçoit (`l = h ∘ v`), deux situations qu'il ne distingue pas imposent
`2ε` au moins égal à l'écart de leurs vraies pertes, quelle que soit `h`. -/
theorem indiscernable {V : Type} (v : O → V) (h : V → Nat) {ε : Nat}
    (hp : Proches L (fun o => h (v o)) ε) {o o' : O} (hv : v o = v o') :
    L o' ≤ L o + 2 * ε := by
  have h₀ := hp o
  have h₁ := hp o'
  dsimp only at h₀ h₁
  rw [hv] at h₀
  omega

/-- **La borne est atteinte** : deux situations indiscernables, de pertes `0` et
`2k`, et une criticité apprise à `k` près, ce qui est le mieux possible. -/
theorem indiscernable_serre (k : Nat) :
    ∃ (L : Bool → Nat) (v : Bool → Unit) (h : Unit → Nat),
      Proches L (fun o => h (v o)) k ∧ L true = L false + 2 * k := by
  refine ⟨fun b => if b then 2 * k else 0, fun _ => (), fun _ => k, ?_, ?_⟩
  · intro o; cases o <;> simp <;> omega
  · simp

end Proche

/-! ## 4. Quoi apprendre : l'effet de son aide, pas le danger

Une criticité peut mesurer le **danger** d'une difficulté (la perte qu'elle
causerait si personne ne s'en occupait) ou le **gain** d'une aide (ce que la
venue de l'agent retire à cette perte). Le couplage porte sur les options de
l'agent : c'est le gain qu'il faut ranger juste. -/

section Gain

/-- **Le danger exact ne suffit pas.** Deux difficultés : la plus dangereuse ne
gagne rien à être aidée, l'autre gagne `K`. Aider la plus dangereuse laisse une
perte plus grande de `K`, pour tout `K`, même avec un danger connu sans erreur. -/
theorem danger_pas_gain (K : Nat) :
    ∃ seule gain : Bool → Nat, (∀ d, gain d ≤ seule d) ∧ seule false < seule true ∧
      (seule true + seule false) - gain true =
        (seule true + seule false) - gain false + K := by
  refine ⟨fun b => if b then K + 1 else K, fun b => if b then 0 else K, ?_, ?_, ?_⟩
  · intro d; cases d <;> simp
  · simp
  · simp

/-- **Le gain rangé juste suffit.** Si la criticité apprise range les options
comme leur vrai gain, l'option qu'elle juge la plus critique laisse la plus
petite perte. -/
theorem gain_range_juste {O : Type} (T : Nat) (gain c : O → Nat) (hT : ∀ o, gain o ≤ T)
    (ho : ∀ o o', c o < c o' ↔ gain o < gain o') {o₀ : O} (hmax : ∀ o, c o ≤ c o₀) :
    ∀ o, T - gain o₀ ≤ T - gain o := by
  intro o
  have h₁ := hmax o
  have h₂ : ¬ gain o₀ < gain o := fun h => Nat.not_le_of_lt ((ho o₀ o).mpr h) h₁
  have := hT o; have := hT o₀
  omega

end Gain

end AMAS
