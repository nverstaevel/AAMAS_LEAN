import AMAS.Criticite

namespace AMAS

variable {E : Environnement}

/-! ## Réparations parallèles sur voisinages disjoints

Le mode synchrone échoue parce que deux réparations, chacune coopérative
isolément, interfèrent. On montre que si les **zones d'influence** des
agents qui agissent simultanément sont disjointes, la réparation
parallèle respecte la règle de criticité, donc l'auto-organisation
converge.

* `voisin b c` : la criticité de `b` dépend de l'état local de `c` ;
* **localité de la criticité** : `cr x b` ne dépend que des voisins de `b` ;
* **indépendance** : aucun agent n'est voisin de deux acteurs distincts. -/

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

end AMAS
