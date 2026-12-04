/-! # Coopérer entre rôles différents

Plusieurs rôles : chacun a ses perceptions, ses actes, donc ses criticités. Un
drone voit loin et n'éteint rien ; un camion éteint et ne voit presque rien.

Question : **faut-il connaître le rôle des autres pour coopérer ?** Ici, un
agent annonce l'**effet** de son acte sur le monde, pas qui il est. La criticité
globale `G` est dans une unité commune à tous les rôles.

1. Décider d'après les effets annoncés ne dépend ni de l'émetteur ni de l'ordre
   des annonces, et chaque décision baisse `G` (`annonces_anonymes`,
   `decision_baisse`, `decisions_finies`).
2. L'équipe atteint toujours `G = 0` si et seulement si toute difficulté peut
   être baissée par au moins un agent, quel que soit son rôle
   (`competence_mixte_ssi`) ; et il se peut qu'aucun rôle n'y suffise seul
   (`equipe_mixte_suffit`, `eteindre_seul_echoue`, `observer_seul_echoue`).
3. Sans annonce, il peut falloir connaître le rôle de l'autre
   (`sans_annonce_echoue`). Mais si la perte ne dépend de l'autre que par son
   effet, connaître l'effet vaut connaître le rôle (`effet_vaut_role`).

Ce module ne dit pas que l'effet annoncé est exact : un agent qui change d'avis
après son annonce, ou qui se trompe, sort des hypothèses. -/

namespace AMAS
namespace Roles

/-! ## Des annonces anonymes -/

section Annonces

variable {S Eff : Type} (app : S → Eff → S) (G : S → Nat)

/-- Le monde prévu, une fois appliqués les effets annoncés. -/
def prevu (x : S) (l : List Eff) : S := l.foldl app x

/-- Deux effets se combinent de la même façon dans les deux ordres. C'est le cas
quand on ajoute des actes datés (« telle case, tel tour ») à un même calendrier. -/
def Commutent : Prop := ∀ x e f, app (app x e) f = app (app x f) e

/-- L'ordre des annonces, donc leur émetteur, ne change rien au monde prévu. -/
theorem annonces_anonymes (hc : Commutent app) {l l' : List Eff} (h : l.Perm l') :
    ∀ x, prevu app x l = prevu app x l' := by
  induction h with
  | nil => intro x; rfl
  | cons e _ ih => intro x; exact ih (app x e)
  | swap e f l => intro x; simp only [prevu, List.foldl_cons, hc x]
  | trans _ _ h1 h2 => intro x; exact (h1 x).trans (h2 x)

/-- **Règle de décision.** Un agent remplace son effet `a` par un effet `e` dont il
est capable si, avec les annonces `recu`, la criticité prévue baisse. -/
def Aide (cap : Eff → Prop) (x : S) (recu : List Eff) (a e : Eff) : Prop :=
  cap e ∧ G (prevu app x (e :: recu)) < G (prevu app x (a :: recu))

/-- La décision est la même quel que soit l'émetteur de chaque annonce. -/
theorem decision_anonyme (hc : Commutent app) (cap : Eff → Prop) (x : S)
    {recu recu' : List Eff} (h : recu.Perm recu') (a e : Eff) :
    Aide app G cap x recu a e ↔ Aide app G cap x recu' a e := by
  simp only [Aide, annonces_anonymes app hc (h.cons e) x,
    annonces_anonymes app hc (h.cons a) x]

variable {Agent Role : Type} [DecidableEq Agent]

/-- Ce qu'un agent reçoit : les effets des autres, sans leur nom. -/
def recu (agents : List Agent) (p : Agent → Eff) (i : Agent) : List Eff :=
  (agents.erase i).map p

/-- Criticité globale prévue pour les effets annoncés par toute l'équipe. -/
def globale (agents : List Agent) (x : S) (p : Agent → Eff) : Nat :=
  G (prevu app x (agents.map p))

/-- Un agent révise son annonce d'après la règle. `cap r` : ce dont le rôle `r`
est capable ; seul le rôle de celui qui décide intervient. -/
def Decision (agents : List Agent) (role : Agent → Role) (cap : Role → Eff → Prop)
    (x : S) (p q : Agent → Eff) : Prop :=
  ∃ i ∈ agents, Aide app G (cap (role i)) x (recu agents p i) (p i) (q i) ∧
    ∀ j, j ≠ i → q j = p j

/-- **Chaque décision baisse la criticité globale**, sans connaître aucun autre rôle. -/
theorem decision_baisse (hc : Commutent app) {agents : List Agent} (hn : agents.Nodup)
    (role : Agent → Role) (cap : Role → Eff → Prop) (x : S) {p q : Agent → Eff}
    (h : Decision app G agents role cap x p q) :
    globale app G agents x q < globale app G agents x p := by
  obtain ⟨i, hi, ⟨_, hlt⟩, hj⟩ := h
  have e : recu agents q i = recu agents p i := by
    apply List.map_congr_left
    intro j hjm
    exact hj j fun hji => hn.not_mem_erase (hji ▸ hjm)
  have k : ∀ r : Agent → Eff,
      globale app G agents x r = G (prevu app x (r i :: recu agents r i)) := fun r =>
    congrArg G (annonces_anonymes app hc ((List.perm_cons_erase hi).map r) x)
  rw [k q, k p, e]
  exact hlt

/-- **Les décisions s'arrêtent** : pas plus que la criticité globale de départ. -/
theorem decisions_finies (hc : Commutent app) {agents : List Agent} (hn : agents.Nodup)
    (role : Agent → Role) (cap : Role → Eff → Prop) (x : S) (f : Nat → Agent → Eff)
    (n : Nat) (h : ∀ k, k < n → Decision app G agents role cap x (f k) (f (k + 1))) :
    globale app G agents x (f n) + n ≤ globale app G agents x (f 0) := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    have h1 := ih fun k hk => h k (by omega)
    have h2 := decision_baisse app G hc hn role cap x (h n (by omega))
    omega

end Annonces

/-! ## Des compétences complémentaires -/

section Competence

variable {S Eff Agent Role : Type} (app : S → Eff → S) (G : S → Nat)
  (role : Agent → Role) (cap : Role → Eff → Prop)

/-- Un agent applique un effet de son rôle qui baisse la criticité globale. -/
def Pas (x y : S) : Prop := ∃ i e, cap (role i) e ∧ y = app x e ∧ G y < G x

/-- Atteint en un nombre fini de pas. -/
inductive Atteint : S → S → Prop
  | refl (x : S) : Atteint x x
  | suite {x y z : S} : Pas app G role cap x y → Atteint y z → Atteint x z

/-- **Compétence mixte** : toute difficulté peut être baissée par au moins un
agent, peu importe son rôle. -/
def CompetenceMixte : Prop := ∀ x, 0 < G x → ∃ y, Pas app G role cap x y

/-- **L'équipe atteint toujours l'état sans criticité si et seulement si sa
compétence est mixte.** -/
theorem competence_mixte_ssi :
    CompetenceMixte app G role cap ↔ ∀ x, ∃ y, Atteint app G role cap x y ∧ G y = 0 := by
  constructor
  · intro h x
    suffices H : ∀ n x, G x ≤ n → ∃ y, Atteint app G role cap x y ∧ G y = 0 from
      H _ x (Nat.le_refl _)
    intro n
    induction n with
    | zero => intro x hx; exact ⟨x, .refl x, by omega⟩
    | succ n ih =>
      intro x hx
      by_cases h0 : G x = 0
      · exact ⟨x, .refl x, h0⟩
      · obtain ⟨y, hy⟩ := h x (by omega)
        have hlt : G y < G x := by obtain ⟨_, _, _, _, h⟩ := hy; exact h
        obtain ⟨z, hz, hz0⟩ := ih y (by omega)
        exact ⟨z, .suite hy hz, hz0⟩
  · intro h x hx
    obtain ⟨y, hy, hy0⟩ := h x
    cases hy with
    | refl => omega
    | suite h1 _ => exact ⟨_, h1⟩

end Competence

/-! ### L'exemple du drone et du camion -/

/-- Deux rôles : observer, éteindre. -/
inductive Metier | drone | camion
  deriving DecidableEq

/-- L'acte : regarder, ou jeter de l'eau. -/
inductive Acte | regarde | arrose

/-- Le monde : le feu est-il repéré, et combien de cases brûlent. -/
abbrev Feu := Bool × Nat

/-- On n'éteint qu'un feu repéré. -/
def effet : Feu → Acte → Feu
  | (_, b), .regarde => (true, b)
  | (true, b), .arrose => (true, b - 1)
  | (false, b), .arrose => (false, b)

/-- La perte : les cases en feu, plus ce que coûte de l'ignorer. Même unité. -/
def perte : Feu → Nat
  | (true, b) => b
  | (false, b) => b + 1

/-- Chaque rôle a un seul acte. -/
def peut : Metier → Acte → Prop
  | .drone, .regarde => True
  | .camion, .arrose => True
  | _, _ => False

/-- Un drone et un camion ensemble ramènent toujours la perte à zéro. -/
theorem equipe_mixte_suffit (x : Feu) :
    ∃ y, Atteint effet perte (id : Metier → Metier) peut x y ∧ perte y = 0 := by
  refine (competence_mixte_ssi effet perte id peut).mp ?_ x
  intro x hx
  match x, hx with
  | (false, b), _ =>
    exact ⟨(true, b), .drone, .regarde, trivial, rfl, by simp [perte]⟩
  | (true, b), hx =>
    simp only [perte] at hx
    exact ⟨(true, b - 1), .camion, .arrose, trivial, rfl, by simp only [perte]; omega⟩

/-- Des camions seuls restent bloqués devant un feu que personne n'a repéré. -/
theorem eteindre_seul_echoue {Agent : Type} :
    ¬ CompetenceMixte effet perte (fun _ : Agent => Metier.camion) peut := by
  intro h
  obtain ⟨y, i, e, he, hy, hlt⟩ := h (false, 1) (by simp [perte])
  cases e with
  | regarde => exact he
  | arrose => rw [hy] at hlt; simp [effet, perte] at hlt

/-- Des drones seuls restent bloqués devant un feu repéré. -/
theorem observer_seul_echoue {Agent : Type} :
    ¬ CompetenceMixte effet perte (fun _ : Agent => Metier.drone) peut := by
  intro h
  obtain ⟨y, i, e, he, hy, hlt⟩ := h (true, 1) (by simp [perte])
  cases e with
  | regarde => rw [hy] at hlt; simp [effet, perte] at hlt
  | arrose => exact he

/-! ## Connaître le rôle, ou connaître l'effet -/

section Savoir

variable {A R M Eff : Type}

/-- **Ce qu'il faut savoir.** Avec une information `o r` sur l'autre, une règle qui
ne perd rien existe si et seulement si, pour chaque information possible, un même
acte convient à tous les rôles qu'elle confond. -/
theorem information_suffisante (p : A → R → Nat) (o : R → M) :
    (∃ d : M → A, ∀ r, p (d (o r)) r = 0) ↔ ∀ m, ∃ a, ∀ r, o r = m → p a r = 0 := by
  constructor
  · rintro ⟨d, hd⟩ m
    exact ⟨d m, fun r hr => hr ▸ hd r⟩
  · intro h
    exact ⟨fun m => (h m).choose, fun r => (h (o r)).choose_spec r rfl⟩

/-- **L'effet vaut le rôle.** Si la perte ne dépend de l'autre que par son effet,
alors à toute règle qui connaît le rôle correspond une règle qui ne connaît que
l'effet et ne fait jamais pire, pour aucun rôle. -/
theorem effet_vaut_role [Nonempty A] (p : A → Eff → Nat) (eff : R → Eff) (d : R → A) :
    ∃ d' : Eff → A, ∀ r, p (d' (eff r)) (eff r) ≤ p (d r) (eff r) := by
  classical
  by_cases hR : Nonempty R
  · obtain ⟨r0⟩ := hR
    have key : ∀ e, ∃ a, ∀ r, eff r = e → p a e ≤ p (d r) e := by
      intro e
      suffices H : ∀ n r, eff r = e → p (d r) e ≤ n →
          ∃ a, ∀ r, eff r = e → p a e ≤ p (d r) e by
        by_cases h : ∃ r, eff r = e
        · obtain ⟨r, hr⟩ := h
          exact H _ r hr (Nat.le_refl _)
        · exact ⟨d r0, fun r hr => absurd ⟨r, hr⟩ h⟩
      intro n
      induction n with
      | zero => intro r _ h0; exact ⟨d r, fun _ _ => by omega⟩
      | succ n ih =>
        intro r hr hn
        by_cases h : ∃ s, eff s = e ∧ p (d s) e < p (d r) e
        · obtain ⟨s, hs, hlt⟩ := h
          exact ih s hs (by omega)
        · exact ⟨d r, fun s hs => Nat.le_of_not_lt fun hlt => h ⟨s, hs, hlt⟩⟩
    exact ⟨fun e => (key e).choose, fun r => (key (eff r)).choose_spec r rfl⟩
  · exact ⟨fun _ => Classical.choice ‹Nonempty A›, fun r => absurd ⟨r⟩ hR⟩

end Savoir

/-- Deux tâches à couvrir à deux : la perte est nulle si chacun fait la sienne. -/
def doublon (a b : Bool) : Nat := if a = b then 1 else 0

/-- **Sans annonce, il faut connaître le rôle.** L'autre fait la tâche de son rôle ;
tout acte choisi sans rien savoir de lui échoue face à l'un des deux rôles. -/
theorem sans_annonce_echoue : ¬ ∃ a : Bool, ∀ r : Bool, doublon a r = 0 := by
  rintro ⟨a, h⟩
  have := h a
  simp [doublon] at this

/-- Une fois l'effet annoncé, la même règle convient aux deux rôles. -/
theorem annonce_suffit : ∃ d : Bool → Bool, ∀ r, doublon (d r) r = 0 :=
  ⟨not, fun r => by cases r <;> rfl⟩

end Roles
end AMAS
