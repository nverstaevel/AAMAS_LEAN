import AMAS.Outils

/-! # Atelier flexible : s'entendre à plusieurs

Des pièces passent sur des machines ; il faut choisir qui fait quoi et dans quel
ordre. La criticité n'y tombe pas forcément à zéro (un retard peut être
inévitable) : la question n'est pas « atteint-on un état sans criticité ? » mais
« où s'arrête-t-on ? ».

Une **entente** est une action concertée : quelques agents changent leur choix
ensemble. Elle est négociée à blanc et n'est appliquée que si la **criticité
globale** baisse. La criticité globale est la liste des criticités comparée en
commençant par la plus haute, encodée par `Σ (n+1) ^ criticité`.

* `choix_libre` : quelle que soit la façon de choisir les ententes, on s'arrête.
* `bloque_mono` : qui est bloqué avec des ententes larges l'est avec des étroites.
* `bloque_ssi_optimal` : si tous peuvent s'entendre, seuls les plans optimaux bloquent.
* `commun_*` : des groupes simultanés gardent la garantie si chaque proposition est
  vérifiée sur le plan commun au moment de l'appliquer.
* `place_sans_cycle`, `chemins_bornes` : ce qu'une opération doit lire chez ses
  voisins pour prédire l'effet de son déplacement. -/

namespace AMAS
namespace Atelier

/-! ## La criticité globale -/

section Globale

variable {S α : Type} (agents : List α) (cr : S → α → Nat)

/-- La criticité globale d'un plan. -/
def globale (x : S) : Nat := somme agents (fun a => (agents.length + 1) ^ cr x a)

/-- Nombre d'agents de criticité exactement `k`. -/
def nb (l : List α) (f : α → Nat) (k : Nat) : Nat := l.countP (fun a => f a = k)

/-- Somme sur les niveaux `0 … K-1`. -/
def niveaux (B : Nat) (g : Nat → Nat) : Nat → Nat
  | 0 => 0
  | K + 1 => niveaux B g K + g K * B ^ K

theorem niveaux_ajoute (B : Nat) (g h : Nat → Nat) (c K : Nat)
    (hh : ∀ k, h k = g k + if c = k then 1 else 0) :
    niveaux B h K = niveaux B g K + if c < K then B ^ c else 0 := by
  induction K with
  | zero => simp [niveaux]
  | succ K ih =>
    simp only [niveaux, ih, hh K, Nat.add_mul]
    by_cases h1 : c = K
    · subst h1
      simp
      omega
    · by_cases h2 : c < K
      · have h3 : c < K + 1 := by omega
        simp [h1, h2, h3]
        omega
      · have h3 : ¬ c < K + 1 := by omega
        simp [h1, h2, h3]

theorem somme_niveaux (B K : Nat) (f : α → Nat) (l : List α) (hK : ∀ a ∈ l, f a < K) :
    somme l (fun a => B ^ f a) = niveaux B (nb l f) K := by
  induction l with
  | nil =>
    have : ∀ K, niveaux B (nb ([] : List α) f) K = 0 := by
      intro K
      induction K with
      | zero => rfl
      | succ K ih => simp [niveaux, ih, nb]
    simp [somme, this]
  | cons a l ih =>
    have h1 := niveaux_ajoute B (nb l f) (nb (a :: l) f) (f a) K (by
      intro k
      simp [nb, List.countP_cons])
    have h2 := hK a (List.mem_cons_self ..)
    have h3 := ih (fun b hb => hK b (List.mem_cons_of_mem _ hb))
    simp only [somme, h1, h3, ite_eq_left h2]
    omega

theorem somme_petits {l : List α} {f : α → Nat} {B k : Nat} (hB : 0 < B)
    (h : ∀ a ∈ l, f a ≤ k) : somme l (fun a => B ^ f a) ≤ l.length * B ^ k := by
  induction l with
  | nil => simp [somme]
  | cons a l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have h1 : B ^ f a ≤ B ^ k := Nat.pow_le_pow_right hB (h a (List.mem_cons_self ..))
    have h2 := ih (fun b hb => h b (List.mem_cons_of_mem _ hb))
    omega

theorem terme_le_somme (l : List α) (f : α → Nat) (a : α) (h : a ∈ l) :
    f a ≤ somme l f := by
  induction l with
  | nil => cases h
  | cons b l ih =>
    simp only [somme]
    rcases List.mem_cons.mp h with rfl | h
    · omega
    · have := ih h
      omega

/-- Si tout le monde est sous `m` après, et qu'un agent valait `m` avant, la
criticité globale a baissé. -/
theorem baisse_du_pire (x y : S) (a : α) (ha : a ∈ agents)
    (h : ∀ b ∈ agents, cr y b < cr x a) : globale agents cr y < globale agents cr x := by
  have hpos : 0 < cr x a := Nat.lt_of_le_of_lt (Nat.zero_le _) (h a ha)
  obtain ⟨k, hk⟩ : ∃ k, cr x a = k + 1 := ⟨cr x a - 1, by omega⟩
  have h1 := somme_petits (l := agents) (f := cr y) (k := k)
    (show 0 < agents.length + 1 from Nat.succ_pos _)
    (fun b hb => by have := h b hb; omega)
  have h2 := terme_le_somme agents (fun b => (agents.length + 1) ^ cr x b) a ha
  have h3 : 0 < (agents.length + 1) ^ k := Nat.pow_pos (Nat.succ_pos _)
  have h4 : (agents.length + 1) ^ (k + 1)
      = agents.length * (agents.length + 1) ^ k + (agents.length + 1) ^ k := by
    rw [Nat.pow_succ, Nat.mul_add, Nat.mul_one, Nat.mul_comm]
  simp only [hk] at h2
  unfold globale
  omega

/-- **Comparer en commençant par le plus haut.** Si les niveaux au-dessus de `m`
sont aussi peuplés et le niveau `m` l'est moins, la criticité globale baisse. -/
theorem baisse_lexicographique (x y : S) (m : Nat)
    (haut : ∀ k, m < k → nb agents (cr y) k = nb agents (cr x) k)
    (moins : nb agents (cr y) m < nb agents (cr x) m) :
    globale agents cr y < globale agents cr x := by
  let B := agents.length + 1
  have hB : 0 < B := Nat.succ_pos _
  -- un majorant commun des criticités
  have borne : ∀ (l : List α) (f : α → Nat), ∃ K, ∀ a ∈ l, f a < K := by
    intro l f
    induction l with
    | nil => exact ⟨0, fun a h => by cases h⟩
    | cons b l ih =>
      obtain ⟨K, hK⟩ := ih
      refine ⟨K + f b + 1, fun a ha => ?_⟩
      rcases List.mem_cons.mp ha with rfl | ha
      · omega
      · have := hK a ha
        omega
  obtain ⟨K1, h1⟩ := borne agents (cr x)
  obtain ⟨K2, h2⟩ := borne agents (cr y)
  let d := K1 + K2
  have ex : globale agents cr x = niveaux B (nb agents (cr x)) (m + 1 + d) :=
    somme_niveaux B _ _ agents (fun a ha => by have := h1 a ha; omega)
  have ey : globale agents cr y = niveaux B (nb agents (cr y)) (m + 1 + d) :=
    somme_niveaux B _ _ agents (fun a ha => by have := h2 a ha; omega)
  -- sous le niveau m, tout le monde réuni pèse moins qu'un seul agent de niveau m
  have bas : ∀ (f : α → Nat) (k : Nat), niveaux B (nb agents f) k < B ^ k := by
    intro f k
    have hle : ∀ (l : List α), niveaux B (nb l f) k ≤ l.length * B ^ (k - 1) := by
      intro l
      induction l with
      | nil =>
        have : ∀ K, niveaux B (nb ([] : List α) f) K = 0 := by
          intro K
          induction K with
          | zero => rfl
          | succ K ih => simp [niveaux, ih, nb]
        simp [this]
      | cons a l ih =>
        have h := niveaux_ajoute B (nb l f) (nb (a :: l) f) (f a) k (by
          intro j
          simp [nb, List.countP_cons])
        rw [h, List.length_cons, Nat.succ_mul]
        by_cases hk : f a < k
        · have := Nat.pow_le_pow_right hB (show f a ≤ k - 1 by omega)
          simp only [ite_eq_left hk]
          omega
        · simp only [ite_eq_right hk]
          omega
    cases k with
    | zero => simp [niveaux]
    | succ k =>
      have h := hle agents
      have h3 : 0 < B ^ k := Nat.pow_pos hB
      have h4 : B ^ (k + 1) = agents.length * B ^ k + B ^ k := by
        show (agents.length + 1) ^ (k + 1) = _
        rw [Nat.pow_succ, Nat.mul_add, Nat.mul_one, Nat.mul_comm]
      simp only [Nat.add_sub_cancel] at h
      omega
  have base : niveaux B (nb agents (cr y)) (m + 1) < niveaux B (nb agents (cr x)) (m + 1) := by
    simp only [niveaux]
    have h := bas (cr y) m
    have h5 := Nat.mul_le_mul_right (B ^ m) (Nat.succ_le_of_lt moins)
    rw [Nat.succ_mul] at h5
    omega
  have : ∀ d, niveaux B (nb agents (cr y)) (m + 1 + d)
      < niveaux B (nb agents (cr x)) (m + 1 + d) := by
    intro d
    induction d with
    | zero => exact base
    | succ d ih =>
      have e := haut (m + 1 + d) (by omega)
      show niveaux B (nb agents (cr y)) (m + 1 + d) + nb agents (cr y) (m + 1 + d) * B ^ (m + 1 + d)
        < niveaux B (nb agents (cr x)) (m + 1 + d) + nb agents (cr x) (m + 1 + d) * B ^ (m + 1 + d)
      rw [e]
      omega
  rw [ex, ey]
  exact this d

end Globale

/-! ## Les ententes -/

section Ententes

variable {α β : Type} (agents : List α) (valide : (α → β) → Prop) (G : (α → β) → Nat)

/-- `y` s'obtient de `x` par une entente d'au plus `k` agents. -/
def Entente (k : Nat) (x y : α → β) : Prop :=
  ∃ acteurs : List α, acteurs.length ≤ k ∧ ∀ b, b ∉ acteurs → y b = x b

/-- Un **acte** : une entente d'au plus `k` agents, vers un plan valide, qui fait
baisser la criticité globale. Rien n'est dit sur la façon de le trouver. -/
def Acte (k : Nat) (x y : α → β) : Prop := valide y ∧ Entente k x y ∧ G y < G x

/-- Plan **bloqué** : aucune entente d'au plus `k` agents n'aide. -/
def Bloque (k : Nat) (x : α → β) : Prop := ∀ y, ¬ Acte valide G k x y

/-- **Le choix est libre.** Une suite d'actes a au plus `G` (plan de départ)
étapes, quels que soient les actes choisis et la taille des ententes. -/
theorem choix_libre (k : Nat → Nat) (f : Nat → α → β) (n : Nat)
    (h : ∀ i, i < n → Acte valide G (k i) (f i) (f (i + 1))) : G (f n) + n ≤ G (f 0) := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    have h1 := ih (fun i hi => h i (by omega))
    have h2 := (h n (by omega)).2.2
    omega

/-- Donc depuis tout plan on atteint un plan bloqué, par des actes seulement. -/
theorem atteint_bloque (k : Nat) (x : α → β) :
    ∃ (n : Nat) (f : Nat → α → β), f 0 = x ∧
      (∀ i, i < n → Acte valide G k (f i) (f (i + 1))) ∧ Bloque valide G k (f n) := by
  suffices h : ∀ N x, G x ≤ N → ∃ (n : Nat) (f : Nat → α → β), f 0 = x ∧
      (∀ i, i < n → Acte valide G k (f i) (f (i + 1))) ∧ Bloque valide G k (f n) from
    h (G x) x (Nat.le_refl _)
  intro N
  induction N with
  | zero =>
    intro x hx
    exact ⟨0, fun _ => x, rfl, fun i hi => absurd hi (Nat.not_lt_zero i), fun y hy => by
      have : G y < G x := hy.2.2
      omega⟩
  | succ N ih =>
    intro x hx
    by_cases hb : Bloque valide G k x
    · exact ⟨0, fun _ => x, rfl, fun i hi => absurd hi (Nat.not_lt_zero i), hb⟩
    · obtain ⟨y, hy⟩ : ∃ y, Acte valide G k x y :=
        Classical.byContradiction fun h => hb fun y hy => h ⟨y, hy⟩
      obtain ⟨n, f, h0, hf, hn⟩ := ih y (by have := hy.2.2; omega)
      refine ⟨n + 1, fun i => match i with | 0 => x | i + 1 => f i, rfl, ?_, hn⟩
      intro i hi
      cases i with
      | zero => simpa [h0] using hy
      | succ i => exact hf i (by omega)

/-- **S'entendre plus largement ne peut que débloquer.** -/
theorem bloque_mono {k k' : Nat} (hk : k ≤ k') (x : α → β) (h : Bloque valide G k' x) :
    Bloque valide G k x := by
  intro y hy
  obtain ⟨acteurs, hl, hb⟩ := hy.2.1
  exact h y ⟨hy.1, ⟨acteurs, Nat.le_trans hl hk, hb⟩, hy.2.2⟩

/-- Un meilleur plan qui ne diffère que chez `d` agents débloque dès les ententes
à `d`. -/
theorem debloque (x y : α → β) (acteurs : List α) (hy : valide y)
    (hb : ∀ b, b ∉ acteurs → y b = x b) (hG : G y < G x) :
    ¬ Bloque valide G acteurs.length x :=
  fun h => h y ⟨hy, ⟨acteurs, Nat.le_refl _, hb⟩, hG⟩

/-- **Si tous peuvent s'entendre, bloqué veut dire optimal.** -/
theorem bloque_ssi_optimal (complet : ∀ a, a ∈ agents) (x : α → β) :
    Bloque valide G agents.length x ↔ ∀ y, valide y → G x ≤ G y := by
  constructor
  · intro h y hy
    refine Nat.le_of_not_lt fun hlt => ?_
    exact h y ⟨hy, ⟨agents, Nat.le_refl _, fun b hb => absurd (complet b) hb⟩, hlt⟩
  · intro h y hy
    have := h y hy.1
    have := hy.2.2
    omega

/-- Et, pour la criticité globale, optimal veut dire que le **pire** est au plus
bas : aucun plan valide ne met tout le monde sous le plus critique de `x`. -/
theorem bloque_pire_minimal {γ : Type} (cibles : List γ) (cr : (α → β) → γ → Nat)
    (complet : ∀ a, a ∈ agents) (x : α → β)
    (h : Bloque valide (globale cibles cr) agents.length x) (c : γ) (hc : c ∈ cibles)
    (y : α → β) (hy : valide y) : ∃ b ∈ cibles, cr x c ≤ cr y b := by
  refine Classical.byContradiction fun hn => ?_
  have hlt := baisse_du_pire cibles cr x y c hc (fun b hb =>
    Nat.lt_of_not_le fun hle => hn ⟨b, hb, hle⟩)
  have := (bloque_ssi_optimal agents valide (globale cibles cr) complet x).mp h y hy
  omega

end Ententes

/-! ### S'entendre est parfois nécessaire

Deux opérations, deux machines. La première va plus vite sur `true`, la seconde sur
`false`, mais chacune occupe la machine de l'autre. Aucune n'a intérêt à bouger
seule ; échanger leurs machines aide. -/

/-- Durée sur la bonne machine : 2 ; sur l'autre : 3. Opération `i` préfère `i`. -/
def dureeEchange (x : Bool → Bool) (i : Bool) : Nat := if x i = i then 2 else 3

/-- Criticité d'une opération : fin de la machine qu'elle occupe. -/
def crEchange (x : Bool → Bool) (i : Bool) : Nat :=
  dureeEchange x i + if x (!i) = x i then dureeEchange x (!i) else 0

/-- **Seuls bloqués, à deux débloqués.** -/
theorem echange_necessaire :
    Bloque (fun _ => True) (globale [false, true] crEchange) 1 (fun i => !i) ∧
    ¬ Bloque (fun _ => True) (globale [false, true] crEchange) 2 (fun i => !i) := by
  constructor
  · intro y hy
    obtain ⟨_, ⟨acteurs, hl, hb⟩, hG⟩ := hy
    -- au moins une des deux opérations n'a pas bougé
    have hfixe : y false = true ∨ y true = false := by
      by_cases h1 : false ∈ acteurs
      · by_cases h2 : true ∈ acteurs
        · match acteurs, hl, h1, h2 with
          | [a], _, h1, h2 =>
            have e1 := List.mem_singleton.mp h1
            have e2 := List.mem_singleton.mp h2
            rw [← e1] at e2
            cases e2
        · exact Or.inr (hb true h2)
      · exact Or.inl (hb false h1)
    cases hf : y false <;> cases ht : y true <;>
      simp [globale, somme, crEchange, dureeEchange, hf, ht] at hG hfixe
  · exact debloque (fun _ => True) _ _ (fun i => i) [false, true] trivial
      (fun b hb => by cases b <;> simp at hb) (by
        simp [globale, somme, crEchange, dureeEchange])

/-! ## Des groupes simultanés autour d'un plan commun -/

section Commun

variable {S : Type} (valide : S → Prop) (G : S → Nat)

open Classical in
/-- Une proposition arrive : elle n'est appliquée que si elle est valide et baisse
la criticité globale du plan commun **tel qu'il est maintenant**. -/
noncomputable def applique (p q : S) : S := if valide q ∧ G q < G p then q else p

/-- Le plan commun après les `n` premières propositions, dans l'ordre d'arrivée. -/
noncomputable def commun (prop : Nat → S) (p0 : S) : Nat → S
  | 0 => p0
  | n + 1 => applique valide G (commun prop p0 n) (prop n)

theorem commun_valide (prop : Nat → S) (p0 : S) (h0 : valide p0) (n : Nat) :
    valide (commun valide G prop p0 n) := by
  induction n with
  | zero => exact h0
  | succ n ih =>
    simp only [commun, applique]
    split
    · rename_i h
      exact h.1
    · exact ih

theorem commun_pas (prop : Nat → S) (p0 : S) (n : Nat) :
    G (commun valide G prop p0 (n + 1)) ≤ G (commun valide G prop p0 n) := by
  simp only [commun, applique]
  split
  · rename_i h
    exact Nat.le_of_lt h.2
  · exact Nat.le_refl _

/-- **Le plan commun ne se dégrade jamais**, même si les groupes travaillent sur
des copies périmées et proposent n'importe quoi. -/
theorem commun_decroit (prop : Nat → S) (p0 : S) (n d : Nat) :
    G (commun valide G prop p0 (n + d)) ≤ G (commun valide G prop p0 n) := by
  induction d with
  | zero => exact Nat.le_refl _
  | succ d ih => exact Nat.le_trans (commun_pas valide G prop p0 (n + d)) ih

/-- Il est au moins aussi bon que toute proposition valide déjà reçue. -/
theorem commun_meilleur (prop : Nat → S) (p0 : S) (i n : Nat) (hi : i < n)
    (hv : valide (prop i)) : G (commun valide G prop p0 n) ≤ G (prop i) := by
  have h1 : G (commun valide G prop p0 (i + 1)) ≤ G (prop i) := by
    simp only [commun, applique]
    split
    · exact Nat.le_refl _
    · rename_i h
      exact Nat.le_of_not_lt fun hlt => h ⟨hv, hlt⟩
  have h2 := commun_decroit valide G prop p0 (i + 1) (n - (i + 1))
  rw [show i + 1 + (n - (i + 1)) = n by omega] at h2
  exact Nat.le_trans h2 h1

/-- **Il finit par ne plus changer** : au bout d'un certain nombre de
propositions, plus aucune n'est appliquée. -/
theorem commun_stable (prop : Nat → S) (p0 : S) :
    ∃ n, ∀ d, commun valide G prop p0 (n + d) = commun valide G prop p0 n := by
  suffices h : ∀ N n, G (commun valide G prop p0 n) ≤ N →
      ∃ n, ∀ d, commun valide G prop p0 (n + d) = commun valide G prop p0 n from
    h _ 0 (Nat.le_refl _)
  intro N
  induction N with
  | zero =>
    intro n hn
    refine ⟨n, fun d => ?_⟩
    induction d with
    | zero => rfl
    | succ d ih =>
      show applique valide G (commun valide G prop p0 (n + d)) (prop (n + d)) = _
      rw [ih]
      simp only [applique]
      split
      · omega
      · rfl
  | succ N ih =>
    intro n hn
    by_cases h : ∃ d, G (commun valide G prop p0 (n + d)) < G (commun valide G prop p0 n)
    · obtain ⟨d, hd⟩ := h
      exact ih (n + d) (by omega)
    · refine ⟨n, fun d => ?_⟩
      induction d with
      | zero => rfl
      | succ d ihd =>
        have hd : ¬ G (commun valide G prop p0 (n + (d + 1)))
            < G (commun valide G prop p0 n) := fun hlt => h ⟨d + 1, hlt⟩
        have e : commun valide G prop p0 (n + (d + 1))
            = applique valide G (commun valide G prop p0 (n + d)) (prop (n + d)) := rfl
        rw [e, ihd] at hd ⊢
        simp only [applique] at hd ⊢
        split
        · rename_i hc
          rw [ite_eq_left hc] at hd
          exact absurd hc.2 hd
        · rfl

end Commun

/-! ## Prévoir en lisant ses voisins

Les opérations forment un graphe : `suit u v` si `v` attend la fin de `u` (opération
suivante de la pièce, ou suivante sur la machine). La criticité d'une opération est
la longueur du plus long chemin qui passe par elle. -/

section Graphe

variable {O : Type} (suit : O → O → Prop) (p : O → Nat)

/-- Une suite d'opérations qui s'attendent l'une l'autre. -/
def Chemin : List O → Prop
  | [] => True
  | [_] => True
  | u :: v :: l => suit u v ∧ Chemin (v :: l)

/-- Durée d'un chemin. -/
def longueur (l : List O) : Nat := somme l p

/-- `r` est un calendrier : chacun commence après la fin de ceux qu'il attend. -/
def Calendrier (r : O → Nat) : Prop := ∀ u v, suit u v → r u + p u ≤ r v

/-- Le long d'un chemin de `u` à `v`, `v` commence après la fin de `u`. -/
theorem calendrier_chemin (r : O → Nat) (hr : Calendrier suit p r) :
    ∀ (l : List O) (u v : O), Chemin suit (u :: l ++ [v]) → r u + p u ≤ r v := by
  intro l
  induction l with
  | nil =>
    intro u v h
    exact hr u v h.1
  | cons w l ih =>
    intro u v h
    have h1 := hr u w h.1
    have h2 := ih w v h.2
    omega

/-- **Une place sans cycle se lit sur deux horaires.** Si `u` finit après le début
de `a`, aucun chemin ne mène de `u` à `a` : se placer après `a` et avant `u` ne
crée pas de cycle. -/
theorem place_sans_cycle (r : O → Nat) (hr : Calendrier suit p r) (u a : O)
    (h : r a < r u + p u) : ∀ l, ¬ Chemin suit (u :: l ++ [a]) := by
  intro l hl
  have := calendrier_chemin suit p r hr l u a hl
  omega

theorem longueur_append (l l' : List O) :
    longueur p (l ++ l') = longueur p l + longueur p l' := by
  induction l with
  | nil => simp [longueur, somme]
  | cons a l ih =>
    simp only [longueur, List.cons_append, somme] at *
    omega

/-- **Prévoir son effet.** Après le déplacement de `v`, tout chemin est borné par
le plus grand de deux nombres : ce que valent les chemins sans `v`, et
`tête + durée + queue`, où la tête et la queue sont lues chez les voisins de `v`.
Si les deux sont sous `M`, plus personne ne dépasse `M`. -/
theorem chemins_bornes (v : O) (T Q M : Nat)
    (tete : ∀ l, Chemin suit (l ++ [v]) → v ∉ l → longueur p l ≤ T)
    (queue : ∀ l, Chemin suit (v :: l) → v ∉ l → longueur p l ≤ Q)
    (sans : ∀ l, Chemin suit l → v ∉ l → longueur p l ≤ M)
    (avec : T + p v + Q ≤ M) (l : List O) (hl : Chemin suit l) (hn : l.Nodup) :
    longueur p l ≤ M := by
  by_cases hv : v ∈ l
  · obtain ⟨l1, l2, rfl⟩ := List.append_of_mem hv
    have hn' := List.nodup_append.mp hn
    have hn2 := List.nodup_cons.mp hn'.2.1
    have hgauche : ∀ (a b : List O), Chemin suit (a ++ b) → Chemin suit a := by
      intro a
      induction a with
      | nil => intro _ _; trivial
      | cons x a ih =>
        intro b h
        cases a with
        | nil => trivial
        | cons y a => exact ⟨h.1, ih b h.2⟩
    have hdroite : ∀ (a b : List O), Chemin suit (a ++ b) → Chemin suit b := by
      intro a
      induction a with
      | nil => intro _ h; exact h
      | cons x a ih =>
        intro b h
        cases a with
        | nil =>
          cases b with
          | nil => trivial
          | cons y b => exact h.2
        | cons y a => exact ih b h.2
    have h1 := tete l1 (hgauche (l1 ++ [v]) l2 (by simpa using hl))
      (fun h => hn'.2.2 v h v (List.mem_cons_self ..) rfl)
    have h2 := queue l2 (hdroite l1 (v :: l2) hl) hn2.1
    rw [longueur_append]
    have h3 : longueur p (v :: l2) = p v + longueur p l2 := rfl
    omega
  · exact sans l hl hv

end Graphe

end Atelier
end AMAS
