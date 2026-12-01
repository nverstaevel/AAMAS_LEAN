import AMAS.Progres

/-!
# Feux coopératifs sur un réseau urbain (boulevards de Toulouse)

Chaque carrefour est un agent qui choisit sa phase de feux en ne voyant que
ses files d'attente (et celles de ses voisins). La criticité d'une voie
d'approche est son **attente** : le nombre de décisions écoulées depuis son
dernier vert alors que des véhicules y attendent.

Résultats :

* **T1** (`phase_sure`, `phase_maximale`, `plus_critique_au_vert`) : la phase
  construite à partir de la voie la plus critique ne met jamais au vert deux
  mouvements incompatibles, ne gaspille aucun vert, et sert la voie la plus
  critique.
* **T2** (`conservation`, `capacite_respectee`) : aucun véhicule n'est créé ni
  perdu dans le réseau, et aucune voie ne dépasse sa capacité (pas de
  véhicule engagé sur une voie pleine : pas de blocage du carrefour).
* **T3** (`criticite_bornee`, `absence_famine`) : si l'on sert à chaque
  décision la voie la plus critique, l'attente de toute voie reste
  strictement inférieure au nombre de voies. Contrairement aux résultats de
  terminaison (le système ne s'arrête jamais), la règle d'aide au plus
  critique *borne* la criticité en régime permanent.
* **T4** (`saturation_sans_competence`) : si la demande d'un groupe de
  mouvements conflictuels dépasse la capacité du carrefour, aucun partage du
  temps de vert n'est coopératif, donc aucune criticité n'est compétente.
  Instance directe de `sans_etat_cooperatif`.
-/

namespace AMAS
namespace Feux

/-! ## Outils : comptage -/

/-- Nombre d'éléments de la liste qui vérifient `p`. -/
def compte {α : Type} : List α → (α → Bool) → Nat
  | [],     _ => 0
  | b :: l, p => (if p b then 1 else 0) + compte l p

theorem compte_le_length {α : Type} (l : List α) (p : α → Bool) :
    compte l p ≤ l.length := by
  induction l with
  | nil => simp [compte]
  | cons b l ih =>
    simp only [compte, List.length_cons]
    split <;> omega

theorem compte_mono {α : Type} (l : List α) (p q : α → Bool)
    (h : ∀ b, p b = true → q b = true) : compte l p ≤ compte l q := by
  induction l with
  | nil => simp [compte]
  | cons b l ih =>
    simp only [compte]
    have hb := h b
    cases hp : p b <;> cases hq : q b
    · simp only [Bool.false_eq_true, ite_false]; omega
    · simp only [Bool.false_eq_true, ite_false, ite_true]; omega
    · exact absurd (hb hp) (by simp [hq])
    · simp only [ite_true]; omega

/-- Un élément de `l` qui vérifie `q` mais pas `p`, avec `p ⊆ q`, fait
baisser strictement le compte. -/
theorem compte_lt {α : Type} (l : List α) (p q : α → Bool)
    (h : ∀ b, p b = true → q b = true) (a : α) (ha : a ∈ l)
    (hpa : p a = false) (hqa : q a = true) : compte l p + 1 ≤ compte l q := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [compte]
    have hm := compte_mono l p q h
    have hb := h b
    cases ha with
    | head => simp only [hpa, hqa, Bool.false_eq_true, ite_false, ite_true]; omega
    | tail _ ha' =>
      have := ih ha'
      cases hp : p b <;> cases hq : q b
      · simp only [Bool.false_eq_true, ite_false]; omega
      · simp only [Bool.false_eq_true, ite_false, ite_true]; omega
      · exact absurd (hb hp) (by simp [hq])
      · simp only [ite_true]; omega

theorem compte_pos {α : Type} (l : List α) (p : α → Bool) (a : α) (ha : a ∈ l)
    (hpa : p a = true) : 1 ≤ compte l p := by
  have := compte_lt l (fun _ => false) p (fun _ h => by cases h) a ha rfl hpa
  omega

theorem compte_zero {α : Type} (l : List α) (p : α → Bool)
    (h : ∀ b ∈ l, p b = false) : compte l p = 0 := by
  induction l with
  | nil => rfl
  | cons c l ih =>
    simp only [compte, h c (List.mem_cons_self ..), Bool.false_eq_true, ite_false,
      Nat.zero_add]
    exact ih (fun b hb => h b (List.mem_cons_of_mem _ hb))

/-! ## T1 : phases sûres -/

/-- Un carrefour : ses mouvements (voies d'approche) et leurs conflits. -/
structure Carrefour where
  Voie    : Type
  conflit : Voie → Voie → Bool
  irrefl  : ∀ v, conflit v v = false
  symm    : ∀ u v, conflit u v = conflit v u
  voies   : List Voie
  complet : ∀ v, v ∈ voies

variable (K : Carrefour)

/-- Une phase (liste des mouvements au vert) est sûre si elle ne contient
aucune paire de mouvements incompatibles. -/
def Sure (G : List K.Voie) : Prop :=
  ∀ u ∈ G, ∀ v ∈ G, K.conflit u v = false

/-- Construction gloutonne d'une phase : on parcourt les voies par priorité
et on ajoute chaque voie compatible avec celles déjà au vert. -/
def completer : List K.Voie → List K.Voie → List K.Voie
  | acc, []     => acc
  | acc, v :: r =>
    if acc.all (fun u => !K.conflit u v) then completer (v :: acc) r
    else completer acc r

/-- Phase de l'AMAS : la voie la plus critique `a` d'abord, puis toutes les
voies compatibles. -/
def phase (a : K.Voie) : List K.Voie := completer K [a] K.voies

theorem completer_mem (acc l : List K.Voie) (a : K.Voie) (ha : a ∈ acc) :
    a ∈ completer K acc l := by
  induction l generalizing acc with
  | nil => exact ha
  | cons v r ih =>
    simp only [completer]
    split
    · exact ih _ (List.mem_cons_of_mem _ ha)
    · exact ih _ ha

theorem completer_sure (acc l : List K.Voie) (h : Sure K acc) :
    Sure K (completer K acc l) := by
  induction l generalizing acc with
  | nil => exact h
  | cons v r ih =>
    simp only [completer]
    split
    · rename_i hall
      apply ih
      have hv : ∀ u ∈ acc, K.conflit u v = false := by
        intro u hu
        have := List.all_eq_true.mp hall u hu
        simpa using this
      intro x hx y hy
      cases hx with
      | head =>
        cases hy with
        | head => exact K.irrefl _
        | tail _ hy => rw [K.symm]; exact hv y hy
      | tail _ hx =>
        cases hy with
        | head => exact hv x hx
        | tail _ hy => exact h x hx y hy
    · exact ih _ h

/-- Maximalité : toute voie examinée est au vert ou en conflit avec une voie
au vert. Aucun vert n'est gaspillé. -/
theorem completer_maximal (acc l : List K.Voie) :
    ∀ v ∈ l, v ∈ completer K acc l ∨
      ∃ u ∈ completer K acc l, K.conflit u v = true := by
  induction l generalizing acc with
  | nil => intro v hv; cases hv
  | cons w r ih =>
    intro v hv
    simp only [completer]
    split
    · rename_i hall
      cases hv with
      | head => exact Or.inl (completer_mem K _ r _ (List.mem_cons_self ..))
      | tail _ hv => exact ih _ v hv
    · rename_i hall
      cases hv with
      | head =>
        right
        have : ∃ u ∈ acc, ¬ ((!K.conflit u w) = true) := by
          apply Classical.byContradiction
          intro hn
          apply hall
          apply List.all_eq_true.mpr
          intro u hu
          exact Classical.byContradiction fun hc => hn ⟨u, hu, hc⟩
        obtain ⟨u, hu, hc⟩ := this
        exact ⟨u, completer_mem K acc r u hu, by simpa using hc⟩
      | tail _ hv => exact ih _ v hv

/-- **T1 (sûreté)** : la phase de l'AMAS ne met jamais au vert deux
mouvements incompatibles. -/
theorem phase_sure (a : K.Voie) : Sure K (phase K a) := by
  apply completer_sure
  intro u hu v hv
  cases hu with
  | head => cases hv with
    | head => exact K.irrefl _
    | tail _ h => cases h
  | tail _ h => cases h

/-- **T1 (priorité)** : la voie la plus critique est au vert. -/
theorem plus_critique_au_vert (a : K.Voie) : a ∈ phase K a :=
  completer_mem K _ _ _ (List.mem_singleton.mpr rfl)

/-- **T1 (maximalité)** : toute voie rouge est en conflit avec une voie
verte. -/
theorem phase_maximale (a v : K.Voie) :
    v ∈ phase K a ∨ ∃ u ∈ phase K a, K.conflit u v = true :=
  completer_maximal K _ _ v (K.complet v)

/-! ## T3 : attente bornée (criticité bornée en régime permanent)

Résultat générique, valable pour tout ensemble fini d'agents : à chaque
décision, l'agent le plus critique est servi (criticité ramenée à 0) et tout
autre agent gagne au plus 1. Alors aucune criticité n'atteint jamais le
nombre d'agents. -/

section Bornee

variable {α : Type} (agents : List α)

/-- Un pas de service : l'agent `a`, le plus critique, est servi ; les autres
attendent au plus une décision de plus (ou sont servis aussi, s'ils sont
compatibles, ou se vident). -/
def Service (w w' : α → Nat) : Prop :=
  ∃ a ∈ agents, (∀ b ∈ agents, w b ≤ w a) ∧ w' a = 0 ∧ ∀ b, w' b ≤ w b + 1

/-- Invariant de comptage : au plus `n - t` agents ont une attente `≥ t`. -/
def InvAttente (w : α → Nat) : Prop :=
  ∀ t, t ≤ agents.length → compte agents (fun b => decide (t ≤ w b)) + t ≤ agents.length

theorem inv_initial : InvAttente agents (fun _ => 0) := by
  intro t ht
  cases t with
  | zero => simpa using compte_le_length agents _
  | succ t =>
    have : compte agents (fun b => decide (t + 1 ≤ (fun _ => 0) b)) = 0 :=
      compte_zero agents _ (fun b _ => by simp)
    omega

theorem inv_service (w w' : α → Nat) (h : Service agents w w')
    (hinv : InvAttente agents w) : InvAttente agents w' := by
  obtain ⟨a, ha, hmax, ha0, hb⟩ := h
  intro t ht
  cases t with
  | zero => simpa using compte_le_length agents _
  | succ t =>
    have hsub : ∀ b, decide (t + 1 ≤ w' b) = true → decide (t ≤ w b) = true := by
      intro b hb'
      have := hb b
      simp at hb' ⊢
      omega
    have hit := hinv t (by omega)
    by_cases hwa : t ≤ w a
    · have := compte_lt agents _ _ hsub a ha (by simp [ha0]) (by simp [hwa])
      omega
    · -- personne n'attend `t` : personne n'attendra `t + 1`
      have hnul : compte agents (fun b => decide (t + 1 ≤ w' b)) = 0 := by
        have hnone : ∀ b ∈ agents, decide (t + 1 ≤ w' b) = false := by
          intro b hbm
          have := hmax b hbm
          have := hb b
          simp
          omega
        exact compte_zero agents _ hnone
      omega

/-- **Criticité bornée** : le long de toute exécution qui sert à chaque pas
l'agent le plus critique, en partant d'attentes nulles, toute attente reste
strictement inférieure au nombre d'agents. -/
theorem criticite_bornee (f : Nat → α → Nat) (h0 : f 0 = fun _ => 0)
    (hf : ∀ k, Service agents (f k) (f (k + 1))) :
    ∀ k, ∀ b ∈ agents, f k b < agents.length := by
  have hinv : ∀ k, InvAttente agents (f k) := by
    intro k
    induction k with
    | zero => rw [h0]; exact inv_initial agents
    | succ k ih => exact inv_service agents _ _ (hf k) ih
  intro k b hb
  apply Classical.byContradiction
  intro hn
  have h1 := compte_pos agents (fun c => decide (agents.length ≤ f k c)) b hb
    (by simp; omega)
  have := hinv k agents.length (Nat.le_refl _)
  omega

end Bornee

/-- Un pas de feux de l'AMAS sur le carrefour `K` : la voie `a` la plus
critique est choisie, la phase `phase K a` passe au vert ; les voies vertes
remettent leur attente à 0, les autres attendent une décision de plus (ou
tombent à 0 si elles sont vides). -/
def PasFeux (w w' : K.Voie → Nat) : Prop :=
  ∃ a, (∀ b, w b ≤ w a) ∧
    (∀ b ∈ phase K a, w' b = 0) ∧ (∀ b, w' b ≤ w b + 1)

/-- **T3 (absence de famine)** : avec la règle de l'AMAS, aucune voie
n'attend `n` décisions sans passer au vert, où `n` est le nombre de voies
du carrefour. Hypothèse : la sortie des voies servies n'est pas bloquée. -/
theorem absence_famine (f : Nat → K.Voie → Nat) (h0 : f 0 = fun _ => 0)
    (hf : ∀ k, PasFeux K (f k) (f (k + 1))) :
    ∀ k b, f k b < K.voies.length := by
  intro k b
  apply criticite_bornee K.voies f h0 _ k b (K.complet b)
  intro k
  obtain ⟨a, hmax, hvert, hb⟩ := hf k
  exact ⟨a, K.complet a, fun b _ => hmax b, hvert a (plus_critique_au_vert K a), hb⟩

/-! ## T2 : conservation des véhicules et capacités -/

/-- Un réseau de voies : chaque voie a une capacité et, pour chaque
véhicule, une voie aval (`none` : sortie du réseau). -/
structure Reseau where
  Voie     : Type
  decV     : DecidableEq Voie
  capacite : Voie → Nat
  voies    : List Voie
  nodup    : voies.Nodup
  complet  : ∀ v, v ∈ voies

variable (R : Reseau)

instance : DecidableEq R.Voie := R.decV

/-- État du réseau : la file de chaque voie, et les compteurs d'entrées et
de sorties. -/
structure EtatR where
  q       : R.Voie → Nat
  entrees : Nat
  sorties : Nat

/-- Remplacer la file de la voie `i`. -/
def fixe (q : R.Voie → Nat) (i : R.Voie) (n : Nat) : R.Voie → Nat :=
  fun v => if v = i then n else q v

/-- Mouvements élémentaires d'un pas de simulation. Un véhicule ne s'engage
que si la voie aval a de la place. -/
inductive Mouv : EtatR R → EtatR R → Prop
  | arrivee (s : EtatR R) (i : R.Voie) (h : s.q i < R.capacite i) :
      Mouv s ⟨fixe R s.q i (s.q i + 1), s.entrees + 1, s.sorties⟩
  | transfert (s : EtatR R) (i j : R.Voie) (hij : i ≠ j) (hi : 0 < s.q i)
      (hj : s.q j < R.capacite j) :
      Mouv s ⟨fixe R (fixe R s.q i (s.q i - 1)) j (s.q j + 1), s.entrees, s.sorties⟩
  | sortie (s : EtatR R) (i : R.Voie) (hi : 0 < s.q i) :
      Mouv s ⟨fixe R s.q i (s.q i - 1), s.entrees, s.sorties + 1⟩

/-- Suite de mouvements. -/
inductive Suite : EtatR R → EtatR R → Prop
  | refl (s : EtatR R) : Suite s s
  | pas {s t u : EtatR R} : Mouv R s t → Suite t u → Suite s u

theorem somme_fixe (l : List R.Voie) (hl : l.Nodup) (q : R.Voie → Nat)
    (i : R.Voie) (hi : i ∈ l) (n : Nat) :
    somme l (fixe R q i n) + q i = somme l q + n := by
  induction l with
  | nil => cases hi
  | cons b l ih =>
    simp only [somme, fixe]
    have hnd := List.nodup_cons.mp hl
    by_cases hbi : b = i
    · subst hbi
      have hrest : somme l (fixe R q b n) = somme l q := by
        have hnot := hnd.1
        clear ih hl hi hnd
        induction l with
        | nil => rfl
        | cons c l ih2 =>
          simp only [somme, fixe] at *
          have hcb : c ≠ b := fun h => hnot (h ▸ List.mem_cons_self ..)
          simp only [hcb, ite_false]
          rw [ih2 (fun h => hnot (List.mem_cons_of_mem _ h))]
      simp only [ite_true]
      have : somme l (fun v => if v = b then n else q v) = somme l q := hrest
      omega
    · have hi' : i ∈ l := by
        cases hi with
        | head => exact absurd rfl hbi
        | tail _ h => exact h
      have := ih hnd.2 hi'
      simp only [hbi, ite_false]
      try simp only [fixe] at this
      omega

/-- Nombre de véhicules présents dans le réseau. -/
def presents (s : EtatR R) : Nat := somme R.voies s.q

theorem mouv_conservation (s t : EtatR R) (h : Mouv R s t) :
    presents R t + t.sorties + s.entrees = presents R s + s.sorties + t.entrees := by
  cases h with
  | arrivee i hcap =>
    have := somme_fixe R R.voies R.nodup s.q i (R.complet i) (s.q i + 1)
    simp only [presents]
    omega
  | transfert i j hij hi hj =>
    have h1 := somme_fixe R R.voies R.nodup s.q i (R.complet i) (s.q i - 1)
    have h2 := somme_fixe R R.voies R.nodup (fixe R s.q i (s.q i - 1)) j (R.complet j)
      (s.q j + 1)
    have hj' : fixe R s.q i (s.q i - 1) j = s.q j := by
      simp [fixe, Ne.symm hij]
    rw [hj'] at h2
    simp only [presents]
    omega
  | sortie i hi =>
    have := somme_fixe R R.voies R.nodup s.q i (R.complet i) (s.q i - 1)
    simp only [presents]
    omega

/-- **T2 (conservation)** : véhicules présents + sortis − entrés est constant :
aucun véhicule n'est créé ni perdu. -/
theorem conservation (s t : EtatR R) (h : Suite R s t) :
    presents R t + t.sorties + s.entrees = presents R s + s.sorties + t.entrees := by
  induction h with
  | refl => rfl
  | pas hm _ ih =>
    have := mouv_conservation R _ _ hm
    omega

/-- **T2 (capacités)** : aucune voie ne dépasse sa capacité. -/
theorem capacite_respectee (s t : EtatR R) (h : Suite R s t)
    (hs : ∀ v, s.q v ≤ R.capacite v) : ∀ v, t.q v ≤ R.capacite v := by
  induction h with
  | refl => exact hs
  | pas hm _ ih =>
    apply ih
    cases hm with
    | arrivee i hcap =>
      intro v; simp only [fixe]; split
      · subst_vars; omega
      · exact hs v
    | transfert i j _ _ hj =>
      intro v; simp only [fixe]; split
      · subst_vars; omega
      · split
        · have := hs v; subst_vars; omega
        · exact hs v
    | sortie i _ =>
      intro v; simp only [fixe]; split
      · have := hs v; subst_vars; omega
      · exact hs v

/-! ## T4 : saturation irréductible

Plan de feux sur un cycle de `T` décisions : chaque mouvement `a` reçoit
`g a` décisions de vert. Un groupe `G` de mouvements deux à deux
conflictuels se partage le cycle. Un mouvement est satisfait si son vert
écoule sa demande : `d a ≤ debit * g a`. -/

/-- Données d'un carrefour chargé. -/
structure Charge where
  Voie    : Type
  voies   : List Voie
  complet : ∀ v, v ∈ voies
  groupe  : List Voie       -- mouvements deux à deux conflictuels
  cycle   : Nat             -- T
  debit   : Nat             -- véhicules écoulés par décision de vert
  demande : Voie → Nat      -- véhicules arrivant par cycle

variable (C : Charge)

/-- Un partage du temps de vert est réalisable et satisfait toutes les
demandes. -/
def Satisfait (g : C.Voie → Nat) (a : C.Voie) : Prop :=
  somme C.groupe g ≤ C.cycle ∧ C.demande a ≤ C.debit * g a

open Classical in
noncomputable def critC (g : C.Voie → Nat) (a : C.Voie) : Nat :=
  if Satisfait C g a then 0 else C.demande a + 1

def envFeux : Environnement where
  Fonction := Unit
  adequat  := fun _ => True

/-- Le partage du temps de vert comme dynamique du cadre général : chaque
mouvement ajuste son temps de vert, en aidant le plus critique. -/
noncomputable def dynC : Dynamique envFeux where
  Agent       := C.Voie
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun g a _ => Satisfait C g a
  fonction    := fun _ => ()
  pas         := fun x y => ∃ a, critC C y a < critC C x a ∧
                   ∀ b, critC C y b ≤ critC C x b ∨ critC C y b < critC C x a

theorem critC_zero (x : C.Voie → Nat) (a : C.Voie) :
    critC C x a = 0 ↔ AgentCooperatif ((dynC C).config x) a := by
  constructor
  · intro h s hs
    obtain ⟨_, hn⟩ := hs
    by_cases hc : Satisfait C x a
    · rcases hn with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 hc
    · unfold critC at h
      simp only [hc, ite_false] at h
      omega
  · intro h
    have hc : Satisfait C x a :=
      Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
    unfold critC
    simp [hc]

noncomputable def critFeux : Dynamique.Criticite (dynC C) where
  cr           := critC C
  agents       := C.voies
  complet      := C.complet
  nul_ssi_coop := critC_zero C

/-- Le réajustement des temps de vert par aide au plus critique termine. -/
theorem partage_terminaison : ¬ (dynC C).ExecutionInfinie :=
  Dynamique.terminaison _ ((critFeux C).potentiel_decroit (fun _ _ h => h))

theorem somme_mul (l : List C.Voie) (k : Nat) (g : C.Voie → Nat) :
    somme l (fun v => k * g v) = k * somme l g := by
  induction l with
  | nil => simp [somme]
  | cons b l ih => simp only [somme, ih, Nat.mul_add]

theorem somme_le (l : List C.Voie) (f g : C.Voie → Nat)
    (h : ∀ v ∈ l, f v ≤ g v) : somme l f ≤ somme l g := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme]
    have := h b (List.mem_cons_self ..)
    have := ih (fun v hv => h v (List.mem_cons_of_mem _ hv))
    omega

/-- Si la demande du groupe conflictuel dépasse ce que le carrefour peut
écouler en un cycle, aucun partage du vert n'est coopératif. -/
theorem saturation_jamais_cooperatif
    (hsat : C.debit * C.cycle < somme C.groupe C.demande) (g : C.Voie → Nat) :
    ¬ MilieuInterieurCooperatif ((dynC C).config g) := by
  intro hcoop
  have hs : ∀ a, Satisfait C g a := fun a =>
    Classical.byContradiction fun hn => hcoop a () ⟨trivial, Or.inr (Or.inr hn)⟩
  have hd : somme C.groupe C.demande ≤ somme C.groupe (fun v => C.debit * g v) :=
    somme_le C _ _ _ (fun v _ => (hs v).2)
  rw [somme_mul] at hd
  have hne : C.groupe ≠ [] := by
    intro h; rw [h] at hsat; simp [somme] at hsat
  obtain ⟨a, _⟩ := List.exists_mem_of_ne_nil _ hne
  have hT : C.debit * somme C.groupe g ≤ C.debit * C.cycle :=
    Nat.mul_le_mul_left C.debit (hs a).1
  omega

/-- **T4** : en saturation, aucune criticité n'est compétente, quel que soit
le voisinage. Seul un changement de structure (capacité, report de demande,
itinéraire alternatif) peut aider. -/
theorem saturation_sans_competence
    (hsat : C.debit * C.cycle < somme C.groupe C.demande)
    (voisin : C.Voie → C.Voie → Prop) :
    ¬ (critFeux C).Competence voisin :=
  (critFeux C).sans_etat_cooperatif voisin (fun _ => (0 : Nat))
    (saturation_jamais_cooperatif C hsat)

/-- Exemple : deux mouvements conflictuels (Bool), 3 véhicules par cycle
chacun, cycle de 2 décisions, débit 2 par décision : 6 > 4. -/
def chargeExemple : Charge where
  Voie    := Bool
  voies   := [false, true]
  complet := fun v => by cases v <;> simp
  groupe  := [false, true]
  cycle   := 2
  debit   := 2
  demande := fun _ => 3

theorem exemple_sature (voisin) :
    ¬ (critFeux chargeExemple).Competence voisin :=
  saturation_sans_competence chargeExemple (by decide) voisin

end Feux
end AMAS
