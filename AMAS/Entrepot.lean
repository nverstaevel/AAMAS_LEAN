import AMAS.Patrouille

/-!
# Entrepôt robotisé coopératif

Des robots se partagent les commandes d'un entrepôt et se déplacent sur une
grille, une case par cycle. Le modèle réutilise celui de la patrouille
(terrain, flotte, arbitrage synchrone `deplacer`) et les résultats génériques
du cadre.

Résultats :

* **W1** (`surete`, `jamais_case_occupee`, `pas_d_echange`) : jamais deux
  robots sur la même case, jamais un robot qui entre dans une case occupée au
  début du cycle, donc jamais d'échange de places (collision de face), quelles
  que soient les intentions des robots.
* **W2** (`panne_immobile`, `pannes_sures`) : un robot en panne reste sur
  place et les garanties de sûreté tiennent pour les autres, quel que soit le
  nombre de pannes. Le système reste sûr quand il perd des agents.
* **W3** (`latence_bornee`) : si, à chaque décision, la commande qui attend
  depuis le plus longtemps est servie en au plus `D` cycles, aucune commande
  n'attend `n × D` cycles, pour `n` commandes. Instance de
  `Bornitude.criticite_bornee_delai`.
* **W5** (`surete_suivi`, `pas_d_echange_suivi`, `suivi_etend`,
  `panne_suivi`) : une règle d'arbitrage avec **suivi** (entrer dans une case
  que son occupant libère au même cycle) garde W1 ; elle étend la règle de W1
  et un robot en panne ne bouge toujours pas.
* **W6** (`poussee_valide`, `poussee_sure`, `vivacite_plus_critique`) : le
  robot le plus critique pousse une chaîne de robots jusqu'à une case libre ;
  cette poussée est sûre, et si elle est possible à chaque cycle le long d'un
  plus court chemin, il atteint son but en autant de cycles que sa distance :
  pas d'interblocage pour lui.
* **W4** (`renforts_necessaires`) : si le travail apporté par les commandes
  sur une période dépasse ce que la flotte peut fournir, aucun état
  coopératif n'existe : il faut des robots de plus. Instance de
  `Feux.saturation_sans_competence`.
-/

namespace AMAS
namespace Entrepot

open Patrouille

variable {T : Terrain} (F : Flotte T)

/-! ## W1 : sûreté -/

/-- **W1 (cases)** : l'arbitrage ne met jamais deux robots sur la même case.
C'est P1 de la patrouille. -/
theorem surete (x : Etat F) (prop : F.Robot → T.Case) (h : SansCollision F x.pos) :
    SansCollision F (deplacer F x prop) :=
  Patrouille.surete F x prop h

/-- **W1 (cases occupées)** : un robot n'entre jamais dans une case occupée au
début du cycle par un autre robot : il n'avance que vers une case libre. -/
theorem jamais_case_occupee (x : Etat F) (prop : F.Robot → T.Case)
    (h : SansCollision F x.pos) (r r' : F.Robot)
    (h1 : deplacer F x prop r = x.pos r') : r = r' := by
  unfold deplacer at h1
  by_cases ha : Avance F x prop r
  · simp only [ha, ite_true] at h1
    exact absurd h1.symm (ha.1 r')
  · simp only [ha, ite_false] at h1
    exact h r r' h1

/-- **W1 (échanges)** : en particulier, deux robots ne peuvent pas échanger
leurs places en un cycle (collision de face). -/
theorem pas_d_echange (x : Etat F) (prop : F.Robot → T.Case) (h : SansCollision F x.pos)
    (r r' : F.Robot) (hne : r ≠ r')
    (h1 : deplacer F x prop r = x.pos r') (_h2 : deplacer F x prop r' = x.pos r) : False :=
  hne (jamais_case_occupee F x prop h r r' h1)

/-! ## W2 : pannes -/

/-- **W2** : un robot en panne propose de rester sur place, et il y reste. -/
theorem panne_immobile (x : Etat F) (prop : F.Robot → T.Case) (r : F.Robot)
    (hpanne : prop r = x.pos r) : deplacer F x prop r = x.pos r := by
  unfold deplacer
  split
  · exact hpanne
  · rfl

/-- **W2** : quel que soit l'ensemble des robots en panne, la flotte reste sans
collision ni échange, et chaque robot en panne reste immobile. -/
theorem pannes_sures (x : Etat F) (prop : F.Robot → T.Case) (h : SansCollision F x.pos)
    (panne : F.Robot → Prop) (hp : ∀ r, panne r → prop r = x.pos r) :
    SansCollision F (deplacer F x prop) ∧
    (∀ r, panne r → deplacer F x prop r = x.pos r) ∧
    (∀ r r', r ≠ r' → deplacer F x prop r = x.pos r' → deplacer F x prop r' = x.pos r → False) :=
  ⟨surete F x prop h, fun r hr => panne_immobile F x prop r (hp r hr),
   fun r r' hne h1 h2 => pas_d_echange F x prop h r r' hne h1 h2⟩

/-! ## W3 : latence bornée -/

/-- **W3** : les commandes sont des agents dont la criticité est l'attente. Si,
entre deux décisions, la plus ancienne est servie et les autres attendent au
plus `D` cycles de plus, aucune attente n'atteint `n × D`. -/
theorem latence_bornee {Cmd : Type} (commandes : List Cmd) (D : Nat) (hD : 0 < D)
    (attente : Nat → Cmd → Nat) (h0 : attente 0 = fun _ => 0)
    (hservice : ∀ k, Bornitude.ServiceDelai commandes D (attente k) (attente (k + 1))) :
    ∀ k, ∀ c ∈ commandes, attente k c < commandes.length * D :=
  Bornitude.criticite_bornee_delai commandes D hD attente h0 hservice

/-! ## W4 : renforts nécessaires -/

/-- La charge d'un entrepôt sur une période : les zones de prélèvement (dont
les commandes se disputent les mêmes robots), la durée de la période, le
nombre de robots et le travail apporté par les commandes de chaque zone
(nombre de commandes × durée de service, en cycles). -/
def charge {Zone : Type} (zones : List Zone) (complet : ∀ z, z ∈ zones)
    (periode robots : Nat) (travail : Zone → Nat) : Feux.Charge where
  Voie    := Zone
  voies   := zones
  complet := complet
  groupe  := zones
  cycle   := periode
  debit   := robots
  demande := travail

/-- **W4** : si le travail total dépasse `robots × période`, aucun partage du
temps des robots n'est coopératif, et aucune criticité n'est compétente :
la réorganisation ne suffit pas, il faut des robots de plus. -/
theorem renforts_necessaires {Zone : Type} (zones : List Zone) (complet : ∀ z, z ∈ zones)
    (periode robots : Nat) (travail : Zone → Nat)
    (hsat : robots * periode < somme zones travail)
    (voisin : Zone → Zone → Prop) :
    ¬ (Feux.critFeux (charge zones complet periode robots travail)).Competence voisin :=
  Feux.saturation_sans_competence (charge zones complet periode robots travail) hsat voisin

/-! ## W5 : arbitrage avec suivi

L'arbitrage de W1 interdit d'entrer dans une case occupée au début du cycle,
même si son occupant la quitte : dans une file de robots, seul le premier
avance. La règle avec suivi l'autorise. Un ensemble de robots `bouge` est
**valide** si chaque robot qui bouge :

* propose une autre case que la sienne ;
* est le gagnant (plus haut rang) parmi les robots qui proposent cette case ;
* vise une case libre, ou une case dont l'occupant bouge lui aussi, et pas
  vers sa propre case (pas d'échange).

L'ensemble des robots qui bougent se calcule de proche en proche, depuis les
robots qui visent une case libre ; la sûreté ne dépend que de la validité. -/

/-- Le robot `r` gagne la case qu'il propose. -/
def Gagnant (prop : F.Robot → T.Case) (r : F.Robot) : Prop :=
  ∀ r', prop r' = prop r → F.rang r' ≤ F.rang r

/-- Un ensemble de robots qui bougent, valide pour la règle avec suivi. -/
def SuiviValide (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop) : Prop :=
  ∀ r, bouge r → prop r ≠ x.pos r ∧ Gagnant F prop r ∧
    ∀ r', x.pos r' = prop r → bouge r' ∧ prop r' ≠ x.pos r

open Classical in
/-- Nouvelles positions : les robots qui bougent vont à leur case proposée. -/
noncomputable def deplacerSuivi (x : Etat F) (prop : F.Robot → T.Case)
    (bouge : F.Robot → Prop) : F.Robot → T.Case :=
  fun r => if bouge r then prop r else x.pos r

/-- **W5 (cases)** : avec un ensemble valide, jamais deux robots sur une même
case, même quand un robot entre dans une case que son occupant libère. -/
theorem surete_suivi (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop)
    (h : SansCollision F x.pos) (hv : SuiviValide F x prop bouge) :
    SansCollision F (deplacerSuivi F x prop bouge) := by
  intro r r' heq
  unfold deplacerSuivi at heq
  by_cases hr : bouge r <;> by_cases hr' : bouge r'
  · simp only [hr, hr', ite_true] at heq
    have h1 := (hv r hr).2.1 r' heq.symm
    have h2 := (hv r' hr').2.1 r heq
    exact F.rang_inj r r' (by omega)
  · simp only [hr, hr', ite_true, ite_false] at heq
    exact absurd ((hv r hr).2.2 r' heq.symm).1 hr'
  · simp only [hr, hr', ite_true, ite_false] at heq
    exact absurd ((hv r' hr').2.2 r heq).1 hr
  · simp only [hr, hr', ite_false] at heq
    exact h r r' heq

/-- **W5 (échanges)** : jamais deux robots qui échangent leurs places. -/
theorem pas_d_echange_suivi (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop)
    (h : SansCollision F x.pos) (hv : SuiviValide F x prop bouge)
    (r r' : F.Robot) (hne : r ≠ r')
    (h1 : deplacerSuivi F x prop bouge r = x.pos r')
    (h2 : deplacerSuivi F x prop bouge r' = x.pos r) : False := by
  unfold deplacerSuivi at h1 h2
  by_cases hr : bouge r
  · simp only [hr, ite_true] at h1
    obtain ⟨hb', hne'⟩ := (hv r hr).2.2 r' h1.symm
    simp only [hb', ite_true] at h2
    exact hne' h2
  · simp only [hr, ite_false] at h1
    exact hne (h r r' h1)

/-- **W5 (extension)** : la règle avec suivi étend celle de W1 : tout robot que
l'ancienne règle fait avancer forme, avec les autres, un ensemble valide. -/
theorem suivi_etend (x : Etat F) (prop : F.Robot → T.Case) :
    SuiviValide F x prop (fun r => Avance F x prop r) := by
  intro r ha
  refine ⟨fun heq => ha.1 r heq.symm, ha.2, fun r' hr' => absurd hr' (ha.1 r')⟩

/-- Les deux règles donnent les mêmes positions sur les robots de l'ancienne
règle : `deplacer` est le cas particulier de `deplacerSuivi`. -/
theorem deplacer_cas_particulier (x : Etat F) (prop : F.Robot → T.Case) :
    deplacerSuivi F x prop (fun r => Avance F x prop r) = deplacer F x prop := rfl

/-- **W5 (pannes)** : un robot en panne (qui propose sa propre case) ne fait
partie d'aucun ensemble valide : il reste immobile. -/
theorem panne_suivi (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop)
    (hv : SuiviValide F x prop bouge) (r : F.Robot) (hpanne : prop r = x.pos r) :
    deplacerSuivi F x prop bouge r = x.pos r := by
  unfold deplacerSuivi
  by_cases hr : bouge r
  · exact absurd hpanne (hv r hr).1
  · simp [hr]

/-! ## W6 : vivacité du plus critique

Le robot le plus critique pousse devant lui une chaîne de robots jusqu'à une
case libre : chacun avance d'une case dans la chaîne, la dernière case visée
étant libre. C'est la criticité héritée poussée jusqu'au bout. On prouve que
cette poussée est un ensemble valide au sens de W5, donc sûr, et que si le
robot le plus critique peut, à chaque cycle, pousser ainsi le long d'un plus
court chemin, il atteint son but en autant de cycles que sa distance. -/

/-- Une poussée : les robots qui ne bougent pas proposent leur case ; les
robots qui bougent visent des cases deux à deux distinctes, autres que la
leur ; toute case visée est libre ou occupée par un robot qui bouge aussi,
et pas vers la case de celui qui le pousse. -/
def Poussee (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop) : Prop :=
  (∀ q, ¬ bouge q → prop q = x.pos q) ∧
  (∀ q q', bouge q → bouge q' → prop q = prop q' → q = q') ∧
  (∀ q, bouge q → prop q ≠ x.pos q) ∧
  (∀ q, bouge q → ∀ q', x.pos q' = prop q → bouge q' ∧ prop q' ≠ x.pos q)

/-- **W6 (poussée valide)** : une poussée est un ensemble valide au sens de W5 :
chaque robot qui bouge est le seul à viser sa case. -/
theorem poussee_valide (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop)
    (hp : Poussee F x prop bouge) : SuiviValide F x prop bouge := by
  obtain ⟨hstay, hinj, hne, hocc⟩ := hp
  intro q hq
  refine ⟨hne q hq, fun r' heq => ?_, hocc q hq⟩
  by_cases hr' : bouge r'
  · rw [hinj r' q hr' hq heq]; exact Nat.le_refl _
  · have hpos : x.pos r' = prop q := by rw [← hstay r' hr']; exact heq
    exact absurd (hocc q hq r' hpos).1 hr'

/-- **W6 (poussée sûre)** : après une poussée, jamais deux robots sur une case
ni d'échange, et chaque robot de la chaîne est sur sa case visée. -/
theorem poussee_sure (x : Etat F) (prop : F.Robot → T.Case) (bouge : F.Robot → Prop)
    (h : SansCollision F x.pos) (hp : Poussee F x prop bouge) :
    SansCollision F (deplacerSuivi F x prop bouge) ∧
    (∀ q, bouge q → deplacerSuivi F x prop bouge q = prop q) := by
  refine ⟨surete_suivi F x prop bouge h (poussee_valide F x prop bouge hp), fun q hq => ?_⟩
  unfold deplacerSuivi
  simp [hq]

/-- Le plus ancien reste le plus ancien : toutes les attentes augmentent au même
rythme, donc le robot le plus critique le reste tant qu'il n'a pas fini. -/
theorem plus_ancien_reste_critique (t0a t0b t : Nat) (h : t0a ≤ t0b) (hb : t0b ≤ t) :
    t - t0b ≤ t - t0a := by omega

/-- Une exécution où le robot `r` vise la case `but`, avec une distance
`dist` au but (nulle seulement au but). À chaque cycle où `r` n'est pas au
but, le cycle est une poussée dans laquelle `r` avance d'une case sur un plus
court chemin. -/
structure PousseeCritique (exec : Nat → Etat F) (r : F.Robot) (but : T.Case)
    (dist : T.Case → Nat) : Prop where
  zero   : ∀ c, dist c = 0 → c = but
  saine  : SansCollision F (exec 0).pos
  pas    : ∀ n, (exec n).pos r ≠ but → ∃ prop bouge,
             Poussee F (exec n) prop bouge ∧ bouge r ∧
             dist (prop r) + 1 = dist ((exec n).pos r) ∧
             (exec (n + 1)).pos = deplacerSuivi F (exec n) prop bouge

/-- Premier instant où une propriété est vraie, s'il en existe un avant `N`. -/
theorem premier_instant (P : Nat → Prop) : ∀ N, (∃ n, n ≤ N ∧ P n) →
    ∃ n, n ≤ N ∧ P n ∧ ∀ k, k < n → ¬ P k := by
  intro N
  induction N with
  | zero =>
    intro ⟨n, hn, hp⟩
    have : n = 0 := by omega
    subst this
    exact ⟨0, Nat.le_refl _, hp, fun k hk => absurd hk (Nat.not_lt_zero _)⟩
  | succ N ih =>
    intro ⟨n, hn, hp⟩
    by_cases h : ∃ m, m ≤ N ∧ P m
    · obtain ⟨m, hm, hpm, hmin⟩ := ih h
      exact ⟨m, by omega, hpm, hmin⟩
    · have hnN : n = N + 1 := by
        apply Classical.byContradiction
        intro hne
        exact h ⟨n, by omega, hp⟩
      subst hnN
      exact ⟨N + 1, Nat.le_refl _, hp, fun k hk hpk => h ⟨k, by omega, hpk⟩⟩

/-- **W6 (vivacité du plus critique)** : le robot le plus critique atteint son
but en au plus `dist` cycles, et aucun cycle avant son arrivée ne produit de
collision ni d'échange : il n'y a pas d'interblocage pour lui. -/
theorem vivacite_plus_critique (exec : Nat → Etat F) (r : F.Robot) (but : T.Case)
    (dist : T.Case → Nat) (P : PousseeCritique F exec r but dist) :
    ∃ n, n ≤ dist ((exec 0).pos r) ∧ (exec n).pos r = but ∧
      ∀ k, k ≤ n → SansCollision F (exec k).pos := by
  -- tant que r n'est pas au but, sa distance baisse d'un par cycle et l'état reste sain
  have key : ∀ n, (∀ k, k < n → (exec k).pos r ≠ but) →
      dist ((exec n).pos r) + n = dist ((exec 0).pos r) ∧ SansCollision F (exec n).pos := by
    intro n
    induction n with
    | zero => intro _; exact ⟨by omega, P.saine⟩
    | succ n ih =>
      intro hk
      obtain ⟨h1, h2⟩ := ih (fun k hk' => hk k (by omega))
      obtain ⟨prop, bouge, hp, hr, hd, hstep⟩ := P.pas n (hk n (by omega))
      obtain ⟨hs, hmv⟩ := poussee_sure F (exec n) prop bouge h2 hp
      rw [hstep]
      refine ⟨?_, hs⟩
      rw [hmv r hr]
      omega
  -- r atteint le but au plus tard au cycle `dist`
  have reach : ∃ n, n ≤ dist ((exec 0).pos r) ∧ (exec n).pos r = but := by
    apply Classical.byContradiction
    intro hno
    have hall : ∀ k, k ≤ dist ((exec 0).pos r) → (exec k).pos r ≠ but :=
      fun k hk heq => hno ⟨k, hk, heq⟩
    have := (key (dist ((exec 0).pos r)) (fun k hk => hall k (by omega))).1
    have h0 : dist ((exec (dist ((exec 0).pos r))).pos r) = 0 := by omega
    exact hall _ (Nat.le_refl _) (P.zero _ h0)
  -- au premier instant d'arrivée, tous les états précédents sont sains
  obtain ⟨n, hn, harr, hmin⟩ := premier_instant (fun k => (exec k).pos r = but) _ reach
  refine ⟨n, hn, harr, fun k hk => (key k (fun j hj => hmin j (by omega))).2⟩

end Entrepot
end AMAS
