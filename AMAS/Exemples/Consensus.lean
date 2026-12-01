import AMAS.Progres

/-! # Exemple : consensus à deux agents

Oscillation en mode synchrone, convergence en mode asynchrone, criticité,
diagnostic par les zones d'influence, compétence. -/

namespace AMAS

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

/-! ### Compétence -/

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

end AMAS
