import AMAS.Classifieur

/-!
# Agents contexte à processus gaussien local

Chaque agent contexte porte une zone de validité (qui peut chevaucher celle
des autres), un modèle local de régression (un processus gaussien en
pratique, n'importe quel modèle ici) et la mémoire des points où il s'est
trompé. Sur une observation `(x, y)` :

* **inexactitude** : un agent valide en `x` dont la prédiction n'est pas
  acceptable en `(x, y)` (erreur au-delà de quelques écarts-types) se rétracte
  pour exclure `x` et mémorise `x` ;
* **incompétence** : si aucun agent valide n'est acceptable, un agent s'étend
  jusqu'à `x` ou un nouvel agent est créé, dont le modèle, réajusté, est
  acceptable en `(x, y)` ;
* **concurrence** : plusieurs agents valides combinent leurs prédictions en les
  pondérant par leur précision (produit d'experts, comme le rBCM).

Résultats :

* **R1** (`apprentissage_tolerance`) : juste après l'apprentissage de
  `(x, y)`, au moins un agent est valide en `x` et tous les agents valides y
  ont une prédiction acceptable.
* **R2** (`sain_conserve`) : un agent ne recouvre jamais un point où il s'est
  trompé.
* **R3** (`retractations_bornees`) : sur des observations tirées de `D`, un
  agent se rétracte au plus `|D|` fois.
* **R4** (`fusion_enveloppe`, `fusion_precision`) : la prédiction fusionnée
  reste dans l'enveloppe des prédictions des experts, et sa précision dépasse
  celle de chacun d'eux : la fusion ne peut ni extrapoler au-delà des experts
  ni être moins sûre que le meilleur.

R1 à R3 généralisent K1 à K3 du classifieur : la classe est remplacée par un
modèle local quelconque et l'accord de classe par l'acceptabilité de sa
prédiction.
-/

namespace AMAS
namespace ContextesGP

variable {X M Y : Type}

/-- Un agent contexte : zone de validité, modèle local, points mémorisés. -/
structure Agent (X M : Type) where
  zone   : X → Prop
  modele : M
  contre : List X

variable (ok : M → X → Y → Prop)

/-- Le système est compétent en `(x, y)` : un agent au moins est valide en `x`,
et tous les agents valides y ont une prédiction acceptable. -/
def Competent (A : List (Agent X M)) (x : X) (y : Y) : Prop :=
  (∃ a ∈ A, a.zone x) ∧ ∀ a ∈ A, a.zone x → ok a.modele x y

/-- Mise à jour d'un agent existant sur l'observation `(x, y)`. -/
def Maj (x : X) (y : Y) (a a' : Agent X M) : Prop :=
  -- inexactitude : rétractation et mémorisation
  (a.zone x ∧ ¬ ok a.modele x y ∧ (∀ z, a'.zone z → a.zone z) ∧ ¬ a'.zone x ∧
    a'.contre = x :: a.contre) ∨
  -- sinon : zone inchangée ou étendue sans recouvrir les points mémorisés ;
  -- le modèle peut être réajusté, mais s'il est valide en `x` il doit y être
  -- acceptable
  (¬ (a.zone x ∧ ¬ ok a.modele x y) ∧ a'.contre = a.contre ∧
    (∀ z, a.zone z → a'.zone z) ∧ (∀ z ∈ a.contre, ¬ a'.zone z) ∧
    (a'.zone x → ok a'.modele x y))

/-- Relation entre deux listes, élément par élément. -/
inductive Forall2 (R : Agent X M → Agent X M → Prop) :
    List (Agent X M) → List (Agent X M) → Prop
  | nil : Forall2 R [] []
  | cons {a b : Agent X M} {l l' : List (Agent X M)} : R a b → Forall2 R l l' →
      Forall2 R (a :: l) (b :: l')

/-- Apprentissage de `(x, y)`. -/
def Apprend (x : X) (y : Y) (A A' : List (Agent X M)) : Prop :=
  ∃ A0 nouveaux, Forall2 (Maj ok x y) A A0 ∧ A' = A0 ++ nouveaux ∧
    (∀ n ∈ nouveaux, n.zone x ∧ ok n.modele x y ∧ n.contre = []) ∧
    (∃ a ∈ A', a.zone x)

theorem forall2_mem {R : Agent X M → Agent X M → Prop} :
    ∀ {A A0 : List (Agent X M)}, Forall2 R A A0 → ∀ a' ∈ A0, ∃ a ∈ A, R a a' := by
  intro A A0 h
  induction h with
  | nil => intro a' ha; cases ha
  | cons hr _ ih =>
    intro a' ha
    cases ha with
    | head => exact ⟨_, List.mem_cons_self .., hr⟩
    | tail _ ha =>
      obtain ⟨a, haA, hra⟩ := ih a' ha
      exact ⟨a, List.mem_cons_of_mem _ haA, hra⟩

/-- **R1** : après l'apprentissage de `(x, y)`, le système est compétent en
`(x, y)`. -/
theorem apprentissage_tolerance (x : X) (y : Y) (A A' : List (Agent X M))
    (h : Apprend ok x y A A') : Competent ok A' x y := by
  obtain ⟨A0, nouveaux, hf, rfl, hn, hex⟩ := h
  refine ⟨hex, fun b hb hbx => ?_⟩
  rcases List.mem_append.mp hb with hb | hb
  · obtain ⟨b0, _, hm⟩ := forall2_mem hf b hb
    rcases hm with ⟨_, _, _, hnx, _⟩ | ⟨_, _, _, _, hok⟩
    · exact absurd hbx hnx
    · exact hok hbx
  · exact (hn b hb).2.1

/-- Aucun agent ne recouvre l'un de ses points mémorisés. -/
def Sain (A : List (Agent X M)) : Prop := ∀ a ∈ A, ∀ z ∈ a.contre, ¬ a.zone z

/-- **R2** : l'apprentissage préserve `Sain`. -/
theorem sain_conserve (x : X) (y : Y) (A A' : List (Agent X M))
    (h : Apprend ok x y A A') (hs : Sain A) : Sain A' := by
  obtain ⟨A0, nouveaux, hf, rfl, hn, _⟩ := h
  intro b hb z hz
  rcases List.mem_append.mp hb with hb | hb
  · obtain ⟨a, haA, hm⟩ := forall2_mem hf b hb
    rcases hm with ⟨_, _, hsub, hnx, hco⟩ | ⟨_, hco, _, hav, _⟩
    · rw [hco] at hz
      cases hz with
      | head => exact hnx
      | tail _ hz => exact fun hb' => hs a haA z hz (hsub z hb')
    · rw [hco] at hz
      exact hav z hz
  · rw [(hn b hb).2.2] at hz
    cases hz

/-- Les points mémorisés d'un agent : sans doublon, tous tirés de `D`. -/
def Borne (D : List X) (a : Agent X M) : Prop :=
  a.contre.Nodup ∧ (∀ z ∈ a.contre, z ∈ D) ∧ ∀ z ∈ a.contre, ¬ a.zone z

theorem maj_borne (D : List X) (x : X) (hx : x ∈ D) (y : Y) (a a' : Agent X M)
    (hm : Maj ok x y a a') (hb : Borne D a) : Borne D a' := by
  obtain ⟨hnd, hD, hs⟩ := hb
  rcases hm with ⟨hax, _, hsub, hnx, hco⟩ | ⟨_, hco, _, hav, _⟩
  · unfold Borne; rw [hco]
    refine ⟨List.nodup_cons.mpr ⟨fun hmem => hs x hmem hax, hnd⟩, ?_, ?_⟩
    · intro z hz
      cases hz with
      | head => exact hx
      | tail _ hz => exact hD z hz
    · intro z hz
      cases hz with
      | head => exact hnx
      | tail _ hz => exact fun hb' => hs z hz (hsub z hb')
  · unfold Borne; rw [hco]; exact ⟨hnd, hD, fun z hz => hav z hz⟩

/-- **R3** : un agent qui reste dans les bornes a mémorisé au plus `|D|` points ;
chaque rétractation en ajoute un. -/
theorem retractations_bornees [DecidableEq X] (D : List X) (a : Agent X M)
    (hb : Borne D a) : a.contre.length ≤ D.length :=
  Classifieur.nodup_length_le a.contre D hb.1 hb.2.1

/-- Toute suite de mises à jour d'un agent neuf, sur des observations de `D`,
reste dans les bornes. -/
theorem suivi_borne (D : List X) (obs : Nat → X × Y) (hobs : ∀ k, (obs k).1 ∈ D)
    (ag : Nat → Agent X M) (h0 : (ag 0).contre = [])
    (hmaj : ∀ k, Maj ok (obs k).1 (obs k).2 (ag k) (ag (k + 1))) :
    ∀ k, Borne D (ag k) := by
  intro k
  induction k with
  | zero => unfold Borne; rw [h0]; refine ⟨List.nodup_nil, ?_, ?_⟩ <;> simp
  | succ k ih => exact maj_borne ok D _ (hobs k) _ _ _ (hmaj k) ih

/-! ## R4 : fusion des experts

Chaque expert valide fournit une précision `w` (inverse de sa variance, mise
à l'échelle en entier) et une moyenne `μ`. Le produit d'experts combine les
précisions en les additionnant et les moyennes en les pondérant :
`μ = Σ wᵢ μᵢ / Σ wᵢ`. On l'énonce sans division. -/

/-- Précision totale. -/
def precision : List (Nat × Int) → Nat
  | [] => 0
  | e :: r => e.1 + precision r

/-- Somme pondérée des moyennes. -/
def pondere : List (Nat × Int) → Int
  | [] => 0
  | e :: r => (e.1 : Int) * e.2 + pondere r

/-- **R4 (précision)** : la précision fusionnée dépasse celle de chaque expert ;
la variance fusionnée est donc au plus celle du meilleur expert. -/
theorem fusion_precision (E : List (Nat × Int)) (e : Nat × Int) (he : e ∈ E) :
    e.1 ≤ precision E := by
  induction E with
  | nil => cases he
  | cons f r ih =>
    simp only [precision]
    cases he with
    | head => omega
    | tail _ he => have := ih he; omega

/-- **R4 (enveloppe)** : si toutes les moyennes des experts sont entre `lo` et
`hi`, la moyenne fusionnée aussi : `lo × Σw ≤ Σ wμ ≤ hi × Σw`. -/
theorem fusion_enveloppe (E : List (Nat × Int)) (lo hi : Int)
    (h : ∀ e ∈ E, lo ≤ e.2 ∧ e.2 ≤ hi) :
    lo * (precision E : Int) ≤ pondere E ∧ pondere E ≤ hi * (precision E : Int) := by
  induction E with
  | nil => simp [precision, pondere]
  | cons f r ih =>
    obtain ⟨h1, h2⟩ := ih (fun e he => h e (List.mem_cons_of_mem _ he))
    obtain ⟨hf1, hf2⟩ := h f (List.mem_cons_self ..)
    simp only [precision, pondere]
    rw [Int.natCast_add, Int.mul_add, Int.mul_add]
    have hw : (0 : Int) ≤ (f.1 : Int) := Int.natCast_nonneg _
    have a1 : lo * (f.1 : Int) ≤ (f.1 : Int) * f.2 := by
      rw [Int.mul_comm]; exact Int.mul_le_mul_of_nonneg_left hf1 hw
    have a2 : (f.1 : Int) * f.2 ≤ hi * (f.1 : Int) := by
      rw [Int.mul_comm hi]; exact Int.mul_le_mul_of_nonneg_left hf2 hw
    constructor <;> omega

end ContextesGP
end AMAS
