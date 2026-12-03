import AMAS.Altisen
import AMAS.Parallele

/-! # Auto-stabilisation du cadre général

Un système est **auto-stabilisant** si, depuis n'importe quel état, il revient de lui-même à un bon
état et y reste. C'est la propriété qui dit qu'il se remet de toute panne passagère.

* `silence` : un milieu coopératif ne bouge plus.
* `reparations_finies` : depuis tout état, au plus `Φ - n` réparations, dans n'importe quel ordre.
* `auto_stabilisation` : **toute** exécution devient coopérative et le reste, sans hypothèse d'équité.
  `convergence` disait seulement qu'une exécution y mène.
* `retour` : après une perturbation quelconque, le système est coopératif au plus tard `Φ - n` pas plus
  tard, et jusqu'à la perturbation suivante. `cout_perturbation` majore `Φ - n`.
* `election_stabilise` : des réparations correctes une par une restent correctes **toutes ensemble** si,
  entre deux agents dont les effets se croisent, seul le mieux classé agit. Un démon inéquitable peut
  faire agir n'importe quelle partie des élus. C'est le remède au consensus qui oscille. -/

namespace AMAS
namespace Dynamique

variable {E : Environnement} {D : Dynamique E}

/-! ## Toute exécution, depuis tout état -/

/-- **Silence** : un milieu coopératif ne change plus. -/
theorem Criticite.silence (C : Criticite D) (h : C.AideCritique) (x y : D.Etat)
    (hx : MilieuInterieurCooperatif (D.config x)) : ¬ D.pas x y := by
  intro hxy
  obtain ⟨a, ha, _⟩ := h x y hxy
  have := (C.nul_ssi_coop x a).mpr (hx a)
  omega

/-- Le potentiel vaut au moins le nombre d'agents. -/
theorem Criticite.potentiel_min (C : Criticite D) (x : D.Etat) :
    C.agents.length ≤ C.potentiel x := by
  unfold Criticite.potentiel
  have hB : 0 < C.base := Nat.succ_pos _
  induction C.agents with
  | nil => exact Nat.zero_le _
  | cons a l ih =>
    have := Nat.pow_pos (n := C.cr x a) hB
    simp only [somme, List.length_cons]
    omega

/-- Le nombre de réparations possibles depuis `x`. -/
def Criticite.reserve (C : Criticite D) (x : D.Etat) : Nat := C.potentiel x - C.agents.length

theorem Criticite.reserve_baisse (C : Criticite D) (h : C.AideCritique) (x y : D.Etat)
    (hxy : D.pas x y) : C.reserve y + 1 ≤ C.reserve x := by
  have h1 := C.potentiel_decroit h x y hxy
  have h2 := C.potentiel_min y
  unfold Criticite.reserve
  omega

/-- **Réparations bornées** : aucune suite de réparations n'est plus longue que la réserve. -/
theorem Criticite.reparations_finies (C : Criticite D) (h : C.AideCritique)
    (f : Nat → D.Etat) (N : Nat) (hf : ∀ n, n < N → D.pas (f n) (f (n + 1))) :
    N ≤ C.reserve (f 0) := by
  have key : ∀ n, n ≤ N → C.reserve (f n) + n ≤ C.reserve (f 0) := by
    intro n
    induction n with
    | zero => intro _; omega
    | succ n ih =>
      intro hn
      have := ih (by omega)
      have := C.reserve_baisse h _ _ (hf n (by omega))
      omega
  have := key N (Nat.le_refl _)
  omega

/-- Une vie du système : à chaque instant, une réparation si c'est possible, rien sinon, ou une
perturbation quelconque aux instants `P`. -/
def Vie (D : Dynamique E) (P : Nat → Prop) (f : Nat → D.Etat) : Prop :=
  ∀ n, P n ∨ D.pas (f n) (f (n + 1)) ∨ ((∀ y, ¬ D.pas (f n) y) ∧ f (n + 1) = f n)

/-- **Retour** : après l'instant `s`, si rien ne perturbe le système jusqu'à `t`, il est coopératif dès
que la réserve est passée, quels que soient l'état laissé en `s` et les choix faits. -/
theorem Criticite.retour (C : Criticite D) (h : C.AideCritique) (hp : D.Progres)
    (P : Nat → Prop) (f : Nat → D.Etat) (hf : Vie D P f) (s t : Nat)
    (hcalme : ∀ n, s ≤ n → n < t → ¬ P n) (ht : s + C.reserve (f s) ≤ t) :
    MilieuInterieurCooperatif (D.config (f t)) := by
  have key : ∀ k, s + k ≤ t →
      MilieuInterieurCooperatif (D.config (f (s + k))) ∨
        C.reserve (f (s + k)) + k ≤ C.reserve (f s) := by
    intro k
    induction k with
    | zero => intro _; exact Or.inr (Nat.le_refl _)
    | succ k ih =>
      intro hk
      rcases hf (s + k) with h1 | h1 | h1
      · exact absurd h1 (hcalme _ (by omega) (by omega))
      · rcases ih (by omega) with hc | hr
        · exact absurd h1 (C.silence h _ _ hc)
        · right
          have := C.reserve_baisse h _ _ h1
          show C.reserve (f (s + k + 1)) + (k + 1) ≤ _
          omega
      · left
        show MilieuInterieurCooperatif (D.config (f (s + k + 1)))
        rw [h1.2]
        exact stable_cooperatif hp _ h1.1
  obtain ⟨k, rfl⟩ : ∃ k, t = s + k := ⟨t - s, by omega⟩
  rcases key k (Nat.le_refl _) with hc | hr
  · exact hc
  · -- la réserve est vide : plus aucune réparation n'est possible
    refine stable_cooperatif hp _ fun y hy => ?_
    have := C.reserve_baisse h _ _ hy
    omega

/-- **Auto-stabilisation** : sans perturbation, toute exécution devient coopérative en au plus la
réserve de son état de départ, et le reste. Aucune équité n'est supposée. -/
theorem Criticite.auto_stabilisation (C : Criticite D) (h : C.AideCritique) (hp : D.Progres)
    (f : Nat → D.Etat) (hf : Vie D (fun _ => False) f) :
    ∀ n, C.reserve (f 0) ≤ n → MilieuInterieurCooperatif (D.config (f n)) :=
  fun n hn => C.retour h hp _ f hf 0 n (fun _ _ _ h => h) (by omega)

/-- … et fonctionnellement adéquate, si les configurations sont couplées. -/
theorem Criticite.auto_adequation (C : Criticite D) (h : C.AideCritique) (hp : D.Progres)
    (hcpl : ∀ x, Couple (D.config x)) (f : Nat → D.Etat) (hf : Vie D (fun _ => False) f) :
    ∀ n, C.reserve (f 0) ≤ n → FonctionnellementAdequat (D.config (f n)) :=
  fun n hn => reciproque _ (hcpl _) (C.auto_stabilisation h hp f hf n hn)

/-- **Coût d'une perturbation** : si elle laisse au plus `k` agents en difficulté, de criticité au plus
`M`, il faut au plus `k (n + 1)^M` réparations. -/
theorem Criticite.cout_perturbation (C : Criticite D) (x : D.Etat) (touches : List D.Agent)
    (hn : C.agents.Nodup) (M : Nat) (hM : ∀ a, C.cr x a ≤ M)
    (ht : ∀ a, 0 < C.cr x a → a ∈ touches) :
    C.reserve x ≤ touches.length * C.base ^ M := by
  classical
  have hB : 0 < C.base := Nat.succ_pos _
  have h1 : ∀ l : List D.Agent, somme l (fun b => C.base ^ C.cr x b) ≤
      l.length + (l.filter (fun a => decide (0 < C.cr x a))).length * C.base ^ M := by
    intro l
    induction l with
    | nil => simp [somme]
    | cons a l ih =>
      by_cases ha : 0 < C.cr x a
      · rw [List.filter_cons_of_pos (by simpa using ha)]
        have := Nat.pow_le_pow_right hB (hM a)
        simp only [somme, List.length_cons, Nat.succ_mul]
        omega
      · rw [List.filter_cons_of_neg (by simpa using ha)]
        have h0 : C.cr x a = 0 := by omega
        simp only [somme, List.length_cons, h0, Nat.pow_zero]
        omega
  have h2 : (C.agents.filter (fun a => decide (0 < C.cr x a))).length ≤ touches.length :=
    (hn.sublist List.filter_sublist).length_le_of_subset fun a ha =>
      ht a (by simpa using (List.mem_filter.mp ha).2)
  have h3 := h1 C.agents
  have h4 := Nat.mul_le_mul_right (C.base ^ M) h2
  unfold Criticite.reserve Criticite.potentiel
  omega

/-! ## Agir tous en même temps -/

/-- Les effets de deux agents se croisent : un agent est dans la zone des deux. -/
def Croise (voisin : D.Agent → D.Agent → Prop) (g g' : D.Agent) : Prop :=
  ∃ b, voisin b g ∧ voisin b g'

/-- Ce que chacun veut faire, et un classement. Il peut dépendre de l'état (la criticité d'abord, un
numéro ensuite) ; deux agents n'ont jamais le même rang. -/
structure Election (C : Criticite D) where
  veut : D.Etat → D.Agent → Prop
  nouv : D.Etat → D.Agent → D.Local
  rang : D.Etat → D.Agent → Nat
  inj  : ∀ x g g', rang x g = rang x g' → g = g'
  /-- Chaque réparation, seule, respecte la règle. -/
  coop : ∀ x g, veut x g → C.MouvementCoop x (maj x g (nouv x g))
  /-- Tant que le milieu n'est pas coopératif, quelqu'un peut réparer. -/
  vif  : ∀ x, ¬ MilieuInterieurCooperatif (D.config x) → ∃ g, veut x g

/-- Un agent est élu s'il est le mieux classé de tous ceux dont les effets croisent les siens. -/
def Election.elu {C : Criticite D} (V : Election C) (voisin : D.Agent → D.Agent → Prop)
    (x : D.Etat) (g : D.Agent) : Prop :=
  V.veut x g ∧ ∀ g', V.veut x g' → Croise voisin g g' → g' = g ∨ V.rang x g' < V.rang x g

/-- **Les élus ne se gênent pas.** -/
theorem Election.independants {C : Criticite D} (V : Election C)
    (voisin : D.Agent → D.Agent → Prop) (x : D.Etat) (acteurs : List D.Agent)
    (h : ∀ g ∈ acteurs, V.elu voisin x g) : Independants voisin acteurs := by
  intro g₁ h₁ g₂ h₂ b hb₁ hb₂
  rcases (h g₁ h₁).2 g₂ (h g₂ h₂).1 ⟨b, hb₁, hb₂⟩ with e | hlt
  · exact e.symm
  · rcases (h g₂ h₂).2 g₁ (h g₁ h₁).1 ⟨b, hb₂, hb₁⟩ with e | hlt'
    · exact e
    · omega

/-- **Il y a toujours un élu** tant que quelqu'un peut réparer. -/
theorem Election.existe {C : Criticite D} (V : Election C)
    (voisin : D.Agent → D.Agent → Prop) (x : D.Etat) (h : ∃ g, V.veut x g) :
    ∃ g, V.elu voisin x g := by
  obtain ⟨g, hg⟩ := h
  obtain ⟨g0, _, h0, hmax⟩ := existe_max_sous C.agents (V.veut x) (V.rang x)
    ⟨g, C.complet g, hg⟩
  refine ⟨g0, h0, fun g' hg' _ => ?_⟩
  by_cases e : V.rang x g' = V.rang x g0
  · exact Or.inl (V.inj x _ _ e)
  · have := hmax g' (C.complet g') hg'
    exact Or.inr (by omega)

/-- À chaque pas, un démon fait agir ensemble n'importe quels élus, au moins un. Il peut être
inéquitable, et ignorer toujours le même. -/
def Election.Etapes {C : Criticite D} (V : Election C)
    (voisin : D.Agent → D.Agent → Prop) : Prop :=
  ∀ x y, D.pas x y ↔ ∃ acteurs : List D.Agent, acteurs ≠ [] ∧
    (∀ g ∈ acteurs, V.elu voisin x g) ∧ y = majPar x acteurs (V.nouv x)

theorem Election.aide_critique {C : Criticite D} (V : Election C)
    (voisin : D.Agent → D.Agent → Prop) (hloc : C.Locale voisin) (he : V.Etapes voisin) :
    C.AideCritique :=
  C.parallele_aide_critique voisin hloc fun x y hxy => by
    obtain ⟨acteurs, hne, hel, rfl⟩ := (he x y).mp hxy
    exact ⟨acteurs, V.nouv x, hne, V.independants voisin x acteurs hel, rfl,
      fun g hg => V.coop x g (hel g hg).1⟩

theorem Election.progres {C : Criticite D} (V : Election C)
    (voisin : D.Agent → D.Agent → Prop) (he : V.Etapes voisin) : D.Progres := by
  intro x hx
  obtain ⟨g, hg⟩ := V.existe voisin x (V.vif x hx)
  exact ⟨_, (he x _).mpr ⟨[g], by simp, by simpa using hg, rfl⟩⟩

/-- **Agir ensemble sans osciller.** Des réparations correctes une par une, une criticité locale et une
élection entre voisins donnent un système auto-stabilisant, même si plusieurs agents agissent
à la fois et si le démon est inéquitable. -/
theorem Election.stabilise {C : Criticite D} (V : Election C)
    (voisin : D.Agent → D.Agent → Prop) (hloc : C.Locale voisin) (he : V.Etapes voisin)
    (f : Nat → D.Etat) (hf : Vie D (fun _ => False) f) :
    ∀ n, C.reserve (f 0) ≤ n → MilieuInterieurCooperatif (D.config (f n)) :=
  C.auto_stabilisation (V.aide_critique voisin hloc he) (V.progres voisin he) f hf

end Dynamique
end AMAS
