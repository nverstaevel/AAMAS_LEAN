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

  Lean 4 core uniquement (pas de Mathlib).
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

/-! ## Contre-exemple : la réparation locale peut osciller

Consensus à deux agents (`true` et `false`), chacun avec un paramètre
booléen. Un agent est en SNC (conflit) quand son paramètre diffère de
celui de l'autre ; sa réparation consiste à adopter la valeur de l'autre.

* En mode **synchrone** (tous les agents en SNC réparent en même temps),
  la dynamique est locale, progresse toujours, des états coopératifs
  existent... et pourtant elle oscille indéfiniment. Il n'existe donc
  aucun potentiel.
* En mode **asynchrone** (un agent à la fois), le même système converge.

Mêmes agents, mêmes SNC, mêmes réparations : seul l'ordonnancement change. -/

/-- Environnement neutre pour l'exemple. -/
def envConsensus : Environnement where
  Fonction := Bool
  adequat  := fun _ => True

/-- Le système de consensus, paramétré par sa règle de réorganisation. -/
def consensus (pas : (Bool → Bool) → (Bool → Bool) → Prop) :
    Dynamique envConsensus where
  Agent       := Bool
  Signal      := Unit
  Local       := Bool
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => x a = x (!a)
  fonction    := fun x => x true
  pas         := pas

theorem consensus_snc (p) (x : Bool → Bool) (a : Bool) :
    SNC ((consensus p).config x) a () ↔ x a ≠ x (!a) := by
  constructor
  · rintro ⟨_, h | h | h⟩
    · exact absurd trivial h
    · exact absurd trivial h
    · exact h
  · intro h
    exact ⟨trivial, Or.inr (Or.inr h)⟩

theorem consensus_coop_iff (p) (x : Bool → Bool) :
    MilieuInterieurCooperatif ((consensus p).config x) ↔ x true = x false := by
  constructor
  · intro h
    apply Classical.byContradiction
    intro hne
    exact h true () ((consensus_snc p x true).mpr hne)
  · intro heq a s hs
    cases s
    have := (consensus_snc p x a).mp hs
    cases a
    · exact this heq.symm
    · exact this heq

/-! ### Mode synchrone : oscillation -/

/-- Tous les agents en conflit adoptent simultanément la valeur de l'autre. -/
def pasSync (x y : Bool → Bool) : Prop :=
  x true ≠ x false ∧ y = fun a => x (!a)

abbrev consensusSync := consensus pasSync

theorem sync_locale : consensusSync.Locale := by
  rintro x y ⟨_, rfl⟩ a hne
  exact ⟨(), (consensus_snc _ x a).mpr (Ne.symm hne)⟩

theorem sync_progres : consensusSync.Progres := by
  intro x hc
  have hne : x true ≠ x false := fun h => hc ((consensus_coop_iff _ x).mpr h)
  exact ⟨_, hne, rfl⟩

theorem sync_etat_cooperatif_existe :
    MilieuInterieurCooperatif (consensusSync.config (fun _ => true)) :=
  (consensus_coop_iff _ _).mpr rfl

/-- L'exécution oscillante, à partir du désaccord `true ≠ false`. -/
def oscille : Nat → (Bool → Bool)
  | 0     => fun a => a
  | n + 1 => fun a => oscille n (!a)

theorem oscille_desaccord : ∀ n, oscille n true ≠ oscille n false
  | 0     => by decide
  | n + 1 => fun h => oscille_desaccord n h.symm

theorem sync_execution_infinie : consensusSync.ExecutionInfinie :=
  ⟨oscille, fun n => ⟨oscille_desaccord n, rfl⟩⟩

/-- Le long de cette exécution, le milieu n'est jamais coopératif. -/
theorem sync_jamais_cooperatif (n : Nat) :
    ¬ MilieuInterieurCooperatif (consensusSync.config (oscille n)) :=
  fun h => oscille_desaccord n ((consensus_coop_iff _ _).mp h)

/-- Par conséquent, aucun potentiel n'existe pour la dynamique synchrone :
localité + progrès ne suffisent pas à garantir la convergence. -/
theorem sync_sans_potentiel :
    ¬ ∃ μ, consensusSync.Potentiel μ := by
  rintro ⟨μ, hμ⟩
  exact Dynamique.terminaison μ hμ sync_execution_infinie

/-! ### Mode asynchrone : convergence -/

/-- Un seul agent en conflit adopte la valeur de l'autre. -/
def pasAsync (x y : Bool → Bool) : Prop :=
  x true ≠ x false ∧ ∃ a, y = fun b => if b = a then x (!a) else x b

abbrev consensusAsync := consensus pasAsync

theorem async_accord {x y : Bool → Bool} (h : pasAsync x y) :
    y true = y false := by
  obtain ⟨_, a, rfl⟩ := h
  cases a <;> simp

theorem async_locale : consensusAsync.Locale := by
  rintro x y ⟨hne, a, rfl⟩ b hb
  refine ⟨(), (consensus_snc _ x b).mpr ?_⟩
  cases a <;> cases b <;> simp at hb ⊢ <;> first | exact hne | exact Ne.symm hne

theorem async_progres : consensusAsync.Progres := by
  intro x hc
  have hne : x true ≠ x false := fun h => hc ((consensus_coop_iff _ x).mpr h)
  exact ⟨_, hne, true, rfl⟩

/-- Potentiel : 1 en cas de désaccord, 0 sinon. -/
def potentielAsync (x : Bool → Bool) : Nat :=
  if x true = x false then 0 else 1

theorem async_potentiel : consensusAsync.Potentiel potentielAsync := by
  intro x y h
  have hy := async_accord h
  have hx := h.1
  unfold potentielAsync
  rw [ite_eq_left hy, ite_eq_right hx]
  decide

theorem async_converge (x : Bool → Bool) :
    ∃ y, consensusAsync.Atteint x y ∧
      MilieuInterieurCooperatif (consensusAsync.config y) :=
  Dynamique.convergence async_progres potentielAsync async_potentiel x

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

/-- Somme d'une fonction sur une liste (définie ici pour rester en Lean
core, sans Mathlib). -/
def somme {α : Type} : List α → (α → Nat) → Nat
  | [],     _ => 0
  | b :: l, f => f b + somme l f

theorem somme_borne {α : Type} (l : List α) (X Y : α → Nat) (P : Nat)
    (hb : ∀ b, Y b ≤ X b + P) :
    somme l Y ≤ somme l X + l.length * P := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have := hb b
    generalize l.length * P = t at *
    omega

/-- Lemme d'échange : un élément `a` de la liste « paie » `Q`, tous les
autres peuvent gagner au plus `P`. -/
theorem somme_echange {α : Type} (l : List α) (X Y : α → Nat) (P Q : Nat)
    (a : α) (ha : a ∈ l)
    (hb : ∀ b, Y b ≤ X b + P) (haQ : Y a + Q ≤ X a + P) :
    somme l Y + Q ≤ somme l X + l.length * P := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    by_cases hba : b = a
    · subst hba
      have := somme_borne l X Y P hb
      generalize l.length * P = t at *
      omega
    · have ha' : a ∈ l := by
        cases ha with
        | head => exact absurd rfl hba
        | tail _ h => exact h
      have := ih ha'
      have := hb b
      generalize l.length * P = t at *
      omega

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

/-! ### Retour sur le consensus

Criticité naturelle : 1 en cas de désaccord, 0 sinon. Le mode asynchrone
respecte la règle d'aide au plus critique ; le mode synchrone ne peut
respecter la règle pour *aucune* criticité. -/

theorem critConsensus_zero (p) (x : Bool → Bool) (a : Bool) :
    (if x a = x (!a) then 0 else 1) = 0 ↔
      AgentCooperatif ((consensus p).config x) a := by
  constructor
  · intro h s hs
    cases s
    have hne := (consensus_snc p x a).mp hs
    simp [hne] at h
  · intro h
    by_cases he : x a = x (!a)
    · simp [he]
    · exact absurd ((consensus_snc p x a).mpr he) (h ())

def critConsensus (p) : Dynamique.Criticite (consensus p) where
  cr := fun (x : Bool → Bool) (a : Bool) => if x a = x (!a) then 0 else 1
  agents := ([true, false] : List Bool)
  complet := fun (a : Bool) => by
    show a ∈ ([true, false] : List Bool)
    cases a <;> simp
  nul_ssi_coop := critConsensus_zero p

theorem async_aide_critique : (critConsensus pasAsync).AideCritique := by
  intro (x : Bool → Bool) (y : Bool → Bool) hxy
  have hy := async_accord hxy
  have hx := hxy.1
  refine ⟨true, ?_, fun b => Or.inl ?_⟩
  · show (if y true = y (!true) then 0 else 1) < (if x true = x (!true) then 0 else 1)
    rw [ite_eq_left (show y true = y (!true) from hy),
        ite_eq_right (show ¬ x true = x (!true) from hx)]
    decide
  · show (if y b = y (!b) then 0 else 1) ≤ (if x b = x (!b) then 0 else 1)
    have hb : y b = y (!b) := by cases b; exact hy.symm; exact hy
    rw [ite_eq_left hb]
    exact Nat.zero_le _

theorem async_converge_par_criticite (x : Bool → Bool) :
    ∃ y, consensusAsync.Atteint x y ∧ ∀ a, (critConsensus pasAsync).cr y a = 0 :=
  (critConsensus pasAsync).convergence async_progres async_aide_critique x

theorem sync_sans_criticite :
    ¬ ∃ C : Dynamique.Criticite consensusSync, C.AideCritique := by
  rintro ⟨C, hC⟩
  exact sync_sans_potentiel ⟨C.potentiel, C.potentiel_decroit hC⟩

/-! ## Réparations parallèles sur voisinages disjoints

Le mode synchrone échoue parce que deux réparations, chacune coopérative
isolément, interfèrent. On montre que si les **zones d'influence** des
agents qui agissent simultanément sont disjointes, la réparation
parallèle respecte la règle de criticité, donc l'auto-organisation
converge.

* `voisin b c` : la criticité de `b` dépend de l'état local de `c` ;
* **localité de la criticité** : `cr x b` ne dépend que des voisins de `b` ;
* **indépendance** : aucun agent n'est voisin de deux acteurs distincts. -/

/-- Lemme de liste : on choisit l'acteur dont l'agent aidé est le plus
critique. -/
theorem existe_max {α β : Type} (l : List α) (hne : l ≠ [])
    (P : α → β → Prop) (f : β → Nat) (h : ∀ g ∈ l, ∃ a, P g a) :
    ∃ g0 ∈ l, ∃ a0, P g0 a0 ∧ ∀ g ∈ l, ∃ a, P g a ∧ f a ≤ f a0 := by
  induction l with
  | nil => exact absurd rfl hne
  | cons g l ih =>
    obtain ⟨ag, hag⟩ := h g (List.mem_cons_self ..)
    by_cases hl : l = []
    · subst hl
      refine ⟨g, List.mem_cons_self .., ag, hag, fun g' hg' => ?_⟩
      have : g' = g := by simpa using hg'
      subst this
      exact ⟨ag, hag, Nat.le_refl _⟩
    · obtain ⟨g1, hg1, a1, ha1, hmax⟩ :=
        ih hl (fun g' hg' => h g' (List.mem_cons_of_mem _ hg'))
      by_cases hle : f ag ≤ f a1
      · refine ⟨g1, List.mem_cons_of_mem _ hg1, a1, ha1, fun g' hg' => ?_⟩
        rcases List.mem_cons.mp hg' with rfl | hg'
        · exact ⟨ag, hag, hle⟩
        · exact hmax g' hg'
      · refine ⟨g, List.mem_cons_self .., ag, hag, fun g' hg' => ?_⟩
        rcases List.mem_cons.mp hg' with rfl | hg'
        · exact ⟨ag, hag, Nat.le_refl _⟩
        · obtain ⟨a, ha, hfa⟩ := hmax g' hg'
          exact ⟨a, ha, by omega⟩

namespace Dynamique

variable {D : Dynamique E}

open Classical in
/-- Réparation individuelle : l'agent `g` prend l'état local `v`. -/
noncomputable def maj (x : D.Etat) (g : D.Agent) (v : D.Local) : D.Etat :=
  fun b => if b = g then v else x b

theorem maj_self (x : D.Etat) (g : D.Agent) (v : D.Local) : maj x g v g = v := by
  simp [maj]

theorem maj_ne (x : D.Etat) (g : D.Agent) (v : D.Local) (b : D.Agent)
    (h : b ≠ g) : maj x g v b = x b := by
  simp [maj, h]

open Classical in
/-- Réparation parallèle : chaque acteur `g` prend l'état `nouv g`. -/
noncomputable def majPar (x : D.Etat) (acteurs : List D.Agent)
    (nouv : D.Agent → D.Local) : D.Etat :=
  fun b => if b ∈ acteurs then nouv b else x b

/-- La criticité de `b` ne dépend que de l'état de ses voisins. -/
def Criticite.Locale (C : Criticite D) (voisin : D.Agent → D.Agent → Prop) :
    Prop :=
  ∀ x x' b, (∀ c, voisin b c → x c = x' c) → C.cr x b = C.cr x' b

/-- Un mouvement `x → y` respecte la règle d'aide au plus critique. -/
def Criticite.MouvementCoop (C : Criticite D) (x y : D.Etat) : Prop :=
  ∃ a, C.cr y a < C.cr x a ∧ ∀ b, C.cr y b ≤ C.cr x b ∨ C.cr y b < C.cr x a

/-- Zones d'influence disjointes : aucun agent n'est voisin de deux
acteurs distincts. -/
def Independants (voisin : D.Agent → D.Agent → Prop) (acteurs : List D.Agent) :
    Prop :=
  ∀ g₁ ∈ acteurs, ∀ g₂ ∈ acteurs, ∀ b, voisin b g₁ → voisin b g₂ → g₁ = g₂

/-- Un seul acteur est toujours indépendant : le mode asynchrone est un
cas particulier. -/
theorem independants_singleton (voisin : D.Agent → D.Agent → Prop)
    (g : D.Agent) : Independants voisin [g] := by
  intro g₁ h₁ g₂ h₂ _ _ _
  simp at h₁ h₂
  rw [h₁, h₂]

/-- Hors de la zone de `g`, la réparation de `g` ne change rien. -/
theorem Criticite.hors_zone (C : Criticite D) (voisin) (hloc : C.Locale voisin)
    (x : D.Etat) (g : D.Agent) (v : D.Local) (b : D.Agent)
    (hb : ¬ voisin b g) : C.cr (maj x g v) b = C.cr x b := by
  apply hloc
  intro c hc
  have hcg : c ≠ g := fun h => hb (by subst h; exact hc)
  simp [maj, hcg]

/-- Dans la zone de l'acteur `g`, la réparation parallèle a le même effet
que la réparation de `g` seul. -/
theorem Criticite.dans_zone (C : Criticite D) (voisin) (hloc : C.Locale voisin)
    (x : D.Etat) (acteurs : List D.Agent) (nouv : D.Agent → D.Local)
    (hind : Independants voisin acteurs) (g : D.Agent) (hg : g ∈ acteurs)
    (b : D.Agent) (hb : voisin b g) :
    C.cr (majPar x acteurs nouv) b = C.cr (maj x g (nouv g)) b := by
  apply hloc
  intro c hc
  by_cases hcg : c = g
  · subst hcg
    simp [majPar, maj, hg]
  · have hca : c ∉ acteurs := fun hca => hcg (hind c hca g hg b hc hb)
    simp [majPar, maj, hcg, hca]

/-- Hors de toutes les zones, la réparation parallèle ne change rien. -/
theorem Criticite.aucune_zone (C : Criticite D) (voisin) (hloc : C.Locale voisin)
    (x : D.Etat) (acteurs : List D.Agent) (nouv : D.Agent → D.Local)
    (b : D.Agent) (hz : ∀ g ∈ acteurs, ¬ voisin b g) :
    C.cr (majPar x acteurs nouv) b = C.cr x b := by
  apply hloc
  intro c hc
  have hca : c ∉ acteurs := fun hca => hz c hca hc
  simp [majPar, hca]

/-- **Théorème des réparations parallèles** : des réparations
individuellement coopératives, à zones d'influence disjointes, forment une
réparation parallèle coopérative. -/
theorem Criticite.parallele_coop (C : Criticite D) (voisin)
    (hloc : C.Locale voisin) (x : D.Etat) (acteurs : List D.Agent)
    (nouv : D.Agent → D.Local) (hne : acteurs ≠ [])
    (hind : Independants voisin acteurs)
    (hmv : ∀ g ∈ acteurs, C.MouvementCoop x (maj x g (nouv g))) :
    C.MouvementCoop x (majPar x acteurs nouv) := by
  obtain ⟨g0, hg0, a0, ⟨hdec0, _⟩, hmax⟩ := existe_max acteurs hne
    (fun g a => C.cr (maj x g (nouv g)) a < C.cr x a ∧
      ∀ b, C.cr (maj x g (nouv g)) b ≤ C.cr x b ∨
        C.cr (maj x g (nouv g)) b < C.cr x a)
    (C.cr x) hmv
  refine ⟨a0, ?_, fun b => ?_⟩
  · have hv : voisin a0 g0 := by
      apply Classical.byContradiction
      intro hn
      have := C.hors_zone voisin hloc x g0 (nouv g0) a0 hn
      omega
    rw [C.dans_zone voisin hloc x acteurs nouv hind g0 hg0 a0 hv]
    exact hdec0
  · by_cases hz : ∃ g ∈ acteurs, voisin b g
    · obtain ⟨g, hg, hv⟩ := hz
      obtain ⟨a, ⟨_, hall⟩, hle⟩ := hmax g hg
      rw [C.dans_zone voisin hloc x acteurs nouv hind g hg b hv]
      rcases hall b with h | h
      · exact Or.inl h
      · exact Or.inr (by omega)
    · have hz' : ∀ g ∈ acteurs, ¬ voisin b g := fun g hg hv => hz ⟨g, hg, hv⟩
      rw [C.aucune_zone voisin hloc x acteurs nouv b hz']
      exact Or.inl (Nat.le_refl _)

/-- Toute étape de `D` est une réparation parallèle d'acteurs indépendants,
chacun coopératif isolément. -/
def Criticite.ParallelesIndependants (C : Criticite D)
    (voisin : D.Agent → D.Agent → Prop) : Prop :=
  ∀ x y, D.pas x y → ∃ acteurs nouv, acteurs ≠ [] ∧
    Independants voisin acteurs ∧ y = majPar x acteurs nouv ∧
    ∀ g ∈ acteurs, C.MouvementCoop x (maj x g (nouv g))

theorem Criticite.parallele_aide_critique (C : Criticite D) (voisin)
    (hloc : C.Locale voisin) (h : C.ParallelesIndependants voisin) :
    C.AideCritique := by
  intro x y hxy
  obtain ⟨acteurs, nouv, hne, hind, rfl, hmv⟩ := h x y hxy
  exact C.parallele_coop voisin hloc x acteurs nouv hne hind hmv

/-- **Convergence parallèle** : progrès + réparations parallèles
indépendantes et individuellement coopératives ⇒ criticités nulles. -/
theorem Criticite.convergence_parallele (C : Criticite D) (voisin)
    (hloc : C.Locale voisin) (hp : D.Progres)
    (h : C.ParallelesIndependants voisin) (x : D.Etat) :
    ∃ y, D.Atteint x y ∧ ∀ a, C.cr y a = 0 :=
  C.convergence hp (C.parallele_aide_critique voisin hloc h) x

end Dynamique

/-! ### Diagnostic du consensus synchrone

Chaque réparation individuelle du mode synchrone est coopérative ; c'est
leur simultanéité sur des zones qui se chevauchent qui casse la règle. -/

/-- Dans le consensus, chaque agent perçoit les deux paramètres. -/
def voisinConsensus : Bool → Bool → Prop := fun _ _ => True

theorem critConsensus_cr_zero (p) (x : Bool → Bool) (a : Bool)
    (h : x a = x (!a)) : (critConsensus p).cr x a = 0 := by
  show (if x a = x (!a) then 0 else 1) = 0
  simp [h]

theorem critConsensus_cr_un (p) (x : Bool → Bool) (a : Bool)
    (h : x a ≠ x (!a)) : (critConsensus p).cr x a = 1 := by
  show (if x a = x (!a) then 0 else 1) = 1
  simp [h]

theorem critConsensus_locale (p) :
    (critConsensus p).Locale voisinConsensus := by
  intro (x : Bool → Bool) (x' : Bool → Bool) (b : Bool) h
  show (if x b = x (!b) then 0 else 1) = (if x' b = x' (!b) then 0 else 1)
  rw [h b trivial, h (!b) trivial]

/-- Dans le consensus, l'agent `g` qui adopte la valeur de l'autre aide
n'importe quel agent `a` : toutes les criticités passent de 1 à 0. -/
theorem consensus_mouvement_aide (p) (x : Bool → Bool)
    (hx : x true ≠ x false) (g a : Bool) :
    (critConsensus p).cr (Dynamique.maj (D := consensus p) x g (x (!g))) a <
      (critConsensus p).cr x a ∧
    ∀ b, (critConsensus p).cr (Dynamique.maj (D := consensus p) x g (x (!g))) b ≤
        (critConsensus p).cr x b ∨
      (critConsensus p).cr (Dynamique.maj (D := consensus p) x g (x (!g))) b <
        (critConsensus p).cr x a := by
  have hy : ∀ b, (Dynamique.maj (D := consensus p) x g (x (!g)) : Bool → Bool) b =
      (Dynamique.maj (D := consensus p) x g (x (!g)) : Bool → Bool) (!b) := by
    intro b
    have tf : (true : (consensus p).Agent) ≠ false := fun h => Bool.noConfusion h
    have ft : (false : (consensus p).Agent) ≠ true := fun h => Bool.noConfusion h
    cases g <;> cases b
    · exact (Dynamique.maj_self (D := consensus p) x false (x true)).trans
        (Dynamique.maj_ne (D := consensus p) x false (x true) true tf).symm
    · exact (Dynamique.maj_ne (D := consensus p) x false (x true) true tf).trans
        (Dynamique.maj_self (D := consensus p) x false (x true)).symm
    · exact (Dynamique.maj_ne (D := consensus p) x true (x false) false ft).trans
        (Dynamique.maj_self (D := consensus p) x true (x false)).symm
    · exact (Dynamique.maj_self (D := consensus p) x true (x false)).trans
        (Dynamique.maj_ne (D := consensus p) x true (x false) false ft).symm
  have hxa : x a ≠ x (!a) := by
    cases a
    · exact Ne.symm hx
    · exact hx
  refine ⟨?_, fun b => Or.inl ?_⟩
  · rw [critConsensus_cr_zero _ _ _ (hy a), critConsensus_cr_un _ _ _ hxa]
    decide
  · rw [critConsensus_cr_zero _ _ _ (hy b)]
    exact Nat.zero_le _

/-- Chaque réparation du mode synchrone, prise seule, est coopérative. -/
theorem sync_mouvement_individuel_coop (x : Bool → Bool)
    (hx : x true ≠ x false) (g : Bool) :
    (critConsensus pasSync).MouvementCoop x
      (Dynamique.maj (D := consensusSync) x g (x (!g))) :=
  ⟨true, consensus_mouvement_aide pasSync x hx g true⟩

/-- Mais les deux acteurs ne sont pas indépendants : leurs zones se
chevauchent. -/
theorem sync_non_independant :
    ¬ Dynamique.Independants (D := consensusSync) voisinConsensus [true, false] := by
  intro h
  exact Bool.noConfusion
    (h true (List.Mem.head _) false (List.Mem.tail _ (List.Mem.head _))
      true trivial trivial)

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

/-! ### Exemples

* Le consensus est compétent (pour toute règle `pas`).
* Le **conflit irréductible** (l'agent `true` veut l'accord, l'agent
  `false` veut le désaccord) n'a aucun état coopératif : aucune criticité
  ne peut y être compétente. -/

theorem consensus_competent (p) :
    (critConsensus p).Competence voisinConsensus := by
  intro (x : Bool → Bool) (a : Bool) hpos _
  have hx : x true ≠ x false := by
    intro h
    have hxa : x a = x (!a) := by
      cases a
      · exact h.symm
      · exact h
    have := critConsensus_cr_zero p x a hxa
    omega
  exact ⟨a, x (!a), trivial, consensus_mouvement_aide p x hx a a⟩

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

end AMAS

#print axioms AMAS.adequation_fonctionnelle
#print axioms AMAS.reciproque_naive_fausse
#print axioms AMAS.reciproque
#print axioms AMAS.caracterisation
#print axioms AMAS.Dynamique.terminaison
#print axioms AMAS.Dynamique.convergence_adequation
#print axioms AMAS.sync_sans_potentiel
#print axioms AMAS.async_converge
#print axioms AMAS.Dynamique.Criticite.potentiel_decroit
#print axioms AMAS.Dynamique.Criticite.convergence_adequation
#print axioms AMAS.async_converge_par_criticite
#print axioms AMAS.sync_sans_criticite
#print axioms AMAS.Dynamique.Criticite.parallele_coop
#print axioms AMAS.Dynamique.Criticite.convergence_parallele
#print axioms AMAS.sync_mouvement_individuel_coop
#print axioms AMAS.sync_non_independant
#print axioms AMAS.Dynamique.Criticite.progres_par_competence
#print axioms AMAS.Dynamique.Criticite.adequation_locale
#print axioms AMAS.Dynamique.Criticite.sans_etat_cooperatif
#print axioms AMAS.consensus_competent
#print axioms AMAS.conflit_sans_competence
#print axioms AMAS.Dynamique.Criticite.convergence_collective
#print axioms AMAS.cerf_minimum_local
#print axioms AMAS.cerf_non_competent
#print axioms AMAS.cerf_competent_collectif
