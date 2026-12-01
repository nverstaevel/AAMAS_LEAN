import AMAS.Reciproque

namespace AMAS

variable {E : Environnement}

/-! ## Dynamique : auto-organisation par réparation locale des SNC

Le cœur opérationnel de la théorie : chaque agent traite localement ses
situations non coopératives, et le collectif *tend* vers un milieu
intérieur coopératif (donc, s'il est couplé, vers l'adéquation).

Modèle :
* l'ensemble des agents est fixe ; chaque agent a un état local ;
  l'état global est `Agent → Local` ;
* les critères de coopération dépendent de l'état global (un agent
  perçoit ses voisins) ;
* `pas x y` est une étape de réorganisation ;
* **localité** : seuls les agents en SNC modifient leur état local. -/

structure Dynamique (E : Environnement) where
  Agent       : Type
  Signal      : Type
  Local       : Type
  percoit     : (Agent → Local) → Agent → Signal → Prop
  comprend    : (Agent → Local) → Agent → Signal → Prop
  conclut     : (Agent → Local) → Agent → Signal → Prop
  actionUtile : (Agent → Local) → Agent → Signal → Prop
  fonction    : (Agent → Local) → E.Fonction
  pas         : (Agent → Local) → (Agent → Local) → Prop

namespace Dynamique

variable (D : Dynamique E)

/-- État global : l'état local de chaque agent. -/
abbrev Etat := D.Agent → D.Local

/-- Le système (au sens statique) correspondant à un état global. -/
def config (x : D.Etat) : Systeme E where
  Agent       := D.Agent
  Signal      := D.Signal
  percoit     := D.percoit x
  comprend    := D.comprend x
  conclut     := D.conclut x
  actionUtile := D.actionUtile x
  fonction    := D.fonction x

/-- Localité : un agent ne modifie son état que s'il est en SNC. -/
def Locale : Prop :=
  ∀ x y, D.pas x y → ∀ a, y a ≠ x a → ∃ s, SNC (D.config x) a s

/-- Progrès : tant qu'il reste une SNC, une réparation est possible. -/
def Progres : Prop :=
  ∀ x, ¬ MilieuInterieurCooperatif (D.config x) → ∃ y, D.pas x y

/-- Potentiel : une mesure entière qui décroît strictement à chaque
réparation (penser à une criticité globale). -/
def Potentiel (μ : D.Etat → Nat) : Prop :=
  ∀ x y, D.pas x y → μ y < μ x

/-- Accessibilité par une suite finie de réparations. -/
inductive Atteint : D.Etat → D.Etat → Prop
  | refl (x : D.Etat) : Atteint x x
  | pas {x y z : D.Etat} : D.pas x y → Atteint y z → Atteint x z

/-- Exécution infinie de réparations. -/
def ExecutionInfinie : Prop :=
  ∃ f : Nat → D.Etat, ∀ n, D.pas (f n) (f (n + 1))

variable {D}

/-- **Terminaison** : avec un potentiel, toute suite de réparations est
finie. -/
theorem terminaison (μ : D.Etat → Nat) (hμ : D.Potentiel μ) :
    ¬ D.ExecutionInfinie := by
  rintro ⟨f, hf⟩
  have key : ∀ n, μ (f n) + n ≤ μ (f 0) := by
    intro n
    induction n with
    | zero => omega
    | succ n ih =>
      have := hμ _ _ (hf n)
      omega
  have := key (μ (f 0) + 1)
  omega

/-- Un état où plus aucune réparation n'est possible est coopératif. -/
theorem stable_cooperatif (hp : D.Progres) (x : D.Etat)
    (hstable : ∀ y, ¬ D.pas x y) :
    MilieuInterieurCooperatif (D.config x) := by
  apply Classical.byContradiction
  intro hc
  obtain ⟨y, hy⟩ := hp x hc
  exact hstable y hy

/-- **Convergence** : sous progrès et potentiel, depuis tout état, une
suite finie de réparations mène à un milieu intérieur coopératif. -/
theorem convergence (hp : D.Progres) (μ : D.Etat → Nat) (hμ : D.Potentiel μ)
    (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ MilieuInterieurCooperatif (D.config y) := by
  suffices h : ∀ n x, μ x ≤ n →
      ∃ y, D.Atteint x y ∧ MilieuInterieurCooperatif (D.config y) from
    h _ x (Nat.le_refl _)
  intro n
  induction n with
  | zero =>
    intro x hx
    by_cases hc : MilieuInterieurCooperatif (D.config x)
    · exact ⟨x, .refl x, hc⟩
    · obtain ⟨y, hy⟩ := hp x hc
      have := hμ x y hy
      omega
  | succ n ih =>
    intro x hx
    by_cases hc : MilieuInterieurCooperatif (D.config x)
    · exact ⟨x, .refl x, hc⟩
    · obtain ⟨y, hy⟩ := hp x hc
      have := hμ x y hy
      obtain ⟨z, hz, hzc⟩ := ih y (by omega)
      exact ⟨z, .pas hy hz, hzc⟩

/-- **Convergence vers l'adéquation fonctionnelle** : si de plus chaque
configuration est couplée à l'environnement, l'auto-organisation atteint
un état fonctionnellement adéquat. -/
theorem convergence_adequation (hp : D.Progres) (μ : D.Etat → Nat)
    (hμ : D.Potentiel μ) (hcpl : ∀ x, Couple (D.config x)) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ FonctionnellementAdequat (D.config y) := by
  obtain ⟨y, hy, hc⟩ := convergence hp μ hμ x
  exact ⟨y, hy, reciproque _ (hcpl y) hc⟩

end Dynamique

end AMAS
