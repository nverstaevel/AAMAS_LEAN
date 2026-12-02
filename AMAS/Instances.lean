import AMAS.Partage
import AMAS.Permanent
import AMAS.Evolution
import AMAS.Recharge
import AMAS.Tarification
import AMAS.Secours
import AMAS.EmploiDuTemps
import AMAS.Entrepot
import AMAS.PatrouillePartielle
import AMAS.ExpertsLocaux
import AMAS.ContextesGP

/-! # Les applications dans le cadre

Pour chaque application, le lien exact avec la théorie, démontré à partir de son
**protocole** et non posé par définition :

* **partage d'une ressource** : recharge, secours, feux, entrepôt, symbiose ;
* **réparation qui respecte la règle de criticité** : tarification, cascades de la
  symbiose, emploi du temps ;
* **régime permanent** : patrouille, feux, entrepôt, secours ;
* **agents créés et supprimés** : processus gaussiens locaux ;
* **apprentissage exemple par exemple** : classifieur, agents contexte à GP. -/

namespace AMAS
namespace Instances

/-! ## Recharge de véhicules électriques -/

section Recharge
open AMAS.Recharge

variable {α : Type} [DecidableEq α]

instance (x : Recharge.Etat α) (e : α) : Decidable (Critique x e) :=
  inferInstanceAs (Decidable (_ ∧ _))

/-- Les places d'un créneau : un véhicule critique a besoin d'une place, les autres
peuvent attendre. -/
def places (x : Recharge.Etat α) (ves : List α) (nd : ves.Nodup) (hc : ∀ e, e ∈ ves)
    (C : Nat) : Partage.Ressource where
  Agent   := α
  dec     := inferInstance
  agents  := ves
  nodup   := nd
  complet := hc
  besoin  := fun e => if Critique x e then 1 else 0
  total   := C

/-- **Recharge** : si les véhicules critiques ne sont pas plus nombreux que les
places, les cessions de places mènent à une attribution où chacun d'eux charge. -/
theorem recharge_converge (x : Recharge.Etat α) (ves : List α) (nd : ves.Nodup)
    (hc : ∀ e, e ∈ ves) (C : Nat)
    (hp : somme ves (fun e => if Critique x e then 1 else 0) ≤ C) :
    ∃ g : α → Nat, (Partage.dynP (places x ves nd hc C)).Atteint (fun _ => (0 : Nat)) g ∧
      somme ves g ≤ C ∧ ∀ e, Critique x e → 1 ≤ g e := by
  obtain ⟨(g : α → Nat), h1, h2, _⟩ := Partage.partage_converge (places x ves nd hc C) hp
    (fun _ => (0 : Nat)) (Partage.vide_tient _)
  refine ⟨g, h1, h2.1, fun e he => ?_⟩
  have h : (if Critique x e then 1 else 0) ≤ g e := h2.2 e
  simpa [he] using h

/-- **Recharge** : la coupure par criticité donne directement un état coopératif.
S'il n'y a pas `C + 1` véhicules critiques, tout véhicule critique encore à temps
est servi. -/
theorem coupure_critique_cooperative (x : Recharge.Etat α) (C : Nat)
    (dem servis : List α) (h : CoupureCritique x C dem servis)
    (hdem : ∀ e, Critique x e → e ∈ dem) (hpos : ∀ s ∈ servis, 0 < x.besoin s)
    (hpeu : ¬ ∃ L : List α, L.Nodup ∧ L.length = C + 1 ∧ ∀ y ∈ L, Critique x y)
    (e : α) (he : Critique x e) (hok : ¬ Echoue x e) : e ∈ servis := by
  apply Classical.byContradiction
  intro hn
  have hko := critique_non_servi_echoue x (fun y => y ∈ servis) e he hn
  obtain ⟨L, h1, h2, h3, _⟩ :=
    coupure_critique_echec_inevitable x C dem servis h hdem hpos e hok hko
  exact hpeu ⟨L, h1, h2, h3⟩

end Recharge

/-! ## Secours : places d'évacuation -/

section Secours

/-- Les places d'évacuation avant le délai : chaque urgence absolue en demande une. -/
def evacuation (V : Type) [DecidableEq V] (victimes : List V) (nd : victimes.Nodup)
    (hc : ∀ v, v ∈ victimes) (places : Nat) : Partage.Ressource where
  Agent   := V
  dec     := inferInstance
  agents  := victimes
  nodup   := nd
  complet := hc
  besoin  := fun _ => 1
  total   := places

theorem somme_un_chacun {α : Type} (l : List α) : somme l (fun _ => 1) = l.length := by
  induction l with
  | nil => rfl
  | cons a l ih => simp only [somme, ih, List.length_cons]; omega

/-- **Secours** : avec assez de places, chaque urgence absolue en obtient une. -/
theorem secours_converge {V : Type} [DecidableEq V] (victimes : List V)
    (nd : victimes.Nodup) (hc : ∀ v, v ∈ victimes) (places : Nat)
    (hp : victimes.length ≤ places) :
    ∃ g : V → Nat, somme victimes g ≤ places ∧ ∀ v, 1 ≤ g v := by
  obtain ⟨g, _, h2, _⟩ := Partage.partage_converge (evacuation V victimes nd hc places)
    (by show somme victimes (fun _ => 1) ≤ places
        rw [somme_un_chacun]; exact hp)
    (fun _ => (0 : Nat)) (Partage.vide_tient _)
  exact ⟨g, h2.1, h2.2⟩

end Secours

/-! ## Feux et entrepôt : partager du temps -/

section Temps

/-- `unites` de ressource nécessaires pour écouler `d` à raison de `debit` par
unité. -/
def unites (debit d : Nat) : Nat := (d + debit - 1) / debit

theorem unites_suffisent (debit d g : Nat) (hd : 0 < debit) (h : unites debit d ≤ g) :
    d ≤ debit * g := by
  have h1 : d + debit - 1 < debit * (unites debit d + 1) := by
    unfold unites
    have := Nat.lt_div_mul_add (a := d + debit - 1) hd
    rw [Nat.mul_add, Nat.mul_one, Nat.mul_comm]
    exact this
  have h2 := Nat.mul_le_mul_left debit h
  rw [Nat.mul_add, Nat.mul_one] at h1
  omega

/-- Partage du temps : temps de vert d'un cycle entre des voies en conflit, ou temps
des robots entre des zones. -/
def temps (V : Type) [DecidableEq V] (voies : List V) (nd : voies.Nodup)
    (hc : ∀ v, v ∈ voies) (cycle debit : Nat) (demande : V → Nat) :
    Partage.Ressource where
  Agent   := V
  dec     := inferInstance
  agents  := voies
  nodup   := nd
  complet := hc
  besoin  := fun v => unites debit (demande v)
  total   := cycle

/-- **Feux, entrepôt** : si les besoins tiennent dans le cycle, le protocole de
transfert aboutit à un partage qui écoule toutes les demandes. -/
theorem temps_converge {V : Type} [DecidableEq V] (voies : List V) (nd : voies.Nodup)
    (hc : ∀ v, v ∈ voies) (cycle debit : Nat) (hd : 0 < debit) (demande : V → Nat)
    (hp : somme voies (fun v => unites debit (demande v)) ≤ cycle) :
    ∃ g : V → Nat, somme voies g ≤ cycle ∧ ∀ v, demande v ≤ debit * g v := by
  obtain ⟨g, _, h2, _⟩ :=
    Partage.partage_converge (temps V voies nd hc cycle debit demande) hp
      (fun _ => (0 : Nat)) (Partage.vide_tient _)
  exact ⟨g, h2.1, fun v => unites_suffisent debit _ _ hd (h2.2 v)⟩

end Temps

/-! ## Symbiose industrielle -/

section Symbiose

/-- Une matière recyclée à répartir. -/
def matiere (K : Symbiose.Circuit) [DecidableEq K.Preneur] (nd : K.preneurs.Nodup) :
    Partage.Ressource where
  Agent   := K.Preneur
  dec     := inferInstance
  agents  := K.preneurs
  nodup   := nd
  complet := K.complet
  besoin  := K.besoin
  total   := K.gisement

/-- **Symbiose** : la boucle se ferme exactement quand le gisement couvre les
besoins. La réciproque de C4 est donc vraie, et atteinte par un protocole local. -/
theorem circularite_ssi (K : Symbiose.Circuit) [DecidableEq K.Preneur]
    (nd : K.preneurs.Nodup) :
    (∃ r : K.Preneur → Nat, somme K.preneurs r ≤ K.gisement ∧ ∀ p, K.besoin p ≤ r p) ↔
      somme K.preneurs K.besoin ≤ K.gisement := by
  constructor
  · intro ⟨r, h1, h2⟩
    exact Nat.le_trans (Symbiose.somme_le _ _ _ (fun p _ => h2 p)) h1
  · intro h
    obtain ⟨g, _, h2, _⟩ := Partage.partage_converge (matiere K nd) h
      (fun _ => (0 : Nat)) (Partage.vide_tient _)
    exact ⟨g, h2.1, h2.2⟩

/-- Cascade d'usages : la criticité d'un lot est la qualité qui reste à valoriser. -/
def critCascade (U : Symbiose.Usages) (ι : Type) (lots : List ι)
    (complet : ∀ a, a ∈ lots) : Dynamique.Criticite (Symbiose.dynCascade U ι) where
  cr      := fun x a => x a
  agents  := lots
  complet := complet
  nul_ssi_coop := by
    intro x a
    constructor
    · intro h s hs
      rcases hs.2 with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 h
    · intro h
      exact Classical.byContradiction fun hn =>
        h () ⟨trivial, Or.inr (Or.inr hn)⟩

/-- **Symbiose** : chaque usage d'un lot respecte la règle de criticité. La
terminaison C3 est donc aussi une conséquence du potentiel de criticité. -/
theorem cascade_aide_critique (U : Symbiose.Usages) (ι : Type) (lots : List ι)
    (complet : ∀ a, a ∈ lots) : (critCascade U ι lots complet).AideCritique := by
  intro x y ⟨a, p, _, hq, hy, hb⟩
  change ι → Nat at x y
  have hya : (y a : Nat) < x a := by rw [hy]; exact U.degrade p _ hq
  refine ⟨a, hya, fun b => Or.inl ?_⟩
  by_cases h : b = a
  · subst h; exact Nat.le_of_lt hya
  · show (y b : Nat) ≤ x b
    rw [hb b h]
    exact Nat.le_refl _

end Symbiose

/-! ## Tarification B2B -/

section Tarification
open AMAS.Tarification

variable (K : Corridor)

/-- Le prix du palier `k` est sous son plancher. -/
def SousPlancher (p : Fin K.m → Nat) (k : Fin K.m) : Prop := p k < K.plancher k.val

/-- Le prix du palier `k` est sous celui d'un plus gros volume. -/
def Inversion (p : Fin K.m → Nat) (k : Fin K.m) : Prop :=
  ∃ h : k.val + 1 < K.m, p k < p ⟨k.val + 1, h⟩

/-- Remonter le prix du palier `k`. -/
def met (p : Fin K.m → Nat) (k : Fin K.m) (v : Nat) : Fin K.m → Nat :=
  fun j => if j = k then v else p j

/-- Le protocole de réparation de B3 : un palier en défaut remonte à son plancher, ou
au prix du palier suivant. -/
inductive Remonte : (Fin K.m → Nat) → (Fin K.m → Nat) → Prop
  | plancher (p : Fin K.m → Nat) (k : Fin K.m) (h : SousPlancher K p k) :
      Remonte p (met K p k (K.plancher k.val))
  | suivant (p : Fin K.m → Nat) (k : Fin K.m) (h : k.val + 1 < K.m)
      (hp : p k < p ⟨k.val + 1, h⟩) : Remonte p (met K p k (p ⟨k.val + 1, h⟩))

/-- L'environnement (le client et le contrôle de gestion) juge la grille. -/
def envG : Environnement where
  Fonction := Prop
  adequat  := fun p => p

def dynT : Dynamique envG where
  Agent       := Fin K.m
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun p k _ => ¬ SousPlancher K p k ∧ ¬ Inversion K p k
  fonction    := fun p => (∀ k, K.plancher k.val ≤ p k ∧ p k ≤ K.plafond k.val) ∧
    ∀ k : Fin K.m, ∀ h : k.val + 1 < K.m, p ⟨k.val + 1, h⟩ ≤ p k
  pas         := Remonte K

open Classical in
/-- Criticité d'un palier : nulle sans défaut ; sinon, un palier de plus gros volume
est plus critique, car sa hausse entraîne les plus petits. -/
noncomputable def critR (p : Fin K.m → Nat) (k : Fin K.m) : Nat :=
  if SousPlancher K p k ∧ Inversion K p k then 2 * k.val + 2
  else if SousPlancher K p k ∨ Inversion K p k then 2 * k.val + 1
  else 0

theorem critR_zero (p : Fin K.m → Nat) (k : Fin K.m) :
    critR K p k = 0 ↔ ¬ SousPlancher K p k ∧ ¬ Inversion K p k := by
  unfold critR
  by_cases h1 : SousPlancher K p k <;> by_cases h2 : Inversion K p k <;> simp [h1, h2]

noncomputable def critRep : Dynamique.Criticite (dynT K) where
  cr      := critR K
  agents  := List.finRange K.m
  complet := List.mem_finRange
  nul_ssi_coop := by
    intro p k
    refine (critR_zero K p k).trans ⟨fun h s hs => ?_, fun h => ?_⟩
    · rcases hs.2 with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 h
    · exact Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩

theorem critR_le (p : Fin K.m → Nat) (k : Fin K.m) : critR K p k ≤ 2 * k.val + 2 := by
  unfold critR
  split
  · omega
  · split <;> omega

/-- Remonter le palier `k` ne change la criticité que de `k` et du palier juste en
dessous. -/
theorem critR_autre (p : Fin K.m → Nat) (k b : Fin K.m) (v : Nat) (hb : b ≠ k)
    (hb1 : b.val + 1 ≠ k.val) : critR K (met K p k v) b = critR K p b := by
  have e1 : SousPlancher K (met K p k v) b ↔ SousPlancher K p b := by
    simp [SousPlancher, met, hb]
  have e2 : Inversion K (met K p k v) b ↔ Inversion K p b := by
    have : ∀ h : b.val + 1 < K.m, (⟨b.val + 1, h⟩ : Fin K.m) ≠ k :=
      fun h e => hb1 (by rw [← e])
    constructor
    · intro ⟨h, hp⟩
      refine ⟨h, ?_⟩
      simpa [met, hb, this h] using hp
    · intro ⟨h, hp⟩
      refine ⟨h, ?_⟩
      simpa [met, hb, this h] using hp
  have e1' := propext e1
  have e2' := propext e2
  unfold critR
  by_cases h1 : SousPlancher K p b <;> by_cases h2 : Inversion K p b <;>
    simp [e1', e2', h1, h2]

/-- **Tarification** : la réparation B3 respecte la règle de criticité. -/
theorem remonte_aide_critique : (critRep K).AideCritique := by
  intro p p' h
  change Fin K.m → Nat at p p'
  show ∃ a, critR K p' a < critR K p a ∧
    ∀ b, critR K p' b ≤ critR K p b ∨ critR K p' b < critR K p a
  -- il suffit que le palier remonté ait un défaut de moins
  have fin : ∀ (k : Fin K.m) (v : Nat), critR K (met K p k v) k < critR K p k →
      1 ≤ critR K p k → 2 * k.val + 1 ≤ critR K p k →
      ∃ a, critR K (met K p k v) a < critR K p a ∧
        ∀ b, critR K (met K p k v) b ≤ critR K p b ∨
          critR K (met K p k v) b < critR K p a := by
    intro k v hlt _ h2
    refine ⟨k, hlt, fun b => ?_⟩
    by_cases hb : b = k
    · subst hb; exact Or.inl (Nat.le_of_lt hlt)
    · by_cases hb1 : b.val + 1 = k.val
      · right
        have := critR_le K (met K p k v) b
        omega
      · exact Or.inl (Nat.le_of_eq (critR_autre K p k b v hb hb1))
  cases h with
  | plancher k h =>
    have n1 : ¬ SousPlancher K (met K p k (K.plancher k.val)) k := by
      simp [SousPlancher, met]
    have n2 : Inversion K (met K p k (K.plancher k.val)) k → Inversion K p k := by
      intro ⟨hk, hp⟩
      refine ⟨hk, ?_⟩
      have hne : (⟨k.val + 1, hk⟩ : Fin K.m) ≠ k := fun e => by
        have := congrArg Fin.val e
        simp at this
      simp only [met, ite_true, hne, ite_false] at hp
      unfold SousPlancher at h
      omega
    apply fin
    · unfold critR
      by_cases hi : Inversion K p k
      · by_cases hi' : Inversion K (met K p k (K.plancher k.val)) k <;>
          simp [n1, h, hi, hi']
      · have hi' : ¬ Inversion K (met K p k (K.plancher k.val)) k := fun x => hi (n2 x)
        simp [n1, h, hi, hi']
    · unfold critR; by_cases hi : Inversion K p k <;> simp [h, hi]
    · unfold critR; by_cases hi : Inversion K p k <;> simp [h, hi]
  | suivant k hk hp =>
    have hi : Inversion K p k := ⟨hk, hp⟩
    have hne : (⟨k.val + 1, hk⟩ : Fin K.m) ≠ k := fun e => by
      have := congrArg Fin.val e
      simp at this
    have n1 : ¬ Inversion K (met K p k (p ⟨k.val + 1, hk⟩)) k := by
      intro ⟨_, hp'⟩
      simp only [met, ite_true, hne, ite_false] at hp'
      omega
    have n2 : SousPlancher K (met K p k (p ⟨k.val + 1, hk⟩)) k → SousPlancher K p k := by
      intro h'
      simp only [SousPlancher, met, ite_true] at h' ⊢
      omega
    apply fin
    · unfold critR
      by_cases hs : SousPlancher K p k
      · by_cases hs' : SousPlancher K (met K p k (p ⟨k.val + 1, hk⟩)) k <;>
          simp [n1, hi, hs, hs']
      · have hs' : ¬ SousPlancher K (met K p k (p ⟨k.val + 1, hk⟩)) k :=
          fun x => hs (n2 x)
        simp [n1, hi, hs, hs']
    · unfold critR; by_cases hs : SousPlancher K p k <;> simp [hi, hs]
    · unfold critR; by_cases hs : SousPlancher K p k <;> simp [hi, hs]

theorem remonte_progres (p : (dynT K).Etat)
    (hn : ¬ MilieuInterieurCooperatif ((dynT K).config p)) : ∃ p', (dynT K).pas p p' := by
  apply Classical.byContradiction
  intro hno
  apply hn
  intro k s hs
  rcases hs.2 with h1 | h1 | h1
  · exact h1 trivial
  · exact h1 trivial
  · apply h1
    exact ⟨fun h => hno ⟨_, Remonte.plancher p k h⟩,
      fun ⟨h, hp⟩ => hno ⟨_, Remonte.suivant p k h hp⟩⟩

/-- La réparation reste sous toute grille cohérente qui majore la grille. -/
theorem remonte_sous (q : Fin K.m → Nat)
    (hq1 : ∀ k, K.plancher k.val ≤ q k ∧ q k ≤ K.plafond k.val)
    (hq2 : ∀ k : Fin K.m, ∀ h : k.val + 1 < K.m, q ⟨k.val + 1, h⟩ ≤ q k)
    (a b : Fin K.m → Nat) (ha : ∀ k, a k ≤ q k) (h : Remonte K a b) :
    ∀ k, b k ≤ q k := by
  intro k
  cases h with
  | plancher j hj =>
    unfold met
    split
    · rename_i e; rw [e]; exact (hq1 j).1
    · exact ha k
  | suivant j hj hlt =>
    unfold met
    split
    · rename_i e; rw [e]; exact Nat.le_trans (ha _) (hq2 j hj)
    · exact ha k

/-- **Tarification** : si une grille cohérente `q` majore la grille de départ, la
réparation atteint une grille cohérente, donc fonctionnellement adéquate. -/
theorem tarification_adequate (q : Fin K.m → Nat)
    (hq1 : ∀ k, K.plancher k.val ≤ q k ∧ q k ≤ K.plafond k.val)
    (hq2 : ∀ k : Fin K.m, ∀ h : k.val + 1 < K.m, q ⟨k.val + 1, h⟩ ≤ q k)
    (p : Fin K.m → Nat) (hp : ∀ k, p k ≤ q k) :
    ∃ p' : Fin K.m → Nat, (dynT K).Atteint p p' ∧ (∀ k, p' k ≤ q k) ∧
      FonctionnellementAdequat ((dynT K).config p') := by
  have hI : (dynT K).Conserve (fun (p : Fin K.m → Nat) => ∀ k, p k ≤ q k) :=
    fun a b ha h => remonte_sous K q hq1 hq2 a b ha h
  obtain ⟨p', h1, h2, h3⟩ := Dynamique.convergence_sous _ hI
    (fun x _ h => remonte_progres K x h) _
    (fun x y _ h => (critRep K).potentiel_decroit (remonte_aide_critique K) x y h) p hp
  have hd : ∀ k, ¬ SousPlancher K p' k ∧ ¬ Inversion K p' k := fun k =>
    Classical.byContradiction fun hn => h3 k () ⟨trivial, Or.inr (Or.inr hn)⟩
  refine ⟨p', h1, h2, fun k => ⟨?_, ?_⟩, fun k h => ?_⟩
  · exact Nat.le_of_not_lt (hd k).1
  · exact Nat.le_trans (h2 k) (hq1 k).2
  · exact Nat.le_of_not_lt fun hlt => (hd k).2 ⟨h, hlt⟩

end Tarification

/-! ## Emploi du temps -/

section EDT
open AMAS.EDT

variable (I : EDT.Instance)

/-- Le protocole des cours : se placer directement, ou obtenir la place d'un cours
qui peut se déplacer (cession). -/
inductive Protocole : Affect I → Affect I → Prop
  | place (a : Affect I) (c : I.Cours) (r : Resa I) (hc : a c = none)
      (h : Compatible I a c r) : Protocole a (maj I a c (some r))
  | cession (a : Affect I) (c d : I.Cours) (r r' : Resa I) (hc : a c = none)
      (h1 : Compatible I a d r') (h2 : Compatible I (maj I a d (some r')) c r) :
      Protocole a (maj I (maj I a d (some r')) c (some r))

/-- **Emploi du temps** : avec la criticité « 1 si le cours n'est pas placé », le
protocole respecte la règle d'aide au plus critique ; elle n'est pas posée. -/
theorem protocole_cooperatif (a b : Affect I) (ha : Coherent I a)
    (h : Protocole I a b) : ReparationCoop I (fun _ _ => 0) a b := by
  have hs : Suite I a b := by
    cases h with
    | place c r hc h => exact Suite.cons (Pas.placer a c r h) (Suite.refl _)
    | cession c d r r' hc h1 h2 => exact cession_suite I a c d r r' h1 h2
  have hb : Coherent I b := suite_coherente I a b ha hs
  -- le cours aidé est placé, et aucun cours placé ne perd sa place
  have key : ∃ c, a c = none ∧ b c ≠ none ∧ ∀ d, a d ≠ none → b d ≠ none := by
    cases h with
    | place c r hc h =>
      refine ⟨c, hc, by simp [maj], fun d hd => ?_⟩
      unfold maj
      split
      · simp
      · exact hd
    | cession c d r r' hc h1 h2 =>
      refine ⟨c, hc, by simp [maj], fun e he => ?_⟩
      unfold maj
      split
      · simp
      · split
        · simp
        · exact he
  obtain ⟨c, h1, h2, h3⟩ := key
  refine ⟨ha, hs, c, ?_, fun d => Or.inl ?_⟩
  · simp [crit, h1, h2, hb]
  · by_cases hd : a d = none
    · unfold crit
      simp only [hd, ne_eq, not_true_eq_false, false_and, ite_false]
      split <;> omega
    · have := h3 d hd
      simp [crit, hb, this]

end EDT

/-! ## Régimes permanents -/

section Permanent
open Permanent

/-- **Patrouille** : sous le protocole local, le système est coopératif et adéquat en
permanence, à tolérance `(n + 1) × ρ` sur l'oisiveté. -/
theorem patrouille_permanente {T : Patrouille.Terrain} {F : Patrouille.Flotte T}
    {prio : T.Case → Nat} {exec : Nat → Patrouille.Etat F}
    {prop : Nat → F.Robot → T.Case}
    (P : Patrouille.ProtocoleLocal F prio exec prop) (cases : List T.Case)
    (hc : ∀ c, c ∈ cases) (r0 : F.Robot) (t : Nat) :
    MilieuInterieurCooperatif
      (systemeDe (fun c => (exec t).ois c ≤ cases.length * F.rho + F.rho)) :=
  (mic_ssi _).mpr (fun c => Patrouille.oisivete_bornee_locale P cases hc r0 t c)

/-- **Patrouille** : au sens strict (toutes les oisivetés nulles), le milieu
coopératif est inatteignable dès qu'il y a plus de cases que de robots. La tolérance
est nécessaire. -/
theorem patrouille_jamais_stricte {T : Patrouille.Terrain} {F : Patrouille.Flotte T}
    (exec : Nat → Patrouille.Etat F)
    (hmaj : ∀ t, (exec (t + 1)).ois =
      Patrouille.majOisivete F (exec (t + 1)).pos (exec t).ois)
    (cases : List T.Case) (nd : cases.Nodup) (hn : F.robots.length < cases.length)
    (t : Nat) :
    ¬ MilieuInterieurCooperatif (systemeDe (fun c => (exec (t + 1)).ois c = 0)) := by
  intro h
  have h0 := (mic_ssi _).mp h
  have hsub : cases ⊆ F.robots.map (exec (t + 1)).pos := by
    intro c _
    have hc := h0 c
    rw [hmaj] at hc
    unfold Patrouille.majOisivete at hc
    by_cases hr : ∃ r, (exec (t + 1)).pos r = c
    · obtain ⟨r, hr⟩ := hr
      exact List.mem_map.mpr ⟨r, F.complet r, hr⟩
    · simp [hr] at hc
  have := nd.length_le_of_subset hsub
  rw [List.length_map] at this
  omega

/-- **Feux** : avec la règle des phases, le carrefour est coopératif en permanence, à
tolérance « moins de `n` décisions d'attente ». -/
theorem feux_permanents (K : Feux.Carrefour) (f : Nat → K.Voie → Nat)
    (h0 : f 0 = fun _ => 0) (hf : ∀ k, Feux.PasFeux K (f k) (f (k + 1))) (k : Nat) :
    MilieuInterieurCooperatif (systemeDe (fun b => f k b < K.voies.length)) :=
  (mic_ssi _).mpr (fun b => Feux.absence_famine K f h0 hf k b)

/-- **Entrepôt, secours** : si l'attente la plus longue est servie en au plus `D` pas,
le système est coopératif en permanence, à tolérance `n × D`. La règle de service
reste une hypothèse. -/
theorem service_permanent {Cmd : Type} (commandes : List Cmd)
    (hc : ∀ c, c ∈ commandes) (D : Nat) (hD : 0 < D) (attente : Nat → Cmd → Nat)
    (h0 : attente 0 = fun _ => 0)
    (hs : ∀ k, Bornitude.ServiceDelai commandes D (attente k) (attente (k + 1)))
    (k : Nat) :
    MilieuInterieurCooperatif
      (systemeDe (fun c => attente k c < commandes.length * D)) :=
  (regime_cooperatif commandes hc D hD attente h0 hs k).1

end Permanent

/-! ## Processus gaussiens locaux : agents créés et supprimés -/

section GP
open AMAS.ExpertsLocaux

variable {α : Type}

/-- Criticité d'une zone : sa surcharge (au moins 2), 1 si elle est assez petite pour
fusionner, 0 sinon. -/
def critZone (N : Nat) (z : Zone α) : Nat :=
  if N < z.pts.length then z.pts.length - N + 1
  else if 2 * z.pts.length ≤ N then 1 else 0

/-- **GP locaux** : une coupe remplace une zone par deux zones moins critiques ; une
fusion remplace deux zones par une zone pas plus critique. -/
theorem pas_est_evolution (N : Nat) (A B : List (Zone α)) (h : Pas N A B) :
    Evolution.Evol 2 (critZone N) A B := by
  cases h with
  | coupe pre post z m hm hN hg hd =>
    have h1 := length_filter_compl z.pts m
    have h2 := filter_pos_of_mem z.pts m hg
    have h3 := filter_compl_pos_of_mem z.pts m hd
    have e : pre ++ gauche z m :: droite z m :: post =
        pre ++ [gauche z m, droite z m] ++ post := by simp
    rw [e]
    refine Evolution.Evol.remplace pre post z _ (Nat.le_refl 2) (fun b hb => ?_)
    have hz : critZone N z = z.pts.length - N + 1 := by simp [critZone, hN]
    have hb' : b.pts.length < z.pts.length := by
      rcases List.mem_cons.mp hb with rfl | hb
      · simp only [gauche]; omega
      · rcases List.mem_cons.mp hb with rfl | hb
        · simp only [droite]; omega
        · cases hb
    rw [hz]
    unfold critZone
    split
    · omega
    · split <;> omega
  | fusionne pre post a b hab hN =>
    refine Evolution.Evol.fusionne pre post a b _ ?_
    have ha : critZone N a = 1 := by
      unfold critZone
      have h1 : ¬ N < a.pts.length := by omega
      have h2 : 2 * a.pts.length ≤ N := by omega
      simp [h1, h2]
    have hc : critZone N (fusion a b) = 1 := by
      unfold critZone
      have h0 : (fusion a b).pts.length = a.pts.length + b.pts.length := by
        simp [fusion]
      have h1 : ¬ N < (fusion a b).pts.length := by omega
      have h2 : 2 * (fusion a b).pts.length ≤ N := by omega
      simp [h1, h2]
    omega

/-- **GP locaux** : G3 est une instance de la terminaison avec agents variables, et
l'hypothèse `0 < N` n'est plus nécessaire. -/
theorem gp_termine (N : Nat) (f : Nat → List (Zone α)) :
    ¬ ∀ n, Pas N (f n) (f (n + 1)) := fun h =>
  Evolution.evolution_termine 2 (critZone N) f (fun n => pas_est_evolution N _ _ (h n))

end GP

/-! ## Agents contexte : un épisode par exemple -/

section Contextes
open Permanent

/-- Critères des agents contexte face à l'exemple `(x, c)`. Un agent est en SNC s'il
est valide en `x` avec une autre classe (conflit) ; l'exemple est en SNC si personne
n'est valide en `x` (incompétence). -/
def okClasse {X C : Type} (A : List (Classifieur.Ctx X C)) (x : X) (c : C) :
    Option {a // a ∈ A} → Prop
  | some a => a.val.zone x → a.val.classe = c
  | none   => ∃ a ∈ A, a.zone x

theorem classifieur_ssi {X C : Type} (A : List (Classifieur.Ctx X C)) (x : X) (c : C) :
    MilieuInterieurCooperatif (systemeDe (okClasse A x c)) ↔
      Classifieur.Predit A x c := by
  rw [mic_ssi]
  exact ⟨fun h => ⟨h none, fun a ha => h (some ⟨a, ha⟩)⟩,
    fun h o => match o with
      | some a => h.2 a.val a.property
      | none   => h.1⟩

/-- **Classifieur** : un pas d'apprentissage mène au milieu coopératif vis-à-vis de
l'exemple présenté, donc à l'adéquation pour cet exemple. -/
theorem classifieur_episode {X C : Type} (x : X) (c : C)
    (A A' : List (Classifieur.Ctx X C)) (h : Classifieur.Apprend x c A A') :
    MilieuInterieurCooperatif (systemeDe (okClasse A' x c)) :=
  (classifieur_ssi A' x c).mpr (Classifieur.apprentissage_immediat x c A A' h)

/-- Critères des agents contexte à GP face à l'observation `(x, y)`. -/
def okModele {X M Y : Type} (ok : M → X → Y → Prop) (A : List (ContextesGP.Agent X M))
    (x : X) (y : Y) : Option {a // a ∈ A} → Prop
  | some a => a.val.zone x → ok a.val.modele x y
  | none   => ∃ a ∈ A, a.zone x

theorem contextes_ssi {X M Y : Type} (ok : M → X → Y → Prop)
    (A : List (ContextesGP.Agent X M)) (x : X) (y : Y) :
    MilieuInterieurCooperatif (systemeDe (okModele ok A x y)) ↔
      ContextesGP.Competent ok A x y := by
  rw [mic_ssi]
  exact ⟨fun h => ⟨h none, fun a ha => h (some ⟨a, ha⟩)⟩,
    fun h o => match o with
      | some a => h.2 a.val a.property
      | none   => h.1⟩

/-- **Agents contexte à GP** : même résultat, pour un modèle local quelconque. -/
theorem contextes_episode {X M Y : Type} (ok : M → X → Y → Prop) (x : X) (y : Y)
    (A A' : List (ContextesGP.Agent X M)) (h : ContextesGP.Apprend ok x y A A') :
    MilieuInterieurCooperatif (systemeDe (okModele ok A' x y)) :=
  (contextes_ssi ok A' x y).mpr (ContextesGP.apprentissage_tolerance ok x y A A' h)

end Contextes

end Instances
end AMAS
