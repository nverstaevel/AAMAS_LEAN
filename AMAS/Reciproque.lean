import AMAS.Statique

namespace AMAS

variable {E : Environnement}

/-! ## Réciproque

Réciproque visée : « un système à milieu intérieur coopératif est
fonctionnellement adéquat ».

### 1. Sans hypothèse supplémentaire, la réciproque est fausse

Le milieu intérieur ne dit rien de l'environnement : un système sans
agent est trivialement coopératif, même dans un environnement qui ne
juge aucune fonction adéquate. -/

/-- Environnement « hostile » : aucune fonction n'est adéquate. -/
def envHostile : Environnement where
  Fonction := Unit
  adequat  := fun _ => False

/-- Système vide : aucun agent, aucun signal. -/
def systemeVide : Systeme envHostile where
  Agent       := Empty
  Signal      := Empty
  percoit     := fun _ _ => True
  comprend    := fun _ _ => True
  conclut     := fun _ _ => True
  actionUtile := fun _ _ => True
  fonction    := ()

theorem reciproque_naive_fausse :
    ¬ (∀ (E : Environnement) (S : Systeme E),
        MilieuInterieurCooperatif S → FonctionnellementAdequat S) := by
  intro h
  exact h envHostile systemeVide (fun a => nomatch a)

/-! ### 2. Réciproque sous hypothèse de couplage

En théorie des AMAS, le système n'est pas isolé : des agents perçoivent
le retour de l'environnement, et l'utilité de leur action est jugée par
lui. On formalise ce couplage : au moins un agent perçoit un signal de
l'environnement, et son action sur ce signal est utile exactement quand
l'environnement juge la fonction du système adéquate. -/

/-- Le système est couplé à son environnement. -/
def Couple (S : Systeme E) : Prop :=
  ∃ (a : S.Agent) (s : S.Signal),
    S.percoit a s ∧ (S.actionUtile a s ↔ E.adequat S.fonction)

/-- **Réciproque** : un système couplé à milieu intérieur coopératif est
fonctionnellement adéquat. -/
theorem reciproque (S : Systeme E) (hcpl : Couple S)
    (hcoop : MilieuInterieurCooperatif S) :
    FonctionnellementAdequat S := by
  obtain ⟨a, s, hp, hu⟩ := hcpl
  apply Classical.byContradiction
  intro hna
  apply hcoop a s
  exact ⟨hp, Or.inr (Or.inr (fun hut => hna (hu.mp hut)))⟩

/-- Le témoin du théorème direct est couplé à son environnement. -/
theorem temoin_couple (S : Systeme E) : Couple (temoin S) :=
  ⟨(), (), trivial, Iff.rfl⟩

/-! ### 3. Caractérisation

En réunissant les deux sens : un système est fonctionnellement adéquat
si et seulement s'il existe un système couplé, à milieu intérieur
coopératif, qui réalise une fonction équivalente dans le même
environnement. -/

theorem caracterisation (S : Systeme E) :
    FonctionnellementAdequat S ↔
      ∃ S' : Systeme E,
        Couple S' ∧ MilieuInterieurCooperatif S' ∧ FonctionEquivalente S S' := by
  constructor
  · intro h
    exact ⟨temoin S, temoin_couple S, temoin_cooperatif S h, temoin_equivalent S⟩
  · rintro ⟨S', hcpl, hcoop, heq⟩
    have h' : FonctionnellementAdequat S' := reciproque S' hcpl hcoop
    unfold FonctionnellementAdequat FonctionEquivalente at *
    rw [heq]
    exact h'

end AMAS
