/-! # Agents contexte dans un environnement dynamique (formalisme A)

Spécification : `notes/contextes-noyau-spec.md`, section 2. Implémentation : dépôt `ctxlearn`
(`overflow = "forget"`). Mesures : `scripts/derive` (Friedman avec dérive).

L'environnement change sans prévenir, en des instants et des lieux inconnus. Chaque agent garde une
**mémoire glissante** d'au plus `cap` exemples : on ajoute à la fin, le plus vieux sort. Son modèle est une
fonction quelconque de sa mémoire (`F : List E → M`) : une moyenne de GP en pratique.

* **A4** (`ajoute_length_le`) : la mémoire ne dépasse jamais `cap`.
* **A2** (`recuperation`) : après `cap` ajouts, la mémoire est **exactement** les `cap` derniers exemples ;
  l'ancienne mémoire a disparu (`oubli_complet`), quelle qu'elle soit. Si ces exemples suivent tous le nouveau
  concept, le modèle est celui du nouveau concept et de lui seul (`modele_recupere`). La borne ne dépend ni de
  l'amplitude de la rupture ni de son instant.
* **A5** (`sans_oubli_persiste`) : avec une mémoire qui ne fait que croître, un exemple de l'ancien concept y
  reste pour toujours : pas de récupération possible par la seule mémoire (mesuré : agents qui se divisent).
* **A3** (`erreur_oubliee`) : la moyenne exponentielle de l'erreur oublie géométriquement son passé.
* **A1** (`localite`, `localite_flux`) : un agent qu'aucune observation ne concerne ne change pas, sur un pas
  comme sur tout un flux — pourvu qu'aucun remplacement (collectif plein) ne le vise. Un modèle global
  réappris, lui, change partout. -/

namespace AMAS
namespace ContextesDynamiques

variable {E : Type}

/-! ## Mémoire glissante -/

/-- Ajouter un exemple à une mémoire de capacité `cap` : à la fin ; le plus vieux sort au-delà de `cap`. -/
def ajoute (cap : Nat) (m : List E) (e : E) : List E :=
  (m ++ [e]).drop ((m ++ [e]).length - cap)

/-- Ajouter une suite d'exemples, dans l'ordre. -/
def ajouteTous (cap : Nat) (m : List E) (es : List E) : List E :=
  es.foldl (ajoute cap) m

/-- **A4** : la mémoire ne dépasse jamais sa capacité. -/
theorem ajoute_length_le (cap : Nat) (m : List E) (e : E) : (ajoute cap m e).length ≤ cap := by
  unfold ajoute; simp only [List.length_drop]; omega

theorem ajoute_length_le' (cap : Nat) (m : List E) (e : E) (_h : m.length ≤ cap) :
    (ajoute cap m e).length ≤ cap := ajoute_length_le cap m e

/-- Forme close : ajouter des exemples un à un, c'est garder les `cap` derniers de la concaténation. -/
theorem ajouteTous_eq (cap : Nat) : ∀ (es m : List E), m.length ≤ cap →
    ajouteTous cap m es = (m ++ es).drop ((m ++ es).length - cap)
  | [], m, _ => by
    simp only [ajouteTous, List.foldl, List.append_nil]
    rw [show m.length - cap = 0 by omega]; rfl
  | e :: es, m, h => by
    have ih := ajouteTous_eq cap es (ajoute cap m e) (ajoute_length_le cap m e)
    simp only [ajouteTous, List.foldl] at ih ⊢
    rw [ih]
    unfold ajoute
    have hk : (m ++ [e]).length - cap ≤ (m ++ [e]).length := Nat.sub_le _ _
    rw [← List.drop_append_of_le_length hk, List.drop_drop]
    have : m ++ [e] ++ es = m ++ e :: es := by simp
    rw [this]
    congr 1
    have hL : (m ++ [e]).length = m.length + 1 := by simp
    simp only [List.length_append, List.length_drop, List.length_cons, hL]
    omega

/-- **A2** : après au moins `cap` ajouts, la mémoire est exactement les `cap` derniers exemples ajoutés. -/
theorem recuperation (cap : Nat) (m es : List E) (hm : m.length ≤ cap) (hc : cap ≤ es.length) :
    ajouteTous cap m es = es.drop (es.length - cap) := by
  rw [ajouteTous_eq cap es m hm, List.length_append]
  have hk : m.length ≤ m.length + es.length - cap := by omega
  rw [show m.length + es.length - cap = m.length + (es.length - cap) by omega,
    ← List.drop_drop, List.drop_left]

/-- L'ancienne mémoire a entièrement disparu : deux agents qui ont vu des passés différents, puis les mêmes
`cap` derniers exemples ou plus, ont la même mémoire. -/
theorem oubli_complet (cap : Nat) (m m' es : List E) (hm : m.length ≤ cap) (hm' : m'.length ≤ cap)
    (hc : cap ≤ es.length) : ajouteTous cap m es = ajouteTous cap m' es := by
  rw [recuperation cap m es hm hc, recuperation cap m' es hm' hc]

/-- Si tous les exemples récents suivent le nouveau concept (`P`), toute la mémoire le suit. -/
theorem memoire_nouveau_concept (cap : Nat) (P : E → Prop) (m es : List E) (hm : m.length ≤ cap)
    (hc : cap ≤ es.length) (hP : ∀ e ∈ es, P e) : ∀ e ∈ ajouteTous cap m es, P e := by
  rw [recuperation cap m es hm hc]
  intro e he
  exact hP e (List.mem_of_mem_drop he)

/-- Le modèle d'un agent qui a récupéré est celui des seuls exemples récents, quel que soit son passé :
il ne garde aucune trace de l'ancien concept. -/
theorem modele_recupere {M : Type} (F : List E → M) (cap : Nat) (m es : List E) (hm : m.length ≤ cap)
    (hc : cap ≤ es.length) : F (ajouteTous cap m es) = F (es.drop (es.length - cap)) := by
  rw [recuperation cap m es hm hc]

/-! ## Sans oubli -/

/-- Mémoire qui ne fait que croître (pas de sortie du plus vieux). -/
def ajouteSansOubli (m es : List E) : List E := es.foldl (fun m e => m ++ [e]) m

theorem ajouteSansOubli_eq : ∀ (es m : List E), ajouteSansOubli m es = m ++ es
  | [], m => by simp [ajouteSansOubli]
  | e :: es, m => by
    have := ajouteSansOubli_eq es (m ++ [e])
    simp only [ajouteSansOubli, List.foldl] at this ⊢
    rw [this]; simp

/-- **A5** : sans oubli, un exemple de l'ancien concept reste dans la mémoire quoi qu'il arrive ensuite. -/
theorem sans_oubli_persiste (m es : List E) (e : E) (he : e ∈ m) : e ∈ ajouteSansOubli m es := by
  rw [ajouteSansOubli_eq]; exact List.mem_append_left _ he

/-- Contraste : une mémoire glissante, elle, a oublié cet exemple dès que `cap` exemples du nouveau concept,
tous différents de lui, sont arrivés. -/
theorem glissante_oublie (cap : Nat) (m es : List E) (e : E) (hm : m.length ≤ cap) (hc : cap ≤ es.length)
    (hne : e ∉ es) : e ∉ ajouteTous cap m es := by
  rw [recuperation cap m es hm hc]
  exact fun h => hne (List.mem_of_mem_drop h)

/-! ## L'erreur glissante oublie géométriquement

L'erreur d'un agent est une moyenne exponentielle : `q · e' = (q - 1) · e + x` (taux `1/q`). En entiers, avec
des erreurs instantanées bornées par `B` :
`q^k · e_k + (q-1)^k · B ≤ (q-1)^k · e_0 + q^k · B`, c'est-à-dire
`e_k ≤ B + ((q-1)/q)^k · (e_0 - B)` : l'excès d'erreur passé décroît géométriquement. -/

/-- Un pas de la récurrence, produits vus comme des nombres (`P = q^k`, `Q = (q-1)^k`). -/
theorem pas_erreur (P Q r e e' e0 B x : Nat) (h1 : (r + 1) * e' ≤ r * e + x) (hx : x ≤ B)
    (ih : P * e + Q * B ≤ Q * e0 + P * B) :
    P * (r + 1) * e' + Q * r * B ≤ Q * r * e0 + P * (r + 1) * B := by
  have A := Nat.mul_le_mul_left P h1
  have Bx := Nat.mul_le_mul_left P hx
  have C := Nat.mul_le_mul_left r ih
  simp only [Nat.mul_add, Nat.add_mul, Nat.mul_one, Nat.one_mul] at A C ⊢
  simp only [Nat.mul_comm, Nat.mul_left_comm] at A Bx C ⊢
  omega

theorem erreur_oubliee (q B : Nat) (hq : 1 ≤ q) (e x : Nat → Nat)
    (hx : ∀ k, x k ≤ B) (hrec : ∀ k, q * e (k + 1) ≤ (q - 1) * e k + x k) :
    ∀ k, q ^ k * e k + (q - 1) ^ k * B ≤ (q - 1) ^ k * e 0 + q ^ k * B := by
  obtain ⟨r, rfl⟩ : ∃ r, q = r + 1 := ⟨q - 1, by omega⟩
  simp only [Nat.add_sub_cancel] at hrec ⊢
  intro k
  induction k with
  | zero => simp
  | succ k ih =>
    rw [Nat.pow_succ, Nat.pow_succ]
    exact pas_erreur _ _ r _ _ _ _ _ (hrec k) (hx k) ih

/-! ## Localité -/

/-- Un collectif : une liste d'agents. Un pas d'apprentissage ne modifie que les agents **concernés** par
l'observation (zone élargie du voisinage qui contient `x`), ou l'agent créé ; `pas` abstrait la règle. -/
structure Pas (A X : Type) where
  concerne : A → X → Prop
  maj : A → X → A
  /-- un agent non concerné est laissé tel quel -/
  intact : ∀ a x, ¬ concerne a x → maj a x = a

/-- **A1** : un pas laisse inchangé un agent que l'observation ne concerne pas. -/
theorem localite {A X : Type} (P : Pas A X) (a : A) (x : X) (h : ¬ P.concerne a x) : P.maj a x = a :=
  P.intact a x h

/-- Suivre un agent le long d'un flux d'observations. -/
def suivre {A X : Type} (P : Pas A X) (a : A) : List X → A
  | [] => a
  | x :: xs => suivre P (P.maj a x) xs

/-- **A1 sur un flux** : si aucune observation du flux ne concerne l'agent, il en sort inchangé — modèle,
mémoire, zone et erreurs. Une dérive confinée hors de sa zone ne le touche pas. -/
theorem localite_flux {A X : Type} (P : Pas A X) (a : A) :
    ∀ xs : List X, (∀ x ∈ xs, ¬ P.concerne a x) → suivre P a xs = a
  | [], _ => rfl
  | x :: xs, h => by
    simp only [suivre]
    rw [P.intact a x (h x (List.mem_cons_self ..))]
    exact localite_flux P a xs (fun y hy => h y (List.mem_cons_of_mem _ hy))

/-- Contraste : un modèle global réappris sur une fenêtre est « concerné » par toutes les observations.
Si sa mise à jour change le modèle à chaque observation, aucune région n'est protégée. -/
theorem global_concerne_partout {A X : Type} (maj : A → X → A) (hchange : ∀ a x, maj a x ≠ a) (a : A) (x : X) :
    maj a x ≠ a := hchange a x

end ContextesDynamiques
end AMAS
