import AMAS.Atelier
import AMAS.Degats

/-! # Abri et relais : survivre ensemble (Gridcraft)

Des agents se réfugient dans une **zone** de cases libres. Les cases de la zone qui
touchent une case libre du dehors sont des **portes**. Chaque tour, les agents
agissent, puis les monstres avancent d'une case libre et inoccupée, puis frappent
les agents voisins.

* `aucun_entre` : si chaque porte est tenue, ou sans monstre à côté, aucun monstre
  n'entre jamais, quoi que fassent les monstres.
* `interieur_indemne` : seuls les agents placés aux portes peuvent être frappés.
* `coups_bornes` : il n'y a jamais plus de coups par tour que de faces exposées.
* `coup_est_arrivee` : un garde qui riposte n'est frappé que par un nouvel arrivant.
* `locale_globale` : baisser la criticité d'un petit groupe, les autres restant
  inchangés, baisse la criticité globale.
* `relais_baisse`, `relais_finis` : le relais est un tel acte, et il ne peut pas
  tourner en rond.
* `tient_ensemble` : avec le relais, les réserves de vie de **tous** s'ajoutent ;
  `tombe_seul` : sans lui, seule celle du garde compte. -/

namespace AMAS
namespace Abri

/-! ## L'abri : qui peut être touché -/

section Zone

variable {C A M : Type} (voisin : C → C → Prop) (libre Z : C → Prop)

/-- Une **porte** : une case de la zone voisine d'une case libre du dehors. -/
def Porte (g : C) : Prop := Z g ∧ ∃ w, voisin g w ∧ libre w ∧ ¬ Z w

/-- Une case est tenue si un agent s'y trouve (`none` : agent mort). -/
def Tenue (ag : A → Option C) (c : C) : Prop := ∃ i, ag i = some c

/-- Ce qu'un monstre peut faire en un tour : rester, avancer sur une case voisine
libre où il n'y a pas d'agent, ou apparaître (`nait`). Rien d'autre n'est supposé. -/
def Avance (nait : C → Prop) (ag : A → Option C) (o o' : Option C) : Prop :=
  ∀ c', o' = some c' → libre c' ∧
    (o = some c' ∨ (∃ c, o = some c ∧ voisin c c' ∧ ¬ Tenue ag c') ∨ nait c')

/-- Dans le jeu, un monstre n'apparaît pas à moins de `r` cases d'un agent : si toute
la zone est à moins de `r` d'un agent, il n'y apparaît donc pas. -/
theorem apparait_dehors (dist : C → C → Nat) (r : Nat) (ag : A → Option C)
    (couvre : ∀ c, Z c → ∃ i p, ag i = some p ∧ dist p c < r) (c : C)
    (h : ∀ i p, ag i = some p → r ≤ dist p c) : ¬ Z c := by
  intro hz
  obtain ⟨i, p, hp, hd⟩ := couvre c hz
  have := h i p hp
  omega

/-- Les monstres (`m t j`) et les agents après leur phase (`ag t`) sont compatibles
avec les règles, et la zone est **gardée** : à chaque tour, toute porte est tenue ou
n'a aucun monstre à côté d'elle. -/
structure Gardee (nait : Nat → C → Prop) (ag : Nat → A → Option C)
    (m : Nat → M → Option C) : Prop where
  avance : ∀ t j, Avance voisin libre (nait t) (ag t) (m t j) (m (t + 1) j)
  dehors : ∀ t c, nait t c → ¬ Z c
  portes : ∀ t g, Porte voisin libre Z g →
    Tenue (ag t) g ∨ ∀ j c, m t j = some c → ¬ voisin c g

variable (sym : ∀ c d, voisin c d → voisin d c)
include sym

/-- **Aucun monstre n'entre**, quels que soient leurs mouvements et leur nombre. -/
theorem aucun_entre {nait : Nat → C → Prop} {ag : Nat → A → Option C}
    {m : Nat → M → Option C} (h : Gardee voisin libre Z nait ag m)
    (h0 : ∀ j c, m 0 j = some c → libre c ∧ ¬ Z c) :
    ∀ t j c, m t j = some c → libre c ∧ ¬ Z c := by
  intro t
  induction t with
  | zero => exact h0
  | succ t ih =>
    intro j c' hc'
    obtain ⟨hl, hcas⟩ := h.avance t j c' hc'
    refine ⟨hl, ?_⟩
    rcases hcas with hr | ⟨c, hc, hv, ht⟩ | hn
    · exact (ih j c' hr).2
    · intro hz
      have hd := ih j c hc
      rcases h.portes t c' ⟨hz, c, sym c c' hv, hd.1, hd.2⟩ with hp | hp
      · exact ht hp
      · exact hp j c hc hv
    · exact h.dehors t c' hn

/-- **L'intérieur est indemne** : aucun monstre n'est jamais à côté d'une case de la
zone qui n'est pas une porte. -/
theorem interieur_indemne {nait : Nat → C → Prop} {ag : Nat → A → Option C}
    {m : Nat → M → Option C} (h : Gardee voisin libre Z nait ag m)
    (h0 : ∀ j c, m 0 j = some c → libre c ∧ ¬ Z c) (t : Nat) (p : C)
    (hz : Z p) (hp : ¬ Porte voisin libre Z p) (j : M) (c : C)
    (hc : m t j = some c) : ¬ voisin c p := by
  intro hv
  have hd := aucun_entre voisin libre Z sym h h0 t j c hc
  exact hp ⟨hz, c, sym c p hv, hd.1, hd.2⟩

omit sym in
/-- Une porte ni tenue ni éloignée des monstres ne protège rien : entrer est permis. -/
theorem porte_ouverte (nait : C → Prop) (ag : A → Option C) (g c : C)
    (hl : libre g) (hv : voisin c g) (ht : ¬ Tenue ag g) :
    Avance voisin libre nait ag (some c) (some g) := by
  intro c' hc'
  cases hc'
  exact ⟨hl, Or.inr (Or.inl ⟨c, rfl, hv, ht⟩)⟩

omit sym in
/-- **Combien de temps une porte peut rester vide.** `d` est un éloignement de la zone
qui change d'au plus 1 par pas. Un monstre à plus de `k` n'est pas entré après `k`
tours, même si toutes les portes sont vides. -/
theorem breche_sure (d : C → Nat) (hd : ∀ c c', voisin c c' → d c ≤ d c' + 1)
    (hZ : ∀ c, Z c → d c = 0) (ag : Nat → A → Option C) (pos : Nat → Option C)
    (h : ∀ t, Avance voisin libre (fun _ => False) (ag t) (pos t) (pos (t + 1)))
    (k : Nat) (c0 : C) (h0 : pos 0 = some c0) (hk : k < d c0) :
    ∀ t, t ≤ k → ∀ c, pos t = some c → ¬ Z c := by
  have key : ∀ t c, pos t = some c → d c0 ≤ d c + t := by
    intro t
    induction t with
    | zero =>
      intro c hc
      rw [h0] at hc
      cases hc
      omega
    | succ t ih =>
      intro c' hc'
      rcases (h t c' hc').2 with hr | ⟨c, hc, hv, _⟩ | hn
      · have := ih c' hr
        omega
      · have := ih c hc
        have := hd c c' hv
        omega
      · exact hn.elim
  intro t ht c hc hz
  have h1 := key t c hc
  have h2 := hZ c hz
  omega

end Zone

/-! ## Combien de coups -/

section Coups

theorem longueur_incluse {α : Type} (l L : List α) (hn : l.Nodup) (h : ∀ x ∈ l, x ∈ L) :
    l.length ≤ L.length := by
  induction l generalizing L with
  | nil => exact Nat.zero_le _
  | cons a l ih =>
    obtain ⟨L1, L2, rfl⟩ := List.append_of_mem (h a (List.mem_cons_self ..))
    have hn' := List.nodup_cons.mp hn
    have := ih (L1 ++ L2) hn'.2 (fun x hx => by
      have h1 := h x (List.mem_cons_of_mem _ hx)
      simp only [List.mem_append, List.mem_cons] at h1 ⊢
      rcases h1 with h1 | rfl | h1
      · exact Or.inl h1
      · exact absurd hx hn'.1
      · exact Or.inr h1)
    simp only [List.length_append, List.length_cons] at this ⊢
    omega

variable {C : Type} (voisin : C → C → Prop) (libre Z : C → Prop)

/-- **Coups bornés.** Un coup est un couple (case du monstre, case de l'agent frappé) ;
deux coups du même tour sont des couples différents, puisqu'il y a au plus un monstre
et un agent par case. Monstres dehors, agents dans la zone : pas plus de coups que de
**faces exposées**, quel que soit le nombre de monstres. -/
theorem coups_bornes (faces : List (C × C))
    (hf : ∀ c p, voisin c p → libre c → ¬ Z c → Z p → (c, p) ∈ faces)
    (coups : List (C × C)) (hn : coups.Nodup)
    (hc : ∀ x ∈ coups, voisin x.1 x.2 ∧ libre x.1 ∧ ¬ Z x.1 ∧ Z x.2) :
    coups.length ≤ faces.length :=
  longueur_incluse coups faces hn fun x hx =>
    have h := hc x hx
    hf x.1 x.2 h.1 h.2.1 h.2.2.1 h.2.2.2

/-- **Un coup reçu est une arrivée.** Un agent qui attaque n'est pas frappé ce tour-là.
S'il attaque dès qu'un monstre est à côté, aucun monstre n'était au début du tour sur la
case `c` d'où part le coup : celui qui le frappe vient d'avancer. -/
theorem coup_est_arrivee {M : Type} (p : C) (m : M → Option C) (attaque : Prop)
    (riposte : (∃ j c, m j = some c ∧ voisin c p) → attaque) (j : M) (c : C)
    (hv : voisin c p) (frappe : ¬ attaque) : m j ≠ some c :=
  fun h => frappe (riposte ⟨j, c, h, hv⟩)

end Coups

/-! ## Une baisse locale est une baisse globale -/

section Locale

open Atelier (globale nb baisse_lexicographique)

variable {S α : Type} (cr : S → α → Nat)

theorem nb_append (l l' : List α) (f : α → Nat) (k : Nat) :
    nb (l ++ l') f k = nb l f k + nb l' f k := by
  simp [nb, List.countP_append]

/-- **Comparer entre soi suffit.** Un groupe `L` compare ses criticités en commençant
par la plus haute ; les autres (`R`) ne changent pas. Si la liste du groupe baisse, la
criticité globale baisse : le groupe n'a rien à demander aux autres. -/
theorem locale_globale (L R : List α) (x y : S) (hR : ∀ b ∈ R, cr y b = cr x b) (n : Nat)
    (haut : ∀ k, n < k → nb L (cr y) k = nb L (cr x) k)
    (moins : nb L (cr y) n < nb L (cr x) n) :
    globale (L ++ R) cr y < globale (L ++ R) cr x := by
  have e : ∀ k, nb R (cr y) k = nb R (cr x) k := by
    intro k
    apply List.countP_congr
    intro b hb
    simp [hR b hb]
  refine baisse_lexicographique (L ++ R) cr x y n (fun k hk => ?_) ?_
  · rw [nb_append, nb_append, haut k hk, e k]
  · rw [nb_append, nb_append, e n]
    omega

/-- Cas d'un échange à deux : il suffit que le pire des deux baisse. -/
theorem deux_suffisent (a b : α) (R : List α) (x y : S) (hR : ∀ c ∈ R, cr y c = cr x c)
    (h1 : cr y a < cr x a ∨ cr y a < cr x b) (h2 : cr y b < cr x a ∨ cr y b < cr x b) :
    globale (a :: b :: R) cr y < globale (a :: b :: R) cr x := by
  refine locale_globale cr [a, b] R x y hR (max (cr x a) (cr x b)) (fun k hk => ?_) ?_
  · have e1 : cr y a ≠ k := by omega
    have e2 : cr y b ≠ k := by omega
    have e3 : cr x a ≠ k := by omega
    have e4 : cr x b ≠ k := by omega
    simp [nb, e1, e2, e3, e4]
  · have e1 : cr y a ≠ max (cr x a) (cr x b) := by omega
    have e2 : cr y b ≠ max (cr x a) (cr x b) := by omega
    have hz : nb [a, b] (cr y) (max (cr x a) (cr x b)) = 0 := by
      simp [nb, e1, e2]
    rw [hz]
    apply List.countP_pos_iff.mpr
    by_cases h : cr x a = max (cr x a) (cr x b)
    · exact ⟨a, by simp, decide_eq_true h⟩
    · exact ⟨b, by simp, decide_eq_true (show cr x b = _ by omega)⟩

end Locale

/-! ## Le relais -/

section Relais

variable {α : Type} [DecidableEq α]

/-- **Criticité** d'un agent quand `g` est de garde : ce qui lui manque pour sortir
vivant (au moins 1 point) du prochain assaut, qui coûte au plus `e` au garde. -/
def cr (e : Nat) (hp : α → Nat) (g i : α) : Nat :=
  1 + (if i = g then e else 0) - hp i

/-- **Le relais est un acte** : si le garde ne tiendrait pas le prochain assaut et
qu'un autre est plus solide, l'échange baisse la criticité globale de tout groupe qui
les contient. -/
theorem relais_baisse (e : Nat) (hp : α → Nat) (g b : α) (R : List α) (hgb : b ≠ g)
    (hR : ∀ c ∈ R, c ≠ g ∧ c ≠ b) (vivant : 0 < hp g) (faible : hp g ≤ e)
    (mieux : hp g < hp b) :
    Atelier.globale (g :: b :: R) (cr e hp) b < Atelier.globale (g :: b :: R) (cr e hp) g := by
  have e1 : cr e hp g g = 1 + e - hp g := by simp [cr]
  have e2 : cr e hp b g = 1 - hp g := by simp [cr, Ne.symm hgb]
  have e3 : cr e hp b b = 1 + e - hp b := by simp [cr]
  refine deux_suffisent (cr e hp) g b R g b (fun c hc => ?_) (Or.inl ?_) (Or.inl ?_)
  · simp [cr, (hR c hc).1, (hR c hc).2]
  · omega
  · omega

/-- **Pas de ronde sans fin** : tant que les vies ne changent pas, le nombre de
relais qui baissent la criticité globale est borné. -/
theorem relais_finis (e : Nat) (hp : α → Nat) (agents : List α) (g : Nat → α) (n : Nat)
    (h : ∀ k, k < n → Atelier.globale agents (cr e hp) (g (k + 1))
      < Atelier.globale agents (cr e hp) (g k)) :
    n ≤ Atelier.globale agents (cr e hp) (g 0) := by
  suffices h' : Atelier.globale agents (cr e hp) (g n) + n
      ≤ Atelier.globale agents (cr e hp) (g 0) by omega
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    have h1 := ih (fun k hk => h k (by omega))
    have h2 := h n (by omega)
    omega

/-- Un garde que plus aucun relais n'améliore : il tiendra le prochain assaut, ou
personne n'est plus solide que lui. -/
theorem garde_bloque (e : Nat) (hp : α → Nat) (g : α) (agents : List α)
    (vivant : 0 < hp g)
    (bloque : ∀ b ∈ agents, b ≠ g → ∀ R : List α, (∀ c ∈ R, c ≠ g ∧ c ≠ b) →
      ¬ Atelier.globale (g :: b :: R) (cr e hp) b < Atelier.globale (g :: b :: R) (cr e hp) g) :
    e < hp g ∨ ∀ b ∈ agents, hp b ≤ hp g := by
  by_cases h : e < hp g
  · exact Or.inl h
  · refine Or.inr fun b hb => Nat.le_of_not_lt fun hlt => ?_
    have hne : b ≠ g := fun h' => by subst h'; omega
    exact bloque b hb hne [] (fun c hc => by cases hc)
      (relais_baisse e hp g b [] hne (fun c hc => by cases hc) vivant (by omega) hlt)

/-- Une suite d'assauts : le garde `g n` perd au plus `e`, les autres rien. Guérir
entre deux assauts est permis (les vies sont seulement minorées). -/
def Assaut (e : Nat) (g : α) (hp hp' : α → Nat) : Prop :=
  ∀ i, hp i ≤ hp' i + if i = g then e else 0

theorem total_assaut (e : Nat) (agents : List α) (hn : agents.Nodup) (g : α)
    (hp hp' : α → Nat) (h : Assaut e g hp hp') : somme agents hp ≤ somme agents hp' + e := by
  have aux : ∀ l : List α, l.Nodup →
      somme l hp ≤ somme l hp' + if g ∈ l then e else 0 := by
    intro l
    induction l with
    | nil => intro _; simp [somme]
    | cons a l ih =>
      intro hn
      have hn' := List.nodup_cons.mp hn
      have h1 := ih hn'.2
      have h2 := h a
      simp only [somme]
      by_cases hag : a = g
      · subst hag
        simp only [hn'.1, ite_false, ite_true, List.mem_cons, true_or] at h1 h2 ⊢
        omega
      · have hga : ¬ g = a := fun h => hag h.symm
        simp only [hag, ite_false, List.mem_cons, hga, false_or] at h2 ⊢
        omega
  have h1 := aux agents hn
  have h2 : (if g ∈ agents then e else 0) ≤ e := by split <;> omega
  omega

/-- **Ensemble, les vies s'ajoutent.** Si à chaque assaut le garde est tel que plus
aucun relais n'améliore (`garde_bloque`), personne ne meurt pendant `N` assauts dès que
la vie totale dépasse `(N - 1 + nombre d'agents) × e`. -/
theorem tient_ensemble (e : Nat) (agents : List α) (hn : agents.Nodup)
    (hp : Nat → α → Nat) (g : Nat → α) (N : Nat)
    (assaut : ∀ n, n < N → Assaut e (g n) (hp n) (hp (n + 1)))
    (choix : ∀ n, n < N → e < hp n (g n) ∨ ∀ b ∈ agents, hp n b ≤ hp n (g n))
    (depart : ∀ i ∈ agents, 0 < hp 0 i)
    (reserve : (N - 1 + agents.length) * e < somme agents (hp 0)) :
    ∀ n, n ≤ N → ∀ i ∈ agents, 0 < hp n i := by
  -- la vie totale baisse d'au plus e par assaut
  have tot : ∀ n, n ≤ N → somme agents (hp 0) ≤ somme agents (hp n) + n * e := by
    intro n
    induction n with
    | zero => intro _; omega
    | succ n ih =>
      intro hle
      have h1 := ih (by omega)
      have h2 := total_assaut e agents hn (g n) _ _ (assaut n (by omega))
      rw [Nat.succ_mul]
      omega
  intro n
  induction n with
  | zero => intro _; exact depart
  | succ n ih =>
    intro hle i hi
    have hlt : n < N := by omega
    have h1 := assaut n hlt i
    by_cases hig : i = g n
    · subst hig
      simp only [ite_true] at h1
      have : e < hp n (g n) := by
        rcases choix n hlt with h | h
        · exact h
        · -- sinon tous sont à e ou moins : la vie totale serait trop basse
          refine Nat.lt_of_not_le fun hle' => ?_
          have h2 := Degats.somme_majore agents (hp n) e
            (fun b hb => Nat.le_trans (h b hb) hle')
          have h3 := tot n (by omega)
          have h4 : n * e ≤ (N - 1) * e := Nat.mul_le_mul_right e (by omega)
          rw [Nat.add_mul] at reserve
          omega
      omega
    · simp only [hig, ite_false] at h1
      have := ih (by omega) i hi
      omega

/-- **Seul, une vie ne dure que ce qu'elle dure.** Un garde jamais relayé, qui perd `e`
à chaque assaut sans guérir, est tombé dès que `N × e` atteint sa vie, même entouré
d'agents en pleine santé. -/
theorem tombe_seul (e : Nat) (vie : Nat → Nat) (h : ∀ n, vie (n + 1) = vie n - e)
    (N : Nat) (hN : vie 0 ≤ N * e) : vie N = 0 := by
  have : ∀ n, vie n = vie 0 - n * e := by
    intro n
    induction n with
    | zero => simp
    | succ n ih => rw [h n, ih, Nat.succ_mul]; omega
  rw [this N]
  omega

/-- Six agents à 20 points de vie, assauts à 6 points au plus : aucun mort pendant 14
assauts avec le relais ; un garde jamais relayé tombe au quatrième. -/
theorem six_agents : (14 - 1 + 6) * 6 < 6 * 20 ∧ 20 ≤ 4 * 6 := by decide

end Relais

end Abri
end AMAS
