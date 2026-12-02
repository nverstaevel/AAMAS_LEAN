import AMAS.Permanent
import AMAS.Fourmis

/-! # Quand la criticité est apprise

Dans le reste du cadre, la criticité est une valeur vraie. Ici, les agents l'**estiment**
à partir de leur histoire, et peuvent se tromper. Que reste-t-il des garanties ?

* `service_approche` : servir un agent presque aussi ancien que le plus ancien, à `B`
  près, borne encore toutes les attentes, à `n (D + B)`.
* `estimation_approchee` : c'est le cas si l'estimation se trompe d'au plus `ε`, avec
  `B = 2 ε`.
* `apprentissage_libre` : c'est aussi le cas si la priorité est « attente + criticité
  apprise », pourvu que la part apprise soit plafonnée à `B`. **L'apprentissage peut être
  faux, changeant ou hostile** : la garantie n'en dépend pas, seule sa taille en dépend.
* `oubli_borne`, `jamais_vide` : quand l'attente est un temps, la borne devient
  `B + (n - 1) D`. Le plafond ne se paie qu'une fois.
* `sans_exploration` : sans la part d'attente, une sous-estimation peut durer toujours.
  L'agent oublié n'est jamais visité, donc jamais corrigé.
* `inconnu_critique` : tenir l'inconnu pour le plus critique fait visiter tout le monde.
* `surprises_bornees` : une borne apprise qui ne fait que monter n'est mise en défaut
  qu'un nombre fini de fois. -/

namespace AMAS
namespace Apprentissage

open Feux (compte compte_le_length compte_zero compte_lt compte_pos)
open Permanent (systemeDe mic_ssi adequat_ssi)

variable {α : Type} (agents : List α)

/-! ## Servir presque le plus ancien -/

/-- Entre deux décisions, un agent dont l'attente est la plus longue **à `B` près** est
servi ; les autres gagnent au plus `D`. -/
def ServiceApproche (D B : Nat) (w w' : α → Nat) : Prop :=
  ∃ a ∈ agents, (∀ b ∈ agents, w b ≤ w a + B) ∧ w' a = 0 ∧ ∀ b, w' b ≤ w b + D

/-- Au plus `n - t` agents attendent au moins `t (D + B)`. -/
def Inv (D B : Nat) (w : α → Nat) : Prop :=
  ∀ t, t ≤ agents.length →
    compte agents (fun b => decide (t * (D + B) ≤ w b)) + t ≤ agents.length

theorem inv_service (D B : Nat) (hD : 0 < D) (w w' : α → Nat)
    (h : ServiceApproche agents D B w w') (hinv : Inv agents D B w) :
    Inv agents D B w' := by
  obtain ⟨a, ha, hmax, ha0, hb⟩ := h
  intro t ht
  cases t with
  | zero => simpa using compte_le_length agents _
  | succ t =>
    have hm : (t + 1) * (D + B) = t * (D + B) + (D + B) := Nat.succ_mul t (D + B)
    have hit := hinv t (by omega)
    by_cases hwa : t * (D + B) ≤ w a
    · have hsub : ∀ b, decide ((t + 1) * (D + B) ≤ w' b) = true →
          decide (t * (D + B) ≤ w b) = true := by
        intro b hb'
        have := hb b
        simp only [decide_eq_true_eq] at hb' ⊢
        omega
      have := compte_lt agents _ _ hsub a ha
        (by simp only [decide_eq_false_iff_not]; omega)
        (by simp only [decide_eq_true_eq]; exact hwa)
      omega
    · have hnul : compte agents (fun b => decide ((t + 1) * (D + B) ≤ w' b)) = 0 := by
        apply compte_zero
        intro b hbm
        have := hmax b hbm
        have := hb b
        simp only [decide_eq_false_iff_not]
        omega
      omega

/-- **Attentes bornées** malgré un choix approché, sans fin. -/
theorem service_approche (D B : Nat) (hD : 0 < D) (w : Nat → α → Nat)
    (h0 : w 0 = fun _ => 0)
    (hs : ∀ k, ServiceApproche agents D B (w k) (w (k + 1))) :
    ∀ k, ∀ b ∈ agents, w k b < agents.length * (D + B) := by
  have hinv : ∀ k, Inv agents D B (w k) := by
    intro k
    induction k with
    | zero =>
      rw [h0]
      intro t ht
      cases t with
      | zero => simpa using compte_le_length agents _
      | succ t =>
        have hz : compte agents
            (fun b => decide ((t + 1) * (D + B) ≤ (fun _ => 0) b)) = 0 :=
          compte_zero agents _ (fun b _ => by
            have : (t + 1) * (D + B) = t * (D + B) + (D + B) := Nat.succ_mul t (D + B)
            simp only [decide_eq_false_iff_not]
            omega)
        omega
    | succ k ih => exact inv_service agents D B hD _ _ (hs k) ih
  intro k b hb
  apply Classical.byContradiction
  intro hn
  have h1 := compte_pos agents
    (fun c => decide (agents.length * (D + B) ≤ w k c)) b hb
    (by simp only [decide_eq_true_eq]; omega)
  have := hinv k agents.length (Nat.le_refl _)
  omega

/-! ## Deux façons d'apprendre sans perdre la garantie -/

/-- **Estimation à `ε` près** : servir le plus critique *selon l'estimation*. -/
theorem estimation_approchee (D ε : Nat) (hD : 0 < D) (w est : Nat → α → Nat)
    (c : Nat → α) (hc : ∀ k, c k ∈ agents) (h0 : w 0 = fun _ => 0)
    (he : ∀ k b, est k b ≤ w k b + ε ∧ w k b ≤ est k b + ε)
    (hmax : ∀ k, ∀ b ∈ agents, est k b ≤ est k (c k))
    (hsert : ∀ k, w (k + 1) (c k) = 0) (hD' : ∀ k b, w (k + 1) b ≤ w k b + D) :
    ∀ k, ∀ b ∈ agents, w k b < agents.length * (D + 2 * ε) :=
  service_approche agents D (2 * ε) hD w h0 fun k =>
    ⟨c k, hc k, fun b hb => by
      have h1 := (he k b).2
      have h2 := (he k (c k)).1
      have h3 := hmax k b hb
      omega, hsert k, hD' k⟩

/-- **Apprentissage libre** : la priorité est l'attente plus une criticité apprise `L`,
plafonnée à `B`. Aucune hypothèse n'est faite sur la façon dont `L` est appris, ni sur sa
justesse. Le système reste coopératif en permanence, à tolérance `n (D + B)`. -/
theorem apprentissage_libre (hc : ∀ a, a ∈ agents) (D B : Nat) (hD : 0 < D)
    (w L : Nat → α → Nat) (c : Nat → α) (h0 : w 0 = fun _ => 0)
    (hL : ∀ k b, L k b ≤ B)
    (hmax : ∀ k b, w k b + L k b ≤ w k (c k) + L k (c k))
    (hsert : ∀ k, w (k + 1) (c k) = 0) (hD' : ∀ k b, w (k + 1) b ≤ w k b + D) (k : Nat) :
    MilieuInterieurCooperatif (systemeDe (fun a => w k a < agents.length * (D + B))) ∧
    FonctionnellementAdequat (systemeDe (fun a => w k a < agents.length * (D + B))) := by
  have h := service_approche agents D B hD w h0 (fun k =>
    ⟨c k, hc _, fun b _ => by
      have h1 := hmax k b
      have h2 := hL k (c k)
      omega, hsert k, hD' k⟩) k
  have hm := (mic_ssi (fun a => w k a < agents.length * (D + B))).mpr
    (fun a => h a (hc a))
  exact ⟨hm, (adequat_ssi _).mpr hm⟩

/-! ## Une borne bien plus fine, pour l'attente mesurée en temps

Quand la criticité de base est le temps écoulé depuis la dernière visite, toutes les
attentes montent au même rythme. Un agent qui a doublé `b` une fois ne peut plus le
refaire : le plafond `B` ne se paie qu'une fois, et non `n` fois. -/

/-- Le suivi des visites par un agent qui décide. `T k` est la date de la décision `k`,
`der k x` la date de la dernière visite connue de `x`. -/
structure Suivi (D B : Nat) where
  T       : Nat → Nat
  der     : Nat → α → Nat
  c       : Nat → α
  L       : Nat → α → Nat
  mem     : ∀ k, c k ∈ agents
  avance  : ∀ k, T k ≤ T (k + 1) ∧ T (k + 1) ≤ T k + D
  passe   : ∀ k x, der k x ≤ T k
  debut   : ∀ x, T 0 ≤ der 0 x + B
  /-- La criticité apprise est quelconque, mais plafonnée. -/
  plafond : ∀ k x, L k x ≤ B
  /-- On choisit la plus grande priorité : attente + criticité apprise. -/
  choix   : ∀ k x, (T k - der k x) + L k x ≤ (T k - der k (c k)) + L k (c k)
  /-- Le besoin choisi est visité avant la décision suivante. -/
  visite  : ∀ k, der (k + 1) (c k) = T (k + 1)
  /-- Pour les autres, rien ne change, ou un voisin apprend une visite assez récente. -/
  message : ∀ k x, der (k + 1) x = der k x ∨
    (der k x ≤ der (k + 1) x ∧ T (k + 1) ≤ der (k + 1) x + B)

/-- **Oubli borné** : aucun besoin ne reste sans visite connue plus de `B + (n - 1) D`,
quoi que les agents aient appris, juste ou faux. -/
theorem oubli_borne (D B : Nat) (S : Suivi agents D B) (k : Nat) (b : α)
    (hb : b ∈ agents) : S.T k ≤ S.der k b + B + (agents.length - 1) * D := by
  -- les besoins encore assez anciens pour passer devant une visite datée de `s`
  let V := fun k s => compte agents (fun x => decide (S.der k x ≤ s + B))
  have hVpos : ∀ k b, b ∈ agents → 1 ≤ V k (S.der k b) := fun k b hb =>
    compte_pos agents _ b hb (by simp only [decide_eq_true_eq]; omega)
  have key : ∀ k, ∀ b ∈ agents, S.T k ≤ S.der k b + B ∨
      S.T k + D * V k (S.der k b) ≤ S.der k b + B + D * agents.length := by
    intro k
    induction k with
    | zero => intro b _; exact Or.inl (S.debut b)
    | succ k ih =>
      intro b hb
      by_cases hrec : S.T (k + 1) ≤ S.der (k + 1) b + B
      · exact Or.inl hrec
      · right
        have hs : S.der (k + 1) b = S.der k b := by
          rcases S.message k b with h | h
          · exact h
          · exact absurd h.2 hrec
        rw [hs] at hrec ⊢
        have hel : S.der k (S.c k) ≤ S.der k b + B := by
          have h1 := S.choix k b
          have h2 := S.plafond k (S.c k)
          have h3 := S.passe k b
          have h4 := S.passe k (S.c k)
          omega
        have hlt : V (k + 1) (S.der k b) + 1 ≤ V k (S.der k b) := by
          refine compte_lt agents _ _ (fun x hx => ?_) (S.c k) (S.mem k) ?_ ?_
          · simp only [decide_eq_true_eq] at hx ⊢
            rcases S.message k x with h | h
            · omega
            · omega
          · have := S.visite k
            simp only [decide_eq_false_iff_not]
            omega
          · simp only [decide_eq_true_eq]; exact hel
        have hT := (S.avance k).2
        have hm : D * (V (k + 1) (S.der k b) + 1) ≤ D * V k (S.der k b) :=
          Nat.mul_le_mul_left D hlt
        rw [Nat.mul_succ] at hm
        rcases ih b hb with h | h
        · have hn : D * V k (S.der k b) ≤ D * agents.length :=
            Nat.mul_le_mul_left D (compte_le_length agents _)
          omega
        · omega
  have hlen : 1 ≤ agents.length := by
    cases agents with
    | nil => cases hb
    | cons a l => simp
  have hmul : D * agents.length = (agents.length - 1) * D + D := by
    obtain ⟨m, hm⟩ : ∃ m, agents.length = m + 1 := ⟨agents.length - 1, by omega⟩
    rw [hm, Nat.add_sub_cancel, Nat.mul_succ, Nat.mul_comm]
  rcases key k b hb with h | h
  · omega
  · have h1 : D * 1 ≤ D * V k (S.der k b) := Nat.mul_le_mul_left D (hVpos k b hb)
    omega

/-- **Aucune rupture** : si un besoin est rempli à chaque visite et se vide d'au plus `r`
par tour, une réserve plus grande que `r (B + (n - 1) D)` ne tombe jamais à zéro. -/
theorem jamais_vide (D B r C : Nat) (S : Suivi agents D B) (niv : Nat → α → Nat)
    (hn : ∀ k x, C ≤ niv k x + r * (S.T k - S.der k x))
    (hC : r * (B + (agents.length - 1) * D) < C) (k : Nat) (b : α) (hb : b ∈ agents) :
    0 < niv k b := by
  have h1 := oubli_borne agents D B S k b hb
  have h2 := hn k b
  have h3 : r * (S.T k - S.der k b) ≤ r * (B + (agents.length - 1) * D) :=
    Nat.mul_le_mul_left r (by omega)
  omega

/-! ## Pourquoi il faut explorer -/

/-- **Sans exploration, l'erreur est stable.** On sert le plus critique selon
l'estimation, et on n'apprend que de ce qu'on visite. Si `a` est sous-estimé une fois, et
si un autre `b` reste estimé plus haut, `a` n'est jamais servi : son attente dépasse toute
borne, quelle que soit sa vraie criticité. -/
theorem sans_exploration (est w : Nat → α → Nat) (c : Nat → α) (a b : α) (m : Nat)
    (hmax : ∀ k x, est k x ≤ est k (c k))
    (happrend : ∀ k x, x ≠ c k → est (k + 1) x = est k x)
    (ha : est 0 a < m) (hb : ∀ k, m ≤ est k b)
    (hw : ∀ k x, x ≠ c k → w (k + 1) x = w k x + 1) :
    ∀ k, c k ≠ a ∧ est k a = est 0 a ∧ w k a = w 0 a + k := by
  have jamais : ∀ k, est k a = est 0 a → c k ≠ a := by
    intro k hk e
    have h1 := hmax k b
    have h2 := hb k
    rw [e] at h1
    omega
  have key : ∀ k, est k a = est 0 a ∧ w k a = w 0 a + k := by
    intro k
    induction k with
    | zero => exact ⟨rfl, rfl⟩
    | succ k ih =>
      have hne : a ≠ c k := fun e => jamais k ih.1 e.symm
      refine ⟨(happrend k a hne).trans ih.1, ?_⟩
      have := hw k a hne
      omega
  intro k
  exact ⟨jamais k (key k).1, key k⟩

/-- **L'inconnu est critique** : si un agent jamais visité est estimé au maximum `M`, et
tout agent visité strictement en dessous, alors après `n` décisions plus personne n'est
inconnu. -/
theorem inconnu_critique (M : Nat) (est : Nat → α → Nat) (c : Nat → α)
    (hc : ∀ k, c k ∈ agents) (hmax : ∀ k, ∀ x ∈ agents, est k x ≤ est k (c k))
    (hvu : ∀ k, est (k + 1) (c k) < M)
    (hautre : ∀ k x, est k x < M → est (k + 1) x < M) :
    ∀ x ∈ agents, est agents.length x < M := by
  have key : ∀ k, compte agents (fun x => decide (M ≤ est k x)) + k ≤ agents.length ∨
      ∀ x ∈ agents, est k x < M := by
    intro k
    induction k with
    | zero => exact Or.inl (by simpa using compte_le_length agents _)
    | succ k ih =>
      by_cases hall : ∀ x ∈ agents, est k x < M
      · exact Or.inr fun x hx => hautre k x (hall x hx)
      · left
        have hk := ih.resolve_right hall
        have hex : ∃ x ∈ agents, M ≤ est k x := by
          apply Classical.byContradiction
          intro hn
          exact hall fun x hx => Nat.lt_of_not_le fun h => hn ⟨x, hx, h⟩
        obtain ⟨x, hx, hMx⟩ := hex
        have hck : M ≤ est k (c k) := Nat.le_trans hMx (hmax k x hx)
        have hsub : ∀ y, decide (M ≤ est (k + 1) y) = true →
            decide (M ≤ est k y) = true := by
          intro y hy
          simp only [decide_eq_true_eq] at hy ⊢
          apply Nat.le_of_not_lt
          intro h
          have := hautre k y h
          omega
        have := compte_lt agents _ _ hsub (c k) (hc k)
          (by have := hvu k; simp only [decide_eq_false_iff_not]; omega)
          (by simp only [decide_eq_true_eq]; exact hck)
        omega
  rcases key agents.length with h | h
  · intro x hx
    apply Nat.lt_of_not_le
    intro hn
    have := compte_pos agents (fun y => decide (M ≤ est agents.length y)) x hx
      (by simp only [decide_eq_true_eq]; exact hn)
    omega
  · exact h

/-! ## Un nombre fini de surprises -/

open Classical in
/-- On visite `x` et on y observe `o` : la borne apprise monte si elle était trop basse. -/
noncomputable def apprendre (est : α → Nat) (x : α) (o : Nat) : α → Nat :=
  fun y => if y = x then Nat.max (est y) o else est y

/-- Nombre de surprises (une observation au-dessus de la borne apprise) parmi les `k`
premières visites. -/
def surprises (est : Nat → α → Nat) (x : Nat → α) (o : Nat → Nat) : Nat → Nat
  | 0     => 0
  | k + 1 => surprises est x o k + (if est k (x k) < o k then 1 else 0)

/-- **Surprises bornées** : si la vraie demande ne dépasse jamais `R`, la borne apprise
n'est mise en défaut qu'au plus `n R` fois, quel que soit l'ordre des visites et même si
la demande change sans cesse. -/
theorem surprises_bornees (hc : ∀ a, a ∈ agents) (hn : agents.Nodup) (R : Nat)
    (est : Nat → α → Nat) (x : Nat → α) (o : Nat → Nat) (hR : ∀ k, o k ≤ R)
    (h0 : ∀ a, est 0 a ≤ R)
    (h : ∀ k, est (k + 1) = apprendre (est k) (x k) (o k)) (k : Nat) :
    surprises est x o k ≤ agents.length * R := by
  have hle : ∀ k a, est k a ≤ R := by
    intro k
    induction k with
    | zero => exact h0
    | succ k ih =>
      intro a
      rw [h k]
      unfold apprendre
      by_cases ha : a = x k
      · simp only [ha, ite_true]; exact Nat.max_le.mpr ⟨ih _, hR k⟩
      · simp only [ha, ite_false]; exact ih a
  have key : ∀ k, surprises est x o k + somme agents (fun a => R - est k a) ≤
      somme agents (fun a => R - est 0 a) := by
    intro k
    induction k with
    | zero => simp [surprises]
    | succ k ih =>
      have hs := Fourmis.somme_un agents hn (fun a => R - est k a)
        (fun a => R - est (k + 1) a) (x k) (hc _) (fun b hb => by
          show R - est (k + 1) b = R - est k b
          rw [h k]; unfold apprendre; simp only [hb, ite_false])
      have hx : est (k + 1) (x k) = Nat.max (est k (x k)) (o k) := by
        rw [h k]; unfold apprendre; simp only [ite_true]
      have h1 := hle k (x k)
      have h2 := hR k
      unfold surprises
      by_cases hlt : est k (x k) < o k
      · have : Nat.max (est k (x k)) (o k) = o k := Nat.max_eq_right (Nat.le_of_lt hlt)
        simp only [hlt, ite_true]
        rw [this] at hx
        simp only [hx] at hs
        omega
      · have : Nat.max (est k (x k)) (o k) = est k (x k) :=
          Nat.max_eq_left (Nat.le_of_not_lt hlt)
        simp only [hlt, ite_false]
        rw [this] at hx
        simp only [hx] at hs
        omega
  have h1 := key k
  have h2 := Fourmis.somme_const_le agents (fun a => R - est 0 a) R (fun a => Nat.sub_le _ _)
  omega

end Apprentissage
end AMAS
