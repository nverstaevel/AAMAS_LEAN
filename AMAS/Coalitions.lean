import AMAS.Progres

namespace AMAS

variable {E : Environnement}

/-! ## Minima locaux et compétence collective

La compétence individuelle peut échouer alors qu'un état coopératif existe :
c'est un **minimum local**. Aucune réparation d'un seul agent ne respecte la
règle de criticité, mais une réparation **concertée** de plusieurs voisins y
parvient.

Exemple type (une « chasse au cerf ») : deux agents ne sont satisfaits que
si les deux choisissent `true`. Celui qui choisit `true` seul est plus exposé
(criticité 2) qu'en restant à `false` (criticité 1). Depuis l'état
`(false, false)`, toute réparation individuelle rend quelqu'un plus critique,
alors que `(true, true)` est coopératif.

On définit une **compétence collective** : une coalition de voisins de
l'agent aidé agit simultanément. Contrairement aux réparations parallèles
indépendantes, leurs zones peuvent se chevaucher : c'est une action
*coordonnée*, qui demande un mécanisme de concertation entre agents. -/

namespace Dynamique

variable {D : Dynamique E}

theorem majPar_mem (x : D.Etat) (acteurs : List D.Agent)
    (nouv : D.Agent → D.Local) (b : D.Agent) (h : b ∈ acteurs) :
    majPar x acteurs nouv b = nouv b := by
  simp [majPar, h]

theorem majPar_singleton (x : D.Etat) (g : D.Agent) (v : D.Local) :
    majPar x [g] (fun _ => v) = maj x g v := by
  funext b
  by_cases h : b = g
  · simp [majPar, maj, h]
  · simp [majPar, maj, h]

/-- **Compétence collective** : un agent critique, le plus critique de sa
zone, peut être aidé par une coalition de ses voisins agissant ensemble. -/
def Criticite.CompetenceCollective (C : Criticite D)
    (voisin : D.Agent → D.Agent → Prop) : Prop :=
  ∀ x a, 0 < C.cr x a →
    (∀ b g, voisin a g → voisin b g → C.cr x b ≤ C.cr x a) →
    ∃ acteurs nouv, (∀ g ∈ acteurs, voisin a g) ∧
      C.cr (majPar x acteurs nouv) a < C.cr x a ∧
      ∀ b, C.cr (majPar x acteurs nouv) b ≤ C.cr x b ∨
        C.cr (majPar x acteurs nouv) b < C.cr x a

/-- La compétence individuelle est le cas des coalitions à un agent. -/
theorem Criticite.competence_collective (C : Criticite D) (voisin)
    (h : C.Competence voisin) : C.CompetenceCollective voisin := by
  intro x a hpos hmax
  obtain ⟨g, v, hv, hdec, hb⟩ := h x a hpos hmax
  refine ⟨[g], fun _ => v, ?_, ?_, ?_⟩
  · intro g' hg'
    have : g' = g := by simpa using hg'
    subst this
    exact hv
  · rw [majPar_singleton]
    exact hdec
  · rw [majPar_singleton]
    exact hb

/-- Dans un état non coopératif, il existe un agent critique maximal. -/
theorem Criticite.agent_max (C : Criticite D) (x : D.Etat)
    (hnc : ¬ MilieuInterieurCooperatif (D.config x)) :
    ∃ a0, 0 < C.cr x a0 ∧ ∀ b, C.cr x b ≤ C.cr x a0 := by
  have ⟨a, ha⟩ : ∃ a, ¬ AgentCooperatif (D.config x) a :=
    Classical.byContradiction fun h =>
      hnc fun a => Classical.byContradiction fun ha => h ⟨a, ha⟩
  have hpos : 0 < C.cr x a :=
    Nat.pos_of_ne_zero fun h0 => ha ((C.nul_ssi_coop x a).mp h0)
  have hne : C.agents ≠ [] := by
    intro h
    have := C.complet a
    rw [h] at this
    cases this
  obtain ⟨m, _, a0, ha0, hmax⟩ :=
    existe_max C.agents hne (fun g b => b = g) (C.cr x) (fun g _ => ⟨g, rfl⟩)
  have ha0' : a0 = m := ha0
  subst ha0'
  have hmaxb : ∀ b, C.cr x b ≤ C.cr x a0 := by
    intro b
    obtain ⟨b', hb', hle⟩ := hmax b (C.complet b)
    have hb'' : b' = b := hb'
    subst hb''
    exact hle
  exact ⟨a0, Nat.lt_of_lt_of_le hpos (hmaxb a), hmaxb⟩

theorem Criticite.collectif_mouvement (C : Criticite D) (voisin)
    (hcomp : C.CompetenceCollective voisin) (x : D.Etat)
    (hnc : ¬ MilieuInterieurCooperatif (D.config x)) :
    ∃ acteurs nouv, C.MouvementCoop x (majPar x acteurs nouv) := by
  obtain ⟨a0, hpos, hmax⟩ := C.agent_max x hnc
  obtain ⟨acteurs, nouv, _, hdec, hb⟩ := hcomp x a0 hpos (fun b _ _ _ => hmax b)
  exact ⟨acteurs, nouv, a0, hdec, hb⟩

/-- **Compétence collective ⇒ progrès**, si la dynamique autorise les
réparations concertées coopératives. -/
theorem Criticite.progres_collectif (C : Criticite D) (voisin)
    (hcomp : C.CompetenceCollective voisin)
    (hpas : ∀ x acteurs nouv, C.MouvementCoop x (majPar x acteurs nouv) →
      D.pas x (majPar x acteurs nouv)) :
    D.Progres := by
  intro x hnc
  obtain ⟨acteurs, nouv, hmv⟩ := C.collectif_mouvement voisin hcomp x hnc
  exact ⟨_, hpas x acteurs nouv hmv⟩

/-- **Convergence collective** : compétence collective + règle de
criticité ⇒ criticités nulles depuis tout état. -/
theorem Criticite.convergence_collective (C : Criticite D) (voisin)
    (hcomp : C.CompetenceCollective voisin)
    (hpas : ∀ x acteurs nouv, C.MouvementCoop x (majPar x acteurs nouv) →
      D.pas x (majPar x acteurs nouv))
    (hcoop : C.AideCritique) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ ∀ a, C.cr y a = 0 :=
  C.convergence (C.progres_collectif voisin hcomp hpas) hcoop x

end Dynamique

end AMAS
