import AMAS.Outils

/-! # Application : fourmis fourrageuses (cas d'étude de Z. Graja, 2015)

Des fourmis ramènent au nid la nourriture d'un terrain qu'elles ne
connaissent pas. Dans la thèse de Z. Graja (chapitre 6), la convergence et la
résilience sont établies sous une hypothèse d'**équité forte** : l'exploration
au hasard finit par rencontrer la nourriture.

On montre ici :

* ce qui **manque** aux règles d'origine :
  - F1 `exploration_sans_memoire` : sans marque, sans mémoire et sans hasard,
    des fourmis parties du nid laissent une partie du terrain inexplorée dès
    que le nid sépare le terrain en deux, quel que soit leur nombre ;
  - F2 `piste_fantome` : une piste qui n'est ni consommée ni évaporée et mène à
    une source épuisée en cul-de-sac retient les fourmis pour toujours, même si
    elles choisissent au hasard ;
* deux règles coopératives **suffisantes** :
  - *marque d'exploration* : aller vers la voisine la moins marquée, puis
    porter la marque de la case quittée au-dessus de la sienne ;
  - *piste consommable* : chaque pas de retour dépose au plus `g` jetons,
    chaque pas de suivi en consomme un ;
  - F3 `conservation`, F4 `non_blocage`, F5 `recolte_complete` (borne
    explicite, sans équité ni hasard), F6 `resilience` (la même borne depuis
    tout état atteint, après toute perturbation de la nourriture) ;
* F7 `politique_quelconque` : la garantie tient encore quand une politique
  quelconque, apprise ou hostile, choisit les déplacements, pourvu qu'elle paie
  ses écarts aux marques avec un crédit borné.

La règle de marquage est celle de LRTA* (Korf 1990), étudiée pour des robots
« fourmis » par Koenig et ses collègues ; ce qui est ajouté est son couplage
avec la piste consommable et la preuve de l'ensemble. -/

namespace AMAS
namespace Fourmis

/-! ## Outils sur les sommes -/

theorem somme_gain {α : Type} (l : List α) (X Y : α → Nat) (P : Nat) (a : α)
    (ha : a ∈ l) (h : ∀ b, X b ≤ Y b) (hP : X a + P ≤ Y a) :
    somme l X + P ≤ somme l Y := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [somme]
    have hb := h b
    have hl : somme l X ≤ somme l Y := by
      clear ih ha
      induction l with
      | nil => exact Nat.le_refl _
      | cons c l ih => simp only [somme]; have := h c; omega
    rcases List.mem_cons.mp ha with rfl | h'
    · omega
    · have := ih h'
      omega

theorem somme_egale {α : Type} (l : List α) (X Y : α → Nat)
    (h : ∀ b ∈ l, X b = Y b) : somme l X = somme l Y := by
  induction l with
  | nil => rfl
  | cons b l ih =>
    simp only [somme]
    rw [h b (List.mem_cons_self ..), ih (fun c hc => h c (List.mem_cons_of_mem _ hc))]

/-- Changer la valeur d'un seul élément d'une liste sans doublon. -/
theorem somme_un {α : Type} (l : List α) (hn : l.Nodup) (X Y : α → Nat) (a : α)
    (ha : a ∈ l) (h : ∀ b, b ≠ a → Y b = X b) :
    somme l Y + X a = somme l X + Y a := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    have hn' := List.nodup_cons.mp hn
    simp only [somme]
    by_cases hb : b = a
    · subst hb
      have := somme_egale l Y X (fun c hc => h c (fun e => hn'.1 (e ▸ hc)))
      omega
    · have ha' : a ∈ l := by
        rcases List.mem_cons.mp ha with e | e
        · exact absurd e.symm hb
        · exact e
      have := ih hn'.2 ha'
      have := h b hb
      omega

theorem somme_const_le {α : Type} (l : List α) (X : α → Nat) (P : Nat)
    (h : ∀ b, X b ≤ P) : somme l X ≤ l.length * P := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have := h b
    omega

theorem somme_const_ge {α : Type} (l : List α) (X : α → Nat) (P M : Nat)
    (h : ∀ b, P ≤ X b + M) : l.length * P ≤ somme l X + l.length * M := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have := h b
    omega

/-! ## Le terrain -/

/-- Le terrain : un graphe symétrique et sans boucle où toute case a une
voisine (axiomes `axm5`, `axm6` et `axm9` du modèle de Graja). -/
structure Terrain where
  Case    : Type
  voisin  : Case → Case → Prop
  sym     : ∀ {v w}, voisin v w → voisin w v
  irrefl  : ∀ v, ¬ voisin v v
  ouvert  : ∀ v, ∃ w, voisin v w

variable {T : Terrain}

/-- `Chemin n v w` : un chemin de `n` pas relie `v` à `w`. -/
inductive Chemin (T : Terrain) : Nat → T.Case → T.Case → Prop
  | refl (v : T.Case) : Chemin T 0 v v
  | pas {n : Nat} {v w x : T.Case} :
      T.voisin v w → Chemin T n w x → Chemin T (n + 1) v x

/-! ## Ce qui manque aux règles d'origine -/

/-- Trajectoire d'une fourmi dont le déplacement ne dépend que de la case. -/
def orbite (f : T.Case → T.Case) (v : T.Case) : Nat → T.Case
  | 0     => v
  | n + 1 => f (orbite f v n)

/-- **F1. Exploration sans mémoire.** Tant qu'aucune nourriture n'est trouvée,
rien ne change dans le terrain : sans marque, sans mémoire et sans hasard, le
déplacement ne dépend que de la case. Si le nid sépare le terrain en deux côtés
non vides, une case n'est jamais visitée, quel que soit le nombre de fourmis
(elles suivent toutes la même trajectoire). -/
theorem exploration_sans_memoire (nid : T.Case) (cote : T.Case → Prop)
    (f : T.Case → T.Case) (hf : ∀ v, T.voisin v (f v))
    (hcoupe : ∀ v w, T.voisin v w → v ≠ nid → w ≠ nid → (cote v ↔ cote w))
    (c1 c2 : T.Case) (h1 : c1 ≠ nid) (h2 : c2 ≠ nid) (hc1 : cote c1)
    (hc2 : ¬ cote c2) :
    ∃ c, ∀ n, orbite f nid n ≠ c := by
  have key : ∀ n, orbite f nid n = nid ∨
      (orbite f nid n ≠ nid ∧ (cote (orbite f nid n) ↔ cote (f nid))) := by
    intro n
    induction n with
    | zero => exact Or.inl rfl
    | succ n ih =>
      show f (orbite f nid n) = nid ∨
        (f (orbite f nid n) ≠ nid ∧ (cote (f (orbite f nid n)) ↔ cote (f nid)))
      by_cases he : f (orbite f nid n) = nid
      · exact Or.inl he
      · refine Or.inr ⟨he, ?_⟩
        rcases ih with h | ⟨hne, h⟩
        · rw [h]
        · exact (hcoupe _ _ (hf _) hne he).symm.trans h
  by_cases hs : cote (f nid)
  · refine ⟨c2, fun n hn => ?_⟩
    rcases key n with h | ⟨_, h⟩
    · exact h2 (hn.symm.trans h)
    · exact hc2 (hn ▸ h.mpr hs)
  · refine ⟨c1, fun n hn => ?_⟩
    rcases key n with h | ⟨_, h⟩
    · exact h1 (hn.symm.trans h)
    · exact hs (h.mp (hn ▸ hc1))

/-- **F2. Piste fantôme.** `piste` est l'ensemble des cases d'une piste
permanente, `fin` sa dernière case, où la source est épuisée. Sur la piste, la
fourmi la suit ; au bout, elle va où elle veut, au hasard si elle le souhaite,
mais toutes les voisines de `fin` sont sur la piste (cul-de-sac). Elle ne quitte
alors jamais la piste : l'hypothèse d'équité forte est fausse pour ce modèle. -/
theorem piste_fantome (piste : T.Case → Prop) (fin : T.Case)
    (depl : T.Case → T.Case → Prop) (hd : ∀ v w, depl v w → T.voisin v w)
    (hsuit : ∀ v w, piste v → v ≠ fin → depl v w → piste w)
    (hcul : ∀ w, T.voisin fin w → piste w)
    (x : Nat → T.Case) (h0 : piste (x 0)) (hx : ∀ n, depl (x n) (x (n + 1))) :
    ∀ n, piste (x n) := by
  intro n
  induction n with
  | zero => exact h0
  | succ n ih =>
    by_cases he : x n = fin
    · exact hcul _ (he ▸ hd _ _ (hx n))
    · exact hsuit _ _ ih he (hx n)

/-! ## Les règles coopératives -/

section Regles

variable [DecidableEq T.Case]

/-- Remplacer la valeur d'une fonction en un point. -/
def maj {α β : Type} [DecidableEq α] (f : α → β) (a : α) (b : β) : α → β :=
  fun x => if x = a then b else f x

theorem maj_eq {α β : Type} [DecidableEq α] (f : α → β) (a : α) (b : β) :
    maj f a b a = b := by simp [maj]

theorem maj_ne {α β : Type} [DecidableEq α] (f : α → β) (a : α) (b : β) (x : α)
    (h : x ≠ a) : maj f a b x = f x := by simp [maj, h]

/-- Marque de la case quittée `v`, quand la fourmi part vers `w`. -/
def marque (u : T.Case → Nat) (v w : T.Case) : T.Case → Nat :=
  maj u v (Nat.max (u v) (u w + 1))

/-- Les marques de deux cases voisines diffèrent d'au plus 1. -/
def Lisse (u : T.Case → Nat) : Prop := ∀ v w, T.voisin v w → u v ≤ u w + 1

theorem marque_lisse (u : T.Case → Nat) (hu : Lisse u) (v w : T.Case)
    (hmin : ∀ x, T.voisin v x → u w ≤ u x) : Lisse (marque u v w) := by
  intro a b hab
  have huab := hu a b hab
  unfold marque
  have hmax : Nat.max (u v) (u w + 1) = max (u v) (u w + 1) := rfl
  by_cases ha : a = v
  · subst ha
    have hb : b ≠ a := fun e => T.irrefl a (e ▸ hab)
    rw [maj_eq, maj_ne _ _ _ _ hb, hmax]
    have := hmin b hab
    omega
  · rw [maj_ne _ _ _ _ ha]
    by_cases hb : b = v
    · subst hb
      rw [maj_eq, hmax]
      omega
    · rw [maj_ne _ _ _ _ hb]
      exact huab

omit [DecidableEq T.Case] in
theorem lisse_chemin (u : T.Case → Nat) (hu : Lisse u) {n : Nat} {v w : T.Case}
    (h : Chemin T n v w) : u v ≤ u w + n ∧ u w ≤ u v + n := by
  induction h with
  | refl v => exact ⟨Nat.le_refl _, Nat.le_refl _⟩
  | pas hvw _ ih =>
    have h1 := hu _ _ hvw
    have h2 := hu _ _ (T.sym hvw)
    omega

/-- État du système. `porte f = none` : la fourmi cherche ; `some n` : elle est
chargée, à `n` pas du nid. `jetons` est le nombre total de jetons de piste. -/
structure Etat (T : Terrain) (Fourmi : Type) where
  u      : T.Case → Nat
  pos    : Fourmi → T.Case
  porte  : Fourmi → Option Nat
  q      : T.Case → Nat
  jetons : Nat
  nid    : Nat

variable {Fourmi : Type} [DecidableEq Fourmi]

/-- Un pas d'exploration : vers une voisine de marque minimale, sur une case
sans nourriture. -/
inductive Explore : Etat T Fourmi → Etat T Fourmi → Prop
  | mk (s : Etat T Fourmi) (f : Fourmi) (w : T.Case) (hp : s.porte f = none)
      (hq : s.q (s.pos f) = 0) (hv : T.voisin (s.pos f) w)
      (hmin : ∀ x, T.voisin (s.pos f) x → s.u w ≤ s.u x) :
      Explore s { s with u := marque s.u (s.pos f) w, pos := maj s.pos f w }

/-- Les autres pas : suivre une piste (consomme un jeton), récolter sur la case
ou une voisine, rentrer (dépose au plus `g` jetons), déposer au nid. Le nid est
à au plus `D` pas de toute source. -/
inductive Autre (g D : Nat) : Etat T Fourmi → Etat T Fourmi → Prop
  | suivre (s : Etat T Fourmi) (f : Fourmi) (w : T.Case) (N : Nat)
      (hp : s.porte f = none) (hj : s.jetons = N + 1)
      (hv : T.voisin (s.pos f) w) :
      Autre g D s { s with jetons := N, pos := maj s.pos f w }
  | recolte (s : Etat T Fourmi) (f : Fourmi) (c : T.Case) (m n : Nat)
      (hp : s.porte f = none) (hv : c = s.pos f ∨ T.voisin (s.pos f) c)
      (hq : s.q c = m + 1) (hn : n ≤ D) :
      Autre g D s { s with q := maj s.q c m, pos := maj s.pos f c,
                           porte := maj s.porte f (some n) }
  | retour (s : Etat T Fourmi) (f : Fourmi) (w : T.Case) (n j : Nat)
      (hp : s.porte f = some (n + 1)) (hv : T.voisin (s.pos f) w) (hj : j ≤ g) :
      Autre g D s { s with jetons := s.jetons + j, pos := maj s.pos f w,
                           porte := maj s.porte f (some n) }
  | depose (s : Etat T Fourmi) (f : Fourmi) (hp : s.porte f = some 0) :
      Autre g D s { s with porte := maj s.porte f none, nid := s.nid + 1 }

/-- `Suite e a s s'` : de `s` à `s'` en `e` pas d'exploration et `a` autres pas,
dans n'importe quel ordre et par n'importe quelles fourmis. -/
inductive Suite (g D : Nat) : Nat → Nat → Etat T Fourmi → Etat T Fourmi → Prop
  | refl (s : Etat T Fourmi) : Suite g D 0 0 s s
  | explore {e a : Nat} {s s' s'' : Etat T Fourmi} :
      Explore s s' → Suite g D e a s' s'' → Suite g D (e + 1) a s s''
  | autre {e a : Nat} {s s' s'' : Etat T Fourmi} :
      Autre g D s s' → Suite g D e a s' s'' → Suite g D e (a + 1) s s''

/-- Les marques restent lisses. -/
theorem suite_lisse {g D e a : Nat} {s s' : Etat T Fourmi}
    (h : Suite g D e a s s') (hu : Lisse s.u) : Lisse s'.u := by
  induction h with
  | refl => exact hu
  | explore hx _ ih =>
    apply ih
    cases hx with
    | mk f w hp hq hv hmin => exact marque_lisse _ hu _ _ hmin
  | autre hx _ ih =>
    apply ih
    cases hx <;> exact hu

/-! ## F3 : conservation -/

def charge : Option Nat → Nat
  | none   => 0
  | some _ => 1

def total (cases : List T.Case) (fourmis : List Fourmi) (s : Etat T Fourmi) : Nat :=
  somme cases s.q + somme fourmis (fun f => charge (s.porte f)) + s.nid

/-- **F3. Conservation** : aucune unité de nourriture n'est perdue ni créée. -/
theorem conservation (cases : List T.Case) (hcn : cases.Nodup)
    (hc : ∀ c, c ∈ cases) (fourmis : List Fourmi) (hfn : fourmis.Nodup)
    (hf : ∀ f, f ∈ fourmis) {g D e a : Nat} {s s' : Etat T Fourmi}
    (h : Suite g D e a s s') :
    total cases fourmis s' = total cases fourmis s := by
  have chg : ∀ (p : Fourmi → Option Nat) (f : Fourmi) (o : Option Nat),
      somme fourmis (fun x => charge (maj p f o x)) + charge (p f) =
        somme fourmis (fun x => charge (p x)) + charge o := by
    intro p f o
    have := somme_un fourmis hfn (fun x => charge (p x))
      (fun x => charge (maj p f o x)) f (hf f)
      (fun b hb => by simp only [maj_ne _ _ _ _ hb])
    simpa only [maj_eq] using this
  induction h with
  | refl => rfl
  | explore hx _ ih =>
    rw [ih]
    cases hx
    rfl
  | autre hx _ ih =>
    rw [ih]
    cases hx with
    | suivre => rfl
    | recolte f c m n hp hv hq hn =>
      rename_i s0 _ _
      have h1 := chg s0.porte f (some n)
      have h2 := somme_un cases hcn s0.q (maj s0.q c m) c (hc c)
        (fun b hb => maj_ne _ _ _ _ hb)
      rw [maj_eq] at h2
      rw [hp, show charge none = 0 from rfl,
        show charge (some n) = 1 from rfl] at h1
      simp only [total]
      omega
    | retour f w n j hp hv hj =>
      rename_i s0 _ _
      have h1 := chg s0.porte f (some n)
      rw [hp, show charge (some (n + 1)) = 1 from rfl,
        show charge (some n) = 1 from rfl] at h1
      simp only [total]
      omega
    | depose f hp =>
      rename_i s0 _ _
      have h1 := chg s0.porte f none
      rw [hp, show charge none = 0 from rfl,
        show charge (some 0) = 1 from rfl] at h1
      simp only [total]
      omega

/-! ## F4 : non-blocage -/

omit [DecidableEq T.Case] in
theorem voisine_min (u : T.Case → Nat) (v : T.Case) :
    ∃ w, T.voisin v w ∧ ∀ x, T.voisin v x → u w ≤ u x := by
  have key : ∀ n w, T.voisin v w → u w ≤ n →
      ∃ w, T.voisin v w ∧ ∀ x, T.voisin v x → u w ≤ u x := by
    intro n
    induction n with
    | zero => exact fun w hw h0 => ⟨w, hw, fun x _ => by omega⟩
    | succ n ih =>
      intro w hw hn
      by_cases h : ∃ x, T.voisin v x ∧ u x < u w
      · obtain ⟨x, hx, hlt⟩ := h
        exact ih x hx (by omega)
      · exact ⟨w, hw, fun x hx => Nat.le_of_not_lt (fun hlt => h ⟨x, hx, hlt⟩)⟩
  obtain ⟨w, hw⟩ := T.ouvert v
  exact key _ w hw (Nat.le_refl _)

/-- **F4. Non-blocage** : chaque fourmi peut toujours agir. -/
theorem non_blocage (g D : Nat) (s : Etat T Fourmi) (f : Fourmi) :
    ∃ s', (Explore s s' ∨ Autre g D s s') ∧
      (s'.pos f ≠ s.pos f ∨ s'.porte f ≠ s.porte f) := by
  obtain ⟨w, hw, hmin⟩ := voisine_min s.u (s.pos f)
  have hne : w ≠ s.pos f := fun e => T.irrefl (s.pos f) (by rw [e] at hw; exact hw)
  match hp : s.porte f with
  | none =>
    match hq : s.q (s.pos f) with
    | 0 =>
      exact ⟨_, Or.inl (.mk s f w hp hq hw hmin), Or.inl (by simpa [maj] using hne)⟩
    | m + 1 =>
      exact ⟨_, Or.inr (.recolte s f (s.pos f) m 0 hp (Or.inl rfl) hq (Nat.zero_le _)),
        Or.inr (by simp [maj])⟩
  | some 0 => exact ⟨_, Or.inr (.depose s f hp), Or.inr (by simp [maj])⟩
  | some (n + 1) =>
    exact ⟨_, Or.inr (.retour s f w n 0 hp hw (Nat.zero_le _)),
      Or.inl (by simpa [maj] using hne)⟩

/-! ## F5 : récolte complète en temps borné -/

/-- Coût restant d'une fourmi chargée. -/
def cout (g : Nat) : Option Nat → Nat
  | none   => 0
  | some n => 1 + n * (g + 1)

/-- Réserve : majore le nombre de pas qui ne sont pas de l'exploration. -/
def reserve (cases : List T.Case) (fourmis : List Fourmi) (g D : Nat)
    (s : Etat T Fourmi) : Nat :=
  somme cases s.q * (2 + D * (g + 1)) + s.jetons +
    somme fourmis (fun f => cout g (s.porte f))

theorem reserve_autre (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {g D : Nat} {s s' : Etat T Fourmi} (h : Autre g D s s') :
    reserve cases fourmis g D s' + 1 ≤ reserve cases fourmis g D s := by
  have chg : ∀ (p : Fourmi → Option Nat) (f : Fourmi) (o : Option Nat),
      somme fourmis (fun x => cout g (maj p f o x)) + cout g (p f) =
        somme fourmis (fun x => cout g (p x)) + cout g o := by
    intro p f o
    have := somme_un fourmis hfn (fun x => cout g (p x))
      (fun x => cout g (maj p f o x)) f (hf f)
      (fun b hb => by simp only [maj_ne _ _ _ _ hb])
    simpa only [maj_eq] using this
  cases h with
  | suivre f w N hp hj hv =>
    simp only [reserve, hj]
    omega
  | recolte f c m n hp hv hq hn =>
    have h1 := chg s.porte f (some n)
    have h2 : somme cases (maj s.q c m) + 1 ≤ somme cases s.q := by
      refine somme_gain cases _ _ 1 c (hc c) (fun b => ?_) ?_
      · by_cases hb : b = c
        · subst hb; rw [maj_eq]; omega
        · rw [maj_ne _ _ _ _ hb]; exact Nat.le_refl _
      · rw [maj_eq]; omega
    have h3 := Nat.mul_le_mul_right (2 + D * (g + 1)) h2
    rw [Nat.add_mul, Nat.one_mul] at h3
    have h4 := Nat.mul_le_mul_right (g + 1) hn
    rw [hp, show cout g none = 0 from rfl,
      show cout g (some n) = 1 + n * (g + 1) from rfl] at h1
    simp only [reserve]
    omega
  | retour f w n j hp hv hj =>
    have h1 := chg s.porte f (some n)
    rw [hp, show cout g (some (n + 1)) = 1 + (n + 1) * (g + 1) from rfl,
      show cout g (some n) = 1 + n * (g + 1) from rfl, Nat.succ_mul] at h1
    simp only [reserve]
    omega
  | depose f hp =>
    have h1 := chg s.porte f none
    rw [hp, show cout g none = 0 from rfl,
      show cout g (some 0) = 1 + 0 * (g + 1) from rfl, Nat.zero_mul] at h1
    simp only [reserve]
    omega

/-- Niveau des fourmis : somme des marques des cases qu'elles occupent. -/
def niveau (fourmis : List Fourmi) (s : Etat T Fourmi) : Nat :=
  somme fourmis (fun f => s.u (s.pos f))

/-- Un pas d'exploration fait monter `k × Σ marques − niveau` d'au moins 1. -/
theorem explore_gagne (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hf : ∀ f, f ∈ fourmis) {s s' : Etat T Fourmi}
    (h : Explore s s') :
    niveau fourmis s' + fourmis.length * somme cases s.u + 1 ≤
      niveau fourmis s + fourmis.length * somme cases s'.u := by
  cases h with
  | mk f w hp hq hv hmin =>
    have hne : w ≠ s.pos f := fun e => T.irrefl (s.pos f) (by rw [e] at hv; exact hv)
    have hmax : Nat.max (s.u (s.pos f)) (s.u w + 1) =
      max (s.u (s.pos f)) (s.u w + 1) := rfl
    -- δ : hausse de la marque de la case quittée
    obtain ⟨δ, hδ⟩ : ∃ δ, Nat.max (s.u (s.pos f)) (s.u w + 1) = s.u (s.pos f) + δ :=
      ⟨Nat.max (s.u (s.pos f)) (s.u w + 1) - s.u (s.pos f), by omega⟩
    have hu : ∀ c, s.u c ≤ marque s.u (s.pos f) w c ∧
        marque s.u (s.pos f) w c ≤ s.u c + δ := by
      intro c
      unfold marque
      by_cases h : c = s.pos f
      · subst h; rw [maj_eq, hδ]; omega
      · rw [maj_ne _ _ _ _ h]; omega
    have h1 : somme cases s.u + δ ≤ somme cases (marque s.u (s.pos f) w) :=
      somme_gain cases _ _ δ (s.pos f) (hc _) (fun c => (hu c).1)
        (by unfold marque; rw [maj_eq, hδ]; exact Nat.le_refl _)
    have h2 := somme_echange fourmis (fun x => s.u (s.pos x))
      (fun x => marque s.u (s.pos f) w (maj s.pos f w x)) δ 1 f (hf f)
      (fun b => by
        by_cases hb : b = f
        · subst hb
          simp only [maj_eq]
          unfold marque
          rw [maj_ne _ _ _ _ hne]
          omega
        · simp only [maj_ne _ _ _ _ hb]
          exact (hu _).2)
      (by
        simp only [maj_eq]
        unfold marque
        rw [maj_ne _ _ _ _ hne]
        omega)
    have h3 := Nat.mul_le_mul_left fourmis.length h1
    rw [Nat.mul_add] at h3
    simp only [niveau]
    omega

/-- Un autre pas ne change pas les marques et déplace au plus une fourmi d'une
case : le niveau monte d'au plus 1. -/
theorem autre_perd (fourmis : List Fourmi) (hfn : fourmis.Nodup)
    (hf : ∀ f, f ∈ fourmis) {g D : Nat} {s s' : Etat T Fourmi}
    (hu : Lisse s.u) (h : Autre g D s s') :
    s'.u = s.u ∧ niveau fourmis s' ≤ niveau fourmis s + 1 := by
  have dep : ∀ (f : Fourmi) (w : T.Case), s.u w ≤ s.u (s.pos f) + 1 →
      somme fourmis (fun x => s.u (maj s.pos f w x)) ≤
        somme fourmis (fun x => s.u (s.pos x)) + 1 := by
    intro f w hw
    have := somme_un fourmis hfn (fun x => s.u (s.pos x))
      (fun x => s.u (maj s.pos f w x)) f (hf f)
      (fun b hb => by simp only [maj_ne _ _ _ _ hb])
    simp only [maj_eq] at this
    omega
  cases h with
  | suivre f w N hp hj hv => exact ⟨rfl, dep f w (hu _ _ (T.sym hv))⟩
  | recolte f c m n hp hv hq hn =>
    refine ⟨rfl, dep f c ?_⟩
    rcases hv with rfl | hv
    · omega
    · exact hu _ _ (T.sym hv)
  | retour f w n j hp hv hj => exact ⟨rfl, dep f w (hu _ _ (T.sym hv))⟩
  | depose f hp => exact ⟨rfl, Nat.le_succ _⟩

/-- Tant qu'il reste de la nourriture sur `t`, la marque de `t` ne bouge pas. -/
theorem source_intacte {g D e a : Nat} {s s' : Etat T Fourmi} (t : T.Case)
    (h : Suite g D e a s s') : s'.q t ≤ s.q t ∧ (0 < s'.q t → s'.u t = s.u t) := by
  induction h with
  | refl => exact ⟨Nat.le_refl _, fun _ => rfl⟩
  | explore hx _ ih =>
    cases hx with
    | mk f w hp hq hv hmin =>
      rename_i s0 _ _
      refine ⟨ih.1, fun h => (ih.2 h).trans ?_⟩
      have hpos : 0 < s0.q t := Nat.lt_of_lt_of_le h ih.1
      have hne : t ≠ s0.pos f := fun e => by rw [e, hq] at hpos; omega
      exact maj_ne _ _ _ _ hne
  | autre hx _ ih =>
    cases hx with
    | suivre => exact ih
    | recolte f c m n hp hv hq hn =>
      refine ⟨Nat.le_trans ih.1 ?_, ih.2⟩
      by_cases h : t = c
      · subst h; simp only [maj_eq]; omega
      · simp only [maj_ne _ _ _ _ h]; exact Nat.le_refl _
    | retour => exact ih
    | depose => exact ih

/-- Bilan d'une suite : les deux comptes. -/
theorem bilan (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {g D e a : Nat} {s s' : Etat T Fourmi} (h : Suite g D e a s s')
    (hu : Lisse s.u) :
    reserve cases fourmis g D s' + a ≤ reserve cases fourmis g D s ∧
    niveau fourmis s' + fourmis.length * somme cases s.u + e ≤
      niveau fourmis s + fourmis.length * somme cases s'.u + a := by
  induction h with
  | refl => exact ⟨Nat.le_refl _, Nat.le_refl _⟩
  | explore hx _ ih =>
    have h1 := explore_gagne cases hc fourmis hf hx
    have hl := suite_lisse (g := g) (D := D) (.explore hx (.refl _)) hu
    have h2 := ih hl
    have h3 : ∀ {s s' : Etat T Fourmi}, Explore s s' →
        reserve cases fourmis g D s' = reserve cases fourmis g D s := by
      intro s s' h; cases h; rfl
    rw [h3 hx] at h2
    omega
  | autre hx _ ih =>
    have h1 := reserve_autre cases hc fourmis hfn hf hx
    obtain ⟨hu', h2⟩ := autre_perd fourmis hfn hf hu hx
    have h3 := ih (hu' ▸ hu)
    rw [hu'] at h3
    omega

/-- **F5. Récolte complète.** Depuis tout état aux marques lisses, s'il reste de
la nourriture sur une case `t` après une suite de pas, la longueur de la suite
est bornée par `2·k·M·(n+1) + 2·réserve`, pour `k` fourmis, `n` cases et un
terrain où toute case est à au plus `M` pas de `t`. Ni équité, ni hasard, ni
ordre imposé entre les fourmis. -/
theorem recolte_complete (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {g D e a : Nat} {s s' : Etat T Fourmi} (h : Suite g D e a s s')
    (hu : Lisse s.u) (M : Nat) (t : T.Case)
    (hM : ∀ c, ∃ n, n ≤ M ∧ Chemin T n c t) (hreste : 0 < s'.q t) :
    e + a ≤ 2 * (fourmis.length * (M * (cases.length + 1))) +
      2 * reserve cases fourmis g D s := by
  obtain ⟨h1, h2⟩ := bilan cases hc fourmis hfn hf h hu
  have hu' := suite_lisse h hu
  have ht : s'.u t = s.u t := (source_intacte t h).2 hreste
  have born : ∀ (v : T.Case → Nat), Lisse v → ∀ c, v c ≤ v t + M ∧ v t ≤ v c + M := by
    intro v hv c
    obtain ⟨n, hn, hch⟩ := hM c
    have := lisse_chemin v hv hch
    omega
  -- marques finales majorées, marques initiales minorées
  have a1 := somme_const_le cases s'.u (s.u t + M)
    (fun c => ht ▸ (born _ hu' c).1)
  have a2 := somme_const_ge cases s.u (s.u t) M (fun c => (born _ hu c).2)
  have b1 := somme_const_le fourmis (fun f => s.u (s.pos f)) (s.u t + M)
    (fun f => (born _ hu _).1)
  have b2 := somme_const_ge fourmis (fun f => s'.u (s'.pos f)) (s.u t) M
    (fun f => ht ▸ (born _ hu' _).2)
  have c1 := Nat.mul_le_mul_left fourmis.length a1
  have c2 := Nat.mul_le_mul_left fourmis.length a2
  simp only [niveau] at h2
  simp only [Nat.mul_add, Nat.mul_one, Nat.mul_comm M cases.length] at *
  omega

omit [DecidableEq T.Case] in
/-- Au départ, aucune marque : l'hypothèse `Lisse` est vérifiée. -/
theorem depart_lisse : Lisse (T := T) (fun _ => 0) := fun _ _ _ => Nat.zero_le _

/-- **F6. Résilience.** Après toute suite de pas depuis un état lisse, on change
la nourriture de façon quelconque (ajouts, disparitions). La même borne vaut
pour la nouvelle distribution `q'` : toute source ajoutée est trouvée et
récoltée, sans remettre les marques à zéro. -/
theorem resilience (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {g D e0 a0 e a : Nat} {s0 s s' : Etat T Fourmi}
    (h0 : Suite g D e0 a0 s0 s) (hu : Lisse s0.u) (q' : T.Case → Nat)
    (h : Suite g D e a { s with q := q' } s') (M : Nat) (t : T.Case)
    (hM : ∀ c, ∃ n, n ≤ M ∧ Chemin T n c t)
    (hlong : 2 * (fourmis.length * (M * (cases.length + 1))) +
      2 * reserve cases fourmis g D { s with q := q' } < e + a) :
    s'.q t = 0 := by
  have hl : Lisse s.u := suite_lisse h0 hu
  apply Classical.byContradiction
  intro hne
  have := recolte_complete cases hc fourmis hfn hf h hl M t hM
    (Nat.pos_of_ne_zero hne)
  omega

/-! ## F7 : la garantie pour une politique quelconque

Les règles précédentes imposent à la fourmi d'aller vers une voisine de marque
minimale. On ne l'impose plus : une **politique quelconque** (apprise, hasardeuse
ou hostile) choisit la voisine, pourvu que la fourmi puisse payer le détour.

Quand la fourmi quitte `v`, soit `w0` une voisine de marque minimale et `w` la
voisine choisie, avec `u w ≤ u w0 + s` : `s` est l'écart à la règle. La marque de
`v` est relevée comme avant, et le crédit de la fourmi vérifie

  `crédit' + 1 + m × s ≤ crédit + m`

Suivre la règle (`s = 0`) rapporte jusqu'à `m − 1` ; s'en écarter coûte. Une
récolte rend au plus `C`. -/

/-- État de l'enveloppe : l'état du système et le crédit de chaque fourmi. -/
structure EtatEnv (T : Terrain) (Fourmi : Type) where
  s  : Etat T Fourmi
  cr : Fourmi → Nat

/-- Un pas d'une fourmi qui cherche, choisi par une politique quelconque. -/
inductive Choix (m : Nat) : EtatEnv T Fourmi → EtatEnv T Fourmi → Prop
  | mk (x : EtatEnv T Fourmi) (f : Fourmi) (w0 w : T.Case) (s c : Nat)
      (hp : x.s.porte f = none) (hq : x.s.q (x.s.pos f) = 0)
      (hv0 : T.voisin (x.s.pos f) w0)
      (hmin : ∀ y, T.voisin (x.s.pos f) y → x.s.u w0 ≤ x.s.u y)
      (hv : T.voisin (x.s.pos f) w) (hs : x.s.u w ≤ x.s.u w0 + s)
      (hc : c + 1 + m * s ≤ x.cr f + m) :
      Choix m x { s := { x.s with u := marque x.s.u (x.s.pos f) w0,
                                  pos := maj x.s.pos f w },
                  cr := maj x.cr f c }

/-- Les autres pas, inchangés. Le crédit total augmente d'au plus `C`. -/
def AutreEnv (fourmis : List Fourmi) (g D C : Nat) (x y : EtatEnv T Fourmi) : Prop :=
  Autre g D x.s y.s ∧ somme fourmis y.cr ≤ somme fourmis x.cr + C

inductive SuiteEnv (fourmis : List Fourmi) (m g D C : Nat) :
    Nat → Nat → EtatEnv T Fourmi → EtatEnv T Fourmi → Prop
  | refl (x : EtatEnv T Fourmi) : SuiteEnv fourmis m g D C 0 0 x x
  | choix {e a : Nat} {x y z : EtatEnv T Fourmi} :
      Choix m x y → SuiteEnv fourmis m g D C e a y z →
      SuiteEnv fourmis m g D C (e + 1) a x z
  | autre {e a : Nat} {x y z : EtatEnv T Fourmi} :
      AutreEnv fourmis g D C x y → SuiteEnv fourmis m g D C e a y z →
      SuiteEnv fourmis m g D C e (a + 1) x z

/-- L'enveloppe ne bloque jamais la politique : suivre la règle est toujours
abordable dès que `m ≥ 1`. -/
theorem enveloppe_non_bloquante (m : Nat) (hm : 1 ≤ m) (x : EtatEnv T Fourmi)
    (f : Fourmi) (hp : x.s.porte f = none) (hq : x.s.q (x.s.pos f) = 0) :
    ∃ y, Choix m x y := by
  obtain ⟨w, hw, hmin⟩ := voisine_min x.s.u (x.s.pos f)
  exact ⟨_, .mk x f w w 0 (x.cr f) hp hq hw hmin hw (by omega) (by omega)⟩

theorem choix_lisse {m : Nat} {x y : EtatEnv T Fourmi} (h : Choix m x y)
    (hu : Lisse x.s.u) : Lisse y.s.u := by
  cases h with
  | mk f w0 w s c hp hq hv0 hmin hv hs hc => exact marque_lisse _ hu _ _ hmin

theorem autre_marques {g D : Nat} {s s' : Etat T Fourmi} (h : Autre g D s s') :
    s'.u = s.u := by
  cases h <;> rfl

theorem suite_env_lisse {fourmis : List Fourmi} {m g D C e a : Nat}
    {x y : EtatEnv T Fourmi} (h : SuiteEnv fourmis m g D C e a x y)
    (hu : Lisse x.s.u) : Lisse y.s.u := by
  induction h with
  | refl => exact hu
  | choix hx _ ih => exact ih (choix_lisse hx hu)
  | autre hx _ ih =>
    apply ih
    rw [autre_marques hx.1]
    exact hu

/-- Le compte d'un pas choisi librement : ce que le détour fait perdre est payé
par le crédit. -/
theorem choix_gagne (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {m : Nat} {x y : EtatEnv T Fourmi} (h : Choix m x y) :
    m * niveau fourmis y.s + somme fourmis y.cr +
        m * (fourmis.length * somme cases x.s.u) + 1 ≤
      m * niveau fourmis x.s + somme fourmis x.cr +
        m * (fourmis.length * somme cases y.s.u) := by
  cases h with
  | mk f w0 w s c hp hq hv0 hmin hv hs hcr =>
    have hne : w ≠ x.s.pos f := fun e =>
      T.irrefl (x.s.pos f) (by rw [e] at hv; exact hv)
    have hmax : Nat.max (x.s.u (x.s.pos f)) (x.s.u w0 + 1) =
      max (x.s.u (x.s.pos f)) (x.s.u w0 + 1) := rfl
    obtain ⟨δ, hδ⟩ : ∃ δ, Nat.max (x.s.u (x.s.pos f)) (x.s.u w0 + 1) =
        x.s.u (x.s.pos f) + δ :=
      ⟨Nat.max (x.s.u (x.s.pos f)) (x.s.u w0 + 1) - x.s.u (x.s.pos f), by omega⟩
    have hu : ∀ c, x.s.u c ≤ marque x.s.u (x.s.pos f) w0 c ∧
        marque x.s.u (x.s.pos f) w0 c ≤ x.s.u c + δ := by
      intro c
      unfold marque
      by_cases h : c = x.s.pos f
      · subst h; rw [maj_eq, hδ]; omega
      · rw [maj_ne _ _ _ _ h]; omega
    have h1 : somme cases x.s.u + δ ≤ somme cases (marque x.s.u (x.s.pos f) w0) :=
      somme_gain cases _ _ δ (x.s.pos f) (hc _) (fun c => (hu c).1)
        (by unfold marque; rw [maj_eq, hδ]; exact Nat.le_refl _)
    -- les autres fourmis montent d'au plus δ ; la fourmi `f` de δ + s - 1
    have h2 : somme fourmis
        (fun b => marque x.s.u (x.s.pos f) w0 (maj x.s.pos f w b)) + 1 ≤
        niveau fourmis x.s + fourmis.length * δ + s := by
      have e1 := somme_un fourmis hfn (fun b => x.s.u (x.s.pos b) + δ)
        (fun b => if b = f then x.s.u w else x.s.u (x.s.pos b) + δ) f (hf f)
        (fun b hb => by simp [hb])
      have e2 : somme fourmis (fun b => marque x.s.u (x.s.pos f) w0 (maj x.s.pos f w b)) ≤
          somme fourmis (fun b => if b = f then x.s.u w else x.s.u (x.s.pos b) + δ) := by
        have := somme_borne fourmis
          (fun b => if b = f then x.s.u w else x.s.u (x.s.pos b) + δ)
          (fun b => marque x.s.u (x.s.pos f) w0 (maj x.s.pos f w b)) 0
          (fun b => by
            by_cases hb : b = f
            · subst hb
              simp only [maj_eq, ite_true]
              unfold marque
              rw [maj_ne _ _ _ _ hne]
              exact Nat.le_refl _
            · simp only [maj_ne _ _ _ _ hb, hb, ite_false]
              exact (hu _).2)
        simpa using this
      have e3 := somme_borne fourmis (fun b => x.s.u (x.s.pos b))
        (fun b => x.s.u (x.s.pos b) + δ) δ (fun _ => Nat.le_refl _)
      simp only [ite_true] at e1
      simp only [niveau]
      omega
    have h3 := somme_un fourmis hfn x.cr (maj x.cr f c) f (hf f)
      (fun b hb => maj_ne _ _ _ _ hb)
    rw [maj_eq] at h3
    have h4 := Nat.mul_le_mul_left m h2
    have h5 := Nat.mul_le_mul_left m (Nat.mul_le_mul_left fourmis.length h1)
    simp only [Nat.mul_add, Nat.mul_one] at h4 h5
    show m * somme fourmis
          (fun b => marque x.s.u (x.s.pos f) w0 (maj x.s.pos f w b)) +
        somme fourmis (maj x.cr f c) + m * (fourmis.length * somme cases x.s.u) + 1 ≤
      m * niveau fourmis x.s + somme fourmis x.cr +
        m * (fourmis.length * somme cases (marque x.s.u (x.s.pos f) w0))
    omega

theorem source_intacte_env {fourmis : List Fourmi} {m g D C e a : Nat}
    {x y : EtatEnv T Fourmi} (t : T.Case)
    (h : SuiteEnv fourmis m g D C e a x y) :
    y.s.q t ≤ x.s.q t ∧ (0 < y.s.q t → y.s.u t = x.s.u t) := by
  induction h with
  | refl => exact ⟨Nat.le_refl _, fun _ => rfl⟩
  | choix hx _ ih =>
    cases hx with
    | mk f w0 w s c hp hq hv0 hmin hv hs hc =>
      rename_i x0 _ _
      refine ⟨ih.1, fun h => (ih.2 h).trans ?_⟩
      have hpos : 0 < x0.s.q t := Nat.lt_of_lt_of_le h ih.1
      have hne : t ≠ x0.s.pos f := fun e => by rw [e, hq] at hpos; omega
      exact maj_ne _ _ _ _ hne
  | autre hx _ ih =>
    have h1 := source_intacte t (Suite.autre hx.1 (Suite.refl _))
    exact ⟨Nat.le_trans ih.1 h1.1,
      fun h => (ih.2 h).trans (h1.2 (Nat.lt_of_lt_of_le h ih.1))⟩

theorem bilan_env (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {m g D C e a : Nat} {x y : EtatEnv T Fourmi}
    (h : SuiteEnv fourmis m g D C e a x y) (hu : Lisse x.s.u) :
    reserve cases fourmis g D y.s + a ≤ reserve cases fourmis g D x.s ∧
    m * niveau fourmis y.s + m * (fourmis.length * somme cases x.s.u) + e ≤
      m * niveau fourmis x.s + somme fourmis x.cr +
        m * (fourmis.length * somme cases y.s.u) + a * (m + C) := by
  -- on garde le crédit final dans l'invariant, puis on l'oublie
  have key : reserve cases fourmis g D y.s + a ≤ reserve cases fourmis g D x.s ∧
      m * niveau fourmis y.s + somme fourmis y.cr +
          m * (fourmis.length * somme cases x.s.u) + e ≤
        m * niveau fourmis x.s + somme fourmis x.cr +
          m * (fourmis.length * somme cases y.s.u) + a * (m + C) := by
    induction h with
    | refl => exact ⟨Nat.le_refl _, by omega⟩
    | choix hx _ ih =>
      have h1 := choix_gagne cases hc fourmis hfn hf hx
      have h2 := ih (choix_lisse hx hu)
      have h3 : ∀ {x y : EtatEnv T Fourmi}, Choix m x y →
          reserve cases fourmis g D y.s = reserve cases fourmis g D x.s := by
        intro x y h; cases h; rfl
      rw [h3 hx] at h2
      omega
    | autre hx _ ih =>
      have h1 := reserve_autre cases hc fourmis hfn hf hx.1
      obtain ⟨hu', h2⟩ := autre_perd fourmis hfn hf hu hx.1
      have h3 := ih (hu' ▸ hu)
      have h4 := hx.2
      have h5 := Nat.mul_le_mul_left m h2
      rw [Nat.mul_add, Nat.mul_one] at h5
      rw [hu'] at h3
      rw [Nat.succ_mul]
      omega
  exact ⟨key.1, by omega⟩

/-- **F7. Récolte complète sous une politique quelconque.** Quelle que soit la
politique qui choisit les déplacements dans l'enveloppe, s'il reste de la
nourriture sur `t`, la longueur de la suite est bornée. La borne ne dépend que de
`m`, de `C` et du crédit initial, pas de la politique. -/
theorem politique_quelconque (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (fourmis : List Fourmi) (hfn : fourmis.Nodup) (hf : ∀ f, f ∈ fourmis)
    {m g D C e a : Nat} {x y : EtatEnv T Fourmi}
    (h : SuiteEnv fourmis m g D C e a x y) (hu : Lisse x.s.u) (M : Nat)
    (t : T.Case) (hM : ∀ c, ∃ n, n ≤ M ∧ Chemin T n c t) (hreste : 0 < y.s.q t) :
    e + a ≤ m * (2 * (fourmis.length * (M * (cases.length + 1)))) +
      somme fourmis x.cr + reserve cases fourmis g D x.s * (m + C + 1) := by
  obtain ⟨h1, h2⟩ := bilan_env cases hc fourmis hfn hf h hu
  have hu' := suite_env_lisse h hu
  have ht : y.s.u t = x.s.u t := (source_intacte_env t h).2 hreste
  have born : ∀ (v : T.Case → Nat), Lisse v → ∀ c, v c ≤ v t + M ∧ v t ≤ v c + M := by
    intro v hv c
    obtain ⟨n, hn, hch⟩ := hM c
    have := lisse_chemin v hv hch
    omega
  have a1 := somme_const_le cases y.s.u (x.s.u t + M)
    (fun c => ht ▸ (born _ hu' c).1)
  have a2 := somme_const_ge cases x.s.u (x.s.u t) M (fun c => (born _ hu c).2)
  have b1 := somme_const_le fourmis (fun f => x.s.u (x.s.pos f)) (x.s.u t + M)
    (fun f => (born _ hu _).1)
  have b2 := somme_const_ge fourmis (fun f => y.s.u (y.s.pos f)) (x.s.u t) M
    (fun f => ht ▸ (born _ hu' _).2)
  have c1 := Nat.mul_le_mul_left fourmis.length a1
  have c2 := Nat.mul_le_mul_left fourmis.length a2
  -- écart total des deux comptes, avant multiplication par `m`
  have d : niveau fourmis x.s + fourmis.length * somme cases y.s.u ≤
      niveau fourmis y.s + fourmis.length * somme cases x.s.u +
        2 * (fourmis.length * (M * (cases.length + 1))) := by
    simp only [niveau]
    simp only [Nat.mul_add, Nat.mul_one, Nat.mul_comm M cases.length] at *
    omega
  have d' := Nat.mul_le_mul_left m d
  have r := Nat.mul_le_mul_right (m + C + 1) (Nat.le_trans (Nat.le_add_left a _) h1)
  rw [Nat.mul_add a (m + C) 1, Nat.mul_one] at r
  simp only [Nat.mul_add m] at d'
  omega

end Regles

end Fourmis
end AMAS
