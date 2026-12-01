import AMAS.Dynamique

/-!
# Processus gaussiens locaux auto-organisés

Un processus gaussien (GP) global coûte `O(n³)` et n'a qu'un jeu
d'hyperparamètres pour tout l'espace. L'AMAS répartit l'espace d'entrée
(ici un segment d'entiers `[0, L)`) entre des agents : chaque agent est
responsable d'un intervalle, garde les données qui y tombent et y ajuste son
propre GP. Il s'auto-organise par **création et suppression d'agents** :

* un agent surchargé (plus de `N` points) se coupe en deux ;
* deux agents voisins sous-chargés (au plus `N / 2` points à eux deux)
  fusionnent.

Le modèle local `f` est quelconque : un GP, ou tout autre prédicteur.

Résultats :

* **G1** (`pas_valide`, `pas_conserve`) : les zones restent une partition du
  domaine (tout point du domaine relève d'exactement un agent) et aucune donnée
  n'est perdue ni dupliquée.
* **G2** (`interpolation_conservee`, `un_agent_exact`) : si le modèle local
  interpole ses données (c'est le cas de la moyenne a posteriori d'un GP sans
  bruit), l'AMAS interpole toutes les données. Avec un seul agent, l'AMAS est
  exactement le GP global : il le généralise.
* **G3** (`auto_organisation_termine`) : la réorganisation (coupes et
  fusions) termine, dès que le seuil `N` est au moins 1. Premier résultat du projet avec des agents créés et
  supprimés ; potentiel `2 × Σ surcharge + nombre d'agents`.
* **G4** (`stable_charge_bornee`) : à l'arrêt, chaque agent a au plus `N`
  points (sauf s'il ne porte qu'une seule abscisse, donc qu'il est
  impossible à couper) : le coût d'une prédiction est en `O(N³)` et non en
  `O(n³)`.
-/

namespace AMAS
namespace ExpertsLocaux

variable {α : Type}

/-- Un agent : un intervalle `[lo, hi)` et les données qui y tombent. -/
structure Zone (α : Type) where
  lo  : Nat
  hi  : Nat
  pts : List (Nat × α)

abbrev Dedans (z : Zone α) (x : Nat) : Prop := z.lo ≤ x ∧ x < z.hi

theorem ind (p : Prop) [Decidable p] :
    (p ∧ (if p then 1 else 0 : Nat) = 1) ∨ (¬ p ∧ (if p then 1 else 0 : Nat) = 0) := by
  by_cases h : p
  · exact Or.inl ⟨h, by simp [h]⟩
  · exact Or.inr ⟨h, by simp [h]⟩

/-- Nombre d'agents responsables de `x`. -/
def nb (x : Nat) : List (Zone α) → Nat
  | [] => 0
  | z :: r => (if Dedans z x then 1 else 0) + nb x r

/-- Toutes les données du système. -/
def donnees : List (Zone α) → List (Nat × α)
  | [] => []
  | z :: r => z.pts ++ donnees r

theorem nb_append (x : Nat) (A B : List (Zone α)) : nb x (A ++ B) = nb x A + nb x B := by
  induction A with
  | nil => simp [nb]
  | cons z r ih => simp only [List.cons_append, nb, ih]; omega

theorem donnees_append (A B : List (Zone α)) : donnees (A ++ B) = donnees A ++ donnees B := by
  induction A with
  | nil => rfl
  | cons z r ih => simp [donnees, ih]

/-- Un état valide sur le domaine `[0, L)` : chaque point du domaine relève
d'exactement un agent, les agents sont dans le domaine, et chaque agent ne
garde que des données de son intervalle. -/
def Valide (L : Nat) (A : List (Zone α)) : Prop :=
  (∀ x, x < L → nb x A = 1) ∧
  (∀ z ∈ A, z.lo < z.hi ∧ z.hi ≤ L) ∧
  (∀ z ∈ A, ∀ p ∈ z.pts, Dedans z p.1)

/-! ## Coupe et fusion -/

def gauche (z : Zone α) (m : Nat) : Zone α := ⟨z.lo, m, z.pts.filter (fun p => decide (p.1 < m))⟩
def droite (z : Zone α) (m : Nat) : Zone α := ⟨m, z.hi, z.pts.filter (fun p => !decide (p.1 < m))⟩
def fusion (a b : Zone α) : Zone α := ⟨a.lo, b.hi, a.pts ++ b.pts⟩

/-- Un pas de réorganisation, avec le seuil de charge `N`. -/
inductive Pas (N : Nat) : List (Zone α) → List (Zone α) → Prop
  | coupe (pre post : List (Zone α)) (z : Zone α) (m : Nat)
      (hm : z.lo < m ∧ m < z.hi) (hN : N < z.pts.length)
      (hg : ∃ p ∈ z.pts, p.1 < m) (hd : ∃ p ∈ z.pts, m ≤ p.1) :
      Pas N (pre ++ z :: post) (pre ++ gauche z m :: droite z m :: post)
  | fusionne (pre post : List (Zone α)) (a b : Zone α) (hab : a.hi = b.lo)
      (hN : (a.pts.length + b.pts.length) * 2 ≤ N) :
      Pas N (pre ++ a :: b :: post) (pre ++ fusion a b :: post)

theorem length_filter_compl (l : List (Nat × α)) (m : Nat) :
    (l.filter (fun p => decide (p.1 < m))).length +
      (l.filter (fun p => !decide (p.1 < m))).length = l.length := by
  induction l with
  | nil => rfl
  | cons p l ih =>
    by_cases h : p.1 < m <;> simp [h] <;> omega

theorem filter_pos_of_mem (l : List (Nat × α)) (m : Nat) (h : ∃ p ∈ l, p.1 < m) :
    0 < (l.filter (fun p => decide (p.1 < m))).length := by
  obtain ⟨p, hp, hpm⟩ := h
  apply List.length_pos_of_mem (a := p)
  simp [List.mem_filter, hp, hpm]

theorem filter_compl_pos_of_mem (l : List (Nat × α)) (m : Nat) (h : ∃ p ∈ l, m ≤ p.1) :
    0 < (l.filter (fun p => !decide (p.1 < m))).length := by
  obtain ⟨p, hp, hpm⟩ := h
  apply List.length_pos_of_mem (a := p)
  simp only [List.mem_filter, hp, true_and, Bool.not_eq_eq_eq_not, Bool.not_true,
    decide_eq_false_iff_not, Nat.not_lt]
  exact hpm

/-- **G1 (partition)** : coupes et fusions gardent un état valide. -/
theorem pas_valide (L N : Nat) (A B : List (Zone α)) (h : Pas N A B) (hA : Valide L A) :
    Valide L B := by
  obtain ⟨hnb, hz, hp⟩ := hA
  cases h with
  | coupe pre post z m hm _ _ _ =>
    have hzA : z ∈ pre ++ z :: post := by simp
    obtain ⟨hz1, hz2⟩ := hz z hzA
    refine ⟨fun x hx => ?_, fun w hw => ?_, fun w hw q hq => ?_⟩
    · have := hnb x hx
      rw [nb_append] at this ⊢
      simp only [nb] at this ⊢
      rcases ind (Dedans z x) with ⟨h0, e0⟩ | ⟨h0, e0⟩ <;>
      rcases ind (Dedans (gauche z m) x) with ⟨h1, e1⟩ | ⟨h1, e1⟩ <;>
      rcases ind (Dedans (droite z m) x) with ⟨h2, e2⟩ | ⟨h2, e2⟩ <;>
      simp only [Dedans, gauche, droite] at h0 h1 h2 <;> omega
    · simp only [List.mem_append, List.mem_cons] at hw
      rcases hw with hw | rfl | rfl | hw
      · exact hz w (by simp [hw])
      · exact ⟨hm.1, by simp [gauche]; omega⟩
      · exact ⟨hm.2, hz2⟩
      · exact hz w (by simp [hw])
    · simp only [List.mem_append, List.mem_cons] at hw
      rcases hw with hw | rfl | rfl | hw
      · exact hp w (by simp [hw]) q hq
      · simp only [gauche, List.mem_filter, decide_eq_true_eq] at hq
        have := hp z hzA q hq.1
        exact ⟨this.1, hq.2⟩
      · simp only [droite, List.mem_filter, Bool.not_eq_eq_eq_not, Bool.not_true,
          decide_eq_false_iff_not, Nat.not_lt] at hq
        have := hp z hzA q hq.1
        exact ⟨hq.2, this.2⟩
      · exact hp w (by simp [hw]) q hq
  | fusionne pre post a b hab _ =>
    have haA : a ∈ pre ++ a :: b :: post := by simp
    have hbA : b ∈ pre ++ a :: b :: post := by simp
    obtain ⟨ha1, ha2⟩ := hz a haA
    obtain ⟨hb1, hb2⟩ := hz b hbA
    refine ⟨fun x hx => ?_, fun w hw => ?_, fun w hw q hq => ?_⟩
    · have := hnb x hx
      rw [nb_append] at this ⊢
      simp only [nb] at this ⊢
      rcases ind (Dedans a x) with ⟨h0, e0⟩ | ⟨h0, e0⟩ <;>
      rcases ind (Dedans b x) with ⟨h1, e1⟩ | ⟨h1, e1⟩ <;>
      rcases ind (Dedans (fusion a b) x) with ⟨h2, e2⟩ | ⟨h2, e2⟩ <;>
      simp only [Dedans, fusion] at h0 h1 h2 <;> omega
    · simp only [List.mem_append, List.mem_cons] at hw
      rcases hw with hw | rfl | hw
      · exact hz w (by simp [hw])
      · simp only [fusion]; omega
      · exact hz w (by simp [hw])
    · simp only [List.mem_append, List.mem_cons] at hw
      rcases hw with hw | rfl | hw
      · exact hp w (by simp [hw]) q hq
      · simp only [fusion, List.mem_append] at hq
        rcases hq with hq | hq
        · have := hp a haA q hq; exact ⟨this.1, by simp only [fusion]; unfold Dedans at this; omega⟩
        · have := hp b hbA q hq; exact ⟨by simp only [fusion]; unfold Dedans at this; omega, this.2⟩
      · exact hp w (by simp [hw]) q hq

/-- **G1 (conservation)** : une réorganisation ne perd ni ne duplique aucune
donnée. -/
theorem pas_conserve (N : Nat) (A B : List (Zone α)) (h : Pas N A B) :
    (∀ p, p ∈ donnees A ↔ p ∈ donnees B) ∧ (donnees A).length = (donnees B).length := by
  cases h with
  | coupe pre post z m _ _ _ _ =>
    simp only [donnees_append, donnees, gauche, droite]
    refine ⟨fun p => ?_, ?_⟩
    · simp only [List.mem_append, List.mem_filter]
      by_cases hp : p.1 < m <;> simp [hp]
    · simp only [List.length_append]
      have := length_filter_compl z.pts m
      omega
  | fusionne pre post a b _ _ =>
    simp [donnees_append, donnees, fusion, List.append_assoc]

/-! ## G2 : les propriétés du modèle local se transportent -/

/-- Prédiction de l'AMAS en `x` : le modèle local de l'agent responsable. -/
def predire {β : Type} (f : List (Nat × α) → Nat → β) (A : List (Zone α)) (x : Nat) :
    Option β :=
  (A.find? (fun z => decide (Dedans z x))).map (fun z => f z.pts x)

theorem unique_responsable (x : Nat) : ∀ (A : List (Zone α)), nb x A ≤ 1 →
    ∀ z ∈ A, ∀ w ∈ A, Dedans z x → Dedans w x → z = w := by
  intro A
  induction A with
  | nil => intro _ z hz; cases hz
  | cons a r ih =>
    intro h z hz w hw hzx hwx
    simp only [nb] at h
    have hr : ∀ u ∈ r, Dedans u x → nb x r ≥ 1 := by
      intro u hu hux
      clear ih h hz hw
      induction r with
      | nil => cases hu
      | cons b r ih2 =>
        simp only [nb]
        cases hu with
        | head => rw [ite_eq_left_of_eq_true _ _ (eq_true hux)]; omega
        | tail _ hu => have := ih2 hu; omega
    have hax : Dedans a x → nb x r = 0 := by intro hax; rw [ite_eq_left_of_eq_true _ _ (eq_true hax)] at h; omega
    cases hz with
    | head =>
      cases hw with
      | head => rfl
      | tail _ hw => have := hr w hw hwx; have := hax hzx; omega
    | tail _ hz =>
      cases hw with
      | head => have := hr z hz hzx; have := hax hwx; omega
      | tail _ hw =>
        apply ih _ z hz w hw hzx hwx
        split at h <;> omega

theorem mem_donnees (A : List (Zone α)) (p : Nat × α) (h : p ∈ donnees A) :
    ∃ z ∈ A, p ∈ z.pts := by
  induction A with
  | nil => cases h
  | cons z r ih =>
    simp only [donnees, List.mem_append] at h
    rcases h with h | h
    · exact ⟨z, List.mem_cons_self .., h⟩
    · obtain ⟨w, hw, hp⟩ := ih h
      exact ⟨w, List.mem_cons_of_mem _ hw, hp⟩

theorem pts_sous_donnees (A : List (Zone α)) (z : Zone α) (hz : z ∈ A) (p : Nat × α)
    (hp : p ∈ z.pts) : p ∈ donnees A := by
  induction A with
  | nil => cases hz
  | cons w r ih =>
    simp only [donnees, List.mem_append]
    cases hz with
    | head => exact Or.inl hp
    | tail _ hz => exact Or.inr (ih hz)

/-- **G2 (interpolation)** : si le modèle local interpole ses données (valeur
observée rendue en tout point observé, sans ambiguïté), l'AMAS interpole
toutes les données, dans tout état valide. -/
theorem interpolation_conservee {L : Nat} (f : List (Nat × α) → Nat → α)
    (hf : ∀ D x y, (x, y) ∈ D → (∀ y', (x, y') ∈ D → y' = y) → f D x = y)
    (A : List (Zone α)) (hA : Valide L A) (x : Nat) (y : α)
    (hxy : (x, y) ∈ donnees A) (huniq : ∀ y', (x, y') ∈ donnees A → y' = y) :
    predire f A x = some y := by
  obtain ⟨z, hzA, hz⟩ := mem_donnees A (x, y) hxy
  have hzx : Dedans z x := hA.2.2 z hzA (x, y) hz
  have hxL : x < L := by have := hA.2.1 z hzA; unfold Dedans at hzx; omega
  unfold predire
  cases hfind : A.find? (fun z => decide (Dedans z x)) with
  | none =>
    rw [List.find?_eq_none] at hfind
    exact absurd (by simpa using hzx) (hfind z hzA)
  | some w =>
    have hw : w ∈ A := List.mem_of_find?_eq_some hfind
    have hwx : Dedans w x := by simpa using List.find?_some hfind
    have hwz : w = z := unique_responsable x A (by rw [hA.1 x hxL]; exact Nat.le_refl 1) w hw z hzA hwx hzx
    subst hwz
    show some (f w.pts x) = some y
    rw [hf w.pts x y hz (fun y' hy' => huniq y' (pts_sous_donnees A w hzA _ hy'))]

/-- **G2 (généralisation)** : avec un seul agent couvrant le domaine, l'AMAS
est exactement le modèle global. -/
theorem un_agent_exact {β : Type} (f : List (Nat × α) → Nat → β) (L : Nat)
    (D : List (Nat × α)) (x : Nat) (hx : x < L) :
    predire f [⟨0, L, D⟩] x = some (f D x) := by
  simp [predire, List.find?, Dedans, hx]

/-! ## G3 : terminaison de l'auto-organisation -/

/-- Surcharge totale : `Σ (taille - N)`. -/
def surcharge (N : Nat) : List (Zone α) → Nat
  | [] => 0
  | z :: r => (z.pts.length - N) + surcharge N r

theorem surcharge_append (N : Nat) (A B : List (Zone α)) :
    surcharge N (A ++ B) = surcharge N A + surcharge N B := by
  induction A with
  | nil => simp [surcharge]
  | cons z r ih => simp only [List.cons_append, surcharge, ih]; omega

/-- Potentiel : `2 × surcharge + nombre d'agents`. -/
def potentiel (N : Nat) (A : List (Zone α)) : Nat := 2 * surcharge N A + A.length

theorem potentiel_decroit (N : Nat) (hN0 : 0 < N) (A B : List (Zone α)) (h : Pas N A B) :
    potentiel N B < potentiel N A := by
  cases h with
  | coupe pre post z m _ hN hg hd =>
    have h1 := length_filter_compl z.pts m
    have h2 := filter_pos_of_mem z.pts m hg
    have h3 := filter_compl_pos_of_mem z.pts m hd
    unfold potentiel
    rw [surcharge_append, surcharge_append]
    simp only [surcharge, gauche, droite, List.length_append, List.length_cons]
    generalize (z.pts.filter (fun p => decide (p.1 < m))).length = a at *
    generalize (z.pts.filter (fun p => !decide (p.1 < m))).length = b at *
    omega
  | fusionne pre post a b _ hN =>
    simp only [potentiel, surcharge_append, surcharge, fusion, List.length_append,
      List.length_cons]
    omega

def envGP : Environnement where
  Fonction := Unit
  adequat  := fun _ => True

/-- La réorganisation comme dynamique du cadre : l'état du système est la
liste de ses agents, dont le nombre varie. -/
def dynOrg (N : Nat) : Dynamique envGP where
  Agent       := Unit
  Signal      := Unit
  Local       := List (Zone α)
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun _ _ _ => True
  fonction    := fun _ => ()
  pas         := fun x y => Pas N (x ()) (y ())

/-- **G3** : aucune suite infinie de coupes et de fusions. Instance de
`Dynamique.terminaison`. -/
theorem auto_organisation_termine (N : Nat) (hN0 : 0 < N) :
    ¬ ∃ f : Nat → List (Zone α), ∀ n, Pas N (f n) (f (n + 1)) := by
  rintro ⟨f, hf⟩
  apply Dynamique.terminaison (D := dynOrg (α := α) N) (fun x => potentiel N (x ()))
    (fun x y h => potentiel_decroit N hN0 _ _ h)
  exact ⟨fun n _ => f n, fun n => hf n⟩

/-! ## G4 : charge bornée à l'arrêt -/

/-- **G4** : dans un état d'où aucune réorganisation n'est possible, tout agent
porte au plus `N` points, ou bien une seule abscisse (il ne peut pas être
coupé). -/
theorem stable_charge_bornee (L N : Nat) (A : List (Zone α)) (hA : Valide L A)
    (hstable : ∀ B, ¬ Pas N A B) :
    ∀ z ∈ A, z.pts.length ≤ N ∨ ∀ p ∈ z.pts, ∀ q ∈ z.pts, p.1 = q.1 := by
  intro z hz
  apply Classical.byContradiction
  intro h
  simp only [not_or, Nat.not_le] at h
  obtain ⟨hN, hd⟩ := h
  have : ∃ p ∈ z.pts, ∃ q ∈ z.pts, p.1 < q.1 := by
    apply Classical.byContradiction
    intro hn
    apply hd
    intro p hp q hq
    apply Classical.byContradiction
    intro hne
    rcases Nat.lt_or_gt_of_ne hne with hlt | hlt
    · exact hn ⟨p, hp, q, hq, hlt⟩
    · exact hn ⟨q, hq, p, hp, hlt⟩
  obtain ⟨p, hp, q, hq, hpq⟩ := this
  obtain ⟨pre, post, rfl⟩ := List.append_of_mem hz
  have hpz := hA.2.2 z hz p hp
  have hqz := hA.2.2 z hz q hq
  unfold Dedans at hpz hqz
  exact hstable _ (Pas.coupe pre post z q.1 ⟨by omega, hqz.2⟩ hN ⟨p, hp, hpq⟩
    ⟨q, hq, Nat.le_refl _⟩)

end ExpertsLocaux
end AMAS
