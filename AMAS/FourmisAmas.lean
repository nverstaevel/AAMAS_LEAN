import AMAS.Fourmis
import AMAS.Ignorance
import AMAS.Vitesse

/-! # Les fourmis comme instance de la théorie des AMAS

`AMAS/Fourmis.lean` démontre ses résultats directement. Ici, le même système
devient une `Dynamique`, avec des SNC, une criticité explicite et un couplage à
l'environnement ; la récolte complète devient une conséquence du théorème
générique « aider ou apprendre » (`AMAS/Ignorance.lean`).

* **Agents** : les cases, les fourmis et le nid.
* **SNC** : une case a de la nourriture non récoltée ; une fourmi porte une charge
  non livrée ; le nid constate qu'il reste du travail.
* **Criticité** : pour une case, le travail que demande sa nourriture ; pour une
  fourmi, le trajet qui lui reste ; pour le nid, 1 tant qu'il reste du travail.
* **Ignorance** : `m × (k × Σ (U + M − marque) + marques sous les fourmis)`, plus
  les crédits et les jetons en attente, où `U` est la plus grande marque d'une
  case qui a encore de la nourriture. Elle sert à la preuve : aucune fourmi ne la
  connaît.

Récolter, rentrer et déposer **aident** un agent critique. Chercher et suivre une
piste **apprennent**. Une fourmi qui cherche ne change aucune criticité
(`chercher_n_aide_personne`) : la règle d'origine `AideCritique` est fausse pour ce
système, et l'ignorance est ce qui manquait.

Les pas de recherche ne comptent comme réparations que tant qu'il reste de la
nourriture : ensuite, les fourmis qui cherchent n'ont plus rien à réparer. -/

namespace AMAS
namespace Fourmis

/-! ## Outils -/

theorem le_somme {α : Type} (l : List α) (Y : α → Nat) (a : α) (ha : a ∈ l) :
    Y a ≤ somme l Y := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [somme]
    rcases List.mem_cons.mp ha with rfl | h
    · omega
    · have := ih h; omega

theorem somme_zero {α : Type} (l : List α) : somme l (fun _ => 0) = 0 := by
  induction l with
  | nil => rfl
  | cons b l ih => simp only [somme, ih]

theorem somme_nulle {α : Type} (l : List α) (Y : α → Nat) (h : ∀ b, Y b = 0) :
    somme l Y = 0 :=
  (somme_egale l Y (fun _ => 0) (fun b _ => h b)).trans (somme_zero l)

theorem somme_compl {α : Type} (l : List α) (X Y : α → Nat) (Z : Nat)
    (h : ∀ b, X b + Y b = Z) : somme l X + somme l Y = l.length * Z := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have := h b
    omega

theorem somme_le {α : Type} (l : List α) (X Y : α → Nat) (h : ∀ b, X b ≤ Y b) :
    somme l X ≤ somme l Y := by
  have := somme_borne l Y X 0 h
  simpa using this

/-! ## Le système -/

/-- Les agents du système. -/
inductive Agent (T : Terrain) (Fourmi : Type)
  | case   (c : T.Case)
  | fourmi (f : Fourmi)
  | nid

/-- État local d'un agent. Une case porte sa marque, sa nourriture et ses jetons ;
une fourmi sa position, sa charge et son crédit ; le nid ce qu'il a reçu. -/
structure Loc (T : Terrain) where
  pos    : T.Case
  porte  : Option Nat
  u      : Nat
  q      : Nat
  jetons : Nat
  cr     : Nat

/-- L'environnement juge la colonie sur le travail qui reste. -/
def envF : Environnement where
  Fonction := Nat
  adequat  := fun r => r = 0

variable {T : Terrain} [DecidableEq T.Case] {Fourmi : Type} [DecidableEq Fourmi]

/-- Paramètres du système et hypothèses sur le terrain. -/
structure Colonie (T : Terrain) (Fourmi : Type) where
  cases    : List T.Case
  cases_nd : cases.Nodup
  cases_c  : ∀ c, c ∈ cases
  fourmis  : List Fourmi
  four_nd  : fourmis.Nodup
  four_c   : ∀ f, f ∈ fourmis
  /-- gain de crédit, jetons par pas, distance maximale au nid, crédit rendu -/
  m : Nat
  g : Nat
  D : Nat
  C : Nat
  hm : 1 ≤ m
  /-- deux cases sont à au plus `M` pas l'une de l'autre -/
  M : Nat
  relie : ∀ c t, ∃ n, n ≤ M ∧ Chemin T n c t
  /-- il y a au moins une fourmi -/
  f0 : Fourmi

variable (K : Colonie T Fourmi)

/-- L'état global lu dans les états locaux. -/
def lire (x : Agent T Fourmi → Loc T) : EtatEnv T Fourmi where
  s := { u      := fun c => (x (.case c)).u
         pos    := fun f => (x (.fourmi f)).pos
         porte  := fun f => (x (.fourmi f)).porte
         q      := fun c => (x (.case c)).q
         jetons := somme K.cases (fun c => (x (.case c)).jetons)
         nid    := (x .nid).q }
  cr := fun f => (x (.fourmi f)).cr

/-- Travail restant : nourriture sur le terrain et charges non livrées. -/
def reste (z : EtatEnv T Fourmi) : Nat :=
  somme K.cases z.s.q + somme K.fourmis (fun f => charge (z.s.porte f))

/-- Réparations : récolter, rentrer, déposer, suivre une piste ; et chercher, sous
une politique quelconque dans l'enveloppe, tant qu'il reste de la nourriture. -/
def Repar (z z' : EtatEnv T Fourmi) : Prop :=
  AutreEnv K.fourmis K.g K.D K.C z z' ∨ (Choix K.m z z' ∧ ∃ t, 0 < z.s.q t)

/-- Les fourmis comme dynamique d'auto-organisation. -/
def dynF : Dynamique envF where
  Agent       := Agent T Fourmi
  Signal      := Unit
  Local       := Loc T
  percoit     := fun x a _ => match a with
    | .case c   => 0 < (x (.case c)).q
    | .fourmi f => (x (.fourmi f)).porte ≠ none
    | .nid      => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => match a with
    | .case _   => False
    | .fourmi _ => False
    | .nid      => reste K (lire K x) = 0
  fonction    := fun x => reste K (lire K x)
  pas         := fun x y => Repar K (lire K x) (lire K y)

/-! ## La criticité -/

/-- Travail demandé par une unité de nourriture. -/
def poids : Nat := 2 + K.D * (K.g + 1)

/-- Criticité d'un agent, lue dans l'état global. -/
def critE (z : EtatEnv T Fourmi) : Agent T Fourmi → Nat
  | .case c   => z.s.q c * poids K
  | .fourmi f => cout K.g (z.s.porte f)
  | .nid      => if reste K z = 0 then 0 else 1

def agentsF : List (Agent T Fourmi) :=
  .nid :: (K.cases.map .case ++ K.fourmis.map .fourmi)

/-- **La criticité des fourmis**, nulle exactement quand l'agent est coopératif. -/
def critF : Dynamique.Criticite (dynF K) where
  cr := fun x a => critE K (lire K x) a
  agents := agentsF K
  complet := by
    intro a
    cases a with
    | case c =>
      exact List.mem_cons_of_mem _ (List.mem_append.mpr
        (Or.inl (List.mem_map.mpr ⟨c, K.cases_c c, rfl⟩)))
    | fourmi f =>
      exact List.mem_cons_of_mem _ (List.mem_append.mpr
        (Or.inr (List.mem_map.mpr ⟨f, K.four_c f, rfl⟩)))
    | nid => exact List.mem_cons_self ..
  nul_ssi_coop := by
    intro x a
    cases a with
    | case c =>
      show (x (.case c)).q * poids K = 0 ↔ _
      have hp : 0 < poids K := by unfold poids; omega
      constructor
      · intro h s hs
        have h1 : 0 < (x (.case c)).q := hs.1
        have := Nat.mul_pos h1 hp
        omega
      · intro h
        by_cases hq : 0 < (x (.case c)).q
        · exact absurd ⟨hq, Or.inr (Or.inr (fun h => h))⟩ (h ())
        · have : (x (.case c)).q = 0 := by omega
          rw [this, Nat.zero_mul]
    | fourmi f =>
      show cout K.g (x (.fourmi f)).porte = 0 ↔ _
      constructor
      · intro h s hs
        apply hs.1
        match hq : (x (.fourmi f)).porte with
        | none => rfl
        | some n => rw [hq] at h; simp only [cout] at h; omega
      · intro h
        match hq : (x (.fourmi f)).porte with
        | none => rfl
        | some n =>
          refine absurd ⟨?_, Or.inr (Or.inr (fun h => h))⟩ (h ())
          show (x (.fourmi f)).porte ≠ none
          rw [hq]
          exact fun e => by cases e
    | nid =>
      show (if reste K (lire K x) = 0 then 0 else 1) = 0 ↔ _
      constructor
      · intro h s hs
        by_cases hr : reste K (lire K x) = 0
        · rcases hs.2 with h' | h' | h'
          · exact h' trivial
          · exact h' trivial
          · exact h' hr
        · simp [hr] at h
      · intro h
        by_cases hr : reste K (lire K x) = 0
        · simp [hr]
        · exact absurd ⟨trivial, Or.inr (Or.inr hr)⟩ (h ())

/-- **Chercher n'aide personne** : un pas de recherche ne change aucune criticité.
La règle `AideCritique` ne peut donc pas être respectée en cherchant. -/
theorem chercher_n_aide_personne {z z' : EtatEnv T Fourmi} (h : Choix K.m z z')
    (a : Agent T Fourmi) : critE K z' a = critE K z a := by
  cases h with
  | mk => cases a <;> rfl

theorem aide_critique_fausse (x y : (dynF K).Etat)
    (h : Choix K.m (lire K x) (lire K y)) (hq : ∃ t, 0 < (lire K x).s.q t) :
    ¬ (critF K).AideCritique := by
  intro hA
  obtain ⟨a, ha, _⟩ := hA x y (Or.inr ⟨h, hq⟩)
  have := chercher_n_aide_personne K h a
  have ha' : critE K (lire K y) a < critE K (lire K x) a := ha
  omega

/-! ## L'ignorance -/

/-- Plus grande marque d'une case qui a encore de la nourriture. -/
def haut (z : EtatEnv T Fourmi) : Nat :=
  maxi K.cases (fun c => if 0 < z.s.q c then z.s.u c else 0)

/-- Méconnaissance du terrain : une case peu marquée compte beaucoup. -/
def meconnu (z : EtatEnv T Fourmi) : Nat :=
  somme K.cases (fun c => haut K z + K.M - z.s.u c)

def ignE (z : EtatEnv T Fourmi) : Nat :=
  K.m * (K.fourmis.length * meconnu K z) + K.m * niveau K.fourmis z.s +
    somme K.fourmis z.cr + (K.m + K.C + 1) * z.s.jetons

/-- Remontée maximale de l'ignorance quand on aide. -/
def remontee : Nat := K.m + K.C + (K.m + K.C + 1) * K.g

theorem maxi_le' {α : Type} (l : List α) (X Y : α → Nat) (h : ∀ b, X b ≤ Y b) :
    maxi l X ≤ maxi l Y := by
  induction l with
  | nil => exact Nat.le_refl _
  | cons c l ih =>
    exact Nat.max_le.mpr ⟨Nat.le_trans (h c) (Nat.le_max_left _ _),
      Nat.le_trans ih (Nat.le_max_right _ _)⟩

omit [DecidableEq T.Case] [DecidableEq Fourmi] in
/-- Tant qu'il reste de la nourriture, les marques plafonnent. -/
theorem plafond (z : EtatEnv T Fourmi) (hu : Lisse z.s.u) (t : T.Case)
    (ht : 0 < z.s.q t) (c : T.Case) : z.s.u c ≤ haut K z + K.M := by
  obtain ⟨n, hn, hch⟩ := K.relie c t
  have h1 := (lisse_chemin _ hu hch).1
  have h2 := le_maxi K.cases (fun c => if 0 < z.s.q c then z.s.u c else 0) t
    (K.cases_c t)
  simp only [ht, ite_true] at h2
  unfold haut
  omega

/-- Un pas qui n'est pas de recherche fait remonter l'ignorance d'au plus
`m + C`, jetons à part. -/
theorem autre_ignorance {z z' : EtatEnv T Fourmi} (hu : Lisse z.s.u)
    (h : AutreEnv K.fourmis K.g K.D K.C z z') :
    ignE K z' + (K.m + K.C + 1) * z.s.jetons ≤
      ignE K z + (K.m + K.C) + (K.m + K.C + 1) * z'.s.jetons := by
  obtain ⟨hu', hn⟩ := autre_perd K.fourmis K.four_nd K.four_c hu h.1
  have hq : ∀ c, z'.s.q c ≤ z.s.q c := fun c =>
    (source_intacte c (Suite.autre h.1 (Suite.refl _))).1
  have hh : haut K z' ≤ haut K z := by
    apply maxi_le'
    intro c
    have := hq c
    rw [hu']
    by_cases h1 : 0 < z'.s.q c
    · have h2 : 0 < z.s.q c := by omega
      simp only [h1, h2, ite_true]
      exact Nat.le_refl _
    · simp only [h1, ite_false]
      exact Nat.zero_le _
  have hmec : meconnu K z' ≤ meconnu K z := by
    apply somme_le
    intro c
    rw [hu']
    omega
  have h1 := Nat.mul_le_mul_left K.m (Nat.mul_le_mul_left K.fourmis.length hmec)
  have h2 := Nat.mul_le_mul_left K.m hn
  rw [Nat.mul_add, Nat.mul_one] at h2
  have h3 := h.2
  unfold ignE
  omega

/-- Chercher réduit l'ignorance, quelle que soit la politique. -/
theorem choix_ignorance {z z' : EtatEnv T Fourmi} (hu : Lisse z.s.u)
    (h : Choix K.m z z') (t : T.Case) (ht : 0 < z.s.q t) :
    ignE K z' < ignE K z := by
  have hg := choix_gagne K.cases K.cases_c K.fourmis K.four_nd K.four_c h
  have hu' := choix_lisse h hu
  -- la nourriture, donc `haut`, ne change pas
  have hh : haut K z' = haut K z ∧ z'.s.q = z.s.q ∧ z'.s.jetons = z.s.jetons := by
    cases h with
    | mk f w0 w s c hp hq hv0 hmin hv hs hc =>
      refine ⟨?_, rfl, rfl⟩
      have : (fun c => if 0 < z.s.q c then marque z.s.u (z.s.pos f) w0 c else 0) =
          (fun c => if 0 < z.s.q c then z.s.u c else 0) := by
        funext c
        by_cases h1 : 0 < z.s.q c
        · have hne : c ≠ z.s.pos f := fun e => by rw [e, hq] at h1; omega
          simp only [h1, ite_true]
          exact maj_ne _ _ _ _ hne
        · simp only [h1, ite_false]
      unfold haut
      exact congrArg _ this
  have ht' : 0 < z'.s.q t := by rw [hh.2.1]; exact ht
  have p1 := plafond K z hu t ht
  have p2 := plafond K z' hu' t ht'
  have e1 := somme_compl K.cases (fun c => haut K z + K.M - z.s.u c) z.s.u
    (haut K z + K.M) (fun c => by have := p1 c; omega)
  have e2 := somme_compl K.cases (fun c => haut K z' + K.M - z'.s.u c) z'.s.u
    (haut K z + K.M) (fun c => by have := p2 c; have := hh.1; omega)
  have e3 : meconnu K z' + somme K.cases z'.s.u =
      meconnu K z + somme K.cases z.s.u := by
    unfold meconnu
    omega
  have e4 : K.m * (K.fourmis.length * meconnu K z') +
        K.m * (K.fourmis.length * somme K.cases z'.s.u) =
      K.m * (K.fourmis.length * meconnu K z) +
        K.m * (K.fourmis.length * somme K.cases z.s.u) := by
    rw [← Nat.mul_add, ← Nat.mul_add, ← Nat.mul_add, ← Nat.mul_add, e3]
  unfold ignE
  rw [hh.2.2]
  omega

/-! ## Aider ou apprendre -/

omit [DecidableEq T.Case] [DecidableEq Fourmi] in
theorem nid_critique (z z' : EtatEnv T Fourmi) (h : 0 < reste K z) :
    critE K z' .nid ≤ critE K z .nid := by
  have h1 : ¬ reste K z = 0 := by omega
  simp only [critE, h1, ite_false]
  split <;> omega

omit [DecidableEq T.Case] [DecidableEq Fourmi] in
theorem reste_case (z : EtatEnv T Fourmi) (c : T.Case) (h : 0 < z.s.q c) :
    0 < reste K z := by
  have := le_somme K.cases z.s.q c (K.cases_c c)
  unfold reste
  omega

omit [DecidableEq T.Case] [DecidableEq Fourmi] in
theorem reste_fourmi (z : EtatEnv T Fourmi) (f : Fourmi) (n : Nat)
    (h : z.s.porte f = some n) : 0 < reste K z := by
  have h1 : charge (z.s.porte f) ≤ _ :=
    le_somme K.fourmis (fun f => charge (z.s.porte f)) f (K.four_c f)
  have h2 : charge (z.s.porte f) = 1 := by rw [h]; rfl
  unfold reste
  omega

/-- L'invariant : les marques sont lisses. -/
def invF (x : (dynF K).Etat) : Prop := Lisse (lire K x).s.u

theorem invF_conserve : (dynF K).Conserve (invF K) := by
  intro x y hx hxy
  rcases hxy with h | ⟨h, _⟩
  · show Lisse (lire K y).s.u
    rw [autre_marques h.1]
    exact hx
  · exact choix_lisse h hx

/-- **Les fourmis aident ou apprennent** : le système respecte la règle étendue. -/
theorem fourmis_aide_ou_apprend :
    (critF K).AideOuApprend (invF K) (fun x => ignE K (lire K x)) (remontee K) := by
  intro x y hx hxy
  show ((∃ a, critE K (lire K y) a < critE K (lire K x) a ∧
      ∀ b, critE K (lire K y) b ≤ critE K (lire K x) b ∨
        critE K (lire K y) b < critE K (lire K x) a) ∧
      ignE K (lire K y) ≤ ignE K (lire K x) + remontee K) ∨
    ((∀ b, critE K (lire K y) b ≤ critE K (lire K x) b) ∧
      ignE K (lire K y) < ignE K (lire K x))
  have hx' : Lisse (lire K x).s.u := hx
  rcases hxy with h | ⟨h, t, ht⟩
  · have hi := autre_ignorance K hx' h
    generalize lire K x = z at *
    generalize lire K y = z' at *
    -- l'ignorance remonte d'au plus `remontee` si au plus `g` jetons sont déposés
    have rem : z'.s.jetons ≤ z.s.jetons + K.g →
        ignE K z' ≤ ignE K z + remontee K := by
      intro hj
      have := Nat.mul_le_mul_left (K.m + K.C + 1) hj
      rw [Nat.mul_add] at this
      unfold remontee
      omega
    obtain ⟨s, cr⟩ := z
    obtain ⟨s', cr'⟩ := z'
    have ha : Autre K.g K.D s s' := h.1
    cases ha with
    | suivre f w N hp hj hv =>
      refine Or.inr ⟨fun b => ?_, ?_⟩
      · cases b <;> exact Nat.le_refl _
      · have hi' : ignE K ⟨_, cr'⟩ + (K.m + K.C + 1) * s.jetons ≤
          ignE K ⟨s, cr⟩ + (K.m + K.C) + (K.m + K.C + 1) * N := hi
        rw [hj, Nat.mul_succ] at hi'
        omega
    | recolte f c m n hp hv hq hn =>
      refine Or.inl ⟨⟨.case c, ?_, fun b => ?_⟩, rem (Nat.le_add_right _ _)⟩
      · show maj s.q c m c * poids K < s.q c * poids K
        rw [maj_eq, hq, Nat.succ_mul]
        unfold poids
        omega
      · cases b with
        | case b =>
          left
          show maj s.q c m b * poids K ≤ s.q b * poids K
          apply Nat.mul_le_mul_right
          by_cases hb : b = c
          · subst hb; rw [maj_eq]; omega
          · rw [maj_ne _ _ _ _ hb]; exact Nat.le_refl _
        | fourmi b =>
          show cout K.g (maj s.porte f (some n) b) ≤ cout K.g (s.porte b) ∨
            cout K.g (maj s.porte f (some n) b) < s.q c * poids K
          by_cases hb : b = f
          · subst hb
            right
            rw [maj_eq, hq, Nat.succ_mul]
            show 1 + n * (K.g + 1) < m * poids K + poids K
            have := Nat.mul_le_mul_right (K.g + 1) hn
            unfold poids
            omega
          · left; rw [maj_ne _ _ _ _ hb]; exact Nat.le_refl _
        | nid =>
          left
          exact nid_critique K _ _ (reste_case K ⟨s, cr⟩ c (by show 0 < s.q c; omega))
    | retour f w n j hp hv hj =>
      refine Or.inl ⟨⟨.fourmi f, ?_, fun b => ?_⟩, rem (Nat.add_le_add_left hj _)⟩
      · show cout K.g (maj s.porte f (some n) f) < cout K.g (s.porte f)
        rw [maj_eq, hp]
        show 1 + n * (K.g + 1) < 1 + (n + 1) * (K.g + 1)
        rw [Nat.succ_mul]
        omega
      · left
        cases b with
        | case b => exact Nat.le_refl _
        | fourmi b =>
          show cout K.g (maj s.porte f (some n) b) ≤ cout K.g (s.porte b)
          by_cases hb : b = f
          · subst hb
            rw [maj_eq, hp]
            show 1 + n * (K.g + 1) ≤ 1 + (n + 1) * (K.g + 1)
            rw [Nat.succ_mul]
            omega
          · rw [maj_ne _ _ _ _ hb]; exact Nat.le_refl _
        | nid => exact nid_critique K _ _ (reste_fourmi K ⟨s, cr⟩ f _ hp)
    | depose f hp =>
      refine Or.inl ⟨⟨.fourmi f, ?_, fun b => ?_⟩, rem (Nat.le_add_right _ _)⟩
      · show cout K.g (maj s.porte f none f) < cout K.g (s.porte f)
        rw [maj_eq, hp]
        show 0 < 1 + 0 * (K.g + 1)
        omega
      · left
        cases b with
        | case b => exact Nat.le_refl _
        | fourmi b =>
          show cout K.g (maj s.porte f none b) ≤ cout K.g (s.porte b)
          by_cases hb : b = f
          · subst hb; rw [maj_eq]; exact Nat.zero_le _
          · rw [maj_ne _ _ _ _ hb]; exact Nat.le_refl _
        | nid => exact nid_critique K _ _ (reste_fourmi K ⟨s, cr⟩ f _ hp)
  · exact Or.inr ⟨fun b => Nat.le_of_eq (chercher_n_aide_personne K h b),
      choix_ignorance K hx' h t ht⟩

/-! ## Progrès, couplage et résultats -/

/-- Écrire un état global dans les états locaux. -/
def ecrire (c0 : T.Case) (z : EtatEnv T Fourmi) : Agent T Fourmi → Loc T
  | .case c   => ⟨c, none, z.s.u c, z.s.q c, if c = c0 then z.s.jetons else 0, 0⟩
  | .fourmi f => ⟨z.s.pos f, z.s.porte f, 0, 0, 0, z.cr f⟩
  | .nid      => ⟨c0, none, 0, z.s.nid, 0, 0⟩

omit [DecidableEq Fourmi] in
theorem lire_ecrire (c0 : T.Case) (z : EtatEnv T Fourmi) :
    lire K (ecrire c0 z) = z := by
  have h := somme_un K.cases K.cases_nd (fun _ => 0)
    (fun c => if c = c0 then z.s.jetons else 0) c0 (K.cases_c c0)
    (fun b hb => by simp only [hb, ite_false])
  simp only [ite_true, somme_zero] at h
  have h' : somme K.cases (fun c => if c = c0 then z.s.jetons else 0) = z.s.jetons := by
    omega
  obtain ⟨⟨u, pos, porte, q, jetons, nid⟩, cr⟩ := z
  simp only [lire, ecrire]
  rw [h']

/-- **Progrès** : tant qu'un agent est en SNC, une réparation est possible. -/
theorem fourmis_progres (x : (dynF K).Etat)
    (hx : ¬ MilieuInterieurCooperatif ((dynF K).config x)) :
    ∃ y, (dynF K).pas x y := by
  suffices h : ∃ z', Repar K (lire K x) z' by
    obtain ⟨z', hz⟩ := h
    refine ⟨ecrire ((lire K x).s.pos K.f0) z', ?_⟩
    show Repar K (lire K x) (lire K (ecrire _ z'))
    rw [lire_ecrire]
    exact hz
  -- il reste du travail
  have hr : reste K (lire K x) ≠ 0 := by
    intro h0
    apply hx
    intro a
    apply ((critF K).nul_ssi_coop x a).mp
    show critE K (lire K x) a = 0
    generalize lire K x = z at *
    unfold reste at h0
    cases a with
    | case c =>
      have := le_somme K.cases z.s.q c (K.cases_c c)
      have : z.s.q c = 0 := by omega
      simp only [critE, this, Nat.zero_mul]
    | fourmi f =>
      have h1 : charge (z.s.porte f) ≤ _ :=
        le_somme K.fourmis (fun f => charge (z.s.porte f)) f (K.four_c f)
      simp only [critE]
      match hq : z.s.porte f with
      | none => rfl
      | some n =>
        have h2 : charge (z.s.porte f) = 1 := by rw [hq]; rfl
        omega
    | nid =>
      have : reste K z = 0 := by unfold reste; omega
      simp only [critE, this, ite_true]
  generalize lire K x = z at *
  by_cases hc : ∃ f n, z.s.porte f = some n
  · obtain ⟨f, n, hn⟩ := hc
    cases n with
    | zero =>
      exact ⟨⟨_, z.cr⟩, Or.inl ⟨.depose z.s f hn, Nat.le_add_right _ _⟩⟩
    | succ n =>
      obtain ⟨w, hw⟩ := T.ouvert (z.s.pos f)
      exact ⟨⟨_, z.cr⟩, Or.inl ⟨.retour z.s f w n 0 hn hw (Nat.zero_le _),
        Nat.le_add_right _ _⟩⟩
  · have hn : ∀ f, z.s.porte f = none := by
      intro f
      match hq : z.s.porte f with
      | none => rfl
      | some n => exact absurd ⟨f, n, hq⟩ hc
    by_cases hf : ∃ t, 0 < z.s.q t
    · match hq : z.s.q (z.s.pos K.f0) with
      | 0 =>
        obtain ⟨y, hy⟩ := enveloppe_non_bloquante K.m K.hm z K.f0 (hn _) hq
        exact ⟨y, Or.inr ⟨hy, hf⟩⟩
      | m + 1 =>
        exact ⟨⟨_, z.cr⟩, Or.inl ⟨.recolte z.s K.f0 (z.s.pos K.f0) m 0 (hn _)
          (Or.inl rfl) hq (Nat.zero_le _), Nat.le_add_right _ _⟩⟩
    · exfalso
      apply hr
      have h1 := somme_nulle K.cases z.s.q (fun c => by
        by_cases h : 0 < z.s.q c
        · exact absurd ⟨c, h⟩ hf
        · omega)
      have h2 := somme_nulle K.fourmis (fun f => charge (z.s.porte f))
        (fun f => by simp only [hn f, charge])
      unfold reste
      omega

/-- Le nid perçoit le jugement de l'environnement. -/
theorem fourmis_couplees (x : (dynF K).Etat) : Couple ((dynF K).config x) :=
  ⟨(Agent.nid : Agent T Fourmi), (), trivial, Iff.rfl⟩

/-- **F8. Terminaison dans la théorie** : aucune suite infinie de réparations,
quelle que soit la politique de recherche. -/
theorem fourmis_terminaison (f : Nat → (dynF K).Etat) (h0 : invF K (f 0)) :
    ¬ ∀ n, (dynF K).pas (f n) (f (n + 1)) :=
  (critF K).terminaison_ignorance (invF K) (invF_conserve K) _ _
    (fourmis_aide_ou_apprend K) f h0

/-- **F8. Adéquation fonctionnelle** : depuis tout état aux marques lisses,
l'auto-organisation atteint un état fonctionnellement adéquat. Instance du
théorème générique « aider ou apprendre ». -/
theorem fourmis_adequation (x : (dynF K).Etat) (hx : invF K x) :
    ∃ y, (dynF K).Atteint x y ∧ FonctionnellementAdequat ((dynF K).config y) :=
  (critF K).adequation_ignorance (invF K) (invF_conserve K)
    (fun x _ h => fourmis_progres K x h) _ _ (fourmis_aide_ou_apprend K)
    (fourmis_couplees K) x hx

/-- Une suite qui s'arrête faute de réparation s'arrête travail fini. -/
theorem fourmis_arret (x : (dynF K).Etat) (h : ∀ y, ¬ (dynF K).pas x y) :
    reste K (lire K x) = 0 := by
  have hc : MilieuInterieurCooperatif ((dynF K).config x) := by
    apply Classical.byContradiction
    intro hc
    obtain ⟨y, hy⟩ := fourmis_progres K x hc
    exact h y hy
  exact reciproque _ (fourmis_couplees K x) hc

omit [DecidableEq Fourmi] in
/-- La règle de l'AMAS écrit à la main est le cas `m = 1`, sans crédit. -/
theorem explore_est_un_choix [DecidableEq Fourmi] {s s' : Etat T Fourmi}
    (h : Explore s s') : Choix 1 ⟨s, fun _ => 0⟩ ⟨s', fun _ => 0⟩ := by
  cases h with
  | mk f w hp hq hv hmin =>
    have := Choix.mk (m := 1) ⟨s, fun _ => 0⟩ f w w 0 0 hp hq hv hmin hv
      (Nat.le_refl _) (Nat.le_refl _)
    have e : maj (fun _ : Fourmi => 0) f 0 = fun _ => 0 := by
      funext x; simp [maj]
    rw [e] at this
    exact this

end Fourmis
end AMAS
