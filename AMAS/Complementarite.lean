import AMAS.Couplage

/-! # Agents contexte en complément de modèles sources (formalisme B)

Spécification : `notes/contextes-noyau-spec.md`, section 3. Implémentation : dépôt `ctxlearn` (une source
`S`, des agents qui ne prennent la main que là où ils sont *utiles* : erreur estimée sous celle de la source).

On ne remplace pas la source : on décide localement qui croire.

* **B1** (`defaut_sur`, `vide_est_source`, `inutiles_est_source`) : sans agent utile en `x`, la prédiction est
  celle de la source. Un collectif vide, ou dont aucun agent ne bat la source, **est** la source.
* **B2** (`perte_exacte`, `jamais_pire_exact`) : si les erreurs estimées sont les vraies pertes, la perte dans
  chaque zone est le minimum de celle de l'agent et de celle de la source ; au total, jamais pire que la source,
  ni que les agents.
* **B3** (`perte_approchee`, `jamais_pire_approche`, `perte_approchee_serre`) : estimations justes à `ε` près :
  au plus `2ε` de plus que ce minimum dans chaque zone, et cette borne est atteinte.
* **B4** (`plusieurs_sources`) : avec plusieurs sources, le choix par erreur estimée est à `2ε` de la
  **meilleure source de chaque zone** (pas seulement de la meilleure source globale).
* **B5** (`prix_monde_sage`) : là où la source est déjà la meilleure, les agents coûtent au plus `2ε`.

Ce que la mesure a montré (`ctxlearn`, exemple 01) : `ε` n'est pas petit si l'erreur d'un agent ne compte que
les exemples qu'il accepte (biais de sélection), ou si des voisins répondent hors de leur zone. -/

namespace AMAS
namespace Complementarite

/-! ## B1 : le défaut sûr -/

variable {X V : Type}

/-- Ce que la prédiction voit d'un agent : couvre-t-il `x`, combien d'exemples, ses erreurs glissantes. -/
structure Agent (X : Type) where
  couvre : X → Bool
  n : Nat
  err : Nat
  errSrc : Nat

/-- Utile : assez d'exemples, et une erreur sous celle de la source dans sa zone. -/
def utile (nmin : Nat) (a : Agent X) : Bool := decide (nmin ≤ a.n) && decide (a.err < a.errSrc)

/-- Les agents qui répondent en `x`. -/
def repondants (nmin : Nat) (A : List (Agent X)) (x : X) : List (Agent X) :=
  A.filter (fun a => a.couvre x && utile nmin a)

/-- Prédiction : les agents utiles qui couvrent `x` (combinés par `comb`, quelconque), sinon la source. -/
def predire (nmin : Nat) (comb : List (Agent X) → X → V) (s : X → V) (A : List (Agent X)) (x : X) : V :=
  match repondants nmin A x with
  | [] => s x
  | U => comb U x

/-- **B1** : sans agent utile qui couvre `x`, la prédiction est la source. -/
theorem defaut_sur (nmin : Nat) (comb : List (Agent X) → X → V) (s : X → V) (A : List (Agent X)) (x : X)
    (h : ∀ a ∈ A, a.couvre x = true → utile nmin a = false) : predire nmin comb s A x = s x := by
  have : repondants nmin A x = [] := by
    unfold repondants
    rw [List.filter_eq_nil_iff]
    intro a ha hc
    simp only [Bool.and_eq_true] at hc
    have := h a ha hc.1
    rw [this] at hc; exact Bool.false_ne_true hc.2
  unfold predire; rw [this]

/-- Un collectif vide est la source. -/
theorem vide_est_source (nmin : Nat) (comb : List (Agent X) → X → V) (s : X → V) (x : X) :
    predire nmin comb s [] x = s x := rfl

/-- Un collectif dont aucun agent ne bat la source (criticité `≥ 1`) est la source, partout. -/
theorem inutiles_est_source (nmin : Nat) (comb : List (Agent X) → X → V) (s : X → V) (A : List (Agent X))
    (h : ∀ a ∈ A, a.errSrc ≤ a.err) (x : X) : predire nmin comb s A x = s x := by
  apply defaut_sur
  intro a ha _
  have := h a ha
  simp only [utile, Bool.and_eq_false_iff, decide_eq_false_iff_not]
  exact Or.inr (by omega)

/-! ## B2, B3, B5 : une zone, un agent, une source

Dans une zone, l'agent a la vraie perte `la` et l'erreur estimée `ea` ; la source, `ls` et `es`. Le collectif
rend l'agent si `ea < es` (criticité `< 1`), la source sinon. -/

/-- Perte du collectif dans une zone. -/
def perte (la ls ea es : Nat) : Nat := if ea < es then la else ls

/-- **B2** : avec des estimations exactes, la perte est le minimum des deux. -/
theorem perte_exacte (la ls : Nat) : perte la ls la ls = min la ls := by
  unfold perte; split <;> omega

/-- Estimation juste à `ε` près. -/
def Proche (ε v e : Nat) : Prop := e ≤ v + ε ∧ v ≤ e + ε

/-- **B3** : avec des estimations justes à `ε` près, au plus `2ε` de plus que le minimum. -/
theorem perte_approchee (ε la ls ea es : Nat) (ha : Proche ε la ea) (hs : Proche ε ls es) :
    perte la ls ea es ≤ min la ls + 2 * ε := by
  unfold perte Proche at *; split <;> omega

/-- La borne `2ε` est atteinte, à une unité près (erreurs entières, règle stricte `ea < es`) : un agent
sous-estimé de `ε - 1` et une source surestimée de `ε` font choisir l'agent, qui perd `2ε - 1` de plus. -/
theorem perte_approchee_serre (ε : Nat) (hε : 1 ≤ ε) :
    ∃ la ls ea es, Proche ε la ea ∧ Proche ε ls es ∧ perte la ls ea es + 1 = min la ls + 2 * ε := by
  refine ⟨2 * ε - 1, 0, ε - 1, ε, ?_, ?_, ?_⟩
  · unfold Proche; omega
  · unfold Proche; omega
  · unfold perte
    split <;> omega

/-- **B5** : là où la source est déjà au moins aussi bonne que l'agent, le collectif coûte au plus `2ε`
de plus qu'elle ; avec des estimations exactes, rien. -/
theorem prix_monde_sage (ε la ls ea es : Nat) (hsrc : ls ≤ la) (ha : Proche ε la ea) (hs : Proche ε ls es) :
    perte la ls ea es ≤ ls + 2 * ε := by
  have := perte_approchee ε la ls ea es ha hs
  have : min la ls = ls := Nat.min_eq_right hsrc
  omega

/-! ## Sur toutes les zones -/

/-- Une zone : vraies pertes et erreurs estimées de l'agent et de la source. -/
structure Zone where
  la : Nat
  ls : Nat
  ea : Nat
  es : Nat

def perteZone (z : Zone) : Nat := perte z.la z.ls z.ea z.es

def somme (f : Zone → Nat) : List Zone → Nat
  | [] => 0
  | z :: zs => f z + somme f zs

theorem somme_le (f g : Zone → Nat) (c : Nat) :
    ∀ zs : List Zone, (∀ z ∈ zs, f z ≤ g z + c) → somme f zs ≤ somme g zs + zs.length * c
  | [], _ => by simp [somme]
  | z :: zs, h => by
    have h1 := h z (List.mem_cons_self ..)
    have h2 := somme_le f g c zs (fun y hy => h y (List.mem_cons_of_mem _ hy))
    simp only [somme, List.length_cons, Nat.succ_mul]
    omega

/-- **B2 global** : estimations exactes dans chaque zone ⇒ jamais pire que la source, ni que les agents. -/
theorem jamais_pire_exact (zs : List Zone) (h : ∀ z ∈ zs, z.ea = z.la ∧ z.es = z.ls) :
    somme perteZone zs ≤ somme Zone.ls zs ∧ somme perteZone zs ≤ somme Zone.la zs := by
  have hz : ∀ z ∈ zs, perteZone z = min z.la z.ls := by
    intro z hz; obtain ⟨h1, h2⟩ := h z hz
    unfold perteZone; rw [h1, h2]; exact perte_exacte _ _
  constructor
  · have := somme_le perteZone Zone.ls 0 zs (fun z hz' => by rw [hz z hz']; omega)
    simpa using this
  · have := somme_le perteZone Zone.la 0 zs (fun z hz' => by rw [hz z hz']; omega)
    simpa using this

/-- **B3 global** : estimations justes à `ε` près ⇒ au plus `2ε` par zone de plus que la source. -/
theorem jamais_pire_approche (ε : Nat) (zs : List Zone)
    (h : ∀ z ∈ zs, Proche ε z.la z.ea ∧ Proche ε z.ls z.es) :
    somme perteZone zs ≤ somme Zone.ls zs + zs.length * (2 * ε) := by
  apply somme_le
  intro z hz
  have := perte_approchee ε z.la z.ls z.ea z.es (h z hz).1 (h z hz).2
  unfold perteZone; omega

/-! ## B4 : plusieurs sources

Dans chaque zone, les options sont les sources et l'agent ; on retient l'option d'erreur estimée minimale.
C'est `Couplage.choix_local` zone par zone. -/

/-- **B4** : si, dans chaque zone `z`, l'option retenue `c z` minimise l'erreur estimée (juste à `ε` près),
alors pour **toute** affectation `σ` d'une option à chaque zone (par exemple la meilleure source de chaque zone),
la perte totale est au plus celle de `σ`, plus `2ε` par zone. -/
theorem plusieurs_sources {Z O : Type} (L l : Z → O → Nat) (ε : Nat)
    (hp : ∀ z, Couplage.Proches (L z) (l z) ε) (c : Z → O) (hc : ∀ z o, l z (c z) ≤ l z o) (σ : Z → O) :
    ∀ zs : List Z, (zs.map (fun z => L z (c z))).sum ≤ (zs.map (fun z => L z (σ z))).sum + zs.length * (2 * ε)
  | [] => by simp
  | z :: zs => by
    have h1 := Couplage.choix_local (L z) (l z) (hp z) (hc z) (σ z)
    have h2 := plusieurs_sources L l ε hp c hc σ zs
    simp only [List.map_cons, List.sum_cons, List.length_cons, Nat.add_mul, Nat.one_mul]
    omega

end Complementarite
end AMAS
