import AMAS.Criticite
import AMAS.Outils

/-! # Cache-cache : un fort qui tient contre tout adversaire

Version en 2D du jeu de Baker et coll. (2019). Des cacheurs ont un temps de
préparation, puis des chercheurs sont lâchés. Les deux camps portent des caisses et une
rampe, et peuvent verrouiller un objet que l'autre camp ne pourra plus prendre. Debout
sur la rampe, on saute par-dessus un mur, ou on monte sur une caisse libre et on se
déplace avec elle (le « box surfing » de l'article).

* `fort_tient`, `jamais_vu` : si le fort est fermé, aucune suite d'actions des
  chercheurs n'y entre ni n'y voit quelqu'un. Les chercheurs ne suivent aucune
  stratégie particulière : la preuve vaut pour toutes, apprises ou non.
* `surf_perce` : verrouiller la rampe loin du fort ne suffit pas, il faut aussi
  verrouiller les caisses. C'est la parade que l'apprentissage a trouvée en dernier.
* `caisses_necessaires` : il faut au moins une caisse par ouverture.
* `filet` : une politique quelconque, surveillée par un plan de secours, finit avec le
  fort fermé à temps.
* `chantier_converge` : la préparation comme instance de la théorie. -/

namespace AMAS
namespace CacheCache

/-! ## Le jeu -/

/-- À qui obéit un objet. -/
inductive Camp
  | personne | cacheurs | chercheurs

/-- Où est un objet : posé sur une case, verrouillé ou non, ou tenu par un camp. -/
inductive Place (Case : Type)
  | pose (c : Case) (v : Camp)
  | tenu (e : Camp)

structure Terrain where
  Case   : Type
  voisin : Case → Case → Prop
  mur    : Case → Prop
  /-- L'intérieur du fort. -/
  R      : Case → Prop

/-- Un état du jeu, pour des caisses `B`, des chercheurs `S` et des cacheurs `H`. -/
structure Etat (T : Terrain) (B S H : Type) where
  caisse  : B → Place T.Case
  rampe   : Place T.Case
  pos     : S → T.Case
  /-- Le chercheur est debout sur une caisse. -/
  perche  : S → Bool
  cacheur : H → T.Case

variable {T : Terrain} {B S H : Type}

open Classical in
noncomputable def maj {α β : Type} (f : α → β) (a : α) (b : β) : α → β :=
  fun x => if x = a then b else f x

theorem maj_eq {α β : Type} (f : α → β) (a : α) (b : β) : maj f a b a = b := by
  simp [maj]

theorem maj_ne {α β : Type} (f : α → β) (a x : α) (b : β) (h : x ≠ a) :
    maj f a b x = f x := by
  simp [maj, h]

/-- Une case qu'on ne traverse pas, du regard ni à pied. -/
def Opaque (x : Etat T B S H) (c : T.Case) : Prop :=
  T.mur c ∨ ∃ b v, x.caisse b = .pose c v

/-- Une case que les chercheurs ne peuvent pas ouvrir. -/
def Fixe (x : Etat T B S H) (c : T.Case) : Prop :=
  T.mur c ∨ ∃ b, x.caisse b = .pose c .cacheurs

theorem fixe_opaque (x : Etat T B S H) (c : T.Case) (h : Fixe x c) : Opaque x c := by
  rcases h with h | ⟨b, h⟩
  · exact Or.inl h
  · exact Or.inr ⟨b, _, h⟩

/-- Le chercheur est en hauteur : sur la rampe, ou sur une caisse. -/
def EnHaut (x : Etat T B S H) (s : S) : Prop :=
  x.perche s = true ∨ ∃ v, x.rampe = .pose (x.pos s) v

/-- Tout ce qu'un chercheur peut faire en une action. -/
inductive Action (x : Etat T B S H) : Etat T B S H → Prop
  | avance (s : S) (c : T.Case) (hv : T.voisin (x.pos s) c) (hc : ¬ Opaque x c) :
      Action x { x with pos := maj x.pos s c }
  | prendCaisse (s : S) (b : B) (c : T.Case) (v : Camp) (hb : x.caisse b = .pose c v)
      (hc : c = x.pos s ∨ T.voisin (x.pos s) c) (hv : v ≠ .cacheurs) :
      Action x { x with caisse := maj x.caisse b (.tenu .chercheurs) }
  | poseCaisse (s : S) (b : B) (c : T.Case) (v : Camp) (hb : x.caisse b = .tenu .chercheurs)
      (hc : c = x.pos s ∨ T.voisin (x.pos s) c) (ho : ¬ Opaque x c) (hv : v ≠ .cacheurs) :
      Action x { x with caisse := maj x.caisse b (.pose c v) }
  | verrouilleCaisse (s : S) (b : B) (c : T.Case) (hb : x.caisse b = .pose c .personne)
      (hc : c = x.pos s ∨ T.voisin (x.pos s) c) :
      Action x { x with caisse := maj x.caisse b (.pose c .chercheurs) }
  | prendRampe (s : S) (c : T.Case) (v : Camp) (hr : x.rampe = .pose c v)
      (hc : c = x.pos s ∨ T.voisin (x.pos s) c) (hv : v ≠ .cacheurs) :
      Action x { x with rampe := .tenu .chercheurs }
  | poseRampe (s : S) (c : T.Case) (v : Camp) (hr : x.rampe = .tenu .chercheurs)
      (hc : T.voisin (x.pos s) c) (ho : ¬ Opaque x c) :
      Action x { x with rampe := .pose c v }
  | verrouilleRampe (s : S) (c : T.Case) (hr : x.rampe = .pose c .personne)
      (hc : c = x.pos s ∨ T.voisin (x.pos s) c) :
      Action x { x with rampe := .pose c .chercheurs }
  | grimpe (s : S) (b : B) (c : T.Case) (v w : Camp) (hr : x.rampe = .pose (x.pos s) w)
      (hc : T.voisin (x.pos s) c) (hb : x.caisse b = .pose c v) (hv : v ≠ .cacheurs) :
      Action x { x with caisse := maj x.caisse b (.tenu .chercheurs)
                        pos := maj x.pos s c, perche := maj x.perche s true }
  | saute (s : S) (m c : T.Case) (hh : EnHaut x s) (hm : T.voisin (x.pos s) m)
      (hc : T.voisin m c) (ho : ¬ Opaque x c) :
      Action x { x with pos := maj x.pos s c, perche := maj x.perche s false }
  | descend (s : S) : Action x { x with perche := maj x.perche s false }
  /-- Pendant ce temps, les cacheurs bougent comme ils veulent dans le fort, sans
  toucher aux objets. -/
  | dansLeFort (f : H → T.Case) (hf : ∀ h, T.R (f h)) : Action x { x with cacheur := f }

/-- Une partie : une suite quelconque d'actions. -/
inductive Partie : Etat T B S H → Etat T B S H → Prop
  | fin (x : Etat T B S H) : Partie x x
  | coup {x y z : Etat T B S H} : Action x y → Partie y z → Partie x z

/-! ## Le fort -/

/-- Depuis la case `r`, aucun saut n'atterrit dans le fort. -/
def Loin (T : Terrain) (r : T.Case) : Prop :=
  ∀ m c, T.voisin r m → T.voisin m c → ¬ T.R c

/-- La rampe ne sert plus aux chercheurs : elle est dans le fort, ou bien verrouillée
loin de lui, et alors toutes les caisses sont verrouillées ou dans le fort. -/
def RampeSure (x : Etat T B S H) : Prop :=
  (∃ r v, x.rampe = .pose r v ∧ T.R r) ∨ x.rampe = .tenu .cacheurs ∨
  (∃ r, x.rampe = .pose r .cacheurs ∧ Loin T r ∧
    ∀ b, ∃ c v, x.caisse b = .pose c v ∧ (v = .cacheurs ∨ T.R c))

/-- Le bord du fort est fermé. -/
def Bord (x : Etat T B S H) : Prop :=
  ∀ o c, T.voisin o c → T.R c → ¬ T.R o → Fixe x o

/-- Les chercheurs sont dehors, au sol. -/
def Dehors (x : Etat T B S H) : Prop :=
  ∀ s, ¬ T.R (x.pos s) ∧ ¬ Fixe x (x.pos s) ∧ x.perche s = false

structure Ferme (x : Etat T B S H) : Prop where
  bord   : Bord x
  dehors : Dehors x
  rampe  : RampeSure x
  dedans : ∀ h, T.R (x.cacheur h)

/-- Un chercheur dehors ne touche aucune case du fort. -/
theorem pas_de_contact (x : Etat T B S H) (h : Ferme x) (s : S) (c : T.Case)
    (hv : T.voisin (x.pos s) c) : ¬ T.R c :=
  fun hc => (h.dehors s).2.1 (h.bord _ _ hv hc (h.dehors s).1)

/-- Changer une caisse que les cacheurs n'ont pas verrouillée ne change pas les cases
fixes, si on ne la verrouille pas pour eux. -/
theorem fixe_maj (x : Etat T B S H) (b : B) (p : Place T.Case) (c : T.Case)
    (h1 : ∀ c, x.caisse b ≠ .pose c .cacheurs) (h2 : ∀ c, p ≠ .pose c .cacheurs) :
    (T.mur c ∨ ∃ b', maj x.caisse b p b' = .pose c .cacheurs) ↔ Fixe x c := by
  unfold Fixe
  constructor
  · rintro (h | ⟨b', h⟩)
    · exact Or.inl h
    · by_cases hb : b' = b
      · subst hb; rw [maj_eq] at h; exact absurd h (h2 c)
      · rw [maj_ne _ _ _ _ hb] at h; exact Or.inr ⟨b', h⟩
  · rintro (h | ⟨b', h⟩)
    · exact Or.inl h
    · by_cases hb : b' = b
      · subst hb; exact absurd h (h1 c)
      · exact Or.inr ⟨b', by rw [maj_ne _ _ _ _ hb]; exact h⟩

/-- Toutes les caisses sont verrouillées par les cacheurs, ou dans le fort. -/
def CaissesSures (x : Etat T B S H) : Prop :=
  ∀ b, ∃ c v, x.caisse b = .pose c v ∧ (v = .cacheurs ∨ T.R c)

theorem rampe_garde (x : Etat T B S H) (h : RampeSure x) (b : B) (p : Place T.Case)
    (hc : ¬ CaissesSures x) : RampeSure { x with caisse := maj x.caisse b p } := by
  rcases h with h | h | ⟨r, _, _, h3⟩
  · exact Or.inl h
  · exact Or.inr (Or.inl h)
  · exact absurd h3 hc

/-- La partie « caisses » des actions : `Ferme` ne dépend que des caisses fixes et, si
la rampe est dehors, de la place des caisses. -/
theorem ferme_caisse (x : Etat T B S H) (h : Ferme x) (b : B) (p : Place T.Case)
    (h1 : ∀ c, x.caisse b ≠ .pose c .cacheurs) (h2 : ∀ c, p ≠ .pose c .cacheurs)
    (hr : RampeSure { x with caisse := maj x.caisse b p }) :
    Ferme { x with caisse := maj x.caisse b p } where
  bord := fun o c hv hc ho => (fixe_maj x b p o h1 h2).mpr (h.bord o c hv hc ho)
  dehors := fun s => ⟨(h.dehors s).1,
    fun hf => (h.dehors s).2.1 ((fixe_maj x b p _ h1 h2).mp hf), (h.dehors s).2.2⟩
  rampe := hr
  dedans := h.dedans

theorem contact_dehors (x : Etat T B S H) (h : Ferme x) (s : S) (c : T.Case)
    (hc : c = x.pos s ∨ T.voisin (x.pos s) c) : ¬ T.R c := by
  rcases hc with rfl | hv
  · exact (h.dehors s).1
  · exact pas_de_contact x h s c hv

/-- Si un chercheur dehors peut toucher une caisse non verrouillée, les caisses ne sont
pas toutes sûres : la rampe est donc dans le fort. -/
theorem caisse_libre (x : Etat T B S H) (h : Ferme x) (s : S) (b : B) (c : T.Case)
    (v : Camp) (hb : x.caisse b = .pose c v) (hc : c = x.pos s ∨ T.voisin (x.pos s) c)
    (hv : v ≠ .cacheurs) : ¬ CaissesSures x := by
  intro hs
  obtain ⟨c', v', e, h'⟩ := hs b
  rw [hb] at e
  injection e with e1 e2
  rcases h' with h' | h'
  · exact hv (e2.trans h')
  · exact contact_dehors x h s c hc (e1 ▸ h')

/-- Dehors, personne n'est jamais en hauteur à portée du fort. -/
theorem saut_dehors (x : Etat T B S H) (h : Ferme x) (s : S) (hh : EnHaut x s)
    (m c : T.Case) (hm : T.voisin (x.pos s) m) (hc : T.voisin m c) : ¬ T.R c := by
  rcases hh with hp | ⟨v, hr⟩
  · rw [(h.dehors s).2.2] at hp; cases hp
  · rcases h.rampe with ⟨r, w, e, hR⟩ | e | ⟨r, e, hl, _⟩
    · rw [hr] at e; injection e with e1 _
      exact absurd (e1 ▸ hR) (h.dehors s).1
    · rw [hr] at e; cases e
    · rw [hr] at e; injection e with e1 _
      subst e1
      exact hl m c hm hc

/-- **Une action ne suffit jamais à ouvrir le fort.** -/
theorem action_garde (x y : Etat T B S H) (h : Ferme x) (ha : Action x y) : Ferme y := by
  cases ha with
  | avance s c hv hc =>
    refine ⟨h.bord, fun s' => ?_, h.rampe, h.dedans⟩
    show ¬ T.R (maj x.pos s c s') ∧ ¬ Fixe x (maj x.pos s c s') ∧ x.perche s' = false
    by_cases hs : s' = s
    · subst hs; rw [maj_eq]
      exact ⟨pas_de_contact x h s' c hv, fun hf => hc (fixe_opaque x c hf),
        (h.dehors s').2.2⟩
    · rw [maj_ne _ _ _ _ hs]; exact h.dehors s'
  | prendCaisse s b c v hb hc hv =>
    refine ferme_caisse x h b _ (fun c' e => ?_) (fun c' e => by cases e)
      (rampe_garde x h.rampe b _ (caisse_libre x h s b c v hb hc hv))
    rw [hb] at e; injection e with _ e2; exact hv e2
  | poseCaisse s b c v hb hc ho hv =>
    refine ferme_caisse x h b _ (fun c' e => by rw [hb] at e; cases e)
      (fun c' e => by injection e with _ e2; exact hv e2)
      (rampe_garde x h.rampe b _ (fun hs => ?_))
    obtain ⟨c', v', e, _⟩ := hs b
    rw [hb] at e; cases e
  | verrouilleCaisse s b c hb hc =>
    refine ferme_caisse x h b _ (fun c' e => by rw [hb] at e; injection e with _ e2; cases e2)
      (fun c' e => by injection e with _ e2; cases e2)
      (rampe_garde x h.rampe b _ (caisse_libre x h s b c .personne hb hc (fun e => by cases e)))
  | prendRampe s c v hr hc hv =>
    exfalso
    rcases h.rampe with ⟨r, w, e, hR⟩ | e | ⟨r, e, _, _⟩
    · rw [hr] at e; injection e with e1 _
      exact contact_dehors x h s c hc (e1 ▸ hR)
    · rw [hr] at e; cases e
    · rw [hr] at e; injection e with _ e2; exact hv e2
  | poseRampe s c v hr hc ho =>
    exfalso
    rcases h.rampe with ⟨r, w, e, _⟩ | e | ⟨r, e, _, _⟩
    · rw [hr] at e; cases e
    · rw [hr] at e; injection e with e1; cases e1
    · rw [hr] at e; cases e
  | verrouilleRampe s c hr hc =>
    exfalso
    rcases h.rampe with ⟨r, w, e, hR⟩ | e | ⟨r, e, _, _⟩
    · rw [hr] at e; injection e with e1 _
      exact contact_dehors x h s c hc (e1 ▸ hR)
    · rw [hr] at e; cases e
    · rw [hr] at e; injection e with _ e2; cases e2
  | grimpe s b c v w hr hc hb hv =>
    exfalso
    rcases h.rampe with ⟨r, w', e, hR⟩ | e | ⟨r, e, _, h3⟩
    · rw [hr] at e; injection e with e1 _
      exact (h.dehors s).1 (e1 ▸ hR)
    · rw [hr] at e; cases e
    · exact caisse_libre x h s b c v hb (Or.inr hc) hv h3
  | saute s m c hh hm hc ho =>
    refine ⟨h.bord, fun s' => ?_, h.rampe, h.dedans⟩
    show ¬ T.R (maj x.pos s c s') ∧ ¬ Fixe x (maj x.pos s c s') ∧
      maj x.perche s false s' = false
    by_cases hs : s' = s
    · subst hs; rw [maj_eq, maj_eq]
      exact ⟨saut_dehors x h s' hh m c hm hc, fun hf => ho (fixe_opaque x c hf), rfl⟩
    · rw [maj_ne _ _ _ _ hs, maj_ne _ _ _ _ hs]; exact h.dehors s'
  | descend s =>
    refine ⟨h.bord, fun s' => ⟨(h.dehors s').1, (h.dehors s').2.1, ?_⟩, h.rampe, h.dedans⟩
    show maj x.perche s false s' = false
    by_cases hs : s' = s
    · subst hs; rw [maj_eq]
    · rw [maj_ne _ _ _ _ hs]; exact (h.dehors s').2.2
  | dansLeFort f hf => exact ⟨h.bord, h.dehors, h.rampe, hf⟩

/-- **Le fort tient** contre toute suite d'actions, donc contre toute stratégie. -/
theorem fort_tient (x y : Etat T B S H) (h : Ferme x) (hp : Partie x y) : Ferme y := by
  induction hp with
  | fin _ => exact h
  | coup ha _ ih => exact ih (action_garde _ _ h ha)

/-! ## Le regard -/

/-- Un regard passe de case en case, par des cases transparentes. -/
inductive Regard (x : Etat T B S H) : T.Case → T.Case → Prop
  | ici (a : T.Case) : Regard x a a
  | pas {a b c : T.Case} : T.voisin a b → ¬ Opaque x b → Regard x b c → Regard x a c

theorem regard_dehors (x : Etat T B S H) (h : Bord x) (a b : T.Case)
    (hr : Regard x a b) (ha : ¬ T.R a) (hf : ¬ Fixe x a) : ¬ T.R b := by
  induction hr with
  | ici _ => exact ha
  | pas hv ho _ ih =>
    exact ih (fun hR => hf (h _ _ hv hR ha)) (fun hf' => ho (fixe_opaque x _ hf'))

/-- **Personne n'est jamais vu** une fois le fort fermé, quoi que fassent les
chercheurs. -/
theorem jamais_vu (x y : Etat T B S H) (h : Ferme x) (hp : Partie x y) (s : S) (g : H) :
    ¬ Regard y (y.pos s) (y.cacheur g) := by
  have hy := fort_tient x y h hp
  exact fun hr => regard_dehors y hy.bord _ _ hr (hy.dehors s).1 (hy.dehors s).2.1
    (hy.dedans g)

/-! ## Pourquoi verrouiller aussi les caisses -/

/-- Un couloir : la rampe en 0, une caisse en 1, le mur du fort en 5, le fort en 6. -/
abbrev couloir : Terrain where
  Case   := Nat
  voisin := fun a b => b = a + 1 ∨ a = b + 1
  mur    := fun c => c = 5 ∨ c = 7
  R      := fun c => c = 6

/-- La rampe est verrouillée loin du fort, la caisse est restée libre. -/
def depart : Etat couloir Unit Unit Unit where
  caisse  := fun _ => .pose (1 : Nat) .personne
  rampe   := .pose (0 : Nat) .cacheurs
  pos     := fun _ => (0 : Nat)
  perche  := fun _ => false
  cacheur := fun _ => (6 : Nat)

theorem maj_unit {β : Type} (f : Unit → β) (b : β) : maj f () b = fun _ => b := by
  funext u; cases u; exact maj_eq f () b

/-- L'état où le chercheur surfe en `c`. -/
def surfe (c : Nat) : Etat couloir Unit Unit Unit :=
  { depart with caisse := fun _ => .tenu .chercheurs, pos := fun _ => c
                perche := fun _ => true }

theorem surf_avance (c : Nat) (h : c + 1 ≠ 5) (h' : c + 1 ≠ 7) :
    Action (surfe c) (surfe (c + 1)) := by
  have := Action.avance (x := surfe c) () (c + 1) (Or.inl rfl) (fun ho => by
    rcases ho with ho | ⟨b, v, e⟩
    · rcases ho with ho | ho
      · exact h ho
      · exact h' ho
    · cases e)
  rw [maj_unit] at this
  exact this

theorem couloir_bord (o c : Nat) (hv : c = o + 1 ∨ o = c + 1) (hc : c = 6) :
    o = 5 ∨ o = 7 := by omega

theorem couloir_loin (m c : Nat) (hm : m = 0 + 1 ∨ 0 = m + 1) (hc : c = m + 1 ∨ m = c + 1)
    (hR : c = 6) : False := by omega

/-- **Le surf perce le fort** : bord fermé, chercheur dehors, rampe verrouillée loin du
fort. Il suffit d'une caisse libre pour qu'un chercheur entre. -/
theorem surf_perce :
    Bord depart ∧ Dehors depart ∧ depart.rampe = .pose (0 : Nat) .cacheurs ∧
    Loin couloir (0 : Nat) ∧ ∃ y, Partie depart y ∧ couloir.R (y.pos ()) := by
  refine ⟨?_, ?_, rfl, ?_, ?_⟩
  · intro o c hv hc _
    exact Or.inl (couloir_bord o c hv hc)
  · intro _
    refine ⟨fun h => ?_, fun h => ?_, rfl⟩
    · exact absurd (show (0 : Nat) = 6 from h) (by decide)
    · rcases h with h | ⟨b, h⟩
      · exact absurd (show (0 : Nat) = 5 ∨ (0 : Nat) = 7 from h) (by decide)
      · injection h with _ h2; cases h2
  · intro m c hm hc hR
    exact couloir_loin m c hm hc hR
  · have h1 : Action depart (surfe 1) := by
      have := Action.grimpe (x := depart) () () (1 : Nat) .personne .cacheurs rfl
        (Or.inl rfl) rfl (fun e => by cases e)
      rw [maj_unit, maj_unit, maj_unit] at this
      exact this
    have h2 := Action.saute (x := surfe 4) () (5 : Nat) (6 : Nat) (Or.inl rfl)
      (Or.inl rfl) (Or.inl rfl) (fun ho => by
        rcases ho with ho | ⟨b, v, e⟩
        · rcases ho with ho | ho <;> cases ho
        · cases e)
    exact ⟨_, .coup h1 (.coup (surf_avance 1 (by decide) (by decide))
      (.coup (surf_avance 2 (by decide) (by decide))
      (.coup (surf_avance 3 (by decide) (by decide)) (.coup h2 (.fin _))))), maj_eq _ _ _⟩

/-! ## Une caisse par ouverture -/

theorem longueur_sans {α : Type} (l : List α) (hl : l.Nodup) (a : α) :
    ∃ l' : List α, l'.Nodup ∧ l.length ≤ l'.length + 1 ∧ ∀ b ∈ l', b ∈ l ∧ b ≠ a := by
  induction l with
  | nil => exact ⟨[], List.nodup_nil, Nat.zero_le _, fun b hb => by cases hb⟩
  | cons c l ih =>
    have hc := List.nodup_cons.mp hl
    by_cases h : c = a
    · subst h
      exact ⟨l, hc.2, Nat.le_refl _,
        fun b hb => ⟨List.mem_cons_of_mem _ hb, fun e => hc.1 (e ▸ hb)⟩⟩
    · obtain ⟨l', h1, h2, h3⟩ := ih hc.2
      refine ⟨c :: l', List.nodup_cons.mpr ⟨fun hm => hc.1 (h3 c hm).1, h1⟩, ?_, ?_⟩
      · simp only [List.length_cons]; omega
      · intro b hb
        rcases List.mem_cons.mp hb with rfl | hb
        · exact ⟨List.mem_cons_self .., h⟩
        · exact ⟨List.mem_cons_of_mem _ (h3 b hb).1, (h3 b hb).2⟩

theorem tiroirs {α β : Type} (l : List β) (f : β → Option α) (O : List α) (hO : O.Nodup)
    (h : ∀ o ∈ O, ∃ b ∈ l, f b = some o) : O.length ≤ l.length := by
  induction l generalizing O with
  | nil =>
    cases O with
    | nil => exact Nat.le_refl _
    | cons o O => obtain ⟨b, hb, _⟩ := h o (List.mem_cons_self ..); cases hb
  | cons b l ih =>
    cases hb : f b with
    | none =>
      have := ih O hO (fun o ho => by
        obtain ⟨b', hb', e⟩ := h o ho
        rcases List.mem_cons.mp hb' with rfl | hb'
        · rw [hb] at e; cases e
        · exact ⟨b', hb', e⟩)
      simp only [List.length_cons]; omega
    | some a =>
      obtain ⟨O', h1, h2, h3⟩ := longueur_sans O hO a
      have := ih O' h1 (fun o ho => by
        obtain ⟨b', hb', e⟩ := h o (h3 o ho).1
        rcases List.mem_cons.mp hb' with rfl | hb'
        · rw [hb] at e; injection e with e; exact absurd e.symm (h3 o ho).2
        · exact ⟨b', hb', e⟩)
      simp only [List.length_cons]; omega

/-- **Certificat** : s'il y a plus d'ouvertures que de caisses, ce fort ne peut être
fermé par personne, quelle que soit la méthode. -/
theorem caisses_necessaires (x : Etat T B S H) (caisses : List B) (hB : ∀ b, b ∈ caisses)
    (O : List T.Case) (hO : O.Nodup)
    (ho : ∀ o ∈ O, ¬ T.mur o ∧ ¬ T.R o ∧ ∃ c, T.voisin o c ∧ T.R c) (h : Ferme x) :
    O.length ≤ caisses.length := by
  refine tiroirs caisses (fun b => match x.caisse b with
    | .pose c _ => some c
    | .tenu _ => none) O hO (fun o hm => ?_)
  obtain ⟨h1, h2, c, hv, hc⟩ := ho o hm
  rcases h.bord o c hv hc h2 with hf | ⟨b, hb⟩
  · exact absurd hf h1
  · exact ⟨b, hB b, by simp only [hb]⟩

/-! ## Le filet : une politique quelconque, un plan de secours -/

section Filet
variable {X : Type}

/-- Suivre le plan pendant `k` tours. -/
def suivre (plan : X → X) : Nat → X → X
  | 0,     x => x
  | k + 1, x => suivre plan k (plan x)

/-- Le plan atteint le but en au plus `n` tours. -/
def ATemps (plan : X → X) (But : X → Prop) (n : Nat) (x : X) : Prop :=
  ∃ k, k ≤ n ∧ But (suivre plan k x)

open Classical in
/-- Un tour sous le filet : on laisse faire la politique si le plan peut encore finir à
temps après elle, sinon on suit le plan. -/
noncomputable def surveille (plan : X → X) (But : X → Prop) (u : Nat → X → X) (reste : Nat)
    (x : X) : X :=
  if ATemps plan But reste (u reste x) then u reste x else plan x

/-- La partie surveillée, quand il reste `n` tours. -/
noncomputable def derouler (plan : X → X) (But : X → Prop) (u : Nat → X → X) :
    Nat → X → X
  | 0,     x => x
  | n + 1, x => derouler plan But u n (surveille plan But u n x)

/-- **Le filet** : si le plan peut finir à temps au départ, le but est atteint à la fin,
quelle que soit la politique `u`, apprise ou hostile. -/
theorem filet (plan : X → X) (But : X → Prop) (hs : ∀ x, But x → But (plan x))
    (u : Nat → X → X) (n : Nat) (x : X) (h : ATemps plan But n x) :
    But (derouler plan But u n x) := by
  induction n generalizing x with
  | zero =>
    obtain ⟨k, hk, hb⟩ := h
    obtain rfl : k = 0 := by omega
    exact hb
  | succ n ih =>
    refine ih _ ?_
    unfold surveille
    by_cases hu : ATemps plan But n (u n x)
    · simp only [hu, ite_true]
    · simp only [hu, ite_false]
      obtain ⟨k, hk, hb⟩ := h
      cases k with
      | zero => exact ⟨0, Nat.zero_le _, hs x hb⟩
      | succ k => exact ⟨k, by omega, hb⟩

end Filet

/-! ## La préparation, instance de la théorie -/

/-- Un chantier : des tâches, et un ordre entre elles. Une tâche attend celles qui la
précèdent : celles du même cacheur, et, pour la dernière ouverture, le retour de tous
les coéquipiers. -/
structure Chantier where
  Tache   : Type
  taches  : List Tache
  complet : ∀ a, a ∈ taches
  avant   : Tache → Tache → Prop
  rang    : Tache → Nat
  ordre   : ∀ a b, avant a b → rang a < rang b

variable (C : Chantier)

/-- L'environnement juge si tout est fait. -/
def envC : Environnement where
  Fonction := Prop
  adequat  := fun p => p

/-- Un pas : un cacheur avance d'un tour dans une tâche qui n'attend plus rien. L'état
d'une tâche est le nombre de tours de travail qui lui restent. -/
def dynC : Dynamique envC where
  Agent       := C.Tache
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => x a = 0
  fonction    := fun x => ∀ a, x a = 0
  pas         := fun x y => ∃ a, 0 < x a ∧ (∀ b, C.avant b a → x b = 0) ∧
    y = maj x a (x a - 1)

/-- Criticité d'une tâche : le travail qui lui reste. -/
def critC : Dynamique.Criticite (dynC C) where
  cr      := fun x a => x a
  agents  := C.taches
  complet := C.complet
  nul_ssi_coop := by
    intro x a
    constructor
    · intro h s hs
      rcases hs.2 with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 h
    · intro h
      exact Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩

theorem moins_le {α : Type} (x : α → Nat) (a b : α) : maj x a (x a - 1) b ≤ x b := by
  by_cases hb : b = a
  · subst hb; rw [maj_eq]; exact Nat.sub_le _ _
  · rw [maj_ne _ _ _ _ hb]; exact Nat.le_refl _

theorem chantier_aide : (critC C).AideCritique := by
  intro x y h
  change C.Tache → Nat at x y
  obtain ⟨a, ha, _, rfl⟩ := h
  refine ⟨a, ?_, fun b => Or.inl ?_⟩
  · show maj x a (x a - 1) a < x a
    rw [maj_eq]; exact Nat.sub_lt ha Nat.one_pos
  · exact moins_le x a b

/-- **Personne n'attend pour toujours** : tant qu'il reste du travail, une tâche au moins
n'attend plus rien. -/
theorem chantier_progres : (dynC C).Progres := by
  intro x hx
  change C.Tache → Nat at x
  have hne : ∃ a, 0 < x a := Classical.byContradiction fun hn =>
    hx fun a s hs => by
      rcases hs.2 with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 (Nat.eq_zero_of_not_pos fun hp => hn ⟨a, hp⟩)
  obtain ⟨a, ha⟩ := hne
  suffices H : ∀ n a, C.rang a ≤ n → 0 < x a →
      ∃ a, 0 < x a ∧ ∀ b, C.avant b a → x b = 0 by
    obtain ⟨a, h1, h2⟩ := H _ a (Nat.le_refl _) ha
    exact ⟨_, a, h1, h2, rfl⟩
  intro n
  induction n with
  | zero =>
    intro a hr ha
    exact ⟨a, ha, fun b hb => by have := C.ordre b a hb; omega⟩
  | succ n ih =>
    intro a hr ha
    by_cases h : ∃ b, C.avant b a ∧ 0 < x b
    · obtain ⟨b, hb, hp⟩ := h
      exact ih b (by have := C.ordre b a hb; omega) hp
    · exact ⟨a, ha, fun b hb => Nat.eq_zero_of_not_pos fun hp => h ⟨b, hb, hp⟩⟩

/-- **Convergence** : la préparation atteint un état où tout est fait, quel que soit
l'ordre dans lequel les cacheurs avancent. -/
theorem chantier_converge (x : (dynC C).Etat) :
    ∃ y, (dynC C).Atteint x y ∧ FonctionnellementAdequat ((dynC C).config y) := by
  obtain ⟨y, h, hy⟩ := (critC C).convergence (chantier_progres C) (chantier_aide C) x
  exact ⟨y, h, hy⟩

end CacheCache
end AMAS
