import AMAS.Habitudes

/-! # Qui souffre, et qui est en cause

La criticité dit quel agent est en difficulté. Elle ne dit pas quel agent, en changeant, améliorerait
les choses. On distingue ici :

* le **symptôme** : la difficulté de l'agent ;
* la **cause** : ce que son changement ferait gagner à tous.

* `symptome_trompeur` : réparer toujours l'agent le plus en difficulté peut ne rien changer, pour
  toujours, alors qu'un autre agent, sans aucune difficulté, règle tout en un pas.
* `cause_nulle_ssi` : plus aucun agent n'est en cause exactement quand aucun changement isolé
  n'améliore.
* `viser_la_cause` : changer l'agent le plus en cause donne le meilleur gain possible en un
  changement, à `2 ε` près si la cause est estimée à `ε` près.
* `relecture` : une habitude dont le changement n'aurait modifié aucune décision de la partie passée
  n'est en cause dans rien. On le sait **en relisant la partie**, sans la rejouer, sans les règles du
  jeu et sans modèle des autres.
* `relecture_au_premier_ecart` : sinon, les deux parties sont les mêmes jusqu'au premier écart. -/

namespace AMAS
namespace Causale

/-! ## Le symptôme trompe -/

/-- Deux agents. Le premier attend, et ne peut rien y changer ; le second, sans difficulté, le
bloque. L'état dit seulement si le second bloque encore. -/
def peine (bloque : Bool) (agent : Bool) : Nat := if agent && bloque then 1 else 0

/-- Faire agir un agent. Seul le second agent (`false`) peut débloquer. -/
def agir (bloque : Bool) (agent : Bool) : Bool := if agent then bloque else false

/-- **Le symptôme trompe.** L'agent `true` est toujours le plus en difficulté. Le réparer ne change
rien, aussi longtemps qu'on s'y tienne. Réparer l'autre, dont la difficulté est nulle, règle tout en
un pas. -/
theorem symptome_trompeur :
    (∀ a, peine true a ≤ peine true true) ∧ peine true false = 0 ∧
    (∀ n, Nat.repeat (fun s => agir s true) n true = true) ∧
    (∀ a, peine (agir true false) a = 0) := by
  refine ⟨by decide, by decide, fun n => ?_, by decide⟩
  induction n with
  | zero => rfl
  | succ n ih => show agir (Nat.repeat (fun s => agir s true) n true) true = true; rw [ih]; rfl

/-! ## La cause -/

section Cause

variable {Hab Chg : Type} (appl : Hab → Chg → Hab) (score : Hab → Nat)

/-- La criticité causale d'un changement : ce qu'il ferait gagner, à partir d'ici. -/
def cause (h : Hab) (x : Chg) : Nat := score (appl h x) - score h

/-- **Plus rien n'est en cause** exactement quand aucun changement isolé n'améliore. -/
theorem cause_nulle_ssi (h : Hab) :
    (∀ x, cause appl score h x = 0) ↔ ∀ x, score (appl h x) ≤ score h := by
  unfold cause
  constructor
  · intro hx x; have := hx x; omega
  · intro hx x; have := hx x; omega

/-- **Viser la cause** : si l'estimation se trompe d'au plus `ε`, changer ce qui semble le plus en
cause donne le meilleur gain possible en un changement, à `2 ε` près. -/
theorem viser_la_cause (h : Hab) (est : Chg → Nat) (ε : Nat) (c : Chg)
    (he : ∀ x, est x ≤ cause appl score h x + ε ∧ cause appl score h x ≤ est x + ε)
    (hc : ∀ x, est x ≤ est c) (x : Chg) :
    score (appl h x) ≤ max (score h) (score (appl h c)) + 2 * ε := by
  have h1 := (he x).2
  have h2 := (he c).1
  have h3 := hc x
  unfold cause at h1 h2
  omega

/-- Un changement en cause de plus de `2 ε` n'est jamais manqué : celui qu'on choisit améliore. -/
theorem cause_trouvee (h : Hab) (est : Chg → Nat) (ε : Nat) (c x : Chg)
    (he : ∀ x, est x ≤ cause appl score h x + ε ∧ cause appl score h x ≤ est x + ε)
    (hc : ∀ x, est x ≤ est c) (hx : 2 * ε < cause appl score h x) :
    score h < score (appl h c) := by
  have h1 := (he x).2
  have h2 := (he c).1
  have h3 := hc x
  unfold cause at h1 h2 hx
  omega

end Cause

/-! ## Relire au lieu de rejouer -/

/-- Le monde, vu par l'équipe : `suite` est inconnue d'elle. La politique `d h` décide d'après la
situation et l'instant, avec les habitudes `h`. -/
structure Monde where
  Etat   : Type
  Act    : Type
  Hab    : Type
  depart : Etat
  suite  : Nat → Etat → Act → Etat
  d      : Hab → Nat → Etat → Act

variable (M : Monde)

/-- La partie jouée avec les habitudes `h`. -/
def partie (h : M.Hab) : Nat → M.Etat
  | 0     => M.depart
  | t + 1 => M.suite t (partie h t) (M.d h t (partie h t))

/-- **Jusqu'au premier écart, rien ne change.** Si, en relisant les `n` premiers tours de la partie
jouée avec `h`, les habitudes `k` auraient décidé de même, les deux parties sont les mêmes. -/
theorem relecture_au_premier_ecart (h k : M.Hab) (n : Nat)
    (hd : ∀ t, t < n → M.d k t (partie M h t) = M.d h t (partie M h t)) :
    ∀ t, t ≤ n → partie M k t = partie M h t := by
  intro t
  induction t with
  | zero => intro _; rfl
  | succ t ih =>
    intro ht
    have e := ih (by omega)
    show M.suite t (partie M k t) (M.d k t (partie M k t)) = _
    rw [e, hd t (by omega)]
    rfl

/-- **Relecture.** Si aucune décision de la partie passée n'aurait changé, le score ne change pas :
l'habitude n'est en cause dans rien. Il n'a fallu que la partie passée et sa propre façon de
décider, pas la fonction `suite`. -/
theorem relecture (h k : M.Hab) (T : Nat) (score : (Nat → M.Etat) → Nat)
    (hs : ∀ f g : Nat → M.Etat, (∀ t, t ≤ T → f t = g t) → score f = score g)
    (hd : ∀ t, t < T → M.d k t (partie M h t) = M.d h t (partie M h t)) :
    score (partie M k) = score (partie M h) :=
  hs _ _ (relecture_au_premier_ecart M h k T hd)

/-- Autrement dit : **sans écart, pas d'amélioration possible**. Un changement qui améliore a
forcément modifié une décision, et la relecture le garde. -/
theorem relecture_ne_perd_rien (h k : M.Hab) (T : Nat) (score : (Nat → M.Etat) → Nat)
    (hs : ∀ f g : Nat → M.Etat, (∀ t, t ≤ T → f t = g t) → score f = score g)
    (hm : score (partie M h) < score (partie M k)) :
    ∃ t, t < T ∧ M.d k t (partie M h t) ≠ M.d h t (partie M h t) := by
  apply Classical.byContradiction
  intro hn
  have := relecture M h k T score hs fun t ht =>
    Classical.byContradiction fun hne => hn ⟨t, ht, hne⟩
  omega

end Causale
end AMAS
