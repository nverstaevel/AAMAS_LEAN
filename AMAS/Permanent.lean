import AMAS.Bornitude

/-! # Régime permanent : coopératif à une tolérance près

Un système qui ne s'arrête jamais (patrouille, feux, entrepôt, secours) n'atteint
pas de milieu coopératif au sens strict : de nouvelles attentes apparaissent sans
cesse. La bonne notion est la **coopération à tolérance** : un agent est en SNC
quand sa criticité dépasse un seuil `B`. Le système est alors adéquat en permanence
si aucune criticité ne dépasse `B`.

* `systemeDe` : le système dont les agents ont chacun un critère, plus un
  observateur qui perçoit le jugement de l'environnement ;
* `mic_ssi`, `adequat_ssi`, `systemeDe_couple` : il est coopératif, et adéquat,
  exactement quand tous les critères sont remplis ; il est couplé ;
* `regime_cooperatif` : si l'agent le plus critique est servi en au plus `D` pas, le
  système est coopératif à tolérance `n × D` à toutes les décisions. -/

namespace AMAS
namespace Permanent

/-- L'environnement juge si tous les critères sont remplis. -/
def envC : Environnement where
  Fonction := Prop
  adequat  := fun p => p

/-- Le système dont l'agent `a` a pour critère `ok a`. L'agent `none` est
l'observateur : il perçoit le jugement de l'environnement. -/
def systemeDe {α : Type} (ok : α → Prop) : Systeme envC where
  Agent       := Option α
  Signal      := Unit
  percoit     := fun _ _ => True
  comprend    := fun _ _ => True
  conclut     := fun _ _ => True
  actionUtile := fun a _ => match a with
    | some a => ok a
    | none   => ∀ b, ok b
  fonction    := ∀ b, ok b

theorem mic_ssi {α : Type} (ok : α → Prop) :
    MilieuInterieurCooperatif (systemeDe ok) ↔ ∀ a, ok a := by
  constructor
  · intro h a
    exact Classical.byContradiction fun hn =>
      h (some a) () ⟨trivial, Or.inr (Or.inr hn)⟩
  · intro h a s hs
    rcases hs.2 with h1 | h1 | h1
    · exact h1 trivial
    · exact h1 trivial
    · cases a with
      | none => exact h1 h
      | some a => exact h1 (h a)

theorem systemeDe_couple {α : Type} (ok : α → Prop) : Couple (systemeDe ok) :=
  ⟨(none : Option α), (), trivial, Iff.rfl⟩

theorem adequat_ssi {α : Type} (ok : α → Prop) :
    FonctionnellementAdequat (systemeDe ok) ↔ MilieuInterieurCooperatif (systemeDe ok) :=
  (mic_ssi ok).symm

/-- **Régime permanent coopératif** : si, entre deux décisions, l'agent le plus
critique est servi et les autres gagnent au plus `D`, le système est coopératif à
tolérance `n × D` à chaque décision. -/
theorem regime_cooperatif {α : Type} (agents : List α) (hc : ∀ a, a ∈ agents)
    (D : Nat) (hD : 0 < D) (w : Nat → α → Nat) (h0 : w 0 = fun _ => 0)
    (hs : ∀ k, Bornitude.ServiceDelai agents D (w k) (w (k + 1))) (k : Nat) :
    MilieuInterieurCooperatif (systemeDe (fun a => w k a < agents.length * D)) ∧
    FonctionnellementAdequat (systemeDe (fun a => w k a < agents.length * D)) := by
  have h := Bornitude.criticite_bornee_delai agents D hD w h0 hs k
  have hm := (mic_ssi (fun a => w k a < agents.length * D)).mpr (fun a => h a (hc a))
  exact ⟨hm, (adequat_ssi _).mpr hm⟩

end Permanent
end AMAS
