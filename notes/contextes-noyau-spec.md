# Agents contexte à noyau : spécification commune et deux formalismes

Document de travail (2026-12-11). Il fixe l'objet, les règles et les énoncés à prouver **avant** la preuve en Lean
(`AMAS/`) et l'implémentation en Rust (nouveau dépôt). Chaque énoncé renvoie à la mesure qui l'a motivé.

Origine empirique : `scripts/uci/BILAN.md` (approximation, régimes), `scripts/derive/` (dérive de concept),
`scripts/sarcos/BILAN.md` (coordination de sources).

---

## 1. L'objet commun

### Données
- Espace d'entrée `X` (en pratique `ℝ^d`), sortie `Y` (en pratique `ℝ`).
- Un **flux** `(x_t, y_t)`, `t = 0, 1, 2, …`. Protocole prequentiel : à chaque pas, le système **prédit** `ŷ_t`
  puis **apprend** `(x_t, y_t)`.
- Une **source** `s` : un modèle global, lui-même éventuellement appris en ligne (`s_t`). Peut être triviale
  (constante), linéaire récursive, noyau réappris sur fenêtre, ou un modèle externe (physique, réseau).

### Un agent contexte à noyau
Un agent `a` porte :
- une **zone** `Z_a ⊆ X` (en pratique une boîte `[lo, hi]`) ;
- une **mémoire** `M_a` : suite d'au plus `MPTS` exemples `(x, y)` ; ordre d'arrivée conservé ;
- un **modèle** : la moyenne a posteriori d'un GP sur `M_a`,
  `f_a(x) = μ_a + k_a(x)ᵀ (K_a + σ² I)⁻¹ (y_a − μ_a)`, avec `μ_a` la moyenne des sorties de `M_a` ;
  on note `G = (K_a + σ² I)⁻¹` (maintenu incrémentalement) ;
- deux **erreurs glissantes** (moyennes exponentielles de taux `η`) sur les exemples qu'il a vus :
  `e_a` (la sienne, mesurée **avant** d'apprendre l'exemple) et `ê_a` (celle de la source sur les mêmes exemples) ;
- une **criticité** `c_a = e_a / ê_a` ; l'agent est **utile** si `n_a ≥ NMIN` et `c_a < 1`.

Le modèle local est un paramètre : les résultats structurels (sections 2 et 3) valent pour **tout** modèle
qui est une fonction de la mémoire, `f_a = F(M_a)`. Seule la section 4 utilise le noyau.

### Prédiction (commune)
1. agents actifs (`x ∈ Z_a`) et utiles → moyenne de leurs prédictions pondérée par `1 / e_a` ;
2. sinon, voisins utiles (zone élargie de `VOIS`) → idem ;
3. sinon **repli sur la source** `s(x)`.

### Situations non coopératives (SNC) et règles
| SNC | Détection | Règle |
|---|---|---|
| Inexactitude | agent actif, `n ≥ NMIN`, `(y − f_a(x))² > τ² e_a` | rétractation de la zone hors de `x` (ou, formalisme A, oubli — voir 2) |
| Incompétence | aucun agent actif | le meilleur voisin s'étend s'il prédit bien `x`, sinon création d'un agent (boîte de côté `R`) |
| Surcharge | `|M_a| = MPTS` | formalisme A : **oubli du plus vieil exemple** ; variante : division à la médiane |
| Inutilité | `n ≥ 3 NMIN` et `c_a > DETR` | destruction |
| Concurrence | plusieurs agents actifs | pondération par `1 / e_a` (produit d'experts simplifié) |

---

## 2. Formalisme A : apprendre dans un environnement dynamique

**Hypothèse de travail.** Le flux est engendré par un concept `g_t : X → Y` qui change à des instants et en des
lieux **inconnus** : `g_{t+1} = g_t` sauf sur une région `Δ_t ⊆ X` (vide la plupart du temps). Aucune hypothèse
de stationnarité, ni de périodicité, ni de connaissance des ruptures.

### Énoncés
- **A1 Localité.** Si `x_t ∉ Z_a` et `x_t` n'est pas dans le voisinage d'extension de `a`, alors après le pas,
  `M_a`, `f_a`, `e_a` sont inchangés. *Conséquence* : une dérive confinée à `Δ` ne touche que les agents dont la
  zone (élargie de `VOIS`) rencontre `Δ`. Pour un modèle global réappris, tout l'espace est touché.
  *Mesure* : dérive locale (`lea`).
- **A2 Récupération exacte par mémoire glissante.** Si, depuis un instant `t₀`, toutes les observations
  apprises par `a` suivent un même concept `g` (pas de nouvelle rupture dans `Z_a`), alors après `MPTS` ajouts
  à `a`, `M_a` ne contient que des exemples de `g`, et `f_a = F(exemples de g)` : **aucune trace de l'ancien
  concept**. La borne est exacte et ne dépend ni de l'amplitude de la rupture ni de son instant.
  *Mesure* : dérive brutale (`gra`), récupération 2,10 contre 3,22 pour le noyau sur fenêtre.
- **A3 Oubli de l'erreur.** Avec la moyenne exponentielle de taux `η`, l'influence d'une erreur passée sur `e_a`
  est multipliée par `(1 − η)^k` après `k` exemples : bornée, et décroissante géométriquement. Avec des entiers :
  après `k ≥ log(E₀/ε)/η` exemples, la contribution est sous `ε`.
- **A4 Bornes de structure.** Nombre d'agents `≤ CAP` ; mémoire totale `≤ CAP · MPTS` ; coût d'un pas
  `O(m · MPTS²)` avec `m` le nombre d'agents actifs (grâce à la mise à jour incrémentale, voir 4).
- **A5 Sans oubli, pas de récupération (contre-exemple prouvé).** Avec une mémoire qui ne fait que croître
  (division sans oubli), il existe des flux où, après une rupture, l'agent garde indéfiniment des exemples de
  l'ancien concept et ne retrouve jamais le nouveau. Pendant de `Apprentissage.sans_exploration`.
  *Mesure* : agents qui se divisent, récupération 4,1 à 4,8 sur `gra`.
- **A6 Rétractations bornées sous concept fixe.** Repris de `ContextesGP.R3` : entre deux ruptures, sur un
  domaine fini, chaque agent se rétracte un nombre fini de fois.

---

## 3. Formalisme B : complémentarité avec des modèles sources

**Hypothèse de travail.** On dispose d'une ou plusieurs sources `s¹ … sᵖ` (modèles globaux, physiques, appris
ailleurs) dont on ne sait pas où elles sont bonnes. Les agents ne remplacent pas les sources : ils **décident
localement** qui croire, et ne prennent la main que là où ils ont prouvé qu'ils font mieux.

### Énoncés
- **B1 Défaut sûr.** Sans agent utile en `x`, la prédiction est `s(x)`. En particulier, un collectif vide, ou
  dont tous les agents ont une criticité `≥ 1`, **est** la source.
  *Mesure* : UCI, agents + noyau = noyau à 10⁻³ près, repli 42 à 100 %.
- **B2 Pas pire que la source, criticités exactes.** Découpons l'espace en zones où un agent est seul utile. Si
  la criticité est exacte (`e_a`, `ê_a` = vraies pertes de l'agent et de la source dans sa zone), la perte du
  collectif dans chaque zone est `min(perte de l'agent, perte de la source)` ; donc la perte totale est au plus
  celle de la source, et au plus celle des agents.
- **B3 Criticités approchées.** Si les estimations sont justes à `ε` près, la perte dans chaque zone dépasse
  `min(…)` d'au plus `2ε` — application directe de `Couplage.choix_local` — et cette borne est atteinte.
- **B4 Plusieurs sources.** Avec `p` sources et des agents dont la situation inclut les erreurs récentes des
  sources, la même borne vaut contre la **meilleure source par zone** (et non la meilleure source globale).
  *Mesure* : SARCOS, agents 0,0346 contre mélange pondéré 0,0371 et meilleure source 0,047.
- **B5 Prix nul quand le monde est sage.** Si la source est déjà optimale dans une zone, les agents de cette zone
  ont `c ≥ 1 − ε`, ne sont pas utiles, et le collectif rend la source : perte supplémentaire `≤ 2ε`. C'est la
  formalisation de « bonne heuristique en environnement inconnu ».
- **B6 Combinaison A + B.** Source = modèle global qui suit la dérive (noyau sur fenêtre) ; agents à mémoire
  glissante. Le défaut sûr (B1–B3) vaut à chaque instant contre la source **du moment**, et la localité (A1)
  vaut pour les agents. *Mesure* : réglage en cours (`scripts/derive`, `agents-noyau`).

---

## 4. Résultats propres au noyau

- **N1 Ajout exact (complément de Schur).** Si `G = (K + σ² I)⁻¹`, `k` la colonne du nouveau point,
  `u = G k`, `s = 1 + σ² − kᵀ u ≠ 0`, alors
  `[[G + u uᵀ/s, −u/s], [−uᵀ/s, 1/s]]` est l'inverse de la matrice augmentée. Énoncé sur un anneau
  commutatif avec `s` inversible : identité de blocs, sans analyse.
- **N2 Retrait exact du plus vieux.** Si `G` est l'inverse de `[[a, bᵀ], [b, C]]`, écrit `[[e, fᵀ], [f, H]]`,
  alors `C⁻¹ = H − f fᵀ / e`.
- **N3 Généralisation.** Un seul agent, zone = tout l'espace, `MPTS ≥ n`, sans rétractation : le collectif rend
  exactement le GP global (généralise `ExpertsLocaux.G2`).
- **N4 Interpolation.** Sans bruit (`σ = 0`) et `K` inversible, `f_a` interpole sa mémoire ; combiné à A2, après
  récupération l'agent interpole le nouveau concept sur sa mémoire.

---

## 5. Ce qui n'est **pas** garanti (à dire dans la page)
- Aucune borne d'erreur de généralisation : la précision dépend du noyau, de l'échelle, de la dimension. Les bancs
  UCI montrent que la localité coûte des données (petits jeux) et que les boîtes servent mal au-delà de 8 dimensions.
- Les bornes de B supposent des criticités justes à `ε` ; `ε` dépend du nombre d'exemples vus et du taux `η`,
  et n'est pas borné par la théorie ici.
- Le choix des réglages (`τ`, `R`, `MPTS`, échelle) reste empirique.

## 6. Plan de preuve en Lean (sans Mathlib)
- `AMAS/ContextesDynamiques.lean` : A1, A2, A3 (en entiers ou rationnels), A4, A5, A6 (réutilise `ContextesGP`).
- `AMAS/Complementarite.lean` : B1 à B6 (réutilise `Couplage`).
- `AMAS/NoyauLocal.lean` : N1, N2 sur matrices par blocs abstraites (anneau commutatif), N3, N4.
- Chaque module : en-tête qui relie les énoncés aux mesures ; `lake build --wfail` et audit des axiomes.
