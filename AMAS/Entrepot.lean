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

end Entrepot
end AMAS
