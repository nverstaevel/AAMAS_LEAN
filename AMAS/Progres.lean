import AMAS.Parallele

namespace AMAS

variable {E : Environnement}

/-! ## Progrès : conditions locales de compétence

Le progrès (« tant qu'il reste une SNC, une réparation est possible ») était
supposé. On le déduit d'une hypothèse **locale** de compétence :

> tout agent critique qui est le plus critique de sa zone (les agents qui
> partagent avec lui un voisin) peut être aidé par l'un de ses voisins,
> par une réparation qui respecte la règle de criticité.

Le résultat négatif dit quand cette hypothèse est impossible : s'il n'existe
aucun état coopératif (buts contradictoires), aucune criticité n'est
compétente. Le système doit alors changer de structure (évolution :
création, suppression d'agents, nouveaux liens), ce que le modèle à agents
fixes ne peut pas faire. -/

namespace Dynamique

variable {D : Dynamique E}

/-- **Compétence locale** : un agent critique, le plus critique de sa zone,
peut être aidé par un voisin `g` qui prend un nouvel état local `v`. -/
def Criticite.Competence (C : Criticite D) (voisin : D.Agent → D.Agent → Prop) :
    Prop :=
  ∀ x a, 0 < C.cr x a →
    (∀ b g, voisin a g → voisin b g → C.cr x b ≤ C.cr x a) →
    ∃ g v, voisin a g ∧ C.cr (maj x g v) a < C.cr x a ∧
      ∀ b, C.cr (maj x g v) b ≤ C.cr x b ∨ C.cr (maj x g v) b < C.cr x a

/-- La compétence fournit, dans tout état non coopératif, une réparation
individuelle qui respecte la règle de criticité (on aide l'agent le plus
critique du système, qui est a fortiori le plus critique de sa zone). -/
theorem Criticite.competence_mouvement (C : Criticite D) (voisin)
    (hcomp : C.Competence voisin) (x : D.Etat)
    (hnc : ¬ MilieuInterieurCooperatif (D.config x)) :
    ∃ g v, C.MouvementCoop x (maj x g v) := by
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
  have hpos' : 0 < C.cr x a0 := Nat.lt_of_lt_of_le hpos (hmaxb a)
  obtain ⟨g, v, _, hdec, hb⟩ := hcomp x a0 hpos' (fun b _ _ _ => hmaxb b)
  exact ⟨g, v, a0, hdec, hb⟩

/-- **Compétence ⇒ progrès**, dès que la dynamique autorise les réparations
individuelles coopératives. -/
theorem Criticite.progres_par_competence (C : Criticite D) (voisin)
    (hcomp : C.Competence voisin)
    (hpas : ∀ x g v, C.MouvementCoop x (maj x g v) → D.pas x (maj x g v)) :
    D.Progres := by
  intro x hnc
  obtain ⟨g, v, hmv⟩ := C.competence_mouvement voisin hcomp x hnc
  exact ⟨_, hpas x g v hmv⟩

/-- **Auto-organisation locale** : compétence + dynamique qui autorise les
réparations coopératives et n'autorise qu'elles ⇒ convergence vers des
criticités nulles, depuis tout état. Plus aucune hypothèse globale. -/
theorem Criticite.convergence_locale (C : Criticite D) (voisin)
    (hcomp : C.Competence voisin)
    (hpas : ∀ x g v, C.MouvementCoop x (maj x g v) → D.pas x (maj x g v))
    (hcoop : C.AideCritique) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ ∀ a, C.cr y a = 0 :=
  C.convergence (C.progres_par_competence voisin hcomp hpas) hcoop x

/-- … et l'adéquation fonctionnelle si les configurations sont couplées. -/
theorem Criticite.adequation_locale (C : Criticite D) (voisin)
    (hcomp : C.Competence voisin)
    (hpas : ∀ x g v, C.MouvementCoop x (maj x g v) → D.pas x (maj x g v))
    (hcoop : C.AideCritique) (hcpl : ∀ x, Couple (D.config x)) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ FonctionnellementAdequat (D.config y) :=
  C.convergence_adequation (C.progres_par_competence voisin hcomp hpas) hcoop hcpl x

/-- La compétence garantit l'existence d'un état coopératif (indépendamment
de la dynamique `pas`). -/
theorem Criticite.competence_etat_cooperatif (C : Criticite D) (voisin)
    (hcomp : C.Competence voisin) (x : D.Etat) :
    ∃ y, MilieuInterieurCooperatif (D.config y) := by
  suffices h : ∀ n (x : D.Etat), C.potentiel x ≤ n →
      ∃ y, MilieuInterieurCooperatif (D.config y) from
    h _ x (Nat.le_refl _)
  intro n
  induction n with
  | zero =>
    intro x hx
    by_cases hc : MilieuInterieurCooperatif (D.config x)
    · exact ⟨x, hc⟩
    · obtain ⟨g, v, hmv⟩ := C.competence_mouvement voisin hcomp x hc
      have := C.potentiel_mouvement x _ hmv
      omega
  | succ n ih =>
    intro x hx
    by_cases hc : MilieuInterieurCooperatif (D.config x)
    · exact ⟨x, hc⟩
    · obtain ⟨g, v, hmv⟩ := C.competence_mouvement voisin hcomp x hc
      have := C.potentiel_mouvement x _ hmv
      exact ih (maj x g v) (by omega)

/-- **Résultat négatif** : sans état coopératif, aucune criticité n'est
compétente, quel que soit le voisinage. -/
theorem Criticite.sans_etat_cooperatif (C : Criticite D) (voisin) (x0 : D.Etat)
    (h : ∀ x, ¬ MilieuInterieurCooperatif (D.config x)) :
    ¬ C.Competence voisin := by
  intro hcomp
  obtain ⟨y, hy⟩ := C.competence_etat_cooperatif voisin hcomp x0
  exact h y hy

end Dynamique

end AMAS
