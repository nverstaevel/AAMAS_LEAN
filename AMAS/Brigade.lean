import AMAS.Cuisine
import AMAS.Degats

/-! # Une cuisine à N cuisiniers

`Cuisine` traite deux cuisiniers. Ici leur nombre est quelconque, et la garantie tient en deux
temps : **qui est servi**, puis **qui avance**.

1. **Enchères.** Chaque cuisinier vise le besoin qui a pour lui la plus grande valeur, son prix
   déduit ; un besoin disputé devient plus cher. Sans chef, l'affectation obtenue est la
   meilleure, à `ε` près par cuisinier (`enchere_presque_optimale`), en un nombre borné
   d'offres (`encheres_finies`).
2. **Personne n'est oublié.** Si la valeur est l'attente plus une part plafonnée à `B`, un
   besoin laissé de côté n'attend pas plus de `B + ε` de plus que n'importe quel besoin servi
   (`laisse_de_cote`).
3. **Pousser.** Dans une salle qui reste d'un seul tenant quand on en ôte une case, le plus
   critique avance à chaque tour s'il reste une case libre, quel que soit le nombre de
   cuisiniers (`peut_pousser`).
4. **Ensemble** : un service dure au plus son trajet, sa cuisson et ses gestes
   (`service_borne_n`), et aucune commande n'attend plus de `n (D + B + ε)`
   (`brigade_permanente`). -/

namespace AMAS
namespace Brigade

open Cuisine (Salle But Etape reste)

/-! ## Enchères -/

section Encheres

variable {Cui Bes : Type}

/-- Un équilibre d'enchères. `v i j` est la valeur du besoin `j` pour le cuisinier `i`, `p` les
prix, `α` l'affectation. Personne ne gagnerait plus de `ε` à changer, et un besoin que personne
n'a pris est resté gratuit. -/
structure Equilibre (v : Cui → Bes → Nat) (p : Bes → Nat) (α : Cui → Bes) (ε : Nat) : Prop where
  content : ∀ i j, v i j + p (α i) ≤ v i (α i) + p j + ε
  gratuit : ∀ j, (∀ i, α i ≠ j) → p j = 0

theorem somme_image (cui : List Cui) (α : Cui → Bes) (p : Bes → Nat) :
    somme (cui.map α) p = somme cui (fun i => p (α i)) := by
  induction cui with
  | nil => rfl
  | cons i l ih => simp only [List.map_cons, somme, ih]

theorem nodup_image {cui : List Cui} (α : Cui → Bes) (hi : ∀ i j, α i = α j → i = j)
    (hn : cui.Nodup) : (cui.map α).Nodup := by
  induction cui with
  | nil => simp
  | cons i l ih =>
    have h := List.nodup_cons.mp hn
    rw [List.map_cons, List.nodup_cons]
    refine ⟨fun hm => ?_, ih h.2⟩
    obtain ⟨k, hk, e⟩ := List.mem_map.mp hm
    exact h.1 (hi k i e ▸ hk)

open Classical in
/-- Les prix payés comptent tous les prix : le reste est gratuit. -/
theorem prix_payes (bes : List Bes) (p : Bes → Nat) (P : List Bes) (hb : bes.Nodup)
    (h0 : ∀ j, j ∉ P → p j = 0) : somme bes p ≤ somme P p := by
  have h1 : somme bes p = somme (bes.filter (fun j => decide (j ∈ P))) p := by
    clear hb
    induction bes with
    | nil => rfl
    | cons j l ih =>
      by_cases hj : j ∈ P
      · rw [List.filter_cons_of_pos (by simpa using hj)]
        simp only [somme, ih]
      · rw [List.filter_cons_of_neg (by simpa using hj)]
        simp only [somme, ih, h0 j hj, Nat.zero_add]
  rw [h1]
  refine Degats.somme_partie p _ P (hb.sublist List.filter_sublist) fun x hx => ?_
  simpa using (List.mem_filter.mp hx).2

/-- **Presque la meilleure affectation.** À l'équilibre, aucune autre affectation `σ`, même
choisie par un chef qui sait tout, ne vaut plus de `ε` de plus par cuisinier. -/
theorem enchere_presque_optimale (cui : List Cui) (hcn : cui.Nodup) (v : Cui → Bes → Nat)
    (p : Bes → Nat) (α σ : Cui → Bes) (ε : Nat) (hc : ∀ i, i ∈ cui)
    (hσ : ∀ i j, σ i = σ j → i = j) (h : Equilibre v p α ε) :
    somme cui (fun i => v i (σ i)) ≤ somme cui (fun i => v i (α i)) + cui.length * ε := by
  have h1 : somme cui (fun i => v i (σ i)) + somme cui (fun i => p (α i)) ≤
      somme cui (fun i => v i (α i)) + somme cui (fun i => p (σ i)) + cui.length * ε := by
    clear hc hcn
    induction cui with
    | nil => simp [somme]
    | cons i l ih =>
      have := h.content i (σ i)
      simp only [somme, List.length_cons, Nat.succ_mul]
      omega
  have h2 : somme cui (fun i => p (σ i)) ≤ somme cui (fun i => p (α i)) := by
    rw [← somme_image cui σ p, ← somme_image cui α p]
    refine prix_payes _ p _ (nodup_image σ hσ hcn) fun j hj => h.gratuit j fun i e => hj ?_
    exact List.mem_map.mpr ⟨i, hc i, e⟩
  omega

/-- **Enchères finies.** On n'offre que pour un besoin dont le prix ne dépasse pas la plus
grande valeur `V`, et chaque offre monte un prix d'au moins 1. Il y a donc au plus
`m (V + 1)` offres. -/
theorem encheres_finies (bes : List Bes) (hb : ∀ j, j ∈ bes) (hn : bes.Nodup) (V : Nat)
    (p : Nat → Bes → Nat) (j : Nat → Bes) (K : Nat)
    (hoffre : ∀ k, k < K → p k (j k) ≤ V ∧ p k (j k) + 1 ≤ p (k + 1) (j k))
    (hautre : ∀ k, k < K → ∀ x, x ≠ j k → p (k + 1) x = p k x) :
    K ≤ bes.length * (V + 1) := by
  let m := fun k => somme bes (fun x => min (p k x) (V + 1))
  have key : ∀ k, k ≤ K → k ≤ m k := by
    intro k
    induction k with
    | zero => intro _; exact Nat.zero_le _
    | succ k ih =>
      intro hk
      have h1 := ih (by omega)
      have h2 := Fourmis.somme_un bes hn (fun x => min (p k x) (V + 1))
        (fun x => min (p (k + 1) x) (V + 1)) (j k) (hb _)
        (fun x hx => by simp only [hautre k (by omega) x hx])
      have h3 := hoffre k (by omega)
      show k + 1 ≤ somme bes (fun x => min (p (k + 1) x) (V + 1))
      have h1' : k ≤ somme bes (fun x => min (p k x) (V + 1)) := h1
      omega
  have h1 := key K (Nat.le_refl _)
  have h2 : m K ≤ bes.length * (V + 1) :=
    Fourmis.somme_const_le bes _ (V + 1) (fun _ => Nat.min_le_right _ _)
  omega

/-- **Laissé de côté, mais pas oublié.** La valeur est l'attente `w` plus une part `L`
(proximité, habileté) plafonnée à `B`. Un besoin sans cuisinier n'attend pas plus de `B + ε`
de plus que le besoin de n'importe quel cuisinier. -/
theorem laisse_de_cote (w : Bes → Nat) (L : Cui → Bes → Nat) (B ε : Nat)
    (hL : ∀ i j, L i j ≤ B) (p : Bes → Nat) (α : Cui → Bes)
    (h : Equilibre (fun i j => w j + L i j) p α ε) (b : Bes) (hb : ∀ i, α i ≠ b) (i : Cui) :
    w b ≤ w (α i) + (B + ε) := by
  have h1 := h.content i b
  have h2 := h.gratuit b hb
  have h3 := hL i (α i)
  omega

end Encheres

/-! ## Pousser : le plus critique avance toujours -/

open Classical in
/-- Chacun, le long du chemin `l`, avance d'une case ; les autres ne bougent pas. -/
noncomputable def avance {α : Type} : List α → α → α
  | a :: b :: l, x => if x = a then b else avance (b :: l) x
  | _, x => x

/-- Deux cases qui se suivent sur le chemin sont voisines. -/
def Chemin (T : Salle) : List T.Case → Prop
  | a :: b :: l => T.voisin a b ∧ Chemin T (b :: l)
  | _ => True

/-- La salle reste d'un seul tenant quand on en ôte une case : de `x` à `y`, un chemin
évite `a`. -/
def SansCoupure (T : Salle) : Prop := ∀ a x y, x ≠ a → y ≠ a →
  ∃ l : List T.Case, (x :: l).Nodup ∧ a ∉ x :: l ∧ Chemin T (x :: l) ∧
    (x :: l).getLast (List.cons_ne_nil _ _) = y

theorem avance_hors {α : Type} : ∀ (l : List α) (x : α), x ∉ l → avance l x = x
  | [], _, _ => rfl
  | [_], _, _ => rfl
  | a :: b :: l, x, h => by
    have h' : x ≠ a ∧ x ∉ b :: l :=
      ⟨fun e => h (e ▸ List.mem_cons_self ..), fun m => h (List.mem_cons_of_mem _ m)⟩
    unfold avance
    rw [ite_eq_right h'.1]
    exact avance_hors (b :: l) x h'.2

theorem avance_dans {α : Type} : ∀ (l : List α) (x : α), x ∈ l → avance l x ∈ l
  | [a], x, h => by simpa [avance] using h
  | a :: b :: l, x, h => by
    unfold avance
    by_cases hx : x = a
    · rw [ite_eq_left hx]; simp
    · rw [ite_eq_right hx]
      have h' : x ∈ b :: l := (List.mem_cons.mp h).resolve_left hx
      exact List.mem_cons_of_mem _ (avance_dans (b :: l) x h')

/-- On n'avance pas sur le premier du chemin. -/
theorem avance_pas_debut {α : Type} : ∀ (b : α) (l : List α) (x : α), (b :: l).Nodup →
    x ∈ b :: l → x ≠ (b :: l).getLast (List.cons_ne_nil _ _) → avance (b :: l) x ≠ b
  | b, [], x, _, hx, hl => by simp at hx hl; exact absurd hx hl
  | b, c :: l, x, hn, hx, _ => by
    have hb := (List.nodup_cons.mp hn).1
    unfold avance
    by_cases h : x = b
    · rw [ite_eq_left h]; exact fun e => hb (e ▸ List.mem_cons_self ..)
    · rw [ite_eq_right h]
      have h' : x ∈ c :: l := (List.mem_cons.mp hx).resolve_left h
      exact fun e => hb (e ▸ avance_dans (c :: l) x h')

/-- Deux occupants de cases différentes restent sur des cases différentes, si la dernière case
du chemin était libre. -/
theorem avance_injective {α : Type} : ∀ (a : α) (l : List α), (a :: l).Nodup → ∀ x y,
    x ≠ (a :: l).getLast (List.cons_ne_nil _ _) → y ≠ (a :: l).getLast (List.cons_ne_nil _ _) →
    avance (a :: l) x = avance (a :: l) y → x = y
  | a, [], _, x, y, _, _, h => by simpa [avance] using h
  | a, b :: l, hn, x, y, hx, hy, h => by
    have hn' := (List.nodup_cons.mp hn).2
    rw [List.getLast_cons (List.cons_ne_nil b l)] at hx hy
    -- personne d'autre n'arrive en `b`
    have arrive : ∀ z, z ≠ a → z ≠ (b :: l).getLast (List.cons_ne_nil _ _) →
        avance (b :: l) z ≠ b := by
      intro z _ hz
      by_cases hm : z ∈ b :: l
      · exact avance_pas_debut b l z hn' hm hz
      · rw [avance_hors _ z hm]
        exact fun e => hm (e ▸ List.mem_cons_self ..)
    unfold avance at h
    by_cases hxa : x = a
    · by_cases hya : y = a
      · rw [hxa, hya]
      · rw [ite_eq_left hxa, ite_eq_right hya] at h
        exact absurd h.symm (arrive y hya hy)
    · by_cases hya : y = a
      · rw [ite_eq_right hxa, ite_eq_left hya] at h
        exact absurd h (arrive x hxa hx)
      · rw [ite_eq_right hxa, ite_eq_right hya] at h
        exact avance_injective b l hn' x y hx hy h

theorem avance_voisin (T : Salle) : ∀ (l : List T.Case), Chemin T l → ∀ x,
    avance l x = x ∨ T.voisin x (avance l x)
  | [], _, _ => Or.inl rfl
  | [_], _, _ => Or.inl rfl
  | a :: b :: l, h, x => by
    unfold avance
    by_cases hx : x = a
    · rw [ite_eq_left hx, hx]; exact Or.inr h.1
    · rw [ite_eq_right hx]; exact avance_voisin T (b :: l) h.2 x

/-- Personne n'échange sa place avec un autre. -/
theorem avance_sans_echange {α : Type} : ∀ (l : List α), l.Nodup → ∀ x y, x ≠ y →
    avance l x = y → avance l y ≠ x
  | [], _, x, y, h, e => by exact absurd e h
  | [_], _, x, y, h, e => by exact absurd e h
  | a :: b :: l, hn, x, y, h, e => by
    have hn' := List.nodup_cons.mp hn
    unfold avance at e ⊢
    by_cases hx : x = a
    · rw [ite_eq_left hx] at e
      have hy : y ≠ a := fun q => h (hx.trans q.symm)
      rw [ite_eq_right hy, hx]
      have hm : y ∈ b :: l := e ▸ List.mem_cons_self ..
      exact fun q => hn'.1 (q ▸ avance_dans (b :: l) y hm)
    · rw [ite_eq_right hx] at e
      by_cases hy : y = a
      · exfalso
        by_cases hm : x ∈ b :: l
        · have := avance_dans (b :: l) x hm
          rw [e, hy] at this
          exact hn'.1 this
        · rw [avance_hors _ x hm] at e
          exact h e
      · rw [ite_eq_right hy]
        exact avance_sans_echange (b :: l) hn'.2 x y h e

/-- Un tour de déplacement permis, pour des cuisiniers quelconques. -/
structure Deplace (T : Salle) {Cui : Type} (pos pos' : Cui → T.Case) : Prop where
  pas      : ∀ i, pos' i = pos i ∨ T.voisin (pos i) (pos' i)
  separes  : ∀ i j, pos' i = pos' j → i = j
  echange  : ∀ i j, i ≠ j → pos' i = pos j → pos' j ≠ pos i

/-- **Pousser.** Le plus critique `c` veut passer à la case voisine `a'`. S'il reste une case
libre, et si la salle reste d'un seul tenant sans la case de `c`, il avance, quel que soit le
nombre de cuisiniers : ceux qui gênent se décalent tous d'une case vers la case libre. -/
theorem peut_pousser (T : Salle) (hT : SansCoupure T) {Cui : Type} (pos : Cui → T.Case)
    (hpos : ∀ i j, pos i = pos j → i = j) (c : Cui) (a' : T.Case)
    (hv : T.voisin (pos c) a') (libre : T.Case) (hl : ∀ i, pos i ≠ libre) :
    ∃ pos', Deplace T pos pos' ∧ pos' c = a' := by
  obtain ⟨l, hn, ha, hch, hfin⟩ := hT (pos c) a' libre
    (fun e => T.bouge _ _ hv e.symm) (fun e => hl c e.symm)
  have hn2 : (pos c :: a' :: l).Nodup := List.nodup_cons.mpr ⟨ha, hn⟩
  have hlast : (pos c :: a' :: l).getLast (List.cons_ne_nil _ _) = libre := by
    rw [List.getLast_cons (List.cons_ne_nil a' l)]; exact hfin
  refine ⟨fun i => avance (pos c :: a' :: l) (pos i), ⟨fun i => ?_, fun i j e => ?_,
    fun i j hij e => ?_⟩, ?_⟩
  · exact avance_voisin T (pos c :: a' :: l) ⟨hv, hch⟩ (pos i)
  · exact hpos i j (avance_injective _ _ hn2 _ _ (by rw [hlast]; exact hl i)
      (by rw [hlast]; exact hl j) e)
  · exact avance_sans_echange _ hn2 _ _ (fun q => hij (hpos i j q)) e
  · simp [avance]

/-! ## Un service, parmi N cuisiniers -/

/-- Où en est la brigade : les étapes qui restent au plus critique `c`, et les positions. -/
structure Etat (T : Salle) (Cui : Type) where
  etapes : List (Etape T)
  pos    : Cui → T.Case

/-- Un tour : le plus critique avance, attend ou agit ; les autres se déplacent sans choc. -/
inductive Tour (T : Salle) {Cui : Type} (c : Cui) : Etat T Cui → Etat T Cui → Prop
  | avance (e : Etape T) (l : List (Etape T)) (pos pos' : Cui → T.Case)
      (hd : 0 < e.but.d (pos c)) (hm : Deplace T pos pos')
      (hc : pos' c = e.but.suiv (pos c)) : Tour T c ⟨e :: l, pos⟩ ⟨e :: l, pos'⟩
  | attend (e : Etape T) (l : List (Etape T)) (pos pos' : Cui → T.Case)
      (hd : e.but.d (pos c) = 0) (hp : 0 < e.pause) (hm : Deplace T pos pos')
      (hc : pos' c = pos c) : Tour T c ⟨e :: l, pos⟩ ⟨{ e with pause := e.pause - 1 } :: l, pos'⟩
  | agit (e : Etape T) (l : List (Etape T)) (pos pos' : Cui → T.Case)
      (hd : e.but.d (pos c) = 0) (hp : e.pause = 0) (hm : Deplace T pos pos')
      (hc : pos' c = pos c) : Tour T c ⟨e :: l, pos⟩ ⟨l, pos'⟩

/-- **Jamais bloqué** : tant que le service n'est pas fini, un tour est possible, quel que soit
le nombre de cuisiniers, s'il reste une case libre. -/
theorem tour_possible_n (T : Salle) (hT : SansCoupure T) {Cui : Type} (c : Cui)
    (x : Etat T Cui) (hx : x.etapes ≠ []) (hpos : ∀ i j, x.pos i = x.pos j → i = j)
    (hl : ∃ z, ∀ i, x.pos i ≠ z) : ∃ y, Tour T c x y := by
  obtain ⟨l, pos⟩ := x
  obtain ⟨z, hz⟩ := hl
  have repos : Deplace T pos pos :=
    ⟨fun _ => Or.inl rfl, hpos, fun i j hij e => absurd (hpos i j e) hij⟩
  cases l with
  | nil => exact absurd rfl hx
  | cons e l =>
    by_cases hd : 0 < e.but.d (pos c)
    · obtain ⟨pos', h1, h2⟩ := peut_pousser T hT pos hpos c _ (e.but.pas _ hd).1 z hz
      exact ⟨_, .avance e l pos pos' hd h1 h2⟩
    · by_cases hp : 0 < e.pause
      · exact ⟨_, .attend e l pos pos (by omega) hp repos rfl⟩
      · exact ⟨_, .agit e l pos pos (by omega) (by omega) repos rfl⟩

def travail {T : Salle} {Cui : Type} (L : Nat) (c : Cui) (x : Etat T Cui) : Nat :=
  match x.etapes with
  | []     => 0
  | e :: l => e.but.d (x.pos c) + e.pause + 1 + reste L l

theorem tour_rapproche_n (T : Salle) {Cui : Type} (c : Cui) (L : Nat)
    (hL : ∀ (B : But T) z, B.d z ≤ L) (x y : Etat T Cui) (h : Tour T c x y) :
    travail L c y + 1 ≤ travail L c x := by
  cases h with
  | avance e l pos pos' hd hm hc =>
    have := (e.but.pas _ hd).2
    simp only [travail, hc]; omega
  | attend e l pos pos' hd hp hm hc => simp only [travail, hc]; omega
  | agit e l pos pos' hd hp hm hc =>
    cases l with
    | nil => simp only [travail, reste]; omega
    | cons f l =>
      have := hL f.but (pos' c)
      simp only [travail, reste]; omega

/-- **Service borné** : le service du plus critique dure au plus son trajet, sa cuisson et ses
gestes, quel que soit le nombre de cuisiniers autour. -/
theorem service_borne_n (T : Salle) {Cui : Type} (c : Cui) (L : Nat)
    (hL : ∀ (B : But T) z, B.d z ≤ L) (f : Nat → Etat T Cui) (N : Nat)
    (h : ∀ n, n < N → Tour T c (f n) (f (n + 1))) : N ≤ reste L (f 0).etapes := by
  have key : ∀ n, n ≤ N → travail L c (f n) + n ≤ travail L c (f 0) := by
    intro n
    induction n with
    | zero => intro _; exact Nat.le_refl _
    | succ n ih =>
      intro hn
      have := ih (by omega)
      have := tour_rapproche_n T c L hL _ _ (h n (by omega))
      omega
  have h1 := key N (Nat.le_refl _)
  have h2 : travail L c (f 0) ≤ reste L (f 0).etapes := by
    unfold travail
    cases he : (f 0).etapes with
    | nil => exact Nat.zero_le _
    | cons e l => have := hL e.but ((f 0).pos c); simp only [reste]; omega
  omega

/-! ## La brigade sans fin -/

/-- Une décision. Les enchères affectent les cuisiniers ; `c` sert le besoin affecté le plus
ancien, il est donc le plus critique et avance toujours. Pendant ses `N` tours, les attentes
montent d'au plus `N`. -/
structure Decision (T : Salle) {Cui Bes : Type} (B ε : Nat) (w w' : Bes → Nat) where
  L       : Cui → Bes → Nat
  plafond : ∀ i j, L i j ≤ B
  p       : Bes → Nat
  α       : Cui → Bes
  eq      : Equilibre (fun i j => w j + L i j) p α ε
  c       : Cui
  ancien  : ∀ i, w (α i) ≤ w (α c)
  f       : Nat → Etat T Cui
  N       : Nat
  tours   : ∀ n, n < N → Tour T c (f n) (f (n + 1))
  servie  : w' (α c) = 0
  autres  : ∀ b, w' b ≤ w b + N

/-- **La brigade est coopérative en permanence.** Avec des enchères dont la part de proximité
est plafonnée à `B`, et si un service demande au plus `D` tours, aucune des `n` commandes
n'attend `n (D + B + ε)` tours. Il n'y a pas de chef, et le nombre de cuisiniers est
quelconque. -/
theorem brigade_permanente (T : Salle) {Cui Bes : Type} (bes : List Bes)
    (hb : ∀ b, b ∈ bes) (M D B ε : Nat) (hD : 0 < D) (hM : ∀ (Q : But T) z, Q.d z ≤ M)
    (w : Nat → Bes → Nat) (h0 : w 0 = fun _ => 0)
    (s : ∀ k, Decision (Cui := Cui) T B ε (w k) (w (k + 1)))
    (hs : ∀ k, reste M ((s k).f 0).etapes ≤ D) (k : Nat) :
    MilieuInterieurCooperatif
      (Permanent.systemeDe (fun b => w k b < bes.length * (D + (B + ε)))) ∧
    FonctionnellementAdequat
      (Permanent.systemeDe (fun b => w k b < bes.length * (D + (B + ε)))) := by
  have h := Apprentissage.service_approche bes D (B + ε) hD w h0 (fun k => by
    refine ⟨(s k).α (s k).c, hb _, fun b _ => ?_, (s k).servie, fun b => ?_⟩
    · by_cases ha : ∃ i, (s k).α i = b
      · obtain ⟨i, hi⟩ := ha
        have := (s k).ancien i
        rw [hi] at this
        omega
      · exact laisse_de_cote (w k) (s k).L B ε (s k).plafond (s k).p (s k).α (s k).eq b
          (fun i e => ha ⟨i, e⟩) (s k).c
    · have h1 := service_borne_n T (s k).c M hM (s k).f (s k).N (s k).tours
      have h2 := hs k
      have h3 := (s k).autres b
      omega) k
  have hm := (Permanent.mic_ssi (fun b => w k b < bes.length * (D + (B + ε)))).mpr
    (fun b => h b (hb b))
  exact ⟨hm, (Permanent.adequat_ssi _).mpr hm⟩

end Brigade
end AMAS
