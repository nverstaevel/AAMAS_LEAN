/-! # Recharge de véhicules électriques sous contrainte réseau

Application au système décrit par Le Guern-Dall'o et al., « Bandits
Multi-Bras Multi-Agent : application à la recharge intelligente des véhicules
électriques sous contraintes réseau », SGE 2025 (hal-05398185).

Chaque véhicule (VE) est connecté à un transformateur commun. Le temps est
découpé en créneaux. À chaque créneau, les VE qui veulent charger le
demandent ; si la puissance demandée dépasse la capacité, l'agrégateur
**coupe** certains VE pour repasser sous la capacité.

* Système de l'article : les VE coupés sont **tirés au hasard**.
* Variante AMAS proposée ici (elle n'est pas dans l'article) : on coupe les
  VE **les moins critiques** d'abord. La criticité d'un VE est sa
  **laxité** : créneaux restants avant son départ moins créneaux de charge
  encore nécessaires. À laxité nulle, il doit charger à chaque créneau.

Résultats :
* **R1** (`coupure_supprime_congestion`) : la coupure de l'article supprime
  toujours la congestion. Vrai pour les deux systèmes.
* **R2** (`coupure_aleatoire_echec_evitable`) : avec une coupure aléatoire,
  un VE peut échouer alors qu'une autre coupure satisfaisait tout le monde.
* **R3** (`coupure_critique_echec_inevitable`) : avec la coupure par
  criticité, un VE n'échoue que s'il y avait plus de VE à laxité nulle que
  de places ; aucune allocation de ce créneau, même omnisciente, n'aurait
  alors évité un échec.
-/

namespace AMAS
namespace Recharge

/-! ## R1 : la coupure supprime la congestion

Tous les VE chargent à 7 kW. Si `D` VE demandent et que la capacité est
`Cap` kW, l'agrégateur coupe `⌈(7D − Cap)/7⌉` VE (le ratio de la demande
excédentaire à la puissance nominale, arrondi au-dessus). -/

/-- Nombre de VE coupés par l'agrégateur. -/
def nbCoupes (D Cap : Nat) : Nat := (D * 7 - Cap + 6) / 7

/-- **R1** : après coupure, la puissance appelée ne dépasse pas la capacité. -/
theorem coupure_supprime_congestion (D Cap : Nat) :
    (D - nbCoupes D Cap) * 7 ≤ Cap := by
  unfold nbCoupes
  omega

/-- La coupure est minimale : couper un VE de moins laisserait une
congestion (dès qu'il y a congestion). -/
theorem coupure_minimale (D Cap : Nat) (h : Cap < D * 7) :
    Cap < (D - nbCoupes D Cap + 1) * 7 := by
  unfold nbCoupes
  omega

/-! ## Modèle d'un créneau

Chaque VE a un **besoin** (créneaux de charge encore nécessaires) et un
nombre de créneaux **restants** avant son départ. Il **échoue** si son besoin
dépasse les créneaux restants : il ne pourra plus atteindre sa cible. -/

variable {α : Type}

/-- Besoin et créneaux restants de chaque VE. -/
structure Etat (α : Type) where
  besoin  : α → Nat
  restant : α → Nat

/-- Le VE `e` ne peut plus atteindre sa cible. -/
def Echoue (x : Etat α) (e : α) : Prop := x.restant e < x.besoin e

instance (x : Etat α) (e : α) : Decidable (Echoue x e) :=
  inferInstanceAs (Decidable (x.restant e < x.besoin e))

/-- Le VE `e` est critique : laxité nulle ou négative (besoin au moins égal
aux créneaux restants) et besoin positif ; s'il ne charge pas maintenant, il
échoue. -/
def Critique (x : Etat α) (e : α) : Prop :=
  x.restant e ≤ x.besoin e ∧ 0 < x.besoin e

/-- État après un créneau : les VE servis chargent une unité. -/
def apres (x : Etat α) (servi : α → Prop) [DecidablePred servi] : Etat α where
  besoin  := fun e => if servi e then x.besoin e - 1 else x.besoin e
  restant := fun e => x.restant e - 1

/-- Pendant un créneau, un VE qui n'avait pas échoué n'échoue que s'il était
critique et n'a pas été servi. -/
theorem echec_un_creneau (x : Etat α) (servi : α → Prop) [DecidablePred servi]
    (e : α) (hok : ¬ Echoue x e) (hko : Echoue (apres x servi) e) :
    ¬ servi e ∧ Critique x e := by
  unfold Echoue apres at *
  by_cases hs : servi e
  · simp only [hs, ite_true] at hko
    omega
  · simp only [hs, ite_false] at hko
    exact ⟨hs, by omega, by omega⟩

/-- Un VE critique non servi échoue. -/
theorem critique_non_servi_echoue (x : Etat α) (servi : α → Prop)
    [DecidablePred servi] (e : α) (hc : Critique x e) (hs : ¬ servi e) :
    Echoue (apres x servi) e := by
  unfold Echoue apres Critique at *
  simp only [hs, ite_false]
  omega

/-! ## Règles de coupure

`dem` : les VE qui demandent à charger ; `servis` : ceux qui chargent.
Une coupure est **valide** (règle de l'article) si les servis sont des
demandeurs distincts et si, dès qu'un demandeur est coupé, la capacité `C`
(en nombre de VE) est entièrement utilisée. Le tirage aléatoire de l'article
peut produire n'importe quelle coupure valide. -/

def CoupureValide (C : Nat) (dem servis : List α) : Prop :=
  servis.Nodup ∧ (∀ s ∈ servis, s ∈ dem) ∧ servis.length ≤ C ∧
  ((∃ e ∈ dem, e ∉ servis) → servis.length = C)

/-- **Coupure par criticité** (variante AMAS) : coupure valide où tout VE
coupé qui peut encore atteindre sa cible est au moins aussi peu critique
(laxité au moins aussi grande) que chaque VE servi. Les VE qui ont déjà
échoué ne sont pas contraints : ils peuvent céder leur place. -/
def CoupureCritique (x : Etat α) (C : Nat) (dem servis : List α) : Prop :=
  CoupureValide C dem servis ∧
  ∀ e ∈ dem, e ∉ servis → ¬ Echoue x e → ∀ s ∈ servis,
    x.restant s - x.besoin s ≤ x.restant e - x.besoin e

/-! ## R2 : la coupure aléatoire peut causer un échec évitable

Capacité d'un VE. Le VE `true` doit charger maintenant (besoin 1, 1 créneau
restant) ; le VE `false` peut attendre (besoin 1, 2 créneaux). Les deux
demandent. Couper `true` est une coupure valide, et `true` échoue. Couper
`false` à la place ne fait échouer personne, et `false` pourra charger au
créneau suivant. -/

/-- État du contre-exemple. -/
def x0 : Etat Bool where
  besoin  := fun _ => 1
  restant := fun e => if e then 1 else 2

/-- **R2** : une coupure valide (donc possible pour un tirage aléatoire)
fait échouer un VE, alors qu'une autre coupure valide ne fait échouer
personne et qu'un seul VE est critique (pas de surcharge). -/
theorem coupure_aleatoire_echec_evitable :
    -- la coupure qui sert `false` est valide et fait échouer `true`
    CoupureValide 1 [true, false] [false] ∧
    Echoue (apres x0 (fun e => e = false)) true ∧
    -- la coupure qui sert `true` est valide et ne fait échouer personne
    CoupureValide 1 [true, false] [true] ∧
    (∀ e, ¬ Echoue (apres x0 (fun e => e = true)) e) ∧
    -- un seul VE est critique : la capacité suffisait
    (∀ e, Critique x0 e → e = true) := by
  refine ⟨⟨by decide, by decide, by decide, fun _ => rfl⟩, by decide,
          ⟨by decide, by decide, by decide, fun _ => rfl⟩, ?_, ?_⟩
  · intro e
    cases e <;> decide
  · intro e he
    cases e
    · exact absurd he.1 (by decide)
    · rfl

/-! ## R3 : la coupure par criticité n'échoue jamais de façon évitable -/

/-- **Pigeonhole** : avec au plus `C` places, parmi `C + 1` VE distincts,
au moins un n'est pas servi. -/
theorem un_non_servi (L servis : List α) (hL : L.Nodup) (C : Nat)
    (hlen : L.length = C + 1) (hs : servis.length ≤ C) :
    ∃ y ∈ L, y ∉ servis := by
  apply Classical.byContradiction
  intro h
  have hsub : L ⊆ servis := fun y hy =>
    Classical.byContradiction fun hn => h ⟨y, hy, hn⟩
  have := hL.length_le_of_subset hsub
  omega

/-- **R3** : avec la coupure par criticité, si un VE qui n'avait pas échoué
échoue pendant le créneau, alors il existe `C + 1` VE critiques distincts,
et **toute** allocation de ce créneau à au plus `C` VE en fait échouer un.
L'échec était inévitable : la règle de coupure n'en est jamais la cause.

Hypothèse de demande : un VE critique demande toujours à charger (c'est le
cas de tout agent qui cherche à atteindre sa cible, en particulier des
bandits de l'article, qui sélectionnent alors tous les créneaux restants). -/
theorem coupure_critique_echec_inevitable [DecidableEq α] (x : Etat α) (C : Nat)
    (dem servis : List α) (h : CoupureCritique x C dem servis)
    (hdem : ∀ e, Critique x e → e ∈ dem)
    (hservi_pos : ∀ s ∈ servis, 0 < x.besoin s)
    (e : α) (hok : ¬ Echoue x e)
    (hko : Echoue (apres x (fun y => y ∈ servis)) e) :
    ∃ L : List α, L.Nodup ∧ L.length = C + 1 ∧ (∀ y ∈ L, Critique x y) ∧
      ∀ servis' : List α, servis'.length ≤ C →
        ∃ y ∈ L, Echoue (apres x (fun z => z ∈ servis')) y := by
  obtain ⟨hns, hc⟩ := echec_un_creneau x _ e hok hko
  have hcert : (e :: servis).Nodup ∧ (e :: servis).length = C + 1 ∧
      ∀ y ∈ e :: servis, Critique x y := by
    obtain ⟨⟨hnd, _, _, hplein⟩, hcrit⟩ := h
    refine ⟨List.nodup_cons.mpr ⟨hns, hnd⟩, ?_, ?_⟩
    · simp only [List.length_cons, hplein ⟨e, hdem e hc, hns⟩]
    · intro y hy
      rcases List.mem_cons.mp hy with rfl | hy
      · exact hc
      · have hle := hcrit e (hdem e hc) hns hok y hy
        have hpos := hservi_pos y hy
        unfold Critique at hc ⊢
        omega
  obtain ⟨hnd, hlen, hall⟩ := hcert
  refine ⟨e :: servis, hnd, hlen, hall, fun servis' hs' => ?_⟩
  obtain ⟨y, hy, hny⟩ := un_non_servi _ servis' hnd C hlen hs'
  exact ⟨y, hy, critique_non_servi_echoue x _ y (hall y hy) hny⟩

/-- Contraste avec R2 : dans le contre-exemple, aucune surcharge n'existe
(un seul VE critique pour une place), et pourtant la coupure aléatoire a
causé un échec. La coupure par criticité, elle, sert `true`. -/
theorem contre_exemple_coupure_critique :
    CoupureCritique x0 1 [true, false] [true] ∧
    ¬ CoupureCritique x0 1 [true, false] [false] := by
  refine ⟨⟨⟨by decide, by decide, by decide, fun _ => rfl⟩, ?_⟩, ?_⟩
  · intro e he hns _ s hs
    simp at hs
    subst hs
    cases e
    · decide
    · exact absurd (List.mem_singleton_self true) hns
  · rintro ⟨_, hcrit⟩
    have := hcrit true (by decide) (by decide) (by decide) false (by decide)
    exact absurd this (by decide)

end Recharge
end AMAS
