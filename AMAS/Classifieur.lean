import AMAS.Statique

/-!
# Classification par agents contexte

Inspiré d'AMOEBA et d'ALEX : chaque **agent contexte** porte une zone de
validité (un hyperrectangle en pratique, n'importe quelle partie de l'espace
ici), une classe, et la liste des contre-exemples qui l'ont fait se
rétracter. Sur un exemple `(x, c)` :

* **conflit** : tout agent valide en `x` d'une autre classe se rétracte pour
  exclure `x` (sa zone ne peut que diminuer) et mémorise `x` ;
* **incompétence** : si aucun agent de classe `c` n'est valide en `x`, un agent
  de classe `c` étend sa zone jusqu'à `x` (sans recouvrir ses contre-exemples)
  ou un nouvel agent est créé autour de `x` ;
* les autres agents peuvent étendre leur zone, sans recouvrir leurs
  contre-exemples, et seuls des agents de classe `c` peuvent l'étendre
  jusqu'à `x`.

Résultats :

* **K1** (`apprentissage_immediat`) : juste après l'apprentissage de `(x, c)`,
  le système prédit `c` en `x` : au moins un agent est valide en `x`, et tous
  ceux qui le sont sont de classe `c`.
* **K2** (`sain_conserve`) : un agent ne recouvre jamais un contre-exemple
  qu'il a mémorisé : un conflit résolu ne se reproduit pas pour cet agent.
* **K3** (`retractations_bornees`) : sur des exemples tirés d'un jeu `D`, un
  agent se rétracte au plus `|D|` fois au cours de toute sa vie : pas
  d'oscillation infinie extension / rétractation.
* **K4** (`donnees_contradictoires`) : si le jeu de données contient un même
  point avec deux classes, aucun état ne les classe tous correctement.
-/

namespace AMAS
namespace Classifieur

variable {X C : Type}

/-- Un agent contexte. -/
structure Ctx (X C : Type) where
  zone   : X → Prop
  classe : C
  contre : List X

/-- Le système prédit `c` en `x` : un agent au moins est valide en `x`, et tous
les agents valides en `x` sont de classe `c`. -/
def Predit (A : List (Ctx X C)) (x : X) (c : C) : Prop :=
  (∃ a ∈ A, a.zone x) ∧ ∀ a ∈ A, a.zone x → a.classe = c

/-- Mise à jour d'un agent existant sur l'exemple `(x, c)`. -/
def Maj (x : X) (c : C) (a a' : Ctx X C) : Prop :=
  -- conflit : rétractation, mémorisation du contre-exemple
  (a.zone x ∧ a.classe ≠ c ∧ (∀ y, a'.zone y → a.zone y) ∧ ¬ a'.zone x ∧
    a'.classe = a.classe ∧ a'.contre = x :: a.contre) ∨
  -- sinon : zone inchangée ou étendue, sans recouvrir les contre-exemples ;
  -- seul un agent de classe `c` peut s'étendre jusqu'à `x`
  (¬ (a.zone x ∧ a.classe ≠ c) ∧ a'.classe = a.classe ∧ a'.contre = a.contre ∧
    (∀ y, a.zone y → a'.zone y) ∧ (∀ y ∈ a.contre, ¬ a'.zone y) ∧
    (a'.zone x → a.classe = c))

/-- Relation entre deux listes, élément par élément. -/
inductive Forall2 (R : Ctx X C → Ctx X C → Prop) : List (Ctx X C) → List (Ctx X C) → Prop
  | nil : Forall2 R [] []
  | cons {a b : Ctx X C} {l l' : List (Ctx X C)} : R a b → Forall2 R l l' →
      Forall2 R (a :: l) (b :: l')

/-- Apprentissage de l'exemple `(x, c)` : chaque agent est mis à jour, de
nouveaux agents de classe `c` peuvent être créés autour de `x`, et à la fin un
agent de classe `c` au moins est valide en `x`. -/
def Apprend (x : X) (c : C) (A A' : List (Ctx X C)) : Prop :=
  ∃ A0 nouveaux, Forall2 (Maj x c) A A0 ∧ A' = A0 ++ nouveaux ∧
    (∀ n ∈ nouveaux, n.zone x ∧ n.classe = c ∧ n.contre = []) ∧
    (∃ a ∈ A', a.zone x ∧ a.classe = c)

theorem forall2_mem {R : Ctx X C → Ctx X C → Prop} :
    ∀ {A A0 : List (Ctx X C)}, Forall2 R A A0 → ∀ a' ∈ A0, ∃ a ∈ A, R a a' := by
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

/-- **K1 (apprentissage immédiat)** : après l'apprentissage de `(x, c)`, le
système prédit `c` en `x`. -/
theorem apprentissage_immediat (x : X) (c : C) (A A' : List (Ctx X C))
    (h : Apprend x c A A') : Predit A' x c := by
  obtain ⟨A0, nouveaux, hf, rfl, hn, ⟨a, ha, hax, _⟩⟩ := h
  refine ⟨⟨a, ha, hax⟩, fun b hb hbx => ?_⟩
  rcases List.mem_append.mp hb with hb | hb
  · obtain ⟨b0, _, hm⟩ := forall2_mem hf b hb
    rcases hm with ⟨_, _, _, hnx, _, _⟩ | ⟨_, hcl, _, _, _, hcx⟩
    · exact absurd hbx hnx
    · rw [hcl]; exact hcx hbx
  · exact (hn b hb).2.1

/-- Aucun agent ne recouvre l'un de ses contre-exemples. -/
def Sain (A : List (Ctx X C)) : Prop := ∀ a ∈ A, ∀ y ∈ a.contre, ¬ a.zone y

/-- **K2** : l'apprentissage préserve `Sain` : un conflit résolu ne se
reproduit jamais pour l'agent qui l'a résolu. -/
theorem sain_conserve (x : X) (c : C) (A A' : List (Ctx X C)) (h : Apprend x c A A')
    (hs : Sain A) : Sain A' := by
  obtain ⟨A0, nouveaux, hf, rfl, hn, _⟩ := h
  intro b hb y hy
  rcases List.mem_append.mp hb with hb | hb
  · obtain ⟨a, haA, hm⟩ := forall2_mem hf b hb
    rcases hm with ⟨_, _, hsub, hnx, _, hco⟩ | ⟨_, _, hco, _, hav, _⟩
    · rw [hco] at hy
      cases hy with
      | head => exact hnx
      | tail _ hy => exact fun hz => hs a haA y hy (hsub y hz)
    · rw [hco] at hy
      exact hav y hy
  · rw [(hn b hb).2.2] at hy
    cases hy

/-! ## K3 : rétractations bornées

On suit un agent au fil des apprentissages : sa liste de contre-exemples
reste sans doublon (un contre-exemple n'est mémorisé qu'au moment où l'agent
le recouvre, ce qui, d'après K2, n'arrive jamais pour un contre-exemple déjà
mémorisé) et ne contient que des exemples du jeu de données. -/

/-- Les contre-exemples d'un agent : sans doublon, tous tirés de `D`. -/
def Borne (D : List X) (a : Ctx X C) : Prop :=
  a.contre.Nodup ∧ (∀ y ∈ a.contre, y ∈ D) ∧ ∀ y ∈ a.contre, ¬ a.zone y

theorem maj_borne (D : List X) (x : X) (hx : x ∈ D) (c : C) (a a' : Ctx X C)
    (hm : Maj x c a a') (hb : Borne D a) : Borne D a' := by
  obtain ⟨hnd, hD, hs⟩ := hb
  rcases hm with ⟨hax, _, hsub, hnx, _, hco⟩ | ⟨_, _, hco, _, hav, _⟩
  · unfold Borne; rw [hco]
    refine ⟨List.nodup_cons.mpr ⟨fun hmem => hs x hmem hax, hnd⟩, ?_, ?_⟩
    · intro y hy
      cases hy with
      | head => exact hx
      | tail _ hy => exact hD y hy
    · intro y hy
      cases hy with
      | head => exact hnx
      | tail _ hy => exact fun hz => hs y hy (hsub y hz)
  · unfold Borne; rw [hco]; exact ⟨hnd, hD, fun y hy => hav y hy⟩

/-- Une liste sans doublon dont tous les éléments sont dans `D` est au plus
aussi longue que `D`. -/
theorem nodup_length_le [DecidableEq X] : ∀ (l D : List X), l.Nodup → (∀ y ∈ l, y ∈ D) →
    l.length ≤ D.length := by
  intro l
  induction l with
  | nil => intro D _ _; exact Nat.zero_le _
  | cons a l ih =>
    intro D hnd hsub
    have haD : a ∈ D := hsub a (List.mem_cons_self ..)
    have hnd' := List.nodup_cons.mp hnd
    have := ih (D.erase a) hnd'.2 (fun y hy => by
      have hyD := hsub y (List.mem_cons_of_mem _ hy)
      have hne : y ≠ a := fun h => hnd'.1 (h ▸ hy)
      exact (List.mem_erase_of_ne hne).mpr hyD)
    rw [List.length_erase_of_mem haD] at this
    have hpos : 0 < D.length := List.length_pos_of_mem haD
    simp only [List.length_cons]
    omega

/-- **K3** : un agent qui reste dans les bornes a mémorisé au plus `|D|`
contre-exemples. Chaque rétractation en ajoute un : un agent se rétracte au
plus `|D|` fois au cours de toute sa vie. -/
theorem retractations_bornees [DecidableEq X] (D : List X) (a : Ctx X C) (hb : Borne D a) :
    a.contre.length ≤ D.length :=
  nodup_length_le a.contre D hb.1 hb.2.1

/-- Le suivi d'un agent : toute suite de mises à jour sur des exemples de `D`,
à partir d'un agent neuf, reste dans les bornes. -/
theorem suivi_borne (D : List X) (ex : Nat → X × C) (hex : ∀ k, (ex k).1 ∈ D)
    (ag : Nat → Ctx X C) (h0 : (ag 0).contre = [])
    (hmaj : ∀ k, Maj (ex k).1 (ex k).2 (ag k) (ag (k + 1))) :
    ∀ k, Borne D (ag k) := by
  intro k
  induction k with
  | zero => unfold Borne; rw [h0]; refine ⟨List.nodup_nil, ?_, ?_⟩ <;> simp
  | succ k ih => exact maj_borne D _ (hex k) _ _ _ (hmaj k) ih

/-! ## K4 : données contradictoires -/

/-- **K4** : si un même point porte deux classes différentes dans les données,
aucun état du système ne les prédit toutes. Il faut alors des agents
capables de représenter l'incertitude (ou nettoyer les données). -/
theorem donnees_contradictoires (x : X) (c c' : C) (hcc : c ≠ c') (A : List (Ctx X C)) :
    ¬ (Predit A x c ∧ Predit A x c') := by
  rintro ⟨⟨⟨a, ha, hax⟩, hc⟩, ⟨_, hc'⟩⟩
  exact hcc ((hc a ha hax).symm.trans (hc' a ha hax))

end Classifieur
end AMAS
