import AMAS.Symbiose

/-!
# Tarification B2B : une grille de prix cohérente par construction

Pour un produit et un segment de clients, la grille comporte `m` paliers de
volume (0 = plus petit volume). Chaque prix est un agent. Une grille est
**cohérente** si chaque prix reste dans son corridor (plancher = coût plus
marge minimale, plafond = prix catalogue) et si un plus gros volume ne paie
jamais plus cher qu'un plus petit.

Résultats :

* **B1** (`hausse_coherente`, `baisse_coherente`) : un agent qui ajuste son
  prix en propageant l'ajustement à ses voisins (une hausse entraîne les
  petits volumes, une baisse entraîne les gros volumes) garde la grille
  cohérente, dès que le nouveau prix respecte le corridor des seuls paliers
  touchés. Vérification locale, garantie globale.
* **B2** (`sous_plancher_impossible`) : aucune vente ne se fait sous le
  plancher de marge.
* **B3** (`reparation_terminaison`, `reparation_minimale`) : après un choc
  (hausse des coûts, donc des planchers), la réparation par les agents en
  défaut termine ; si une grille cohérente existe au-dessus de la grille
  courante, la réparation aboutit à une grille cohérente qui est **sous
  toute** grille cohérente de ce type : les prix montent juste ce qu'il faut.
* **B4** (`corridor_vide_sans_competence`) : si le plancher d'un gros volume
  dépasse le plafond d'un plus petit, aucune grille n'est cohérente ; instance
  de `sans_etat_cooperatif`. Il faut renégocier le corridor.
-/

namespace AMAS
namespace Tarification

/-- Le corridor de prix d'une grille à `m` paliers. -/
structure Corridor where
  m        : Nat
  plancher : Nat → Nat
  plafond  : Nat → Nat

variable (K : Corridor)

/-- Grille cohérente : corridor respecté et prix décroissants avec le volume. -/
def Coherente (p : Nat → Nat) : Prop :=
  (∀ k, k < K.m → K.plancher k ≤ p k ∧ p k ≤ K.plafond k) ∧
  (∀ k, k + 1 < K.m → p (k + 1) ≤ p k)

/-! ## B1 : ajustements propagés -/

/-- Hausse du palier `k` jusqu'à `v`, propagée aux paliers de plus petit
volume (qui doivent rester au moins aussi chers). -/
def hausse (p : Nat → Nat) (k v : Nat) : Nat → Nat :=
  fun j => if j ≤ k then max (p j) v else p j

/-- Baisse du palier `k` jusqu'à `v`, propagée aux paliers de plus gros
volume (qui doivent rester au plus aussi chers). -/
def baisse (p : Nat → Nat) (k v : Nat) : Nat → Nat :=
  fun j => if k ≤ j then min (p j) v else p j

/-- **B1 (hausse)** : il suffit que `v` respecte le plafond des paliers
entraînés. -/
theorem hausse_coherente (p : Nat → Nat) (h : Coherente K p) (k v : Nat)
    (hv : ∀ j, j ≤ k → j < K.m → v ≤ K.plafond j) :
    Coherente K (hausse p k v) := by
  obtain ⟨hc, hm⟩ := h
  refine ⟨fun j hj => ?_, fun j hj => ?_⟩
  · have := hc j hj
    simp only [hausse]
    split
    · rename_i hjk
      have := hv j hjk hj
      omega
    · exact this
  · have h1 := hm j hj
    simp only [hausse]
    split <;> split <;> omega

/-- **B1 (baisse)** : il suffit que `v` respecte le plancher des paliers
entraînés. -/
theorem baisse_coherente (p : Nat → Nat) (h : Coherente K p) (k v : Nat)
    (hv : ∀ j, k ≤ j → j < K.m → K.plancher j ≤ v) :
    Coherente K (baisse p k v) := by
  obtain ⟨hc, hm⟩ := h
  refine ⟨fun j hj => ?_, fun j hj => ?_⟩
  · have := hc j hj
    simp only [baisse]
    split
    · rename_i hjk
      have := hv j hjk hj
      omega
    · exact this
  · have h1 := hm j hj
    simp only [baisse]
    split <;> split <;> omega

/-- Le palier ajusté atteint bien le prix visé : `v` pour une hausse au-dessus
du prix courant, `v` pour une baisse sous le prix courant. -/
theorem hausse_atteint (p : Nat → Nat) (k v : Nat) (h : p k ≤ v) : hausse p k v k = v := by
  simp only [hausse, Nat.le_refl, ite_true]
  omega

theorem baisse_atteint (p : Nat → Nat) (k v : Nat) (h : v ≤ p k) : baisse p k v k = v := by
  simp only [baisse, Nat.le_refl, ite_true]
  omega

/-! ## B2 : plancher de marge -/

/-- **B2** : dans une grille cohérente, aucun prix n'est sous le plancher
(coût plus marge minimale). -/
theorem sous_plancher_impossible (p : Nat → Nat) (h : Coherente K p) (k : Nat)
    (hk : k < K.m) : K.plancher k ≤ p k :=
  (h.1 k hk).1

/-! ## B3 : réparation après un choc -/

/-- Remplacer le prix du palier `k`. -/
def fixe (p : Nat → Nat) (k v : Nat) : Nat → Nat :=
  fun j => if j = k then v else p j

/-- Un pas de réparation : un agent en défaut remonte son prix, soit au
plancher, soit au prix du palier de plus gros volume qui le dépasse. -/
def Reparation (p p' : Nat → Nat) : Prop :=
  ∃ k, k < K.m ∧
    ((p k < K.plancher k ∧ p' = fixe p k (K.plancher k)) ∨
     (k + 1 < K.m ∧ p k < p (k + 1) ∧ p' = fixe p k (p (k + 1))))

/-- Toutes les valeurs utiles sont sous la borne `M`. -/
def SousBorne (M : Nat) (p : Nat → Nat) : Prop :=
  ∀ j, j < K.m → p j ≤ M ∧ K.plancher j ≤ M

def envTarif : Environnement where
  Fonction := Unit
  adequat  := fun _ => True

/-- La réparation comme dynamique du cadre général (agents = paliers). -/
abbrev dynReparation (M : Nat) : Dynamique envTarif where
  Agent       := Nat
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun _ _ _ => True
  fonction    := fun _ => ()
  pas         := fun p p' => Reparation K p p' ∧ SousBorne K M p

theorem reparation_sous_borne (M : Nat) (p p' : Nat → Nat) (h : Reparation K p p')
    (hb : SousBorne K M p) : SousBorne K M p' := by
  obtain ⟨k, hk, ⟨_, rfl⟩ | ⟨hk1, _, rfl⟩⟩ := h
  · intro j hj
    have := hb j hj
    have := hb k hk
    simp only [fixe]; split <;> omega
  · intro j hj
    have := hb j hj
    have := hb (k + 1) hk1
    simp only [fixe]; split <;> omega

/-- Le potentiel `Σ (M - prix)` décroît strictement à chaque pas. -/
theorem potentiel_reparation (M : Nat) (p p' : Nat → Nat) (hr : Reparation K p p')
    (hb : SousBorne K M p) :
    somme (List.range K.m) (fun j => M - p' j) < somme (List.range K.m) (fun j => M - p j) := by
  have hb' := reparation_sous_borne K M p p' hr hb
  obtain ⟨k, hk, hcase⟩ := hr
  have hkm : k ∈ List.range K.m := List.mem_range.mpr hk
  have hp' : p k < p' k ∧ ∀ j, j ≠ k → p' j = p j := by
    rcases hcase with ⟨hlt, h⟩ | ⟨_, hlt, h⟩
    · subst h; exact ⟨by simp [fixe]; omega, fun j hj => by simp [fixe, hj]⟩
    · subst h; exact ⟨by simp [fixe]; omega, fun j hj => by simp [fixe, hj]⟩
  have hM := (hb' k hk).1
  apply Symbiose.somme_lt _ _ _ _ k hkm
  · omega
  · intro j
    by_cases hj : j = k
    · subst hj; omega
    · rw [hp'.2 j hj]; exact Nat.le_refl _

/-- **B3 (terminaison)** : la réparation ne peut pas durer indéfiniment. Instance
de `Dynamique.terminaison`, avec pour potentiel `Σ (M - prix)`. -/
theorem reparation_terminaison (M : Nat) : ¬ (dynReparation K M).ExecutionInfinie :=
  Dynamique.terminaison (D := dynReparation K M)
    (fun (p : Nat → Nat) => somme (List.range K.m) (fun j => M - p j))
    (fun p p' h => potentiel_reparation K M p p' h.1 h.2)

/-- Un pas de réparation reste sous toute grille cohérente qui majore déjà
la grille courante. -/
theorem reparation_sous (q : Nat → Nat) (hq : Coherente K q) (p p' : Nat → Nat)
    (h : Reparation K p p') (hpq : ∀ j, j < K.m → p j ≤ q j) :
    ∀ j, j < K.m → p' j ≤ q j := by
  obtain ⟨k, hk, ⟨_, rfl⟩ | ⟨hk1, _, rfl⟩⟩ := h
  · intro j hj
    simp only [fixe]
    split
    · subst_vars; exact (hq.1 _ hk).1
    · exact hpq j hj
  · intro j hj
    simp only [fixe]
    split
    · subst_vars
      have := hq.2 _ hk1
      have := hpq _ hk1
      omega
    · exact hpq j hj

/-- **B3 (réparation minimale)** : si une grille cohérente `q` majore la
grille de départ, tout état final de la réparation est cohérent et sous `q`.
La réparation remonte donc les prix au plus petit niveau cohérent. -/
theorem reparation_minimale (M : Nat) (q : Nat → Nat) (hq : Coherente K q)
    (p0 : Nat → Nat) (hb : SousBorne K M p0) (hpq : ∀ j, j < K.m → p0 j ≤ q j)
    (p : Nat → Nat) (hat : (dynReparation K M).Atteint p0 p)
    (hfin : ∀ p', ¬ (dynReparation K M).pas p p') :
    Coherente K p ∧ ∀ j, j < K.m → p j ≤ q j := by
  -- invariants le long de l'exécution
  have inv : ∀ (a b : (dynReparation K M).Etat), (dynReparation K M).Atteint a b →
      SousBorne K M a → (∀ j, j < K.m → (a j : Nat) ≤ q j) →
      SousBorne K M b ∧ ∀ j, j < K.m → (b j : Nat) ≤ q j := by
    intro a b h
    induction h with
    | refl => exact fun h1 h2 => ⟨h1, h2⟩
    | pas hp _ ih =>
      intro h1 h2
      exact ih (reparation_sous_borne K M _ _ hp.1 h1) (reparation_sous K q hq _ _ hp.1 h2)
  obtain ⟨hbp, hle⟩ := inv p0 p hat hb hpq
  refine ⟨⟨fun k hk => ⟨?_, ?_⟩, fun k hk => ?_⟩, hle⟩
  · apply Classical.byContradiction
    intro hlt
    exact hfin _ ⟨⟨k, hk, Or.inl ⟨by omega, rfl⟩⟩, hbp⟩
  · have h1 : p k ≤ q k := hle k hk
    have h2 : q k ≤ K.plafond k := (hq.1 k hk).2
    exact Nat.le_trans h1 h2
  · apply Classical.byContradiction
    intro hlt
    exact hfin _ ⟨⟨k, by omega, Or.inr ⟨hk, by omega, rfl⟩⟩, hbp⟩

/-! ## B4 : corridor vide -/

/-- Agent `a` (palier) coopératif : dans son corridor, et pas moins cher que
le palier de volume suivant. -/
def AgentCoherent (x : Fin K.m → Nat) (a : Fin K.m) : Prop :=
  K.plancher a.val ≤ x a ∧ x a ≤ K.plafond a.val ∧
  ∀ b : Fin K.m, b.val = a.val + 1 → x b ≤ x a

open Classical in
noncomputable def critT (x : Fin K.m → Nat) (a : Fin K.m) : Nat :=
  if AgentCoherent K x a then 0 else 1

noncomputable def dynGrille : Dynamique envTarif where
  Agent       := Fin K.m
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => AgentCoherent K x a
  fonction    := fun _ => ()
  pas         := fun x y => ∃ a, critT K y a < critT K x a ∧
                   ∀ b, critT K y b ≤ critT K x b ∨ critT K y b < critT K x a

theorem critT_zero (x : Fin K.m → Nat) (a : Fin K.m) :
    critT K x a = 0 ↔ AgentCooperatif ((dynGrille K).config x) a := by
  constructor
  · intro h s hs
    obtain ⟨_, hn⟩ := hs
    by_cases hc : AgentCoherent K x a
    · rcases hn with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 hc
    · unfold critT at h
      simp only [hc, ite_false] at h
      omega
  · intro h
    have hc : AgentCoherent K x a :=
      Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
    unfold critT
    simp [hc]

noncomputable def critGrille : Dynamique.Criticite (dynGrille K) where
  cr           := critT K
  agents       := List.finRange K.m
  complet      := List.mem_finRange
  nul_ssi_coop := critT_zero K

/-- Si le plancher du palier `k` dépasse le plafond d'un palier `j ≤ k` (plus
petit volume), aucune grille n'est coopérative. -/
theorem corridor_vide_jamais_cooperatif (j k : Nat) (hjk : j ≤ k) (hk : k < K.m)
    (hvide : K.plafond j < K.plancher k) (x : Fin K.m → Nat) :
    ¬ MilieuInterieurCooperatif ((dynGrille K).config x) := by
  intro hcoop
  have hs : ∀ a, AgentCoherent K x a := fun a =>
    Classical.byContradiction fun hn => hcoop a () ⟨trivial, Or.inr (Or.inr hn)⟩
  -- les prix décroissent du palier j au palier k
  have chaine : ∀ d, (hd : j + d < K.m) → x ⟨j + d, hd⟩ ≤ x ⟨j, by omega⟩ := by
    intro d
    induction d with
    | zero => intro _; exact Nat.le_refl _
    | succ d ih =>
      intro hd
      have h1 := (hs ⟨j + d, by omega⟩).2.2 ⟨j + (d + 1), hd⟩ (by simp; omega)
      have h2 := ih (by omega)
      omega
  have hkj := chaine (k - j) (by omega)
  have he : (⟨j + (k - j), by omega⟩ : Fin K.m) = ⟨k, hk⟩ := Fin.ext (by simp only; omega)
  rw [he] at hkj
  have hfk : K.plancher k ≤ x ⟨k, hk⟩ := (hs ⟨k, hk⟩).1
  have hcj : x ⟨j, by omega⟩ ≤ K.plafond j := (hs ⟨j, by omega⟩).2.1
  omega

/-- **B4** : avec un corridor vide, aucune criticité n'est compétente : la
réorganisation des prix ne suffit pas, il faut renégocier le corridor (coûts,
marge minimale ou prix catalogue). -/
theorem corridor_vide_sans_competence (j k : Nat) (hjk : j ≤ k) (hk : k < K.m)
    (hvide : K.plafond j < K.plancher k) (voisin : Fin K.m → Fin K.m → Prop) :
    ¬ (critGrille K).Competence voisin :=
  (critGrille K).sans_etat_cooperatif voisin (fun _ => (0 : Nat))
    (corridor_vide_jamais_cooperatif K j k hjk hk hvide)

end Tarification
end AMAS
