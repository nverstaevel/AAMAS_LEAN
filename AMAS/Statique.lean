/-
  Théorème de l'adéquation fonctionnelle (théorie des AMAS)
  =========================================================

  Énoncé informel (Camps, Gleizes, Glize ; Capera et al. 2003) :

    « Pour tout système fonctionnellement adéquat, il existe au moins un
      système à milieu intérieur coopératif qui réalise une fonction
      équivalente dans le même environnement. »

  Choix de modélisation (à discuter : le théorème original est informel) :

  * Un environnement fixe l'ensemble des fonctions observables `Fonction`
    et porte un jugement `adequat` : il « juge » si l'activité d'un
    système lui est bénéfique.
  * Un système multi-agent a des parties (agents), des signaux, et pour
    chaque agent et signal perçu trois critères de coopération :
      - compréhension (cper) : le signal est compris sans ambiguïté ;
      - raisonnement  (cdec) : il mène à une conclusion ;
      - action        (cact) : l'action qui en résulte est utile.
    Le système réalise globalement une `fonction`.
  * Une Situation Non Coopérative (SNC) est la perception d'un signal pour
    lequel l'un des trois critères échoue (incompréhension, ambiguïté,
    improductivité, inutilité...).
  * Milieu intérieur coopératif : aucune SNC entre les parties.
  * Fonctionnellement adéquat : l'environnement juge la fonction adéquate.
-/

namespace AMAS

/-- L'environnement : un espace de fonctions observables et un jugement. -/
structure Environnement where
  Fonction : Type
  adequat  : Fonction → Prop

/-- Un système multi-agent plongé dans l'environnement `E`. -/
structure Systeme (E : Environnement) where
  Agent       : Type
  Signal      : Type
  percoit     : Agent → Signal → Prop
  comprend    : Agent → Signal → Prop   -- c_per
  conclut     : Agent → Signal → Prop   -- c_dec
  actionUtile : Agent → Signal → Prop   -- c_act
  fonction    : E.Fonction

variable {E : Environnement}

/-- Situation non coopérative : un signal perçu viole un des trois critères. -/
def SNC (S : Systeme E) (a : S.Agent) (s : S.Signal) : Prop :=
  S.percoit a s ∧ (¬ S.comprend a s ∨ ¬ S.conclut a s ∨ ¬ S.actionUtile a s)

/-- Un agent est coopératif s'il n'est dans aucune SNC. -/
def AgentCooperatif (S : Systeme E) (a : S.Agent) : Prop :=
  ∀ s, ¬ SNC S a s

/-- Milieu intérieur coopératif : toutes les parties sont coopératives. -/
def MilieuInterieurCooperatif (S : Systeme E) : Prop :=
  ∀ a, AgentCooperatif S a

/-- Adéquation fonctionnelle : l'environnement juge la fonction adéquate. -/
def FonctionnellementAdequat (S : Systeme E) : Prop :=
  E.adequat S.fonction

/-- Deux systèmes réalisent des fonctions équivalentes dans `E`. -/
def FonctionEquivalente (S S' : Systeme E) : Prop :=
  S.fonction = S'.fonction

/-! ### Construction du témoin

Le système témoin a un unique agent qui incarne la fonction de `S`.
Son seul signal est le retour de l'environnement ; il le comprend, en
conclut quelque chose, et son action est utile *exactement quand*
l'environnement juge la fonction adéquate. La coopération du témoin est
donc une conséquence de l'adéquation fonctionnelle de `S`, et non une
hypothèse ad hoc. -/

def temoin (S : Systeme E) : Systeme E where
  Agent       := Unit
  Signal      := Unit
  percoit     := fun _ _ => True
  comprend    := fun _ _ => True
  conclut     := fun _ _ => True
  actionUtile := fun _ _ => E.adequat S.fonction
  fonction    := S.fonction

theorem temoin_equivalent (S : Systeme E) : FonctionEquivalente S (temoin S) :=
  rfl

theorem temoin_adequat (S : Systeme E) (h : FonctionnellementAdequat S) :
    FonctionnellementAdequat (temoin S) :=
  h

theorem temoin_cooperatif (S : Systeme E) (h : FonctionnellementAdequat S) :
    MilieuInterieurCooperatif (temoin S) := by
  intro a s ⟨_, hnc⟩
  rcases hnc with hc | hc | hc
  · exact hc trivial
  · exact hc trivial
  · exact hc h

/-! ### Théorème de l'adéquation fonctionnelle -/

theorem adequation_fonctionnelle (S : Systeme E)
    (h : FonctionnellementAdequat S) :
    ∃ S' : Systeme E,
      MilieuInterieurCooperatif S' ∧
      FonctionEquivalente S S' ∧
      FonctionnellementAdequat S' :=
  ⟨temoin S, temoin_cooperatif S h, temoin_equivalent S, temoin_adequat S h⟩

/-! ### Remarque : l'hypothèse d'adéquation est nécessaire pour ce témoin

Si `S` n'est pas adéquat, le témoin est en SNC (inutilité). -/

theorem temoin_non_cooperatif (S : Systeme E) (h : ¬ FonctionnellementAdequat S) :
    ¬ MilieuInterieurCooperatif (temoin S) := by
  intro hc
  exact hc () () ⟨trivial, Or.inr (Or.inr h)⟩

end AMAS
