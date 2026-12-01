import AMAS.Exemples.Consensus

/-! # Exemple : conflit irréductible

L'agent `true` veut l'accord, l'agent `false` le désaccord : aucun état
coopératif, donc aucune criticité compétente. -/

namespace AMAS

/-- Conflit irréductible entre deux agents. -/
def conflit : Dynamique envConsensus where
  Agent       := Bool
  Signal      := Unit
  Local       := Bool
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => match a with
    | true  => x true = x false
    | false => x true ≠ x false
  fonction    := fun x => x true
  pas         := fun _ _ => False

theorem conflit_jamais_cooperatif (x : conflit.Etat) :
    ¬ MilieuInterieurCooperatif (conflit.config x) := by
  intro hc
  by_cases h : (x : Bool → Bool) true = x false
  · exact hc false () ⟨trivial, Or.inr (Or.inr (fun hne => hne h))⟩
  · exact hc true () ⟨trivial, Or.inr (Or.inr h)⟩

theorem conflit_sans_competence (C : Dynamique.Criticite conflit)
    (voisin : conflit.Agent → conflit.Agent → Prop) :
    ¬ C.Competence voisin :=
  C.sans_etat_cooperatif voisin (fun _ => true) conflit_jamais_cooperatif

end AMAS
