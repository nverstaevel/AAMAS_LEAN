import AMAS.Coalitions
import AMAS.Exemples.Consensus

namespace AMAS

/-! ### La chasse au cerf : un minimum local -/

/-- Deux agents, satisfaits seulement si les deux choisissent `true`. -/
def cerf : Dynamique envConsensus where
  Agent       := Bool
  Signal      := Unit
  Local       := Bool
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x _ _ => x true = true ∧ x false = true
  fonction    := fun x => x true
  pas         := fun _ _ => True

theorem cerf_coop_iff (x : Bool → Bool) (a : Bool) :
    AgentCooperatif (cerf.config x) a ↔ (x true = true ∧ x false = true) := by
  constructor
  · intro h
    apply Classical.byContradiction
    intro hn
    exact h () ⟨trivial, Or.inr (Or.inr hn)⟩
  · rintro hb s ⟨_, h | h | h⟩
    · exact h trivial
    · exact h trivial
    · exact h hb

/-- Criticité : 0 si les deux chassent le cerf, 2 pour celui qui le chasse
seul, 1 sinon. -/
def critCerfFn (x : Bool → Bool) (a : Bool) : Nat :=
  if (x true && x false) = true then 0 else if x a = true then 2 else 1

theorem critCerf_zero (x : Bool → Bool) (a : Bool) :
    critCerfFn x a = 0 ↔ AgentCooperatif (cerf.config x) a := by
  rw [cerf_coop_iff]
  unfold critCerfFn
  cases ht : x true <;> cases hf : x false <;> cases a <;> simp [ht, hf]

def critCerf : Dynamique.Criticite cerf where
  cr := critCerfFn
  agents := ([true, false] : List Bool)
  complet := fun (a : Bool) => by
    show a ∈ ([true, false] : List Bool)
    cases a <;> simp
  nul_ssi_coop := critCerf_zero

/-- Dès qu'un agent reste à `false`, toutes les criticités valent au moins 1. -/
theorem critCerf_pos (y : Bool → Bool) (g : Bool) (h : y g = false) (a : Bool) :
    1 ≤ critCerfFn y a := by
  unfold critCerfFn
  have hand : (y true && y false) = false := by
    cases g
    · simp [h]
    · simp [h]
  rw [hand]
  cases y a <;> simp

/-- Point de départ : personne ne chasse le cerf. -/
def cerfDepart : Bool → Bool := fun _ => false

theorem critCerf_depart (a : Bool) : critCerfFn cerfDepart a = 1 := by
  cases a <;> rfl

/-- **Minimum local** : aucune réparation individuelle ne respecte la règle
de criticité depuis `(false, false)`. -/
theorem cerf_minimum_local (g v : Bool) :
    ¬ critCerf.MouvementCoop cerfDepart (Dynamique.maj (D := cerf) cerfDepart g v) := by
  rintro ⟨a, hdec, _⟩
  have hne : (!g : cerf.Agent) ≠ g := by
    cases g
    · exact fun h => Bool.noConfusion h
    · exact fun h => Bool.noConfusion h
  have hother : (Dynamique.maj (D := cerf) cerfDepart g v : Bool → Bool) (!g) = false :=
    Dynamique.maj_ne (D := cerf) cerfDepart g v (!g) hne
  have h1 := critCerf_pos _ (!g) hother a
  have h2 := critCerf_depart a
  change critCerfFn _ a < critCerfFn cerfDepart a at hdec
  omega

/-- … alors qu'un état coopératif existe. -/
theorem cerf_etat_cooperatif :
    MilieuInterieurCooperatif (cerf.config (fun _ => true)) :=
  fun a => (cerf_coop_iff _ a).mpr ⟨rfl, rfl⟩

/-- Donc la chasse au cerf n'est pas compétente individuellement, quel que
soit le voisinage. -/
theorem cerf_non_competent (voisin : cerf.Agent → cerf.Agent → Prop) :
    ¬ critCerf.Competence voisin := by
  intro hcomp
  have hpos : 0 < critCerf.cr cerfDepart true := by
    change 0 < critCerfFn cerfDepart true
    rw [critCerf_depart]
    decide
  obtain ⟨g, v, _, hdec, hb⟩ := hcomp cerfDepart true hpos (fun b _ _ _ => by
    exact Nat.le_of_eq ((critCerf_depart b).trans (critCerf_depart true).symm))
  exact cerf_minimum_local g v ⟨true, hdec, hb⟩

/-- Mais elle est **collectivement** compétente : les deux agents passent
ensemble à `true`. -/
theorem cerf_competent_collectif :
    critCerf.CompetenceCollective (fun _ _ => True) := by
  intro x a hpos _
  have hall : ∀ b, (Dynamique.majPar (D := cerf) x [true, false] (fun _ => true) : Bool → Bool) b = true := by
    intro b
    cases b
    · exact Dynamique.majPar_mem (D := cerf) x [true, false] _ false
        (List.Mem.tail _ (List.Mem.head _))
    · exact Dynamique.majPar_mem (D := cerf) x [true, false] _ true
        (List.Mem.head _)
  have hzero : ∀ b, critCerf.cr (Dynamique.majPar (D := cerf) x [true, false] (fun _ => true)) b = 0 := by
    intro b
    change critCerfFn _ b = 0
    unfold critCerfFn
    rw [hall true, hall false]
    rfl
  refine ⟨[true, false], fun _ => true, fun _ _ => trivial, ?_, fun b => Or.inl ?_⟩
  · rw [hzero a]
    exact hpos
  · rw [hzero b]
    exact Nat.zero_le _

/-- Le voisinage compte : si chacun n'a que lui-même pour voisin, la chasse au cerf n'est pas
compétente collectivement, alors qu'un état coopératif existe. C'est la portée des ententes qui
sépare les deux notions : quand tous peuvent s'entendre, elles sont équivalentes
(`Criticite.collective_ssi`). -/
theorem cerf_voisinage_necessaire :
    ¬ critCerf.CompetenceCollective (fun a b => b = a) := by
  intro hcomp
  have hpos : 0 < critCerf.cr cerfDepart true := by
    change 0 < critCerfFn cerfDepart true
    rw [critCerf_depart]
    decide
  obtain ⟨acteurs, nouv, hv, hdec, _⟩ := hcomp cerfDepart true hpos (fun b _ _ _ =>
    Nat.le_of_eq ((critCerf_depart b).trans (critCerf_depart true).symm))
  have hnot : (false : cerf.Agent) ∉ acteurs := fun h => Bool.noConfusion (hv false h)
  have hother : (Dynamique.majPar (D := cerf) cerfDepart acteurs nouv : Bool → Bool) false = false := by
    unfold Dynamique.majPar
    exact ite_eq_right hnot
  have h1 := critCerf_pos _ false hother true
  have h2 := critCerf_depart true
  change critCerfFn _ true < critCerfFn cerfDepart true at hdec
  omega

end AMAS
