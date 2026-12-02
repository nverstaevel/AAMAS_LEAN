import AMAS.Criticite

/-! # Criticité et ignorance

La règle `AideCritique` demande que **chaque** réparation fasse baisser la
criticité d'un agent. Elle suppose donc que les agents savent où est le problème.
Un agent qui cherche (une fourmi, un secouriste, un robot qui explore) n'aide
personne pendant sa recherche : aucune criticité ne baisse.

On ajoute une mesure d'**ignorance**, et on admet deux sortes de réparations :

* **aider** : la règle de criticité est respectée, et l'ignorance peut remonter,
  mais d'au plus `P` ;
* **apprendre** : aucune criticité n'augmente, et l'ignorance baisse.

Les hypothèses ne sont demandées que sur un invariant `I`, vrai au départ et
conservé. Quand l'ignorance est nulle partout, on retrouve `AideCritique`. -/

namespace AMAS

variable {E : Environnement}

namespace Dynamique

variable {D : Dynamique E}

/-! ## Terminaison et convergence sous un invariant -/

/-- `I` est conservé par les réparations. -/
def Conserve (D : Dynamique E) (I : D.Etat → Prop) : Prop :=
  ∀ x y, I x → D.pas x y → I y

/-- Une mesure qui baisse à chaque réparation faite depuis l'invariant. -/
def PotentielSous (D : Dynamique E) (I : D.Etat → Prop) (μ : D.Etat → Nat) : Prop :=
  ∀ x y, I x → D.pas x y → μ y < μ x

theorem terminaison_sous (I : D.Etat → Prop) (hI : D.Conserve I)
    (μ : D.Etat → Nat) (hμ : D.PotentielSous I μ) (f : Nat → D.Etat)
    (h0 : I (f 0)) : ¬ ∀ n, D.pas (f n) (f (n + 1)) := by
  intro hf
  have key : ∀ n, I (f n) ∧ μ (f n) + n ≤ μ (f 0) := by
    intro n
    induction n with
    | zero => exact ⟨h0, Nat.le_refl _⟩
    | succ n ih =>
      have := hμ _ _ ih.1 (hf n)
      exact ⟨hI _ _ ih.1 (hf n), by omega⟩
  have := (key (μ (f 0) + 1)).2
  omega

theorem convergence_sous (I : D.Etat → Prop) (hI : D.Conserve I)
    (hp : ∀ x, I x → ¬ MilieuInterieurCooperatif (D.config x) → ∃ y, D.pas x y)
    (μ : D.Etat → Nat) (hμ : D.PotentielSous I μ) (x : D.Etat) (hx : I x) :
    ∃ y, D.Atteint x y ∧ I y ∧ MilieuInterieurCooperatif (D.config y) := by
  suffices h : ∀ n x, I x → μ x ≤ n →
      ∃ y, D.Atteint x y ∧ I y ∧ MilieuInterieurCooperatif (D.config y) from
    h _ x hx (Nat.le_refl _)
  intro n
  induction n with
  | zero =>
    intro x hx hn
    by_cases hc : MilieuInterieurCooperatif (D.config x)
    · exact ⟨x, .refl x, hx, hc⟩
    · obtain ⟨y, hy⟩ := hp x hx hc
      have := hμ x y hx hy
      omega
  | succ n ih =>
    intro x hx hn
    by_cases hc : MilieuInterieurCooperatif (D.config x)
    · exact ⟨x, .refl x, hx, hc⟩
    · obtain ⟨y, hy⟩ := hp x hx hc
      have := hμ x y hx hy
      obtain ⟨z, hz, hzI, hzc⟩ := ih y (hI x y hx hy) (by omega)
      exact ⟨z, .pas hy hz, hzI, hzc⟩

/-! ## La règle « aider ou apprendre » -/

/-- **Aider ou apprendre** : sous l'invariant `I`, chaque réparation aide un agent
critique (l'ignorance remonte d'au plus `P`) ou réduit l'ignorance sans aggraver
aucune criticité. -/
def Criticite.AideOuApprend (C : Criticite D) (I : D.Etat → Prop)
    (ign : D.Etat → Nat) (P : Nat) : Prop :=
  ∀ x y, I x → D.pas x y →
    ((∃ a, C.cr y a < C.cr x a ∧ ∀ b, C.cr y b ≤ C.cr x b ∨ C.cr y b < C.cr x a) ∧
      ign y ≤ ign x + P) ∨
    ((∀ b, C.cr y b ≤ C.cr x b) ∧ ign y < ign x)

/-- Le potentiel : la criticité l'emporte sur l'ignorance. -/
def Criticite.potentielIgnorance (C : Criticite D) (ign : D.Etat → Nat) (P : Nat)
    (x : D.Etat) : Nat :=
  (P + 1) * C.potentiel x + ign x

theorem Criticite.potentiel_mono (C : Criticite D) (x y : D.Etat)
    (h : ∀ b, C.cr y b ≤ C.cr x b) : C.potentiel y ≤ C.potentiel x := by
  have := somme_borne C.agents (fun b => C.base ^ C.cr x b)
    (fun b => C.base ^ C.cr y b) 0
    (fun b => Nat.pow_le_pow_right (Nat.succ_pos _) (h b))
  simpa [Criticite.potentiel] using this

theorem Criticite.ignorance_decroit (C : Criticite D) (I : D.Etat → Prop)
    (ign : D.Etat → Nat) (P : Nat) (h : C.AideOuApprend I ign P) :
    D.PotentielSous I (C.potentielIgnorance ign P) := by
  intro x y hx hxy
  unfold Criticite.potentielIgnorance
  rcases h x y hx hxy with ⟨ha, hi⟩ | ⟨hc, hi⟩
  · have h1 := C.potentiel_mouvement x y ha
    have h2 := Nat.mul_le_mul_left (P + 1) h1
    rw [Nat.mul_succ] at h2
    omega
  · have h1 := Nat.mul_le_mul_left (P + 1) (C.potentiel_mono x y hc)
    omega

/-- **Terminaison** : aider ou apprendre ne peut pas durer indéfiniment. -/
theorem Criticite.terminaison_ignorance (C : Criticite D) (I : D.Etat → Prop)
    (hI : D.Conserve I) (ign : D.Etat → Nat) (P : Nat)
    (h : C.AideOuApprend I ign P) (f : Nat → D.Etat) (h0 : I (f 0)) :
    ¬ ∀ n, D.pas (f n) (f (n + 1)) :=
  terminaison_sous I hI _ (C.ignorance_decroit I ign P h) f h0

/-- **Convergence** : avec le progrès, on atteint un état où toutes les
criticités sont nulles. -/
theorem Criticite.convergence_ignorance (C : Criticite D) (I : D.Etat → Prop)
    (hI : D.Conserve I)
    (hp : ∀ x, I x → ¬ MilieuInterieurCooperatif (D.config x) → ∃ y, D.pas x y)
    (ign : D.Etat → Nat) (P : Nat) (h : C.AideOuApprend I ign P) (x : D.Etat)
    (hx : I x) : ∃ y, D.Atteint x y ∧ ∀ a, C.cr y a = 0 := by
  obtain ⟨y, hy, _, hc⟩ :=
    convergence_sous I hI hp _ (C.ignorance_decroit I ign P h) x hx
  exact ⟨y, hy, fun a => (C.nul_ssi_coop y a).mpr (hc a)⟩

/-- **Adéquation** : si de plus les configurations sont couplées, l'état atteint
est fonctionnellement adéquat. -/
theorem Criticite.adequation_ignorance (C : Criticite D) (I : D.Etat → Prop)
    (hI : D.Conserve I)
    (hp : ∀ x, I x → ¬ MilieuInterieurCooperatif (D.config x) → ∃ y, D.pas x y)
    (ign : D.Etat → Nat) (P : Nat) (h : C.AideOuApprend I ign P)
    (hcpl : ∀ x, Couple (D.config x)) (x : D.Etat) (hx : I x) :
    ∃ y, D.Atteint x y ∧ FonctionnellementAdequat (D.config y) := by
  obtain ⟨y, hy, _, hc⟩ :=
    convergence_sous I hI hp _ (C.ignorance_decroit I ign P h) x hx
  exact ⟨y, hy, reciproque _ (hcpl y) hc⟩

/-- La règle d'origine est le cas sans ignorance. -/
theorem Criticite.aide_critique_sans_ignorance (C : Criticite D) :
    C.AideCritique ↔ C.AideOuApprend (fun _ => True) (fun _ => 0) 0 := by
  constructor
  · exact fun h x y _ hxy => Or.inl ⟨h x y hxy, Nat.le_refl _⟩
  · intro h x y hxy
    rcases h x y trivial hxy with ⟨ha, _⟩ | ⟨_, hi⟩
    · exact ha
    · exact absurd hi (Nat.lt_irrefl 0)

end Dynamique

end AMAS
