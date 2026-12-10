"""SARCOS (dynamique inverse d'un bras à 7 articulations, jeu public du site GPML) : 21 entrées (positions, vitesses,
accélérations des 7 articulations) → 7 couples.

Le fichier d'apprentissage public est enregistré dans l'ordre du temps : 66 trajectoires de 674 points chacune. Le test public
(4 449 points) est à 99,5 % contenu tel quel dans l'apprentissage (le plus proche voisin y fait une erreur nulle) : il ne mesure
pas la généralisation. Notre protocole :
  - RÉGLAGE : trajectoires 0 à 42 pour apprendre, 43 à 52 pour valider ;
  - RÉSERVE : trajectoires 53 à 65 (les 13 dernières, 20 %), mesure unique de la généralisation à des trajectoires jamais vues ;
  - EN LIGNE : le flux des trajectoires dans l'ordre, chaque couple prédit avant d'être appris (réglage : trajectoires 0 à 52).
NMSE : erreur quadratique moyenne de chaque articulation divisée par la variance de ses couples sur l'ensemble évalué,
moyennée sur les 7 articulations (comme dans les articles de référence)."""
import os, numpy as np, scipy.io as sio
ICI = os.path.dirname(os.path.abspath(__file__)); L = 674; NT = 66
REGLAGE_APP, REGLAGE_VAL, RESERVE = range(0, 43), range(43, 53), range(53, 66)


def charge():
    A = sio.loadmat(os.path.join(ICI, 'brut', 'sarcos_inv.mat'))['sarcos_inv']
    assert A.shape == (L * NT, 28)
    return A[:, :21].astype(np.float64), A[:, 21:].astype(np.float64)


def lignes(trajs): return np.concatenate([np.arange(t * L, (t + 1) * L) for t in trajs])


def nmse(P, Y):
    m = ((P - Y) ** 2).mean(0); return float((m / Y.var(0)).mean()), float(m.mean())


def charge_test_public():
    B = sio.loadmat(os.path.join(ICI, 'brut', 'sarcos_inv_test.mat'))['sarcos_inv_test']
    return B[:, :21].astype(np.float64), B[:, 21:].astype(np.float64)
