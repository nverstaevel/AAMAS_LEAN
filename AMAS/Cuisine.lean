import AMAS.Permanent

/-! # Cuisine : deux cuisiniers, des commandes qui attendent

D'après Overcooked (Carroll et coll., 2019). Des marmites demandent trois oignons, cuisent
vingt tours, puis attendent une assiette. Deux cuisiniers se partagent le travail dans un
espace étroit. C'est une chaîne logistique en flux tiré, qui ne s'arrête jamais.

Les agents aidés sont les **commandes**. Leur criticité est leur **temps d'attente**,
comme l'oisiveté d'une case dans la patrouille.

* `passage` : le cuisinier le plus critique avance d'une case à chaque tour si l'autre lui
  cède le passage, et `peut_ceder` : c'est toujours possible sans impasse.
* `impasse_bloque` : dans une impasse, céder est impossible.
* `service_borne` : un service complet (aller, prendre, poser, attendre la cuisson) dure
  exactement le temps de son trajet, quoi que fasse l'autre pourvu qu'il cède.
* `cuisine_permanente` : servir la commande qui attend le plus rend la cuisine coopérative
  en permanence : aucune n'attend `n × D` tours.
* `marmite_plafond` : une marmite ne rend jamais plus d'une soupe par 21 tours, quelle
  que soit la méthode.
* `juste_a_temps` : partir seulement quand le besoin devient critique ne retarde jamais
  la soupe. -/

namespace AMAS
namespace Cuisine

/-! ## Céder le passage -/

structure Salle where
  Case   : Type
  voisin : Case → Case → Prop
  /-- On ne reste pas sur place en avançant. -/
  bouge  : ∀ a b, voisin a b → a ≠ b

/-- Pas d'impasse : quelle que soit la case interdite, une autre voisine existe. -/
def SansImpasse (T : Salle) : Prop := ∀ c x, ∃ y, T.voisin c y ∧ y ≠ x

/-- Un but à atteindre, et le pas qui en rapproche. -/
structure But (T : Salle) where
  d     : T.Case → Nat
  suiv  : T.Case → T.Case
  pas   : ∀ c, 0 < d c → T.voisin c (suiv c) ∧ d (suiv c) + 1 = d c

variable {T : Salle}

/-- Dans une salle de `n` cases, aucun trajet n'atteint `n` pas. C'est la borne `L`
demandée plus bas. -/
theorem trajet_borne (cases : List T.Case) (hc : ∀ c, c ∈ cases) (B : But T) (c : T.Case) :
    B.d c < cases.length := by
  have key : ∀ k c, B.d c = k → ∀ j, j ≤ k → ∃ x, B.d x = j := by
    intro k
    induction k with
    | zero => intro c h j hj; exact ⟨c, by omega⟩
    | succ k ih =>
      intro c h j hj
      by_cases hjk : j = k + 1
      · exact ⟨c, by omega⟩
      · have := (B.pas c (by omega)).2
        exact ih (B.suiv c) (by omega) j (by omega)
  have hsub : List.range (B.d c + 1) ⊆ cases.map B.d := by
    intro j hj
    have hj' : j < B.d c + 1 := List.mem_range.mp hj
    obtain ⟨x, hx⟩ := key _ c rfl j (by omega)
    exact List.mem_map.mpr ⟨x, hc x, hx⟩
  have := List.nodup_range.length_le_of_subset hsub
  rw [List.length_map, List.length_range] at this
  omega

/-- L'autre, en `b`, cède le passage au plus critique qui va de `a` à `a'` : il finit
ailleurs, sans le croiser, par un pas ou en restant sur place. -/
def Cede (a b a' b' : T.Case) : Prop :=
  (b' = b ∨ T.voisin b b') ∧ b' ≠ a' ∧ ¬ (b' = a ∧ a' = b)

/-- **On peut toujours céder** quand il n'y a pas d'impasse. -/
theorem peut_ceder (hT : SansImpasse T) (a b a' : T.Case) :
    ∃ b', Cede a b a' b' := by
  by_cases h : b = a'
  · subst h
    obtain ⟨y, hy, hne⟩ := hT b a
    exact ⟨y, Or.inr hy, fun e => T.bouge b y hy e.symm, fun e => hne e.1⟩
  · exact ⟨b, Or.inl rfl, h, fun e => h e.2.symm⟩

/-- **Dans une impasse, céder est impossible** : si la seule sortie est la case du plus
critique, il ne peut pas entrer. -/
theorem impasse_bloque (a b : T.Case) (hseule : ∀ y, T.voisin b y → y = a) :
    ¬ ∃ b', Cede a b b b' := by
  rintro ⟨b', h | h, hne, hcr⟩
  · exact hne h
  · exact hcr ⟨hseule b' h, rfl⟩

/-! ## Un service complet -/

/-- Une étape : rejoindre un poste, y attendre `pause` tours, puis agir. -/
structure Etape (T : Salle) where
  but   : But T
  pause : Nat

/-- Où en est le plus critique : ses étapes restantes, sa case, celle de l'autre. -/
structure Etat (T : Salle) where
  etapes : List (Etape T)
  a      : T.Case
  b      : T.Case

/-- Un tour. Le plus critique avance, attend, ou agit ; l'autre cède. -/
inductive Tour : Etat T → Etat T → Prop
  | avance (e : Etape T) (l : List (Etape T)) (a b b' : T.Case) (hd : 0 < e.but.d a)
      (hc : Cede a b (e.but.suiv a) b') :
      Tour ⟨e :: l, a, b⟩ ⟨e :: l, e.but.suiv a, b'⟩
  | attend (e : Etape T) (l : List (Etape T)) (a b b' : T.Case) (hd : e.but.d a = 0)
      (hp : 0 < e.pause) (hc : Cede a b a b') :
      Tour ⟨e :: l, a, b⟩ ⟨{ e with pause := e.pause - 1 } :: l, a, b'⟩
  | agit (e : Etape T) (l : List (Etape T)) (a b b' : T.Case) (hd : e.but.d a = 0)
      (hp : e.pause = 0) (hc : Cede a b a b') :
      Tour ⟨e :: l, a, b⟩ ⟨l, a, b'⟩

/-- **Passage** : le plus critique se rapproche d'une case à chaque tour, et les deux
cuisiniers restent sur des cases différentes. -/
theorem passage (e : Etape T) (a b b' : T.Case) (hd : 0 < e.but.d a)
    (hc : Cede a b (e.but.suiv a) b') :
    e.but.d (e.but.suiv a) + 1 = e.but.d a ∧ e.but.suiv a ≠ b' :=
  ⟨(e.but.pas a hd).2, fun h => hc.2.1 h.symm⟩

/-- Durée d'un service, majorée étape par étape : `L` majore les trajets entre postes. -/
def reste (L : Nat) : List (Etape T) → Nat
  | []     => 0
  | e :: l => L + e.pause + 1 + reste L l

/-- Ce qu'il reste à faire, depuis la case actuelle. -/
def travail (L : Nat) (x : Etat T) : Nat :=
  match x.etapes with
  | []     => 0
  | e :: l => e.but.d x.a + e.pause + 1 + reste L l

/-- Tant que le service n'est pas fini, un tour est possible, et tout tour rapproche de la
fin. -/
theorem tour_possible (hT : SansImpasse T) (x : Etat T) (hx : x.etapes ≠ []) :
    ∃ y, Tour x y := by
  obtain ⟨l, a, b⟩ := x
  cases l with
  | nil => exact absurd rfl hx
  | cons e l =>
    by_cases hd : 0 < e.but.d a
    · obtain ⟨b', hb⟩ := peut_ceder hT a b (e.but.suiv a)
      exact ⟨_, .avance e l a b b' hd hb⟩
    · obtain ⟨b', hb⟩ := peut_ceder hT a b a
      by_cases hp : 0 < e.pause
      · exact ⟨_, .attend e l a b b' (by omega) hp hb⟩
      · exact ⟨_, .agit e l a b b' (by omega) (by omega) hb⟩

theorem tour_rapproche (L : Nat) (hL : ∀ (B : But T) c, B.d c ≤ L) (x y : Etat T)
    (h : Tour x y) : travail L y + 1 ≤ travail L x := by
  cases h with
  | avance e l a b b' hd hc =>
    have := (e.but.pas a hd).2
    simp only [travail]; omega
  | attend e l a b b' hd hp hc => simp only [travail]; omega
  | agit e l a b b' hd hp hc =>
    cases l with
    | nil => simp only [travail, reste]; omega
    | cons f l =>
      have := hL f.but a
      simp only [travail, reste]; omega

/-- **Service borné** : toute suite de tours est plus courte que le travail de départ. Le
service de `l` étapes est donc fini en au plus `reste L l` tours, quoi que fasse l'autre
pourvu qu'il cède. -/
theorem service_borne (L : Nat) (hL : ∀ (B : But T) c, B.d c ≤ L) (f : Nat → Etat T)
    (N : Nat) (h : ∀ n, n < N → Tour (f n) (f (n + 1))) :
    N ≤ reste L (f 0).etapes := by
  have key : ∀ n, n ≤ N → travail L (f n) + n ≤ travail L (f 0) := by
    intro n
    induction n with
    | zero => intro _; exact Nat.le_refl _
    | succ n ih =>
      intro hn
      have := ih (by omega)
      have := tour_rapproche L hL _ _ (h n (by omega))
      omega
  have h1 := key N (Nat.le_refl _)
  have h2 : travail L (f 0) ≤ reste L (f 0).etapes := by
    unfold travail
    cases he : (f 0).etapes with
    | nil => exact Nat.zero_le _
    | cons e l => have := hL e.but (f 0).a; simp only [reste]; omega
  omega

/-! ## Les commandes : servir celle qui attend le plus -/

/-- Une décision : la commande `c`, qui attend le plus, est servie en `N` tours par le
cuisinier prioritaire. Pendant ce temps, les autres attendent au plus `N` tours de plus. -/
structure Service (T : Salle) {Cmd : Type} (w w' : Cmd → Nat) where
  c      : Cmd
  plus   : ∀ b, w b ≤ w c
  f      : Nat → Etat T
  N      : Nat
  tours  : ∀ n, n < N → Tour (f n) (f (n + 1))
  servie : w' c = 0
  autres : ∀ b, w' b ≤ w b + N

/-- **La cuisine est coopérative en permanence** : si chaque service demande au plus `D`
tours de trajet, de cuisson et d'action, aucune commande n'attend `n × D` tours aux
instants de décision. La durée du service n'est pas supposée : elle vient du passage
cédé au plus critique. -/
theorem cuisine_permanente {Cmd : Type} (commandes : List Cmd)
    (hc : ∀ c, c ∈ commandes) (L D : Nat) (hD : 0 < D)
    (hL : ∀ (B : But T) c, B.d c ≤ L) (w : Nat → Cmd → Nat) (h0 : w 0 = fun _ => 0)
    (s : ∀ k, Service T (w k) (w (k + 1)))
    (hs : ∀ k, reste L ((s k).f 0).etapes ≤ D) (k : Nat) :
    MilieuInterieurCooperatif
      (Permanent.systemeDe (fun c => w k c < commandes.length * D)) ∧
    FonctionnellementAdequat
      (Permanent.systemeDe (fun c => w k c < commandes.length * D)) := by
  refine Permanent.regime_cooperatif commandes hc D hD w h0 (fun k => ?_) k
  refine ⟨(s k).c, hc _, fun b _ => (s k).plus b, (s k).servie, fun b => ?_⟩
  have h1 := service_borne L hL (s k).f (s k).N (s k).tours
  have h2 := hs k
  have h3 := (s k).autres b
  omega

/-! ## Le plafond d'une marmite -/

/-- Une marmite : quelques oignons (moins de 3), ou en cuisson depuis `j` tours. -/
inductive Marmite
  | froide (n : Nat)
  | cuit (j : Nat)

/-- Un tour de marmite avec deux cuisiniers : au plus deux actions, et la soupe peut être
prise puis la marmite rechargée par l'autre dans le même tour. Le booléen dit si une
soupe est sortie. -/
inductive TourM : Marmite → Bool → Marmite → Prop
  | rien (n : Nat) : TourM (.froide n) false (.froide n)
  | un (n : Nat) (h : n + 1 < 3) : TourM (.froide n) false (.froide (n + 1))
  | deux (n : Nat) (h : n + 2 < 3) : TourM (.froide n) false (.froide (n + 2))
  | allumeUn : TourM (.froide 2) false (.cuit 1)
  | allumeDeux : TourM (.froide 1) false (.cuit 1)
  | cuit (j : Nat) (h : j < 20) : TourM (.cuit j) false (.cuit (j + 1))
  | prete : TourM (.cuit 20) false (.cuit 20)
  | sort : TourM (.cuit 20) true (.froide 0)
  | sortRecharge : TourM (.cuit 20) true (.froide 1)

/-- Nombre de tours que la marmite a forcément déjà pris pour en être là. -/
def avance : Marmite → Nat
  | .froide 0       => 0
  | .froide 1       => 0
  | .froide (_ + 2) => 1
  | .cuit j         => j

/-- Nombre de soupes sorties pendant les `t` premiers tours. -/
def sorties (s : Nat → Bool) : Nat → Nat
  | 0     => 0
  | t + 1 => sorties s t + (if s t = true then 1 else 0)

/-- **Plafond** : en `t` tours, une marmite rend au plus `t / 21` soupes, quels que soient
les cuisiniers. -/
theorem marmite_plafond (m : Nat → Marmite) (s : Nat → Bool) (h0 : m 0 = .froide 0)
    (h : ∀ t, TourM (m t) (s t) (m (t + 1))) (t : Nat) : 21 * sorties s t ≤ t := by
  have key : ∀ t, 21 * sorties s t + avance (m t) ≤ t := by
    intro t
    induction t with
    | zero => rw [h0]; exact Nat.le_refl _
    | succ t ih =>
      have ht := h t
      unfold sorties
      generalize m t = x at ht ih
      generalize m (t + 1) = y at ht
      generalize s t = z at ht
      cases ht with
      | rien n => simp; omega
      | un n hn =>
        match n, hn with
        | 0, _ => simp [avance] at ih ⊢; omega
        | 1, _ => simp [avance] at ih ⊢; omega
      | deux n hn =>
        match n, hn with
        | 0, _ => simp [avance] at ih ⊢; omega
      | allumeUn => simp [avance] at ih ⊢; omega
      | allumeDeux => simp [avance] at ih ⊢; omega
      | cuit j hj => simp [avance] at ih ⊢; omega
      | prete => simp [avance] at ih ⊢; omega
      | sort => simp [avance] at ih ⊢; omega
      | sortRecharge => simp [avance] at ih ⊢; omega
  have := key t
  omega

/-! ## Ne rien faire tant que rien n'est critique -/

/-- La soupe sera prête dans `r` tours, le trajet prend `t` tours, la marge est `m`. Le
besoin devient critique au premier instant `s` où `t + m ≥ r - s`. -/
def depart (t r m : Nat) : Nat := r - (t + m)

/-- **Juste à temps** : partir à ce moment-là fait arriver exactement aussi tôt qu'il
est utile. La soupe n'attend pas plus qu'en partant tout de suite, et le cuisinier
n'attend pas plus de `m` tours devant la marmite. -/
theorem juste_a_temps (t r m : Nat) :
    Nat.max r (depart t r m + t) = Nat.max r t ∧ r ≤ Nat.max r t ∧
    (t + m ≤ r → r - (depart t r m + t) = m) := by
  unfold depart
  refine ⟨?_, Nat.le_max_left _ _, fun h => by omega⟩
  show max r (r - (t + m) + t) = max r t
  omega

end Cuisine
end AMAS
