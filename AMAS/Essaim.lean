import AMAS.Criticite
import AMAS.Ignorance
import AMAS.Fourmis
import AMAS.Symbiose

/-! # Un essaim qui prend une forme et se répare

Des robots occupent les cases d'un terrain quelconque (un graphe), au plus un par
case. Ils doivent remplir une **forme**. Quand des robots disparaissent, ceux qui
restent referment la blessure.

Chaque case de la forme qui est vide est un **trou**. Un trou connaît sa distance
`d` à la réserve la plus proche (un robot en trop, au contact de la forme). Trois
gestes, tous entre cases voisines :

* `approche` : un robot en trop avance vers la forme ;
* `entre`    : un robot en trop, au contact d'un trou, le bouche ;
* `comble`   : un robot de la forme bouche un trou voisin plus éloigné que lui de la
  réserve. Le trou prend sa place : il **recule vers la réserve**.

Résultats, pour tout terrain, toute forme connexe et tout ordre des gestes :

* la règle « aider le plus critique » est respectée par les trois gestes
  (`essaim_aide_critique`) ;
* la forme est atteinte dès qu'il y a assez de robots (`essaim_adequat`), et
  l'essaim ne s'agite jamais sans fin (`essaim_termine`) ;
* le nombre total de gestes est borné par un polynôme (`essaim_borne`) ;
* un essaim bloqué devant un trou **sait** qu'il manque de robots
  (`blocage_certifie`) ;
* même avec des distances fausses, aucun robot n'est perdu et aucune case remplie
  n'est reperdue au total (`champ_faux_sans_perte`). -/

namespace AMAS
namespace Essaim

open Fourmis (somme_un somme_gain somme_const_le)

/-! ## Plus petit rang où une propriété est vraie -/

open Classical in
/-- Plus petit `k < n` qui vérifie `P`, ou `n` s'il n'y en a pas. -/
noncomputable def premier : (Nat → Prop) → Nat → Nat
  | _, 0     => 0
  | P, n + 1 => if P 0 then 0 else 1 + premier (fun k => P (k + 1)) n

theorem premier_le (P : Nat → Prop) (n : Nat) : premier P n ≤ n := by
  induction n generalizing P with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    unfold premier
    split
    · exact Nat.zero_le _
    · have := ih (fun k => P (k + 1)); omega

theorem premier_vrai (P : Nat → Prop) (n : Nat) (h : premier P n < n) :
    P (premier P n) := by
  induction n generalizing P with
  | zero => omega
  | succ n ih =>
    unfold premier at h ⊢
    by_cases h0 : P 0
    · simp [h0]
    · simp only [h0, ite_false] at h ⊢
      have := ih (fun k => P (k + 1)) (by omega)
      rw [Nat.add_comm]
      exact this

theorem premier_min (P : Nat → Prop) (n k : Nat) (hk : P k) : premier P n ≤ k := by
  induction n generalizing P k with
  | zero => exact Nat.zero_le _
  | succ n ih =>
    unfold premier
    by_cases h0 : P 0
    · simp [h0]
    · simp only [h0, ite_false]
      cases k with
      | zero => exact absurd hk h0
      | succ k => have := ih (fun k => P (k + 1)) k hk; omega

theorem premier_mono (P Q : Nat → Prop) (n : Nat) (h : ∀ k, P k → Q k) :
    premier Q n ≤ premier P n := by
  by_cases hp : premier P n < n
  · exact premier_min Q n _ (h _ (premier_vrai P n hp))
  · have := premier_le Q n; omega

/-! ## Le terrain et la forme -/

/-- Un chemin de `k` pas dans un ensemble `S`, de `a` à `b`. -/
inductive Chemin {α : Type} (v : α → α → Prop) (S : α → Prop) : Nat → α → α → Prop
  | ici (a : α) : Chemin v S 0 a a
  | pas {a b c : α} {k : Nat} : v a b → S b → Chemin v S k b c → Chemin v S (k + 1) a c

/-- Un terrain fini et une forme à remplir. -/
structure Forme where
  Case    : Type
  cases   : List Case
  complet : ∀ c, c ∈ cases
  simple  : cases.Nodup
  voisin  : Case → Case → Prop
  sym     : ∀ a b, voisin a b → voisin b a
  /-- Les cases à remplir. -/
  S       : Case → Prop
  /-- Distance d'une case extérieure à la forme. -/
  g       : Case → Nat
  g_pos   : ∀ c, ¬ S c → 0 < g c
  /-- Depuis l'extérieur, on peut toujours se rapprocher de la forme. -/
  g_un    : ∀ c, ¬ S c → g c = 1 → ∃ b, voisin c b ∧ S b
  g_suit  : ∀ c, ¬ S c → 1 < g c → ∃ b, voisin c b ∧ ¬ S b ∧ g b < g c
  /-- Une case extérieure qui touche la forme est à distance 1. -/
  g_bord  : ∀ c b, ¬ S c → voisin c b → S b → g c = 1
  /-- Longueur maximale d'un plus court chemin dans la forme. -/
  M       : Nat
  /-- La forme est d'un seul tenant. -/
  connexe : ∀ a b, S a → S b → ∃ k, k < M ∧ Chemin voisin S k a b

variable (F : Forme)

/-- Une case vide de la forme. -/
def Trou (x : F.Case → Bool) (c : F.Case) : Prop := F.S c ∧ x c = false

/-- Un robot hors de la forme. -/
def EnTrop (x : F.Case → Bool) (c : F.Case) : Prop := ¬ F.S c ∧ x c = true

/-- La case `c` de la forme touche un robot en trop. -/
def Contact (x : F.Case → Bool) (c : F.Case) : Prop :=
  ∃ e, F.voisin c e ∧ EnTrop F x e

/-- La réserve est à `k` pas de `c`, en restant dans la forme. -/
def Reserve (x : F.Case → Bool) (c : F.Case) (k : Nat) : Prop :=
  ∃ b, Chemin F.voisin F.S k c b ∧ F.S b ∧ Contact F x b

/-- Distance de `c` à la réserve (`M` s'il n'y en a pas). -/
noncomputable def d (x : F.Case → Bool) (c : F.Case) : Nat :=
  premier (Reserve F x c) F.M

theorem d_le (x : F.Case → Bool) (c : F.Case) : d F x c ≤ F.M := premier_le _ _

open Classical in
/-- Le robot de la case `a` va dans la case `b`. -/
noncomputable def bouge (x : F.Case → Bool) (a b : F.Case) : F.Case → Bool :=
  fun c => if c = b then true else if c = a then false else x c

theorem bouge_vers (x : F.Case → Bool) (a b : F.Case) : bouge F x a b b = true := by
  simp [bouge]

theorem bouge_de (x : F.Case → Bool) (a b : F.Case) (h : a ≠ b) :
    bouge F x a b a = false := by
  simp [bouge, h]

theorem bouge_autre (x : F.Case → Bool) (a b c : F.Case) (ha : c ≠ a) (hb : c ≠ b) :
    bouge F x a b c = x c := by
  simp [bouge, ha, hb]

/-! ## Le protocole -/

/-- Les trois gestes. Chacun déplace un robot vers une case voisine vide. -/
inductive Geste (x : F.Case → Bool) : (F.Case → Bool) → Prop
  | approche (a b : F.Case) (hv : F.voisin a b) (ha : EnTrop F x a)
      (hb : ¬ F.S b) (hvide : x b = false) (hg : F.g b < F.g a)
      (appel : ∃ c, Trou F x c) : Geste x (bouge F x a b)
  | entre (a b : F.Case) (hv : F.voisin a b) (ha : EnTrop F x a)
      (hb : Trou F x b) : Geste x (bouge F x a b)
  | comble (a b : F.Case) (hv : F.voisin a b) (ha : F.S a) (hplein : x a = true)
      (hb : Trou F x b) (hd : d F x a < d F x b) : Geste x (bouge F x a b)

/-- Dans la forme, les robots qui bougent ne changent pas la réserve. -/
theorem entrop_dedans (x : F.Case → Bool) (a b : F.Case) (ha : F.S a) (hb : F.S b)
    (c : F.Case) : EnTrop F (bouge F x a b) c ↔ EnTrop F x c := by
  unfold EnTrop
  constructor
  · intro h
    have h1 : c ≠ a := fun e => h.1 (e ▸ ha)
    have h2 : c ≠ b := fun e => h.1 (e ▸ hb)
    exact ⟨h.1, by rw [← bouge_autre F x a b c h1 h2]; exact h.2⟩
  · intro h
    have h1 : c ≠ a := fun e => h.1 (e ▸ ha)
    have h2 : c ≠ b := fun e => h.1 (e ▸ hb)
    exact ⟨h.1, by rw [bouge_autre F x a b c h1 h2]; exact h.2⟩

theorem contact_mono (x y : F.Case → Bool) (c : F.Case)
    (h : ∀ e, F.voisin c e → EnTrop F x e → EnTrop F y e) :
    Contact F x c → Contact F y c := by
  rintro ⟨e, he, ht⟩
  exact ⟨e, he, h e he ht⟩

theorem d_mono (x y : F.Case → Bool)
    (h : ∀ c, F.S c → Contact F x c → Contact F y c) (c : F.Case) :
    d F y c ≤ d F x c :=
  premier_mono _ _ _ fun _ ⟨b, hb, hs, hc⟩ => ⟨b, hb, hs, h b hs hc⟩

/-- Un geste dans la forme ne change aucune distance : tous ceux d'un même tour
peuvent donc utiliser les mêmes distances. -/
theorem d_comble (x : F.Case → Bool) (a b : F.Case) (ha : F.S a) (hb : F.S b)
    (c : F.Case) : d F (bouge F x a b) c = d F x c :=
  Nat.le_antisymm
    (d_mono F _ _ (fun c _ => contact_mono F _ _ c
      fun e _ he => (entrop_dedans F x a b ha hb e).mpr he) c)
    (d_mono F _ _ (fun c _ => contact_mono F _ _ c
      fun e _ he => (entrop_dedans F x a b ha hb e).mp he) c)

/-- Un robot qui s'approche ne rallonge aucune distance. -/
theorem d_approche (x : F.Case → Bool) (a b : F.Case) (ha : EnTrop F x a)
    (hb : ¬ F.S b) (hg : F.g b < F.g a) (c : F.Case) :
    d F (bouge F x a b) c ≤ d F x c := by
  apply d_mono
  intro c hc
  apply contact_mono
  intro e he ht
  have hb0 := F.g_pos b hb
  have hea : e ≠ a := by
    intro h
    subst h
    have := F.g_bord e c ht.1 (F.sym _ _ he) hc
    omega
  by_cases heb : e = b
  · subst heb; exact ⟨hb, bouge_vers F x a e⟩
  · exact ⟨ht.1, by rw [bouge_autre F x a b e hea heb]; exact ht.2⟩

/-! ## Instance du cadre -/

/-- L'environnement juge la forme : est-elle remplie ? -/
def envE : Environnement where
  Fonction := Prop
  adequat  := fun p => p

/-- La forme est remplie. -/
def Remplie (x : F.Case → Bool) : Prop := ∀ c, F.S c → x c = true

/-- Les agents sont les cases du terrain. Une case de la forme attend un robot ; une
case extérieure occupée porte un robot inutile tant qu'un trou appelle. -/
def dynE : Dynamique envE where
  Agent       := F.Case
  Signal      := Unit
  Local       := Bool
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x c _ => ¬ Trou F x c ∧ ¬ (EnTrop F x c ∧ ∃ b, Trou F x b)
  fonction    := fun x => Remplie F x
  pas         := Geste F

open Classical in
/-- Criticité : un trou loin de la réserve est plus critique ; un robot inutile l'est
plus que tous les trous, et d'autant plus qu'il est loin de la forme. -/
noncomputable def critE (x : F.Case → Bool) (c : F.Case) : Nat :=
  if Trou F x c then 1 + d F x c
  else if EnTrop F x c ∧ ∃ b, Trou F x b then F.M + 1 + F.g c
  else 0

theorem crit_trou (x : F.Case → Bool) (c : F.Case) (h : Trou F x c) :
    critE F x c = 1 + d F x c := by simp [critE, h]

theorem crit_trop (x : F.Case → Bool) (c : F.Case) (h : EnTrop F x c)
    (ht : ∃ b, Trou F x b) : critE F x c = F.M + 1 + F.g c := by
  have : ¬ Trou F x c := fun h' => h.1 h'.1
  unfold critE
  simp only [this, ite_false]
  simp [h, ht]

theorem crit_zero (x : F.Case → Bool) (c : F.Case) (h1 : ¬ Trou F x c)
    (h2 : ¬ (EnTrop F x c ∧ ∃ b, Trou F x b)) : critE F x c = 0 := by
  unfold critE
  simp only [h1, h2, ite_false]

/-- Dans la forme, la criticité ne dépasse pas `M + 1`. -/
theorem crit_dedans (x : F.Case → Bool) (c : F.Case) (h : F.S c) :
    critE F x c ≤ F.M + 1 := by
  by_cases ht : Trou F x c
  · rw [crit_trou F x c ht]; have := d_le F x c; omega
  · rw [crit_zero F x c ht (fun h' => h'.1.1 h)]; exact Nat.zero_le _

noncomputable def critereE : Dynamique.Criticite (dynE F) where
  cr      := critE F
  agents  := F.cases
  complet := F.complet
  nul_ssi_coop := by
    intro x c
    change F.Case → Bool at x
    constructor
    · intro h s hs
      have h' : critE F x c = 0 := h
      rcases hs.2 with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · apply h1
        constructor
        · intro ht; rw [crit_trou F x c ht] at h'; omega
        · intro ht; rw [crit_trop F x c ht.1 ht.2] at h'; omega
    · intro h
      have hc : ¬ Trou F x c ∧ ¬ (EnTrop F x c ∧ ∃ b, Trou F x b) :=
        Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
      exact crit_zero F x c hc.1 hc.2

/-- Hors des deux cases du geste, un robot en trop le reste, ni plus ni moins. -/
theorem crit_dehors (x : F.Case → Bool) (a b c : F.Case) (hc : ¬ F.S c)
    (ha : c ≠ a) (hb : c ≠ b) (ht : ∃ t, Trou F x t) :
    critE F (bouge F x a b) c ≤ critE F x c := by
  by_cases h : EnTrop F (bouge F x a b) c ∧ ∃ t, Trou F (bouge F x a b) t
  · have hx : EnTrop F x c := ⟨hc, by rw [← bouge_autre F x a b c ha hb]; exact h.1.2⟩
    rw [crit_trop F _ c h.1 h.2, crit_trop F x c hx ht]
    exact Nat.le_refl _
  · rw [crit_zero F _ c (fun h' => hc h'.1) h]; exact Nat.zero_le _

/-- **La règle est respectée par le protocole** : chaque geste aide un agent critique
sans en rendre aucun aussi critique que lui. -/
theorem essaim_aide_critique : (critereE F).AideCritique := by
  intro x y h
  change F.Case → Bool at x y
  show ∃ a, critE F y a < critE F x a ∧
    ∀ b, critE F y b ≤ critE F x b ∨ critE F y b < critE F x a
  cases h with
  | approche a b hv ha hb hvide hg appel =>
    have hab : a ≠ b := fun e => by subst e; omega
    have hxa := crit_trop F x a ha appel
    have hya : critE F (bouge F x a b) a = 0 :=
      crit_zero F _ a (fun h => ha.1 h.1)
        (fun h => by have := h.1.2; rw [bouge_de F x a b hab] at this; cases this)
    refine ⟨a, by omega, fun c => ?_⟩
    by_cases hc : F.S c
    · have := crit_dedans F (bouge F x a b) c hc
      have := F.g_pos a ha.1
      right; omega
    · by_cases hca : c = a
      · subst hca; left; omega
      · by_cases hcb : c = b
        · subst hcb
          right
          by_cases h : EnTrop F (bouge F x a c) c ∧ ∃ t, Trou F (bouge F x a c) t
          · rw [crit_trop F _ c h.1 h.2]; omega
          · rw [crit_zero F _ c (fun h' => hc h'.1) h]; omega
        · exact Or.inl (crit_dehors F x a b c hc hca hcb appel)
  | entre a b hv ha hb =>
    have hab : a ≠ b := fun e => ha.1 (e ▸ hb.1)
    have hxa := crit_trop F x a ha ⟨b, hb⟩
    have hya : critE F (bouge F x a b) a = 0 :=
      crit_zero F _ a (fun h => ha.1 h.1)
        (fun h => by have := h.1.2; rw [bouge_de F x a b hab] at this; cases this)
    refine ⟨a, by omega, fun c => ?_⟩
    by_cases hc : F.S c
    · have := crit_dedans F (bouge F x a b) c hc
      have := F.g_pos a ha.1
      right; omega
    · by_cases hca : c = a
      · subst hca; left; omega
      · exact Or.inl (crit_dehors F x a b c hc hca (fun e => hc (e ▸ hb.1)) ⟨b, hb⟩)
  | comble a b hv ha hplein hb hd =>
    have hab : a ≠ b := fun e => by subst e; omega
    have hxb := crit_trou F x b hb
    have hyb : critE F (bouge F x a b) b = 0 :=
      crit_zero F _ b
        (fun h => by have := h.2; rw [bouge_vers F x a b] at this; cases this)
        (fun h => h.1.1 hb.1)
    refine ⟨b, by omega, fun c => ?_⟩
    by_cases hc : F.S c
    · by_cases ht : Trou F (bouge F x a b) c
      · rw [crit_trou F _ c ht, d_comble F x a b ha hb.1 c]
        by_cases hca : c = a
        · subst hca; right; omega
        · left
          have hcb : c ≠ b := fun e => by
            have := ht.2; rw [e, bouge_vers F x a b] at this; cases this
          have : Trou F x c := ⟨hc, by rw [← bouge_autre F x a b c hca hcb]; exact ht.2⟩
          rw [crit_trou F x c this]; exact Nat.le_refl _
      · left; rw [crit_zero F _ c ht (fun h' => h'.1.1 hc)]; exact Nat.zero_le _
    · exact Or.inl (crit_dehors F x a b c hc (fun e => hc (e ▸ ha))
        (fun e => hc (e ▸ hb.1)) ⟨b, hb⟩)

/-! ## Compter les robots -/

/-- 1 si la case est occupée. -/
def un (x : F.Case → Bool) (c : F.Case) : Nat := if x c = true then 1 else 0

/-- Nombre de robots. -/
def robots (x : F.Case → Bool) : Nat := somme F.cases (un F x)

open Classical in
/-- 1 si la case appartient à la forme. -/
noncomputable def place (c : F.Case) : Nat := if F.S c then 1 else 0

/-- Nombre de cases à remplir. -/
noncomputable def taille : Nat := somme F.cases (place F)

/-- Bouger un robot vers une case vide change deux termes d'une somme. -/
theorem somme_bouge (X Y : F.Case → Nat) (a b : F.Case) (hab : a ≠ b)
    (h : ∀ c, c ≠ a → c ≠ b → Y c = X c) :
    somme F.cases Y + X a + X b = somme F.cases X + Y a + Y b := by
  let Z : F.Case → Nat := open Classical in fun c => if c = a then Y a else X c
  have hZa : Z a = Y a := by simp [Z]
  have hZb : Z b = X b := by simp [Z, Ne.symm hab]
  have h1 := somme_un F.cases F.simple X Z a (F.complet a) (fun c hc => by simp [Z, hc])
  have h2 := somme_un F.cases F.simple Z Y b (F.complet b) (fun c hc => by
    by_cases hca : c = a
    · subst hca; exact hZa.symm
    · simp [Z, hca, h c hca hc])
  omega

theorem robots_bouge (x : F.Case → Bool) (a b : F.Case) (ha : x a = true)
    (hb : x b = false) : robots F (bouge F x a b) = robots F x := by
  have hab : a ≠ b := fun e => by subst e; rw [ha] at hb; cases hb
  have := somme_bouge F (un F x) (un F (bouge F x a b)) a b hab
    (fun c h1 h2 => by simp [un, bouge_autre F x a b c h1 h2])
  simp only [un, bouge_vers, bouge_de F x a b hab, ha, hb] at this
  unfold robots
  have e2 : (if false = true then 1 else 0) = 0 := rfl
  simp only [e2, ite_true] at this
  exact (by omega : somme F.cases (un F (bouge F x a b)) = somme F.cases (un F x))

/-- **Aucun robot n'est créé, perdu ni superposé.** -/
theorem robots_conserve (x y : F.Case → Bool) (h : Geste F x y) :
    robots F y = robots F x := by
  cases h with
  | approche a b hv ha hb hvide hg appel => exact robots_bouge F x a b ha.2 hvide
  | entre a b hv ha hb => exact robots_bouge F x a b ha.2 hb.2
  | comble a b hv ha hplein hb hd => exact robots_bouge F x a b hplein hb.2

/-- Un trou et assez de robots : il y en a un en trop. -/
theorem existe_en_trop (x : F.Case → Bool) (hn : taille F ≤ robots F x)
    (ht : ∃ c, Trou F x c) : ∃ e, EnTrop F x e := by
  apply Classical.byContradiction
  intro h
  obtain ⟨c, hc⟩ := ht
  have hle : ∀ b, un F x b ≤ place F b := by
    intro b
    by_cases hb : F.S b
    · simp only [un, place, hb, ite_true]; split <;> omega
    · have : ¬ x b = true := fun h' => h ⟨b, hb, h'⟩
      simp [un, this]
  have := Symbiose.somme_lt F.cases (un F x) (place F) hle c (F.complet c)
    (by simp [un, place, hc.1, hc.2])
  unfold taille robots at hn
  omega

/-! ## Progrès -/

/-- Plus petit élément d'une mesure parmi ceux qui vérifient `Q`. -/
theorem existe_min {α : Type} (Q : α → Prop) (f : α → Nat) (h : ∃ a, Q a) :
    ∃ a, Q a ∧ ∀ b, Q b → f a ≤ f b := by
  obtain ⟨a, ha⟩ := h
  suffices H : ∀ n a, Q a → f a ≤ n → ∃ a, Q a ∧ ∀ b, Q b → f a ≤ f b from
    H _ a ha (Nat.le_refl _)
  intro n
  induction n with
  | zero => intro a ha h0; exact ⟨a, ha, fun b _ => by omega⟩
  | succ n ih =>
    intro a ha hn
    by_cases hb : ∃ b, Q b ∧ f b < f a
    · obtain ⟨b, hqb, hlt⟩ := hb
      exact ih b hqb (by omega)
    · exact ⟨a, ha, fun b hqb => Nat.le_of_not_lt fun hlt => hb ⟨b, hqb, hlt⟩⟩

/-- Avec une réserve au contact, une distance est atteinte par un chemin. -/
theorem reserve_atteinte (x : F.Case → Bool) (c b : F.Case) (hc : F.S c) (hb : F.S b)
    (hct : Contact F x b) : d F x c < F.M ∧ Reserve F x c (d F x c) := by
  obtain ⟨k, hk, hp⟩ := F.connexe c b hc hb
  have h1 : d F x c ≤ k := premier_min _ _ k ⟨b, hp, hb, hct⟩
  have h2 : d F x c < F.M := by omega
  exact ⟨h2, premier_vrai _ _ h2⟩

/-- **Progrès** : tant qu'il reste un trou et un robot en trop, un geste est
possible. -/
theorem essaim_progres (x : F.Case → Bool) (ht : ∃ c, Trou F x c)
    (he : ∃ e, EnTrop F x e) : ∃ y, Geste F x y := by
  obtain ⟨e, he, hemin⟩ := existe_min (EnTrop F x) F.g he
  by_cases hg : F.g e = 1
  · obtain ⟨b, hv, hb⟩ := F.g_un e he.1 hg
    have hct : Contact F x b := ⟨e, F.sym _ _ hv, he⟩
    obtain ⟨t, ht, htmin⟩ := existe_min (Trou F x) (d F x) ht
    obtain ⟨hlt, b', hp, hb', hct'⟩ := reserve_atteinte F x t b ht.1 hb hct
    generalize hk : d F x t = k at *
    cases hp with
    | ici =>
      obtain ⟨e', hv', he'⟩ := hct'
      exact ⟨_, .entre e' t (F.sym _ _ hv') he' ht⟩
    | @pas _ n _ j hv' hn hp' =>
      have hdn : d F x n ≤ j := premier_min _ _ j ⟨b', hp', hb', hct'⟩
      have hplein : x n = true := by
        cases hxn : x n with
        | true => rfl
        | false => have := htmin n ⟨hn, hxn⟩; omega
      exact ⟨_, .comble n t (F.sym _ _ hv') hn hplein ht (by omega)⟩
  · have h0 := F.g_pos e he.1
    obtain ⟨b, hv, hb, hlt⟩ := F.g_suit e he.1 (by omega)
    have hvide : x b = false := by
      cases hxb : x b with
      | false => rfl
      | true => have := hemin b ⟨hb, hxb⟩; omega
    exact ⟨_, .approche e b hv he hb hvide hlt ht⟩

/-! ## Les résultats -/

/-- Le milieu intérieur est coopératif exactement quand la forme est remplie. -/
theorem cooperatif_ssi_remplie (x : F.Case → Bool) :
    MilieuInterieurCooperatif ((dynE F).config x) ↔ Remplie F x := by
  constructor
  · intro h c hc
    cases hx : x c with
    | true => rfl
    | false =>
      exact absurd (h c) fun h' =>
        h' () ⟨trivial, Or.inr (Or.inr fun hu => hu.1 ⟨hc, hx⟩)⟩
  · intro h c s hs
    have hn : ∀ b, ¬ Trou F x b := fun b hb => by
      have := h b hb.1; rw [hb.2] at this; cases this
    rcases hs.2 with h1 | h1 | h1
    · exact h1 trivial
    · exact h1 trivial
    · exact h1 ⟨hn c, fun h' => h'.2.elim hn⟩

/-- **Terminaison** : aucune suite infinie de gestes, qu'il y ait assez de robots ou
non, quel que soit l'ordre. -/
theorem essaim_termine : ¬ (dynE F).ExecutionInfinie :=
  Dynamique.terminaison _ ((critereE F).potentiel_decroit (essaim_aide_critique F))

/-- **Un essaim arrêté et assez nombreux a rempli la forme.** -/
theorem essaim_arret (x : F.Case → Bool) (hn : taille F ≤ robots F x)
    (h : ∀ y, ¬ Geste F x y) : Remplie F x := by
  intro c hc
  cases hx : x c with
  | true => rfl
  | false =>
    have ht : ∃ c, Trou F x c := ⟨c, hc, hx⟩
    obtain ⟨y, hy⟩ := essaim_progres F x ht (existe_en_trop F x hn ht)
    exact absurd hy (h y)

/-- **Adéquation** : depuis n'importe quelle disposition, donc après n'importe quelle
blessure, un essaim assez nombreux remplit la forme. -/
theorem essaim_adequat (x : F.Case → Bool) (hn : taille F ≤ robots F x) :
    ∃ y, (dynE F).Atteint x y ∧ FonctionnellementAdequat ((dynE F).config y) := by
  obtain ⟨y, hy, _, hc⟩ := Dynamique.convergence_sous (D := dynE F)
    (fun x => taille F ≤ robots F x)
    (fun x y hx h => by
      have := robots_conserve F x y h
      show taille F ≤ robots F y
      omega)
    (fun x hx hc => by
      have ht : ∃ c, Trou F x c := Classical.byContradiction fun hno =>
        hc ((cooperatif_ssi_remplie F x).mpr fun c hs => by
          cases hxc : x c with
          | true => rfl
          | false => exact absurd ⟨c, hs, hxc⟩ hno)
      exact essaim_progres F x ht (existe_en_trop F x hx ht))
    _ (fun x y _ h => (critereE F).potentiel_decroit (essaim_aide_critique F) x y h)
    x hn
  exact ⟨y, hy, (cooperatif_ssi_remplie F y).mp hc⟩

/-- **Certificat** : un essaim bloqué devant un trou a déjà engagé tous ses robots. Il
en manque donc, et aucune autre règle ne remplirait cette forme. -/
theorem blocage_certifie (x : F.Case → Bool) (ht : ∃ c, Trou F x c)
    (h : ∀ y, ¬ Geste F x y) :
    (∀ c, x c = true → F.S c) ∧ robots F x < taille F := by
  constructor
  · intro c hc
    exact Classical.byContradiction fun hs =>
      let ⟨y, hy⟩ := essaim_progres F x ht ⟨c, hs, hc⟩
      h y hy
  · apply Classical.byContradiction
    intro hn
    have hr := essaim_arret F x (by omega) h
    obtain ⟨c, hc⟩ := ht
    have := hr c hc.1
    rw [hc.2] at this
    cases this

/-! ## Nombre de gestes -/

open Classical in
/-- Trajet extérieur qui reste à un robot en trop. -/
noncomputable def trajet (x : F.Case → Bool) (c : F.Case) : Nat :=
  if EnTrop F x c then F.g c else 0

open Classical in
/-- Coût d'un trou : le remplir, plus le chemin jusqu'à la réserve. -/
noncomputable def cout (x : F.Case → Bool) (c : F.Case) : Nat :=
  if Trou F x c then F.cases.length * F.M + 1 + d F x c else 0

/-- Mesure du travail restant. -/
noncomputable def travail (x : F.Case → Bool) : Nat :=
  somme F.cases (trajet F x) + somme F.cases (cout F x)

theorem trajet_trop (x : F.Case → Bool) (c : F.Case) (h : EnTrop F x c) :
    trajet F x c = F.g c := by simp [trajet, h]

theorem trajet_non (x : F.Case → Bool) (c : F.Case) (h : ¬ EnTrop F x c) :
    trajet F x c = 0 := by simp [trajet, h]

theorem cout_trou (x : F.Case → Bool) (c : F.Case) (h : Trou F x c) :
    cout F x c = F.cases.length * F.M + 1 + d F x c := by simp [cout, h]

theorem cout_non (x : F.Case → Bool) (c : F.Case) (h : ¬ Trou F x c) :
    cout F x c = 0 := by simp [cout, h]

theorem trajet_egal (x y : F.Case → Bool) (c : F.Case) (h : EnTrop F y c ↔ EnTrop F x c) :
    trajet F y c = trajet F x c := by
  by_cases hx : EnTrop F x c
  · rw [trajet_trop F x c hx, trajet_trop F y c (h.mpr hx)]
  · rw [trajet_non F x c hx, trajet_non F y c (fun h' => hx (h.mp h'))]

theorem cout_egal (x y : F.Case → Bool) (c : F.Case) (h : Trou F y c ↔ Trou F x c)
    (hd : d F y c = d F x c) : cout F y c = cout F x c := by
  by_cases hx : Trou F x c
  · rw [cout_trou F x c hx, cout_trou F y c (h.mpr hx), hd]
  · rw [cout_non F x c hx, cout_non F y c (fun h' => hx (h.mp h'))]

theorem non_trou_plein (x : F.Case → Bool) (c : F.Case) (h : x c = true) :
    ¬ Trou F x c := fun h' => by have := h'.2; rw [h] at this; cases this

theorem non_trop_vide (x : F.Case → Bool) (c : F.Case) (h : x c = false) :
    ¬ EnTrop F x c := fun h' => by have := h'.2; rw [h] at this; cases this

theorem trou_autre (x : F.Case → Bool) (a b c : F.Case) (ha : c ≠ a) (hb : c ≠ b) :
    Trou F (bouge F x a b) c ↔ Trou F x c := by
  unfold Trou; rw [bouge_autre F x a b c ha hb]

theorem trop_autre (x : F.Case → Bool) (a b c : F.Case) (ha : c ≠ a) (hb : c ≠ b) :
    EnTrop F (bouge F x a b) c ↔ EnTrop F x c := by
  unfold EnTrop; rw [bouge_autre F x a b c ha hb]

/-- Chaque geste réduit le travail restant. -/
theorem travail_baisse (x y : F.Case → Bool) (h : Geste F x y) :
    travail F y < travail F x := by
  unfold travail
  cases h with
  | approche a b hv ha hb hvide hg appel =>
    have hab : a ≠ b := fun e => by subst e; omega
    have h1 := somme_bouge F (trajet F x) (trajet F (bouge F x a b)) a b hab
      (fun c h1 h2 => trajet_egal F x _ c (trop_autre F x a b c h1 h2))
    rw [trajet_trop F x a ha, trajet_non F x b (non_trop_vide F x b hvide),
      trajet_non F _ a (non_trop_vide F _ a (bouge_de F x a b hab)),
      trajet_trop F _ b ⟨hb, bouge_vers F x a b⟩] at h1
    have h2 := somme_borne F.cases (cout F x) (cout F (bouge F x a b)) 0 (fun c => by
      by_cases hs : F.S c
      · have hca : c ≠ a := fun e => ha.1 (e ▸ hs)
        have hcb : c ≠ b := fun e => hb (e ▸ hs)
        by_cases ht : Trou F x c
        · rw [cout_trou F x c ht, cout_trou F _ c ((trou_autre F x a b c hca hcb).mpr ht)]
          have := d_approche F x a b ha hb hg c
          omega
        · rw [cout_non F _ c (fun h => ht ((trou_autre F x a b c hca hcb).mp h))]
          exact Nat.zero_le _
      · rw [cout_non F _ c (fun h => hs h.1)]; exact Nat.zero_le _)
    simp only [Nat.mul_zero, Nat.add_zero] at h2
    omega
  | entre a b hv ha hb =>
    have hab : a ≠ b := fun e => ha.1 (e ▸ hb.1)
    have h1 := somme_bouge F (trajet F x) (trajet F (bouge F x a b)) a b hab
      (fun c h1 h2 => trajet_egal F x _ c (trop_autre F x a b c h1 h2))
    rw [trajet_trop F x a ha, trajet_non F x b (fun h => h.1 hb.1),
      trajet_non F _ a (non_trop_vide F _ a (bouge_de F x a b hab)),
      trajet_non F _ b (fun h => h.1 hb.1)] at h1
    have h2 := somme_echange F.cases (cout F x) (cout F (bouge F x a b)) F.M
      (F.cases.length * F.M + 1 + F.M) b (F.complet b) (fun c => by
        by_cases ht : Trou F (bouge F x a b) c
        · have hca : c ≠ a := fun e => ha.1 (e ▸ ht.1)
          have hcb : c ≠ b := fun e => by
            have := ht.2; rw [e, bouge_vers F x a b] at this; cases this
          rw [cout_trou F _ c ht, cout_trou F x c ((trou_autre F x a b c hca hcb).mp ht)]
          have := d_le F (bouge F x a b) c
          omega
        · rw [cout_non F _ c ht]; exact Nat.zero_le _)
      (by rw [cout_trou F x b hb,
            cout_non F _ b (non_trou_plein F _ b (bouge_vers F x a b))]; omega)
    have := F.g_pos a ha.1
    generalize F.cases.length * F.M = P at *
    omega
  | comble a b hv ha hplein hb hd =>
    have hab : a ≠ b := fun e => by subst e; omega
    have h1 := somme_borne F.cases (trajet F x) (trajet F (bouge F x a b)) 0 (fun c =>
      Nat.le_of_eq (trajet_egal F x _ c (entrop_dedans F x a b ha hb.1 c)))
    have h2 := somme_bouge F (cout F x) (cout F (bouge F x a b)) a b hab
      (fun c h1 h2 => cout_egal F x _ c (trou_autre F x a b c h1 h2)
        (d_comble F x a b ha hb.1 c))
    rw [cout_non F x a (non_trou_plein F x a hplein), cout_trou F x b hb,
      cout_trou F _ a ⟨ha, bouge_de F x a b hab⟩,
      cout_non F _ b (non_trou_plein F _ b (bouge_vers F x a b)),
      d_comble F x a b ha hb.1 a] at h2
    simp only [Nat.mul_zero, Nat.add_zero] at h1
    omega

/-- **Nombre de gestes** : toute suite de gestes est plus courte que le travail de
départ, quel que soit l'ordre. -/
theorem essaim_borne (f : Nat → F.Case → Bool) (N : Nat)
    (h : ∀ n, n < N → Geste F (f n) (f (n + 1))) : N ≤ travail F (f 0) := by
  have key : ∀ n, n ≤ N → travail F (f n) + n ≤ travail F (f 0) := by
    intro n
    induction n with
    | zero => intro _; exact Nat.le_refl _
    | succ n ih =>
      intro hn
      have h1 := ih (by omega)
      have h2 := travail_baisse F _ _ (h n (by omega))
      omega
  have := key N (Nat.le_refl _)
  omega

/-- Le travail de départ est polynomial : pour `n` cases et des robots à distance au
plus `G`, au plus `n (G + n M + 1 + M)` gestes. -/
theorem travail_polynomial (G : Nat) (hG : ∀ c, F.g c ≤ G) (x : F.Case → Bool) :
    travail F x ≤ F.cases.length * G +
      F.cases.length * (F.cases.length * F.M + 1 + F.M) := by
  unfold travail
  have h1 := somme_const_le F.cases (trajet F x) G (fun c => by
    by_cases h : EnTrop F x c
    · rw [trajet_trop F x c h]; exact hG c
    · rw [trajet_non F x c h]; exact Nat.zero_le _)
  have h2 := somme_const_le F.cases (cout F x) (F.cases.length * F.M + 1 + F.M)
    (fun c => by
      by_cases h : Trou F x c
      · rw [cout_trou F x c h]; have := d_le F x c; omega
      · rw [cout_non F x c h]; exact Nat.zero_le _)
  omega

/-! ## Avec des distances fausses -/

/-- Les mêmes gestes sans condition sur les distances : un robot de la forme peut
boucher n'importe quel trou voisin. C'est ce qui se passe quand l'information
circule moins vite que les robots. -/
inductive GesteAveugle (x : F.Case → Bool) : (F.Case → Bool) → Prop
  | dehors (a b : F.Case) (ha : EnTrop F x a) (hvide : x b = false) :
      GesteAveugle x (bouge F x a b)
  | dedans (a b : F.Case) (ha : F.S a) (hplein : x a = true) (hb : Trou F x b) :
      GesteAveugle x (bouge F x a b)

/-- Cases de la forme occupées. -/
noncomputable def pleine (x : F.Case → Bool) (c : F.Case) : Nat := place F c * un F x c

/-- **Une information fausse fait perdre du temps, jamais du terrain** : le nombre de
robots est conservé et le nombre de cases remplies ne baisse pas. -/
theorem champ_faux_sans_perte (x y : F.Case → Bool) (h : GesteAveugle F x y) :
    robots F y = robots F x ∧ somme F.cases (pleine F x) ≤ somme F.cases (pleine F y) := by
  have aux : ∀ a b, x a = true → x b = false → (F.S a → F.S b) →
      robots F (bouge F x a b) = robots F x ∧
      somme F.cases (pleine F x) ≤ somme F.cases (pleine F (bouge F x a b)) := by
    intro a b ha hb hs
    have hab : a ≠ b := fun e => by subst e; rw [ha] at hb; cases hb
    refine ⟨robots_bouge F x a b ha hb, ?_⟩
    have := somme_bouge F (pleine F x) (pleine F (bouge F x a b)) a b hab
      (fun c h1 h2 => by simp [pleine, un, bouge_autre F x a b c h1 h2])
    have e1 : pleine F x a = place F a := by simp [pleine, un, ha]
    have e2 : pleine F x b = 0 := by simp [pleine, un, hb]
    have e3 : pleine F (bouge F x a b) a = 0 := by
      simp [pleine, un, bouge_de F x a b hab]
    have e4 : pleine F (bouge F x a b) b = place F b := by
      simp [pleine, un, bouge_vers]
    have : place F a ≤ place F b := by
      by_cases h : F.S a
      · simp [place, h, hs h]
      · simp [place, h]
    omega
  cases h with
  | dehors a b ha hvide => exact aux a b ha.2 hvide (fun h => absurd h ha.1)
  | dedans a b ha hplein hb => exact aux a b hplein hb.2 (fun _ => hb.1)

/-- Les gestes du protocole sont des gestes aveugles particuliers. -/
theorem geste_aveugle (x y : F.Case → Bool) (h : Geste F x y) : GesteAveugle F x y := by
  cases h with
  | approche a b hv ha hb hvide hg appel => exact .dehors a b ha hvide
  | entre a b hv ha hb => exact .dehors a b ha hb.2
  | comble a b hv ha hplein hb hd => exact .dedans a b ha hplein hb

end Essaim
end AMAS
