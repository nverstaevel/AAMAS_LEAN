import AMAS.Dynamique
import AMAS.Outils

namespace AMAS

variable {E : Environnement}

/-! ## Criticité : construire le potentiel à partir de règles locales

Chaque agent porte une **criticité** (entier naturel), nulle exactement
quand il n'est en aucune SNC. Règle de coopération : un agent agit pour
**aider l'agent le plus critique de son voisinage**, sans rendre aucun
agent aussi critique que celui qu'il aide.

Résultat : cette règle *locale* suffit à fabriquer un potentiel *global*,
la somme pondérée `Σ_b B ^ criticité(b)` avec `B = nombre d'agents + 1`.
C'est l'encodage classique de l'ordre multi-ensemble de Dershowitz–Manna :
faire baisser une criticité `m` compense n'importe quelle hausse vers des
niveaux `< m` chez les autres. -/

namespace Dynamique

variable {D : Dynamique E}

/-- Une criticité pour la dynamique `D`, sur un ensemble fini d'agents. -/
structure Criticite (D : Dynamique E) where
  cr           : D.Etat → D.Agent → Nat
  agents       : List D.Agent
  complet      : ∀ a, a ∈ agents
  nul_ssi_coop : ∀ x a, cr x a = 0 ↔ AgentCooperatif (D.config x) a

/-- **Règle de coopération par criticité** (forme globale) : à chaque
réparation, un agent aidé `a` voit sa criticité baisser strictement, et
tout agent dont la criticité augmente reste strictement moins critique
que `a` ne l'était. -/
def Criticite.AideCritique (C : Criticite D) : Prop :=
  ∀ x y, D.pas x y → ∃ a, C.cr y a < C.cr x a ∧
    ∀ b, C.cr y b ≤ C.cr x b ∨ C.cr y b < C.cr x a

/-- **Règle de coopération par criticité** (forme locale) : l'agent qui
agit aide l'agent le plus critique de son voisinage ; seuls ses voisins
peuvent devenir plus critiques, et jamais autant que l'agent aidé. -/
def Criticite.AideLePlusCritiqueDuVoisinage (C : Criticite D)
    (voisin : D.Agent → D.Agent → Prop) : Prop :=
  ∀ x y, D.pas x y → ∃ ag a,
    voisin ag a ∧
    (∀ c, voisin ag c → C.cr x c ≤ C.cr x a) ∧
    C.cr y a < C.cr x a ∧
    ∀ b, C.cr x b < C.cr y b → voisin ag b ∧ C.cr y b < C.cr x a

/-- La forme locale implique la forme globale. -/
theorem Criticite.locale_globale (C : Criticite D) (voisin)
    (h : C.AideLePlusCritiqueDuVoisinage voisin) : C.AideCritique := by
  intro x y hxy
  obtain ⟨_, a, _, _, hdec, hhausse⟩ := h x y hxy
  refine ⟨a, hdec, fun b => ?_⟩
  by_cases hb : C.cr x b < C.cr y b
  · exact Or.inr (hhausse b hb).2
  · exact Or.inl (Nat.le_of_not_lt hb)

/-- Base de la pondération : nombre d'agents + 1. -/
def Criticite.base (C : Criticite D) : Nat := C.agents.length + 1

/-- Le potentiel induit par la criticité. -/
def Criticite.potentiel (C : Criticite D) (x : D.Etat) : Nat :=
  somme C.agents (fun b => C.base ^ C.cr x b)

/-- **Théorème de la criticité** : la règle d'aide au plus critique fournit
un potentiel au sens de la dynamique. -/
theorem Criticite.potentiel_mouvement (C : Criticite D) (x y : D.Etat)
    (hxy : ∃ a, C.cr y a < C.cr x a ∧
      ∀ b, C.cr y b ≤ C.cr x b ∨ C.cr y b < C.cr x a) :
    C.potentiel y < C.potentiel x := by
  obtain ⟨a, hdec, hb⟩ := hxy
  -- m = criticité de l'agent aidé, m = k + 1
  obtain ⟨k, hk⟩ : ∃ k, C.cr x a = k + 1 := ⟨C.cr x a - 1, by omega⟩
  let B := C.base
  have hB : 0 < B := Nat.succ_pos _
  have hP : 0 < B ^ k := Nat.pow_pos hB
  have hbound : ∀ b, B ^ C.cr y b ≤ B ^ C.cr x b + B ^ k := by
    intro b
    rcases hb b with h | h
    · have := Nat.pow_le_pow_right hB h
      omega
    · have := Nat.pow_le_pow_right hB (show C.cr y b ≤ k by omega)
      omega
  have haQ : B ^ C.cr y a + B ^ (k + 1) ≤ B ^ C.cr x a + B ^ k := by
    have := Nat.pow_le_pow_right hB (show C.cr y a ≤ k by omega)
    rw [hk]
    omega
  have hech := somme_echange C.agents (fun b => B ^ C.cr x b)
    (fun b => B ^ C.cr y b) (B ^ k) (B ^ (k + 1)) a (C.complet a) hbound haQ
  -- n · B^k < B^(k+1) = B^k · (n + 1)
  have hpow : C.agents.length * B ^ k + B ^ k = B ^ (k + 1) := by
    have hbase : C.base = C.agents.length + 1 := rfl
    show C.agents.length * C.base ^ k + C.base ^ k = C.base ^ (k + 1)
    rw [Nat.pow_succ]
    generalize C.base ^ k = P
    rw [hbase, Nat.mul_add, Nat.mul_one, Nat.mul_comm P]
  show somme C.agents (fun b => B ^ C.cr y b) < somme C.agents (fun b => B ^ C.cr x b)
  generalize C.agents.length * B ^ k = t at *
  generalize B ^ (k + 1) = Q at *
  omega

theorem Criticite.potentiel_decroit (C : Criticite D) (h : C.AideCritique) :
    D.Potentiel C.potentiel :=
  fun x y hxy => C.potentiel_mouvement x y (h x y hxy)

/-- **Convergence par criticité** : progrès + règle d'aide au plus critique
⇒ l'auto-organisation atteint un état où toutes les criticités sont nulles. -/
theorem Criticite.convergence (C : Criticite D) (hp : D.Progres)
    (h : C.AideCritique) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ ∀ a, C.cr y a = 0 := by
  obtain ⟨y, hy, hc⟩ := Dynamique.convergence hp C.potentiel (C.potentiel_decroit h) x
  exact ⟨y, hy, fun a => (C.nul_ssi_coop y a).mpr (hc a)⟩

/-- … et, si les configurations sont couplées, un état fonctionnellement
adéquat. -/
theorem Criticite.convergence_adequation (C : Criticite D) (hp : D.Progres)
    (h : C.AideCritique) (hcpl : ∀ x, Couple (D.config x)) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ FonctionnellementAdequat (D.config y) :=
  Dynamique.convergence_adequation hp C.potentiel (C.potentiel_decroit h) hcpl x

end Dynamique

end AMAS
