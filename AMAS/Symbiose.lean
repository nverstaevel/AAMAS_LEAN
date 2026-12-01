import AMAS.Progres

/-!
# Symbiose industrielle : échanges de sous-produits entre entreprises

Les sous-produits d'une zone d'activités (solvants, palettes, chaleur,
plastiques…) sont des agents qui cherchent un preneur plutôt que
l'enfouissement. Un preneur exige une qualité minimale et a une capacité.
Après usage, une matière peut repartir vers un nouvel usage, de qualité
strictement plus faible : c'est la cascade.

Résultats :

* **C1** (`conservation`) : quelle que soit la priorité entre lots et entre
  preneurs, toute la matière produite est soit livrée, soit enfouie : rien
  n'est créé ni perdu.
* **C2** (`livraison_qualite`, `capacite_respectee`) : aucune livraison ne
  descend sous la qualité exigée par le preneur, et aucun preneur ne reçoit
  plus que sa capacité.
* **C3** (`cascade_bornee`, `cascade_terminaison`) : une matière de qualité
  `q` connaît au plus `q` usages successifs ; aucune cascade n'est infinie.
  Instance de `Dynamique.terminaison`, avec la qualité comme potentiel.
* **C4** (`circularite_sans_competence`, `apport_neuf_minimal`) : si les
  besoins en matière recyclée dépassent le gisement de la zone, aucun état
  coopératif n'existe (instance de `sans_etat_cooperatif`), et toute
  répartition laisse au moins `besoins - gisement` à couvrir en matière
  neuve.

Les garanties C1 et C2 ne dépendent pas de l'heuristique de priorité :
l'ordre des lots (par criticité) et l'ordre des preneurs (par distance) sont
des paramètres quelconques.
-/

namespace AMAS
namespace Symbiose

/-! ## Outils sur les sommes -/

theorem somme_le {α : Type} (l : List α) (f g : α → Nat)
    (h : ∀ v ∈ l, f v ≤ g v) : somme l f ≤ somme l g := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme]
    have := h b (List.mem_cons_self ..)
    have := ih (fun v hv => h v (List.mem_cons_of_mem _ hv))
    omega

theorem somme_lt {α : Type} (l : List α) (f g : α → Nat)
    (h : ∀ v, f v ≤ g v) (a : α) (ha : a ∈ l) (hlt : f a < g a) :
    somme l f < somme l g := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [somme]
    have hle := somme_le l f g (fun v _ => h v)
    have hb := h b
    cases ha with
    | head => omega
    | tail _ ha' => have := ih ha'; omega

theorem somme_sub {α : Type} (l : List α) (b r : α → Nat) :
    somme l b ≤ somme l (fun v => b v - r v) + somme l r := by
  induction l with
  | nil => simp [somme]
  | cons x l ih => simp only [somme]; omega

/-! ## Attribution des lots (C1, C2) -/

/-- Les preneurs de la zone. -/
structure Zone where
  Preneur  : Type
  decP     : DecidableEq Preneur
  seuil    : Preneur → Nat      -- qualité minimale exigée
  capacite : Preneur → Nat      -- quantité maximale acceptée

/-- Un lot de sous-produit : une quantité et une qualité. -/
structure Lot where
  qte  : Nat
  qual : Nat

variable (Z : Zone)

instance : DecidableEq Z.Preneur := Z.decP

/-- Capacité restante de chaque preneur. -/
abbrev Cap := Z.Preneur → Nat

/-- Un preneur peut accepter le lot : qualité suffisante et place restante. -/
def Compatible (cap : Cap Z) (l : Lot) (p : Z.Preneur) : Bool :=
  decide (Z.seuil p ≤ l.qual) && decide (l.qte ≤ cap p)

/-- Premier preneur compatible dans l'ordre de préférence du lot. -/
def premier (cap : Cap Z) (l : Lot) : List Z.Preneur → Option Z.Preneur
  | []     => none
  | p :: r => if Compatible Z cap l p then some p else premier cap l r

/-- Retirer `k` de la capacité du preneur `p`. -/
def reduire (cap : Cap Z) (p : Z.Preneur) (k : Nat) : Cap Z :=
  fun v => if v = p then cap v - k else cap v

/-- Attribution : les lots sont traités dans l'ordre donné (par criticité
décroissante, pour l'AMAS) ; chaque lot va au premier preneur compatible de
sa liste de préférence (par distance), sinon il est enfoui. Résultat : les
livraisons et la quantité enfouie. -/
def attribuer (prefs : Lot → List Z.Preneur) :
    Cap Z → List Lot → List (Lot × Z.Preneur) × Nat
  | _,   []     => ([], 0)
  | cap, l :: r =>
    match premier Z cap l (prefs l) with
    | some p =>
      let res := attribuer prefs (reduire Z cap p l.qte) r
      ((l, p) :: res.1, res.2)
    | none =>
      let res := attribuer prefs cap r
      (res.1, res.2 + l.qte)

theorem premier_compatible (cap : Cap Z) (l : Lot) (ps : List Z.Preneur)
    (p : Z.Preneur) (h : premier Z cap l ps = some p) : Compatible Z cap l p = true := by
  induction ps with
  | nil => simp [premier] at h
  | cons q r ih =>
    simp only [premier] at h
    split at h
    · rename_i hc; cases h; exact hc
    · exact ih h

/-- Quantité totale des lots. -/
def total (L : List Lot) : Nat := somme L (fun l => l.qte)

/-- Quantité livrée. -/
def livre (D : List (Lot × Z.Preneur)) : Nat := somme D (fun x => x.1.qte)

/-- Quantité reçue par le preneur `p`. -/
def recu (D : List (Lot × Z.Preneur)) (p : Z.Preneur) : Nat :=
  somme D (fun x => if x.2 = p then x.1.qte else 0)

/-- **C1 (conservation)** : livré + enfoui = produit, quelle que soit la
priorité. -/
theorem conservation (prefs : Lot → List Z.Preneur) (cap : Cap Z) (L : List Lot) :
    livre Z (attribuer Z prefs cap L).1 + (attribuer Z prefs cap L).2 = total L := by
  induction L generalizing cap with
  | nil => simp [attribuer, livre, total, somme]
  | cons l r ih =>
    simp only [attribuer]
    split
    · rename_i p _
      have := ih (reduire Z cap p l.qte)
      simp only [livre, total, somme] at this ⊢
      omega
    · have := ih cap
      simp only [livre, total, somme] at this ⊢
      omega

/-- **C2 (qualité)** : toute livraison respecte la qualité exigée. -/
theorem livraison_qualite (prefs : Lot → List Z.Preneur) (cap : Cap Z) (L : List Lot) :
    ∀ x ∈ (attribuer Z prefs cap L).1, Z.seuil x.2 ≤ x.1.qual := by
  induction L generalizing cap with
  | nil => intro x hx; simp [attribuer] at hx
  | cons l r ih =>
    simp only [attribuer]
    split
    · rename_i p hp
      intro x hx
      cases hx with
      | head =>
        have := premier_compatible Z cap l _ p hp
        simp only [Compatible, Bool.and_eq_true, decide_eq_true_eq] at this
        exact this.1
      | tail _ hx => exact ih _ x hx
    · exact ih cap

/-- **C2 (capacité)** : aucun preneur ne reçoit plus que sa capacité. -/
theorem capacite_respectee (prefs : Lot → List Z.Preneur) (cap : Cap Z) (L : List Lot) :
    ∀ p, recu Z (attribuer Z prefs cap L).1 p ≤ cap p := by
  induction L generalizing cap with
  | nil => intro p; simp [attribuer, recu, somme]
  | cons l r ih =>
    simp only [attribuer]
    split
    · rename_i p0 hp
      have hc := premier_compatible Z cap l _ p0 hp
      simp only [Compatible, Bool.and_eq_true, decide_eq_true_eq] at hc
      intro p
      have := ih (reduire Z cap p0 l.qte) p
      simp only [recu, somme, reduire] at this ⊢
      by_cases hpp : p0 = p
      · subst hpp
        simp only [ite_true] at this ⊢
        omega
      · have hpp' : p ≠ p0 := fun h => hpp h.symm
        simp only [hpp, hpp', ite_false] at this ⊢
        omega
    · exact ih cap

/-! ## Cascade d'usages (C3)

Un usage chez le preneur `p` exige la qualité `seuil p` et rend une matière de
qualité `apres p q`, strictement plus faible. -/

/-- Les usages possibles d'une matière. -/
structure Usages where
  Preneur : Type
  seuil   : Preneur → Nat
  apres   : Preneur → Nat → Nat
  degrade : ∀ p q, 0 < q → apres p q < q

variable (U : Usages)

/-- Une cascade de `n` usages fait passer la qualité de `q` à `q'`. -/
inductive Cascade : Nat → Nat → Nat → Prop
  | fin (q : Nat) : Cascade q q 0
  | usage {q q' n : Nat} (p : U.Preneur) (hs : U.seuil p ≤ q) (hq : 0 < q) :
      Cascade (U.apres p q) q' n → Cascade q q' (n + 1)

/-- **C3 (cascade bornée)** : une matière de qualité `q` connaît au plus `q`
usages successifs. -/
theorem cascade_bornee {q q' n : Nat} (h : Cascade U q q' n) : q' + n ≤ q := by
  induction h with
  | fin => omega
  | usage p _ hq _ ih =>
    have := U.degrade p _ hq
    omega

/-- Environnement neutre pour les instances du cadre. -/
def envSym : Environnement where
  Fonction := Unit
  adequat  := fun _ => True

/-- Les lots de la zone comme dynamique du cadre général : un pas est un
usage d'un lot (sa qualité baisse), les autres lots sont inchangés. Un lot
est coopératif quand il est valorisé jusqu'au bout (qualité nulle). -/
def dynCascade (ι : Type) : Dynamique envSym where
  Agent       := ι
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => x a = 0
  fonction    := fun _ => ()
  pas         := fun x y => ∃ a p, U.seuil p ≤ x a ∧ 0 < x a ∧
                   y a = U.apres p (x a) ∧ ∀ b, b ≠ a → y b = x b

/-- **C3 (terminaison)** : sur un ensemble fini de lots, aucune suite
infinie d'usages n'existe. Instance de `Dynamique.terminaison`, avec pour
potentiel la somme des qualités. -/
theorem cascade_terminaison (ι : Type) (lots : List ι) (complet : ∀ a, a ∈ lots) :
    ¬ (dynCascade U ι).ExecutionInfinie := by
  apply Dynamique.terminaison (fun x => somme lots x)
  intro x y ⟨a, p, _, hq, hy, hb⟩
  apply somme_lt lots y x _ a (complet a)
  · rw [hy]; exact U.degrade p _ hq
  · intro b
    by_cases hba : b = a
    · subst hba; rw [hy]; exact Nat.le_of_lt (U.degrade p _ hq)
    · rw [hb b hba]; exact Nat.le_refl _

/-! ## Limite de la circularité (C4)

Une matière, un gisement `G` (quantité produite par la zone), des preneurs
avec leurs besoins. L'état local d'un preneur est la quantité de matière
recyclée qu'il reçoit. -/

structure Circuit where
  Preneur : Type
  preneurs : List Preneur
  complet  : ∀ p, p ∈ preneurs
  besoin   : Preneur → Nat
  gisement : Nat

variable (K : Circuit)

/-- Un preneur est satisfait si son besoin est couvert par de la matière
recyclée, dans la limite du gisement. -/
def Couvert (r : K.Preneur → Nat) (p : K.Preneur) : Prop :=
  somme K.preneurs r ≤ K.gisement ∧ K.besoin p ≤ r p

open Classical in
noncomputable def critK (r : K.Preneur → Nat) (p : K.Preneur) : Nat :=
  if Couvert K r p then 0 else K.besoin p + 1

noncomputable def dynCircuit : Dynamique envSym where
  Agent       := K.Preneur
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun r p _ => Couvert K r p
  fonction    := fun _ => ()
  pas         := fun x y => ∃ a, critK K y a < critK K x a ∧
                   ∀ b, critK K y b ≤ critK K x b ∨ critK K y b < critK K x a

theorem critK_zero (r : K.Preneur → Nat) (p : K.Preneur) :
    critK K r p = 0 ↔ AgentCooperatif ((dynCircuit K).config r) p := by
  constructor
  · intro h s hs
    obtain ⟨_, hn⟩ := hs
    by_cases hc : Couvert K r p
    · rcases hn with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 hc
    · unfold critK at h
      simp only [hc, ite_false] at h
      omega
  · intro h
    have hc : Couvert K r p :=
      Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
    unfold critK
    simp [hc]

noncomputable def critCircuit : Dynamique.Criticite (dynCircuit K) where
  cr           := critK K
  agents       := K.preneurs
  complet      := K.complet
  nul_ssi_coop := critK_zero K

/-- Si les besoins dépassent le gisement, aucune répartition n'est
coopérative. -/
theorem circularite_jamais_cooperative
    (hdep : K.gisement < somme K.preneurs K.besoin) (r : K.Preneur → Nat) :
    ¬ MilieuInterieurCooperatif ((dynCircuit K).config r) := by
  intro hcoop
  have hs : ∀ p, Couvert K r p := fun p =>
    Classical.byContradiction fun hn => hcoop p () ⟨trivial, Or.inr (Or.inr hn)⟩
  have hne : K.preneurs ≠ [] := by
    intro h; rw [h] at hdep; simp [somme] at hdep
  obtain ⟨a, _⟩ := List.exists_mem_of_ne_nil _ hne
  have hb := somme_le K.preneurs K.besoin r (fun p _ => (hs p).2)
  have := (hs a).1
  omega

/-- **C4** : quand les besoins dépassent le gisement, aucune criticité n'est
compétente, quel que soit le voisinage : la boucle ne peut pas être fermée
par la seule réorganisation des échanges. -/
theorem circularite_sans_competence
    (hdep : K.gisement < somme K.preneurs K.besoin)
    (voisin : K.Preneur → K.Preneur → Prop) :
    ¬ (critCircuit K).Competence voisin :=
  (critCircuit K).sans_etat_cooperatif voisin (fun _ => (0 : Nat))
    (circularite_jamais_cooperative K hdep)

/-- **C4 (certificat)** : toute répartition qui respecte le gisement laisse
au moins `besoins - gisement` à couvrir en matière neuve. -/
theorem apport_neuf_minimal (r : K.Preneur → Nat)
    (hr : somme K.preneurs r ≤ K.gisement) :
    somme K.preneurs K.besoin - K.gisement ≤
      somme K.preneurs (fun p => K.besoin p - r p) := by
  have := somme_sub K.preneurs K.besoin r
  omega

/-! ## Exemple : deux preneurs de solvant régénéré -/

def circuitExemple : Circuit where
  Preneur  := Bool
  preneurs := [false, true]
  complet  := fun p => by cases p <;> simp
  besoin   := fun p => if p then 30 else 25
  gisement := 40

theorem exemple_sans_competence (voisin) :
    ¬ (critCircuit circuitExemple).Competence voisin :=
  circularite_sans_competence circuitExemple (by decide) voisin

end Symbiose
end AMAS
