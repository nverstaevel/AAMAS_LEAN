import AMAS.Ignorance
import AMAS.Symbiose
import AMAS.Fourmis

/-! # Partager une ressource limitée

Des agents se partagent `total` unités d'une ressource ; l'agent `a` en a besoin de
`besoin a`. C'est la structure commune à cinq applications : places de charge,
places d'évacuation, temps de vert, temps des robots, matière recyclée.

Contrairement à une dynamique dont les pas seraient *définis* par la règle de
criticité, on part ici d'un **protocole local** et on démontre qu'il la respecte :

* un agent en manque prend une unité libre, s'il en reste ;
* sinon, un agent qui a plus que son besoin lui en cède une.

Criticité d'un agent : ce qui lui manque. Résultats :

* `partage_aide` : le protocole respecte la règle d'aide à un agent critique ;
* `partage_converge` : si la somme des besoins tient dans `total`, tous les besoins
  sont satisfaits en restant sous `total` ;
* `partage_sans_competence` : sinon, aucun état coopératif n'existe, et aucune
  criticité n'est compétente. -/

namespace AMAS
namespace Partage

/-- Une ressource à partager. -/
structure Ressource where
  Agent   : Type
  dec     : DecidableEq Agent
  agents  : List Agent
  nodup   : agents.Nodup
  complet : ∀ a, a ∈ agents
  besoin  : Agent → Nat
  total   : Nat

variable (R : Ressource)

instance : DecidableEq R.Agent := R.dec

/-- L'agent `a` reçoit `n` unités, les autres ne changent pas. -/
def donne (g : R.Agent → Nat) (a : R.Agent) (n : Nat) : R.Agent → Nat :=
  fun b => if b = a then n else g b

theorem donne_eq (g : R.Agent → Nat) (a : R.Agent) (n : Nat) : donne R g a n a = n := by
  simp [donne]

theorem donne_ne (g : R.Agent → Nat) (a b : R.Agent) (n : Nat) (h : b ≠ a) :
    donne R g a n b = g b := by
  simp [donne, h]

theorem somme_donne (g : R.Agent → Nat) (a : R.Agent) (n : Nat) :
    somme R.agents (donne R g a n) + g a = somme R.agents g + n := by
  have := Fourmis.somme_un R.agents R.nodup g (donne R g a n) a (R.complet a)
    (fun b hb => donne_ne R g a b n hb)
  rw [donne_eq] at this
  exact this

/-- Le protocole local : prendre une unité libre, ou en recevoir une d'un agent qui
a plus que son besoin. -/
inductive Transfert : (R.Agent → Nat) → (R.Agent → Nat) → Prop
  | libre (g : R.Agent → Nat) (a : R.Agent) (ha : g a < R.besoin a)
      (hl : somme R.agents g < R.total) : Transfert g (donne R g a (g a + 1))
  | cede (g : R.Agent → Nat) (a b : R.Agent) (ha : g a < R.besoin a)
      (hb : R.besoin b < g b) :
      Transfert g (donne R (donne R g b (g b - 1)) a (g a + 1))

/-- L'environnement juge le partage sur le manque total. -/
def envP : Environnement where
  Fonction := Prop
  adequat  := fun p => p

/-- Partage réussi : sous le total, et tous les besoins satisfaits. -/
def Reussi (g : R.Agent → Nat) : Prop :=
  somme R.agents g ≤ R.total ∧ ∀ a, R.besoin a ≤ g a

def dynP : Dynamique envP where
  Agent       := R.Agent
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun g a _ => somme R.agents g ≤ R.total ∧ R.besoin a ≤ g a
  fonction    := fun g => Reussi R g
  pas         := Transfert R

/-- Criticité : ce qui manque (plus 1 pour tous si le partage déborde). -/
def manque (g : R.Agent → Nat) (a : R.Agent) : Nat :=
  (R.besoin a - g a) + (if somme R.agents g ≤ R.total then 0 else 1)

def critP : Dynamique.Criticite (dynP R) where
  cr      := manque R
  agents  := R.agents
  complet := R.complet
  nul_ssi_coop := by
    intro g a
    constructor
    · intro h s hs
      have h' : manque R g a = 0 := h
      unfold manque at h'
      by_cases ht : somme R.agents g ≤ R.total
      · simp only [ht, ite_true] at h'
        rcases hs.2 with h1 | h1 | h1
        · exact h1 trivial
        · exact h1 trivial
        · exact h1 ⟨ht, by omega⟩
      · simp only [ht, ite_false] at h'
        omega
    · intro h
      have hc : somme R.agents g ≤ R.total ∧ R.besoin a ≤ g a :=
        Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
      show manque R g a = 0
      unfold manque
      have h1 := hc.1
      have h2 := hc.2
      simp only [h1, ite_true]
      omega

/-- L'invariant : on ne distribue jamais plus que le total. -/
def Tient (g : (dynP R).Etat) : Prop := somme R.agents g ≤ R.total

/-- Au départ, rien n'est distribué. -/
theorem vide_tient : Tient R (fun _ => (0 : Nat)) := by
  have h : ∀ l : List R.Agent, somme l (fun _ => 0) = 0 := by
    intro l
    induction l with
    | nil => rfl
    | cons a l ih => simp only [somme, ih]
  show somme R.agents (fun _ => 0) ≤ R.total
  rw [h]
  exact Nat.zero_le _

theorem transfert_tient (g g' : R.Agent → Nat) (h : Transfert R g g')
    (hg : somme R.agents g ≤ R.total) : somme R.agents g' ≤ R.total := by
  cases h with
  | libre a ha hl =>
    have := somme_donne R g a (g a + 1)
    omega
  | cede a b ha hb =>
    have hab : a ≠ b := fun e => by subst e; omega
    have h1 := somme_donne R g b (g b - 1)
    have h2 := somme_donne R (donne R g b (g b - 1)) a (g a + 1)
    rw [donne_ne R g b a _ hab] at h2
    omega

theorem partage_conserve : (dynP R).Conserve (Tient R) :=
  fun g g' hg h => transfert_tient R g g' h hg

/-- **Le protocole respecte la règle** : l'agent aidé manque d'une unité de moins et
personne d'autre ne manque davantage. -/
theorem partage_aide : (critP R).AideOuApprend (Tient R) (fun _ => 0) 0 := by
  intro g g' hg h
  change R.Agent → Nat at g g'
  have hg' : somme R.agents g' ≤ R.total := transfert_tient R g g' h hg
  have hg0 : somme R.agents g ≤ R.total := hg
  refine Or.inl ⟨?_, Nat.le_refl _⟩
  show ∃ a, manque R g' a < manque R g a ∧
    ∀ b, manque R g' b ≤ manque R g b ∨ manque R g' b < manque R g a
  have e : ∀ c, manque R g c = R.besoin c - g c := fun c => by
    unfold manque; simp only [hg0, ite_true]; omega
  have e' : ∀ c, manque R g' c = R.besoin c - g' c := fun c => by
    unfold manque; simp only [hg', ite_true]; omega
  cases h with
  | libre a ha hl =>
    refine ⟨a, ?_, fun b => Or.inl ?_⟩
    · rw [e, e', donne_eq]; omega
    · rw [e, e']
      by_cases hb : b = a
      · subst hb; rw [donne_eq]; omega
      · rw [donne_ne R g a b _ hb]; exact Nat.le_refl _
  | cede a b ha hb =>
    refine ⟨a, ?_, fun c => Or.inl ?_⟩
    · rw [e, e', donne_eq]; omega
    · rw [e, e']
      by_cases hc : c = a
      · subst hc; rw [donne_eq]; omega
      · rw [donne_ne R _ a c _ hc]
        by_cases hcb : c = b
        · subst hcb; rw [donne_eq]; omega
        · rw [donne_ne R g b c _ hcb]; exact Nat.le_refl _

/-- **Progrès** : si les besoins tiennent dans le total, un agent en manque peut
toujours être aidé. -/
theorem partage_progres (hp : somme R.agents R.besoin ≤ R.total) (g : R.Agent → Nat)
    (hg : Tient R g) (hn : ¬ MilieuInterieurCooperatif ((dynP R).config g)) :
    ∃ g', (dynP R).pas g g' := by
  have hg0 : somme R.agents g ≤ R.total := hg
  have ha : ∃ a, g a < R.besoin a := by
    apply Classical.byContradiction
    intro h
    apply hn
    intro a s hs
    have : R.besoin a ≤ g a := Classical.byContradiction fun h' =>
      h ⟨a, Nat.lt_of_not_le h'⟩
    rcases hs.2 with h1 | h1 | h1
    · exact h1 trivial
    · exact h1 trivial
    · exact h1 ⟨hg0, this⟩
  obtain ⟨a, ha⟩ := ha
  by_cases hl : somme R.agents g < R.total
  · exact ⟨_, Transfert.libre g a ha hl⟩
  · by_cases hb : ∃ b, R.besoin b < g b
    · obtain ⟨b, hb⟩ := hb
      exact ⟨_, Transfert.cede g a b ha hb⟩
    · exfalso
      have := Symbiose.somme_lt R.agents g R.besoin
        (fun b => Nat.le_of_not_lt fun h => hb ⟨b, h⟩) a (R.complet a) ha
      omega

/-- **Convergence** : si les besoins tiennent dans le total, l'auto-organisation
atteint un partage réussi, donc fonctionnellement adéquat. -/
theorem partage_converge (hp : somme R.agents R.besoin ≤ R.total)
    (g : (dynP R).Etat) (hg : Tient R g) :
    ∃ g', (dynP R).Atteint g g' ∧ Reussi R g' ∧
      FonctionnellementAdequat ((dynP R).config g') := by
  obtain ⟨g', h1, h2, h3⟩ := Dynamique.convergence_sous (Tient R) (partage_conserve R)
    (partage_progres R hp) _ ((critP R).ignorance_decroit _ _ 0 (partage_aide R)) g hg
  have hr : Reussi R g' := ⟨h2, fun a => (Classical.byContradiction fun hn =>
    h3 a () ⟨trivial, Or.inr (Or.inr fun h => hn h.2)⟩)⟩
  exact ⟨g', h1, hr, hr⟩

/-- **Terminaison** : aucune suite infinie de transferts, que les besoins tiennent
ou non. -/
theorem partage_termine (f : Nat → (dynP R).Etat) (h0 : Tient R (f 0)) :
    ¬ ∀ n, (dynP R).pas (f n) (f (n + 1)) :=
  (critP R).terminaison_ignorance (Tient R) (partage_conserve R) _ 0
    (partage_aide R) f h0

/-- Un agent au moins est nécessaire pour qu'il y ait un besoin. -/
theorem partage_jamais_cooperatif (hs : R.total < somme R.agents R.besoin)
    (g : (dynP R).Etat) : ¬ MilieuInterieurCooperatif ((dynP R).config g) := by
  intro hc
  have h : ∀ a, somme R.agents g ≤ R.total ∧ R.besoin a ≤ g a := fun a =>
    Classical.byContradiction fun hn => hc a () ⟨trivial, Or.inr (Or.inr hn)⟩
  have hne : R.agents ≠ [] := by
    intro h; rw [h] at hs; simp [somme] at hs
  obtain ⟨a, _⟩ := List.exists_mem_of_ne_nil _ hne
  have h1 := Symbiose.somme_le R.agents R.besoin g (fun b _ => (h b).2)
  have h2 := (h a).1
  omega

/-- **Certificat** : si les besoins dépassent le total, aucune criticité n'est
compétente. Il faut plus de ressource, ou moins de besoins. -/
theorem partage_sans_competence (hs : R.total < somme R.agents R.besoin)
    (voisin : R.Agent → R.Agent → Prop) : ¬ (critP R).Competence voisin :=
  (critP R).sans_etat_cooperatif voisin (fun _ => (0 : Nat))
    (partage_jamais_cooperatif R hs)

end Partage
end AMAS
