import AMAS.Feux
import AMAS.Symbiose

/-!
# Coordination des secours sur un incendie

Un incendie se propage sur un site. Des équipes de secours extraient les
victimes vers un poste médical avancé (PMA) ; des ambulances les évacuent
vers des hôpitaux de niveaux différents. Chaque victime est un agent dont la
criticité est son urgence : elle croît tant qu'elle attend.

Résultats :

* **S1** (`preservation_secouristes`) : si les équipes ne se placent que dans
  la zone sûre (ni en feu, ni voisine du feu) et que le feu ne progresse que
  de proche en proche, aucune équipe ne se trouve jamais dans le feu, même
  pendant la propagation.
* **S2** (`orientation_adaptee`, `lits_respectes`, `aucune_victime_perdue`) :
  l'orientation vers les hôpitaux respecte le niveau de soins requis et le
  nombre de lits, et toute victime est soit orientée, soit encore en attente.
  Instance directe de l'attribution de `Symbiose`, pour toute priorité.
* **S3** (`attente_bornee`) : si chaque départ d'ambulance emmène la victime
  la plus critique, aucune victime n'attend au PMA autant de départs qu'il y
  a de victimes. Instance directe de `Feux.criticite_bornee`.
* **S4** (`debordement_sans_competence`) : s'il y a plus d'urgences absolues
  que de places d'évacuation avant leur délai, aucun état coopératif
  n'existe : il faut des renforts. Instance de `sans_etat_cooperatif`.
-/

namespace AMAS
namespace Secours

/-! ## S1 : préservation des secouristes -/

/-- Le site : des cases et une relation de voisinage. -/
structure Site where
  Case : Type
  adj  : Case → Case → Prop

variable (G : Site)

/-- Le feu ne progresse que vers des cases voisines de cases en feu. -/
def Propagation (feu feu' : G.Case → Prop) : Prop :=
  ∀ c, feu' c → feu c ∨ ∃ f, feu f ∧ G.adj f c

/-- Zone sûre : ni en feu, ni voisine d'une case en feu. -/
def ZoneSure (feu : G.Case → Prop) (c : G.Case) : Prop :=
  ¬ feu c ∧ ∀ f, feu f → ¬ G.adj f c

/-- Une case de la zone sûre n'est pas atteinte par une propagation. -/
theorem zone_sure_epargnee (feu feu' : G.Case → Prop) (hp : Propagation G feu feu')
    (c : G.Case) (hs : ZoneSure G feu c) : ¬ feu' c := by
  intro h
  rcases hp c h with h1 | ⟨f, hf, ha⟩
  · exact hs.1 h1
  · exact hs.2 f hf ha

/-- Une intervention : l'état du feu et la position des équipes à chaque
pas. Au pas `n`, le feu se propage de `feu n` à `feu (n+1)`, puis les équipes
se déplacent de `pos n` à `pos (n+1)`, en restant dans la zone sûre du feu
`feu (n+1)`. -/
structure Intervention where
  Equipe : Type
  feu    : Nat → G.Case → Prop
  pos    : Nat → Equipe → G.Case
  prop   : ∀ n, Propagation G (feu n) (feu (n + 1))
  init   : ∀ e, ZoneSure G (feu 0) (pos 0 e)
  regle  : ∀ n e, ZoneSure G (feu (n + 1)) (pos (n + 1) e)

/-- **S1** : à aucun moment une équipe n'est dans le feu : ni à sa position
du pas `n` avant la propagation, ni pendant la propagation qui suit. -/
theorem preservation_secouristes (I : Intervention G) (n : Nat) (e : I.Equipe) :
    ¬ I.feu n (I.pos n e) ∧ ¬ I.feu (n + 1) (I.pos n e) := by
  have hs : ZoneSure G (I.feu n) (I.pos n e) := by
    cases n with
    | zero => exact I.init e
    | succ n => exact I.regle n e
  exact ⟨hs.1, zone_sure_epargnee G _ _ (I.prop n) _ hs⟩

/-! ## S2 : orientation vers les hôpitaux

Une victime exige un niveau de soins `besoin ≤ M` ; un hôpital offre un
niveau `niveau ≤ M` et un nombre de lits. On encode une victime comme un lot
de quantité 1 et de qualité `M - besoin`, un hôpital comme un preneur de
seuil `M - niveau` : « seuil ≤ qualité » équivaut à « besoin ≤ niveau ».
L'orientation est alors l'attribution de `Symbiose`. -/

structure Hopitaux where
  Hopital : Type
  decH    : DecidableEq Hopital
  M       : Nat
  niveau  : Hopital → Nat
  lits    : Hopital → Nat
  borne   : ∀ h, niveau h ≤ M

variable (H : Hopitaux)

def zone : Symbiose.Zone where
  Preneur  := H.Hopital
  decP     := H.decH
  seuil    := fun h => H.M - H.niveau h
  capacite := H.lits

/-- Une victime de besoin `b`. -/
def victime (b : Nat) : Symbiose.Lot := ⟨1, H.M - b⟩

/-- Besoin d'une victime orientée (on le retrouve à partir de sa qualité). -/
def besoin (l : Symbiose.Lot) : Nat := H.M - l.qual

/-- Orientation : les victimes, par criticité décroissante ; chacune va au
premier hôpital compatible de sa liste (par temps de trajet) ; sinon elle
reste en attente. -/
def orienter (prefs : Symbiose.Lot → List H.Hopital) (L : List Symbiose.Lot) :=
  Symbiose.attribuer (zone H) prefs (zone H).capacite L

/-- **S2 (niveau de soins)** : toute victime orientée l'est vers un hôpital
dont le niveau couvre son besoin. -/
theorem orientation_adaptee (prefs) (L : List Symbiose.Lot) :
    ∀ x ∈ (orienter H prefs L).1, besoin H x.1 ≤ H.niveau x.2 := by
  intro x hx
  have h := Symbiose.livraison_qualite (zone H) prefs _ L x hx
  have hb := H.borne x.2
  simp only [zone] at h
  simp only [besoin]
  omega

/-- **S2 (lits)** : aucun hôpital ne reçoit plus de victimes que de lits. -/
theorem lits_respectes (prefs) (L : List Symbiose.Lot) (h : H.Hopital) :
    Symbiose.recu (zone H) (orienter H prefs L).1 h ≤ H.lits h :=
  Symbiose.capacite_respectee (zone H) prefs _ L h

/-- **S2 (traçabilité)** : orientées + en attente = toutes les victimes. -/
theorem aucune_victime_perdue (prefs) (L : List Symbiose.Lot) :
    Symbiose.livre (zone H) (orienter H prefs L).1 + (orienter H prefs L).2 =
      Symbiose.total L :=
  Symbiose.conservation (zone H) prefs _ L

/-! ## S3 : pas d'abandon au PMA -/

/-- **S3** : si à chaque départ l'ambulance emmène la victime la plus critique
(son attente revient à 0) et que les autres attendent un départ de plus,
aucune attente n'atteint le nombre de victimes. -/
theorem attente_bornee {V : Type} (victimes : List V) (w : Nat → V → Nat)
    (h0 : w 0 = fun _ => 0) (hdep : ∀ k, Feux.Service victimes (w k) (w (k + 1))) :
    ∀ k, ∀ v ∈ victimes, w k v < victimes.length :=
  Feux.criticite_bornee victimes w h0 hdep

/-! ## S4 : débordement des moyens

Chaque urgence absolue doit partir avant le délai `D` ; avant ce délai, les
ambulances offrent `K` places au total. L'état local d'une victime est le
rang de son départ. -/

structure Afflux where
  Victime  : Type
  victimes : List Victime
  complet  : ∀ v, v ∈ victimes
  delai    : Nat
  places   : Nat

variable (A : Afflux)

/-- Une victime est prise en charge à temps si elle part avant le délai et
que les départs avant le délai ne dépassent pas les places. -/
def ATemps (x : A.Victime → Nat) (v : A.Victime) : Prop :=
  Feux.compte A.victimes (fun u => decide (x u < A.delai)) ≤ A.places ∧ x v < A.delai

open Classical in
noncomputable def critA (x : A.Victime → Nat) (v : A.Victime) : Nat :=
  if ATemps A x v then 0 else 1

noncomputable def dynA : Dynamique Symbiose.envSym where
  Agent       := A.Victime
  Signal      := Unit
  Local       := Nat
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x v _ => ATemps A x v
  fonction    := fun _ => ()
  pas         := fun x y => ∃ a, critA A y a < critA A x a ∧
                   ∀ b, critA A y b ≤ critA A x b ∨ critA A y b < critA A x a

theorem critA_zero (x : A.Victime → Nat) (v : A.Victime) :
    critA A x v = 0 ↔ AgentCooperatif ((dynA A).config x) v := by
  constructor
  · intro h s hs
    obtain ⟨_, hn⟩ := hs
    by_cases hc : ATemps A x v
    · rcases hn with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 hc
    · unfold critA at h
      simp only [hc, ite_false] at h
      omega
  · intro h
    have hc : ATemps A x v :=
      Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩
    unfold critA
    simp [hc]

noncomputable def critAfflux : Dynamique.Criticite (dynA A) where
  cr           := critA A
  agents       := A.victimes
  complet      := A.complet
  nul_ssi_coop := critA_zero A

theorem compte_tous {α : Type} (l : List α) (p : α → Bool) (h : ∀ a ∈ l, p a = true) :
    Feux.compte l p = l.length := by
  induction l with
  | nil => rfl
  | cons b l ih =>
    simp only [Feux.compte, h b (List.mem_cons_self ..), ite_true, List.length_cons]
    rw [ih (fun a ha => h a (List.mem_cons_of_mem _ ha))]
    omega

/-- Plus de victimes que de places : aucun état coopératif. -/
theorem debordement_jamais_cooperatif (hdeb : A.places < A.victimes.length)
    (x : A.Victime → Nat) : ¬ MilieuInterieurCooperatif ((dynA A).config x) := by
  intro hcoop
  have hs : ∀ v, ATemps A x v := fun v =>
    Classical.byContradiction fun hn => hcoop v () ⟨trivial, Or.inr (Or.inr hn)⟩
  have hne : A.victimes ≠ [] := by
    intro h; rw [h] at hdeb; simp at hdeb
  obtain ⟨a, _⟩ := List.exists_mem_of_ne_nil _ hne
  have hall := compte_tous A.victimes (fun u => decide (x u < A.delai))
    (fun v _ => by simp [(hs v).2])
  have := (hs a).1
  omega

/-- **S4** : quand les urgences absolues dépassent les places d'évacuation
avant leur délai, aucune criticité n'est compétente : la réorganisation des
moyens présents ne suffit pas, il faut des renforts. -/
theorem debordement_sans_competence (hdeb : A.places < A.victimes.length)
    (voisin : A.Victime → A.Victime → Prop) :
    ¬ (critAfflux A).Competence voisin :=
  (critAfflux A).sans_etat_cooperatif voisin (fun _ => (0 : Nat))
    (debordement_jamais_cooperatif A hdeb)

end Secours
end AMAS
