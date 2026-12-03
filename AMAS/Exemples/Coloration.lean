import AMAS.AutoStabilisation

/-! # Exemple : des voisins de couleurs différentes

Chaque agent porte une couleur, et il est en situation non coopérative (conflit) si un voisin a la même.
Il se répare en prenant une couleur libre autour de lui. Une réparation seule est toujours correcte. Mais si
deux voisins changent ensemble, ils peuvent choisir la même couleur, et recommencer sans fin.

* `coloration_stabilise` : avec une élection entre agents dont les effets se croisent, le système est
  auto-stabilisant, même si tous les élus agissent à la fois et sans équité.
* `coloration_oscille` : sans élection, deux voisins peuvent osciller toujours. -/

namespace AMAS
namespace Coloration

open Dynamique

/-- Un graphe fini, des couleurs, et de quoi trouver une couleur libre autour d'un sommet. -/
structure Graphe where
  Sommet  : Type
  Couleur : Type
  sommets : List Sommet
  complet : ∀ s, s ∈ sommets
  adj     : Sommet → Sommet → Prop
  sym     : ∀ a b, adj a b → adj b a
  irr     : ∀ a, ¬ adj a a
  num     : Sommet → Nat
  num_inj : ∀ a b, num a = num b → a = b
  libre   : (Sommet → Couleur) → Sommet → Couleur
  libre_ok : ∀ x a b, adj a b → x b ≠ libre x a

variable (G : Graphe)

def envColoration : Environnement where
  Fonction := Unit
  adequat  := fun _ => True

/-- Aucun voisin n'a la même couleur. -/
def Bien (x : G.Sommet → G.Couleur) (a : G.Sommet) : Prop := ∀ b, G.adj a b → x b ≠ x a

/-- `voisin b c` : le bien-être de `b` dépend de la couleur de `c`. -/
def voisin (b c : G.Sommet) : Prop := b = c ∨ G.adj b c

/-- `a` est élu : il est en conflit, et le mieux numéroté des agents en conflit dont les effets
croisent les siens. -/
def Elu (x : G.Sommet → G.Couleur) (a : G.Sommet) : Prop :=
  ¬ Bien G x a ∧ ∀ c, ¬ Bien G x c → (∃ b, voisin G b a ∧ voisin G b c) →
    c = a ∨ G.num c < G.num a

open Classical in
/-- Le système : n'importe quels élus, au moins un, changent de couleur ensemble. -/
noncomputable def systeme : Dynamique envColoration where
  Agent       := G.Sommet
  Signal      := Unit
  Local       := G.Couleur
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => Bien G x a
  fonction    := fun _ => ()
  pas         := fun x y => ∃ acteurs : List G.Sommet, acteurs ≠ [] ∧
    (∀ a ∈ acteurs, Elu G x a) ∧ y = fun b => if b ∈ acteurs then G.libre x b else x b

theorem coop_ssi (x : G.Sommet → G.Couleur) (a : G.Sommet) :
    AgentCooperatif ((systeme G).config x) a ↔ Bien G x a := by
  constructor
  · intro h
    exact Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
  · rintro h s ⟨_, h1 | h1 | h1⟩
    · exact h1 trivial
    · exact h1 trivial
    · exact h1 h

open Classical in
noncomputable def crit : Criticite (systeme G) where
  cr := fun (x : G.Sommet → G.Couleur) (a : G.Sommet) => if Bien G x a then 0 else 1
  agents := G.sommets
  complet := G.complet
  nul_ssi_coop := by
    intro (x : G.Sommet → G.Couleur) (a : G.Sommet)
    rw [coop_ssi]
    show (if Bien G x a then 0 else 1) = 0 ↔ _
    by_cases h : Bien G x a <;> simp [h]

open Classical in
theorem cr_bien (x : G.Sommet → G.Couleur) (a : G.Sommet) (h : Bien G x a) :
    (crit G).cr x a = 0 := by
  show (if Bien G x a then 0 else 1) = 0
  simp [h]

open Classical in
theorem cr_mal (x : G.Sommet → G.Couleur) (a : G.Sommet) (h : ¬ Bien G x a) :
    (crit G).cr x a = 1 := by
  show (if Bien G x a then 0 else 1) = 1
  simp [h]

theorem locale : (crit G).Locale (voisin G) := by
  intro (x : G.Sommet → G.Couleur) (x' : G.Sommet → G.Couleur) (b : G.Sommet) h
  have hb : x b = x' b := h b (Or.inl rfl)
  have : Bien G x b ↔ Bien G x' b := by
    constructor
    · intro hx c hc
      have := hx c hc
      rw [h c (Or.inr hc), hb] at this
      exact this
    · intro hx c hc
      have := hx c hc
      rw [← h c (Or.inr hc), ← hb] at this
      exact this
  by_cases hx : Bien G x b
  · rw [cr_bien G x b hx, cr_bien G x' b (this.mp hx)]
  · rw [cr_mal G x b hx, cr_mal G x' b fun h => hx (this.mpr h)]

/-- Prendre une couleur libre règle son conflit et n'en crée aucun. -/
theorem seul_correct (x : G.Sommet → G.Couleur) (g : G.Sommet) (hg : ¬ Bien G x g) :
    (crit G).MouvementCoop x (maj (D := systeme G) x g (G.libre x g)) := by
  have hself : maj (D := systeme G) x g (G.libre x g) g = G.libre x g :=
    maj_self (D := systeme G) x g _
  have hne : ∀ b : G.Sommet, b ≠ g → maj (D := systeme G) x g (G.libre x g) b = x b :=
    fun b hb => maj_ne (D := systeme G) x g _ b hb
  have cr0 : ∀ b : G.Sommet, Bien G (maj (D := systeme G) x g (G.libre x g)) b →
      (crit G).cr (maj (D := systeme G) x g (G.libre x g)) b = 0 :=
    fun b hb => cr_bien G (maj (D := systeme G) x g (G.libre x g)) b hb
  have cr1 : ∀ b : G.Sommet, (crit G).cr (maj (D := systeme G) x g (G.libre x g)) b ≤ 1 := by
    intro b
    by_cases hb : Bien G (maj (D := systeme G) x g (G.libre x g)) b
    · rw [cr0 b hb]; exact Nat.zero_le _
    · exact Nat.le_of_eq (cr_mal G (maj (D := systeme G) x g (G.libre x g)) b hb)
  have hg1 : (crit G).cr x g = 1 := cr_mal G x g hg
  refine ⟨g, ?_, fun (b : G.Sommet) => Or.inl ?_⟩
  · rw [hg1, cr0 g]
    · exact Nat.zero_lt_one
    · intro c hc
      have hcg : c ≠ g := fun e => G.irr g (e ▸ hc)
      rw [hne c hcg, hself]
      exact G.libre_ok x g c hc
  · by_cases hb : Bien G x b
    · rw [cr0 b]
      · exact Nat.zero_le _
      · intro c hc
        by_cases hbg : b = g
        · exact absurd (hbg ▸ hb) hg
        · rw [hne b hbg]
          by_cases hcg : c = g
          · rw [hcg, hself]
            exact (G.libre_ok x g b (G.sym _ _ (hcg ▸ hc))).symm
          · rw [hne c hcg]; exact hb c hc
    · have hb1 : (crit G).cr x b = 1 := cr_mal G x b hb
      rw [hb1]; exact cr1 b

noncomputable def election : Election (crit G) where
  veut := fun x a => ¬ Bien G x a
  nouv := G.libre
  rang := fun _ a => G.num a
  inj  := fun _ a b h => G.num_inj a b h
  coop := seul_correct G
  vif  := by
    intro x hx
    apply Classical.byContradiction
    intro hn
    exact hx fun a => (coop_ssi G x a).mpr
      (Classical.byContradiction fun h => hn ⟨a, h⟩)

/-- **La coloration est auto-stabilisante.** Depuis n'importe quelles couleurs, toute exécution finit
sans aucun conflit et y reste, même si beaucoup d'agents changent à la fois et sans équité. -/
theorem coloration_stabilise (f : Nat → G.Sommet → G.Couleur)
    (hf : Vie (systeme G) (fun _ => False) f) :
    ∀ n, (crit G).reserve (f 0) ≤ n → ∀ a, Bien G (f n) a := by
  intro n hn a
  exact (coop_ssi G (f n) a).mp
    ((election G).stabilise (voisin G) (locale G) (fun _ _ => Iff.rfl) f hf n hn a)

/-! ## Sans élection -/

/-- Deux voisins, deux couleurs. Chacun prend la couleur que l'autre n'a pas, en même temps. -/
def ensemble (x : Bool → Bool) : Bool → Bool := fun a => !(x (!a))

/-- **Sans élection, l'oscillation.** Partis de la même couleur, les deux voisins changent ensemble
sans jamais se distinguer. -/
theorem coloration_oscille (n : Nat) :
    Nat.repeat ensemble n (fun _ => true) true = Nat.repeat ensemble n (fun _ => true) false := by
  have h : ∀ n, ∀ a b, Nat.repeat ensemble n (fun _ => true) a =
      Nat.repeat ensemble n (fun _ => true) b := by
    intro n
    induction n with
    | zero => intro _ _; rfl
    | succ n ih =>
      intro a b
      show (!(Nat.repeat ensemble n (fun _ => true) (!a))) =
        !(Nat.repeat ensemble n (fun _ => true) (!b))
      rw [ih (!a) (!b)]
  exact h n true false

end Coloration
end AMAS
