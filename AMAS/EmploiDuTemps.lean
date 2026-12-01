import AMAS.Progres

/-! # Emploi du temps

Un agent par cours. Chaque cours a un enseignant, un groupe d'étudiants et un
effectif ; il doit obtenir une **réservation** : un créneau et une salle.

Contraintes dures :
* une salle ne reçoit qu'un cours par créneau ;
* un enseignant, un groupe n'a qu'un cours par créneau ;
* la salle est assez grande pour l'effectif ;
* l'enseignant est disponible sur le créneau.

Les agents ne modifient l'emploi du temps que par **pas élémentaires** :
retirer une réservation, ou placer un cours sur une réservation compatible.
Une **cession** (un cours placé se déplace pour laisser sa place à un cours
plus critique) est une suite de tels pas.

Résultats :
* **E1** (`suite_coherente`) : partant d'un emploi du temps cohérent, toute
  suite de pas élémentaires, donc toute réparation de l'AMAS, cession comprise,
  reste cohérente : jamais de double réservation.
* **E2** (`edt_terminaison`) : les réparations coopératives (règle d'aide au
  plus critique) terminent. Instance directe de `potentiel_decroit`.
* **E3** (`cession_necessaire`) : un cours peut n'avoir aucun placement
  direct possible alors qu'une cession produit un emploi du temps complet.
* **E4** (`conflit_sans_competence`) : trois cours d'un même enseignant pour
  deux créneaux : aucun état coopératif, donc aucune criticité compétente.
  Instance directe de `sans_etat_cooperatif`.
-/

namespace AMAS
namespace EDT

/-- Une instance d'emploi du temps. Les enseignants et les groupes sont
identifiés par des entiers. -/
structure Instance where
  Cours    : Type
  Creneau  : Type
  Salle    : Type
  decC     : DecidableEq Cours
  ens      : Cours → Nat
  grp      : Cours → Nat
  effectif : Cours → Nat
  capacite : Salle → Nat
  dispo    : Nat → Creneau → Prop
  cours    : List Cours
  complet  : ∀ c, c ∈ cours

instance (I : Instance) : DecidableEq I.Cours := I.decC

variable (I : Instance)

/-- Une réservation : un créneau et une salle. -/
abbrev Resa := I.Creneau × I.Salle

/-- Un emploi du temps partiel : chaque cours a une réservation ou aucune. -/
abbrev Affect := I.Cours → Option (Resa I)

/-- Le cours `c` reçoit `v`, les autres ne changent pas. -/
def maj (a : Affect I) (c : I.Cours) (v : Option (Resa I)) : Affect I :=
  fun d => if d = c then v else a d

/-- Emploi du temps cohérent : toutes les contraintes dures sont respectées
par les cours placés. -/
def Coherent (a : Affect I) : Prop :=
  (∀ c r, a c = some r → I.effectif c ≤ I.capacite r.2 ∧ I.dispo (I.ens c) r.1) ∧
  (∀ c c', c ≠ c' → ∀ r r', a c = some r → a c' = some r' → r.1 = r'.1 →
    r.2 ≠ r'.2 ∧ I.ens c ≠ I.ens c' ∧ I.grp c ≠ I.grp c')

/-- La réservation `r` est compatible pour `c`, compte tenu des autres cours
déjà placés. -/
def Compatible (a : Affect I) (c : I.Cours) (r : Resa I) : Prop :=
  I.effectif c ≤ I.capacite r.2 ∧ I.dispo (I.ens c) r.1 ∧
  ∀ c', c' ≠ c → ∀ r', a c' = some r' → r'.1 = r.1 →
    r'.2 ≠ r.2 ∧ I.ens c' ≠ I.ens c ∧ I.grp c' ≠ I.grp c

/-! ## E1 : cohérence -/

theorem retirer_coherent (a : Affect I) (h : Coherent I a) (c : I.Cours) :
    Coherent I (maj I a c none) := by
  obtain ⟨h1, h2⟩ := h
  constructor
  · intro d r hd
    unfold maj at hd
    by_cases hdc : d = c
    · simp [hdc] at hd
    · simp only [hdc, ite_false] at hd
      exact h1 d r hd
  · intro d d' hne r r' hd hd' ht
    unfold maj at hd hd'
    by_cases hdc : d = c
    · simp [hdc] at hd
    · by_cases hdc' : d' = c
      · simp [hdc'] at hd'
      · simp only [hdc, ite_false] at hd
        simp only [hdc', ite_false] at hd'
        exact h2 d d' hne r r' hd hd' ht

theorem placer_coherent (a : Affect I) (h : Coherent I a) (c : I.Cours)
    (r : Resa I) (hc : Compatible I a c r) :
    Coherent I (maj I a c (some r)) := by
  obtain ⟨h1, h2⟩ := h
  obtain ⟨hcap, hdisp, hconf⟩ := hc
  constructor
  · intro d r0 hd
    unfold maj at hd
    by_cases hdc : d = c
    · simp only [hdc, ite_true, Option.some.injEq] at hd
      subst hd
      rw [hdc]
      exact ⟨hcap, hdisp⟩
    · simp only [hdc, ite_false] at hd
      exact h1 d r0 hd
  · intro d d' hne r1 r2 hd hd' ht
    unfold maj at hd hd'
    by_cases hdc : d = c <;> by_cases hdc' : d' = c
    · exact absurd (hdc.trans hdc'.symm) hne
    · simp only [hdc, ite_true, Option.some.injEq] at hd
      simp only [hdc', ite_false] at hd'
      subst hd
      obtain ⟨a1, a2, a3⟩ := hconf d' hdc' r2 hd' ht.symm
      rw [hdc]
      exact ⟨Ne.symm a1, Ne.symm a2, Ne.symm a3⟩
    · simp only [hdc, ite_false] at hd
      simp only [hdc', ite_true, Option.some.injEq] at hd'
      subst hd'
      rw [hdc']
      exact hconf d hdc r1 hd ht
    · simp only [hdc, ite_false] at hd
      simp only [hdc', ite_false] at hd'
      exact h2 d d' hne r1 r2 hd hd' ht

/-- Pas élémentaire d'un agent : retirer sa réservation, ou se placer sur une
réservation compatible. -/
inductive Pas : Affect I → Affect I → Prop
  | retirer (a : Affect I) (c : I.Cours) : Pas a (maj I a c none)
  | placer (a : Affect I) (c : I.Cours) (r : Resa I) :
      Compatible I a c r → Pas a (maj I a c (some r))

/-- Suite finie de pas élémentaires. -/
inductive Suite : Affect I → Affect I → Prop
  | refl (a : Affect I) : Suite a a
  | cons {a b c : Affect I} : Pas I a b → Suite b c → Suite a c

theorem pas_coherent (a b : Affect I) (h : Coherent I a) (p : Pas I a b) :
    Coherent I b := by
  cases p with
  | retirer c => exact retirer_coherent I a h c
  | placer c r hc => exact placer_coherent I a h c r hc

/-- **E1** : toute suite de pas élémentaires préserve la cohérence. -/
theorem suite_coherente (a b : Affect I) (h : Coherent I a) (s : Suite I a b) :
    Coherent I b := by
  induction s with
  | refl => exact h
  | cons p _ ih => exact ih (pas_coherent I _ _ h p)

/-- Une **cession** : le cours placé `d` se déplace en `r'`, puis `c` prend
la réservation `r` ainsi libérée. C'est une suite de pas élémentaires. -/
theorem cession_suite (a : Affect I) (c d : I.Cours) (r r' : Resa I)
    (h1 : Compatible I a d r')
    (h2 : Compatible I (maj I a d (some r')) c r) :
    Suite I a (maj I (maj I a d (some r')) c (some r)) :=
  Suite.cons (Pas.placer a d r' h1)
    (Suite.cons (Pas.placer _ c r h2) (Suite.refl _))

/-! ## E2 : les réparations coopératives terminent

On instancie le cadre général. Un cours est coopératif s'il est placé dans un
emploi du temps cohérent. Sa criticité est 0 dans ce cas ; sinon elle vaut
`diff + 1`, où `diff` mesure sa difficulté (par exemple, le nombre de
réservations qui ne lui sont plus accessibles). La forme exacte de `diff`
n'importe pas pour la terminaison. -/

variable (diff : Affect I → I.Cours → Nat)

open Classical in
/-- Criticité d'un cours. -/
noncomputable def crit (a : Affect I) (c : I.Cours) : Nat :=
  if a c ≠ none ∧ Coherent I a then 0 else diff a c + 1

/-- Réparation coopérative : une suite de pas élémentaires, depuis un état
cohérent, qui respecte la règle d'aide au plus critique (un cours aidé voit
sa criticité baisser, aucun autre ne devient aussi critique que lui). -/
def ReparationCoop (a b : Affect I) : Prop :=
  Coherent I a ∧ Suite I a b ∧
  ∃ c, crit I diff b c < crit I diff a c ∧
    ∀ d, crit I diff b d ≤ crit I diff a d ∨ crit I diff b d < crit I diff a c

/-- Environnement neutre. -/
def envEDT : Environnement where
  Fonction := Unit
  adequat  := fun _ => True

/-- L'emploi du temps comme dynamique du cadre général. -/
def dyn : Dynamique envEDT where
  Agent       := I.Cours
  Signal      := Unit
  Local       := Option (Resa I)
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun a c _ => a c ≠ none ∧ Coherent I a
  fonction    := fun _ => ()
  pas         := ReparationCoop I diff

theorem crit_zero (x : Affect I) (c : I.Cours) :
    crit I diff x c = 0 ↔ AgentCooperatif ((dyn I diff).config x) c := by
  constructor
  · intro h s hs
    obtain ⟨_, hn⟩ := hs
    by_cases hc : x c ≠ none ∧ Coherent I x
    · rcases hn with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 hc
    · unfold crit at h
      simp only [hc, ite_false] at h
      omega
  · intro h
    have hc : x c ≠ none ∧ Coherent I x :=
      Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
    unfold crit
    exact ite_eq_left_of_eq_true _ _ (eq_true hc)

/-- La criticité des cours, au sens du cadre général. -/
noncomputable def critEDT : Dynamique.Criticite (dyn I diff) where
  cr           := crit I diff
  agents       := I.cours
  complet      := I.complet
  nul_ssi_coop := crit_zero I diff

theorem edt_aide_critique : (critEDT I diff).AideCritique :=
  fun _ _ h => h.2.2

/-- **E2** : aucune suite infinie de réparations coopératives. -/
theorem edt_terminaison : ¬ (dyn I diff).ExecutionInfinie :=
  Dynamique.terminaison _ ((critEDT I diff).potentiel_decroit (edt_aide_critique I diff))

/-- Les réparations coopératives restent cohérentes (E1). -/
theorem edt_reparation_coherente (a b : Affect I)
    (h : ReparationCoop I diff a b) : Coherent I b :=
  suite_coherente I a b h.1 h.2.1

end EDT

/-! ## E3 : un placement direct peut être impossible, une cession réussit

Deux cours, une salle, deux créneaux. Le cours `true` (enseignant 0,
disponible partout) occupe le créneau `false`. Le cours `false` (enseignant 1)
n'est disponible que sur le créneau `false`. -/

namespace EDT

def instCession : Instance where
  Cours    := Bool
  Creneau  := Bool
  Salle    := Unit
  decC     := inferInstance
  ens      := fun c => if c then 0 else 1
  grp      := fun c => if c then 0 else 1
  effectif := fun _ => 0
  capacite := fun _ => 0
  dispo    := fun e t => e = 0 ∨ t = false
  cours    := [true, false]
  complet  := fun c => by cases c <;> simp

/-- État de départ : `true` en `(false, ())`, `false` non placé. -/
def depart : Affect instCession := fun (c : Bool) => cond c (some (false, ())) none

/-- État après cession : `true` en `(true, ())`, `false` en `(false, ())`. -/
def arrivee : Affect instCession := fun (c : Bool) => cond c (some (true, ())) (some (false, ()))

theorem depart_coherent : Coherent instCession depart := by
  constructor
  · intro c r h
    cases c
    · simp [depart] at h
    · simp only [depart, Bool.cond_true, Option.some.injEq] at h
      subst h
      exact ⟨Nat.le_refl _, Or.inl rfl⟩
  · intro c c' hne r r' hc hc' _
    cases c <;> cases c'
    · exact absurd rfl hne
    · simp [depart] at hc
    · simp [depart] at hc'
    · exact absurd rfl hne

/-- **E3** : aucune réservation n'est compatible pour le cours `false`, mais
la cession (le cours `true` se déplace, `false` prend sa place) aboutit à un
emploi du temps complet et cohérent. -/
theorem cession_necessaire :
    (∀ r, ¬ Compatible instCession depart false r) ∧
    Suite instCession depart arrivee ∧
    Coherent instCession arrivee ∧ (∀ c, arrivee c ≠ none) := by
  have hc1 : Compatible instCession depart true (true, ()) := by
    refine ⟨Nat.le_refl _, Or.inl rfl, ?_⟩
    intro c' hne r' hr' ht
    cases c'
    · simp [depart] at hr'
    · exact absurd rfl hne
  have hc2 : Compatible instCession (maj instCession depart true (some (true, ())))
      false (false, ()) := by
    refine ⟨Nat.le_refl _, Or.inr rfl, ?_⟩
    intro c' hne r' hr' ht
    cases c'
    · exact absurd rfl hne
    · change some ((true, ()) : Resa instCession) = some r' at hr'
      have := Option.some.inj hr'
      subst this
      exact absurd ht (fun h => Bool.noConfusion h)
  have heq : maj instCession (maj instCession depart true (some (true, ()))) false
      (some (false, ())) = arrivee := by
    funext c
    cases c <;> rfl
  refine ⟨?_, ?_, ?_, ?_⟩
  · rintro ⟨t, u⟩ ⟨_, hdisp, hconf⟩
    cases t
    · have := hconf true (fun h => Bool.noConfusion h) (false, ()) rfl rfl
      exact this.1 rfl
    · rcases hdisp with h | h
      · exact absurd h (by simp [instCession])
      · exact Bool.noConfusion h
  · have := cession_suite instCession depart false true (false, ()) (true, ()) hc1 hc2
    rw [heq] at this
    exact this
  · rw [← heq]
    exact placer_coherent _ _ (placer_coherent _ _ depart_coherent true _ hc1) false _ hc2
  · intro c
    cases c <;> simp [arrivee]

/-! ## E4 : conflit irréductible

Trois cours du même enseignant, deux créneaux : aucun emploi du temps complet
n'est cohérent. -/

def instConflit : Instance where
  Cours    := Fin 3
  Creneau  := Bool
  Salle    := Fin 3
  decC     := inferInstance
  ens      := fun _ => 0
  grp      := fun c => c.val
  effectif := fun _ => 0
  capacite := fun _ => 0
  dispo    := fun _ _ => True
  cours    := [0, 1, 2]
  complet  := fun c => by
    show c ∈ ([0, 1, 2] : List (Fin 3))
    match c with
    | ⟨0, _⟩ => simp
    | ⟨1, _⟩ => simp
    | ⟨2, _⟩ => simp

theorem conflit_jamais_cooperatif (diff : Affect instConflit → instConflit.Cours → Nat)
    (x : Affect instConflit) :
    ¬ MilieuInterieurCooperatif ((dyn instConflit diff).config x) := by
  intro hcoop
  have hc : ∀ c, x c ≠ none ∧ Coherent instConflit x := fun c =>
    Classical.byContradiction fun hn => hcoop c () ⟨trivial, Or.inr (Or.inr hn)⟩
  have hcoh := (hc (0 : Fin 3)).2
  have meme : ∀ (c c' : Fin 3) (r r' : Resa instConflit), c ≠ c' →
      x c = some r → x c' = some r' → r.1 ≠ r'.1 := fun c c' r r' hne h h' ht =>
    (hcoh.2 c c' hne r r' h h' ht).2.1 rfl
  cases h0 : x (0 : Fin 3) with
  | none => exact (hc (0 : Fin 3)).1 h0
  | some r0 =>
  cases h1 : x (1 : Fin 3) with
  | none => exact (hc (1 : Fin 3)).1 h1
  | some r1 =>
  cases h2 : x (2 : Fin 3) with
  | none => exact (hc (2 : Fin 3)).1 h2
  | some r2 =>
  have a := meme 0 1 r0 r1 (by decide) h0 h1
  have b := meme 0 2 r0 r2 (by decide) h0 h2
  have c := meme 1 2 r1 r2 (by decide) h1 h2
  revert a b c
  generalize r0.1 = b0
  generalize r1.1 = b1
  generalize r2.1 = b2
  cases b0 <;> cases b1 <;> cases b2 <;> intro a b c <;>
    first | exact a rfl | exact b rfl | exact c rfl

/-- **E4** : dans le conflit irréductible, aucune criticité n'est
compétente, quel que soit le voisinage : seul un relâchement des
contraintes (un créneau de plus, un autre enseignant) peut aider. -/
theorem conflit_sans_competence (diff : Affect instConflit → instConflit.Cours → Nat)
    (voisin : instConflit.Cours → instConflit.Cours → Prop) :
    ¬ (critEDT instConflit diff).Competence voisin :=
  (critEDT instConflit diff).sans_etat_cooperatif voisin (fun _ => none)
    (conflit_jamais_cooperatif diff)

end EDT
end AMAS
