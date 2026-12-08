"""Diagnostic : où se perd la couverture quand le MPC pilote avec le modèle appris par démonstration ?

Un agent couvre un couple (état, poussées). Pour chaque pas des vols du contrôleur (drone.py vole, sans pessimisme) et
des vols du pilote depuis les mêmes départs, on mesure la distance à l'agent le plus proche de trois façons, chacune en
unités de son propre seuil (χ² à 95 % dans sa dimension) : sur l'état et les poussées (ce que fait kCELL), sur l'état seul,
sur les poussées seules (lois marginales de l'ellipse de chaque agent). Un pas est couvert si la distance ≤ seuil·(1 + ln 2),
c'est-à-dire γ ≥ ½.
usage, depuis scripts/commande : PRIOR=aucun MODELE=-demo30 venv/bin/python diagnostic_couverture.py donnees/drone-fige-0-pess0-0.0.json
"""
import os, sys, json, numpy as np, jax.numpy as jnp
from scipy.stats import chi2
import drone as D, kcell as K
from safe_control_gym.controllers.pid.pid import PID

E, o = D.charge(0); M = np.asarray(E['M']); mu = np.asarray(E['mu'])[M]; S = np.asarray(E['S'])[M]; reg = 1e-4
env0 = D.banc(randomized_init=True, seed=0); p = D.parametres(env0, D.COEF); NX = D.NX


def distances(x):
    """Plus petite distance de Mahalanobis² à un agent, en unités de seuil, sur (état, poussées), l'état seul, les poussées seules."""
    r = []
    for idx in (slice(None), slice(0, NX), slice(NX, None)):
        z = x[idx][None] - mu[:, idx]; Sb = S[:, idx, idx] + reg * np.eye(z.shape[1])
        d2 = np.einsum('nd,nd->n', z, np.linalg.solve(Sb, z[..., None])[..., 0]); r.append(d2.min() / chi2.ppf(.95, z.shape[1]))
    return np.array(r)


def bilan(nom, X, U):
    Dd = np.array([distances(np.asarray(D.entree(p, jnp.array(s), jnp.array(u)))) for s, u in zip(X[:-1], U)])
    couv = (Dd <= 1 + np.log(2)).mean(0); U = np.array(U); lo, hi = np.asarray(p['ulo']), np.asarray(p['uhi'])
    bord = (np.isclose(U, lo, atol=1e-4) | np.isclose(U, hi, atol=1e-4)).any(1).mean()
    print(f'{nom:28s} pas {len(U):3d} | couverts : état+poussées {couv[0]:4.0%}  état seul {couv[1]:4.0%}  poussées seules {couv[2]:4.0%} | '
          f'distance médiane (seuils) {np.median(Dd[:, 0]):7.1f} {np.median(Dd[:, 1]):7.1f} {np.median(Dd[:, 2]):7.1f} | '
          f'poussée moyenne {U.mean():.4f}  |u1-u2| moyen {np.abs(U[:, 0] - U[:, 1]).mean():.4f}  à une borne {bord:4.0%}', flush=True)
    return Dd


if __name__ == '__main__':
    vols = json.load(open(sys.argv[1]))
    pilote = PID(env_func=lambda: D.banc(randomized_init=False))
    print(f'{K.nb(E)} agents ; poussée vraie d\'équilibre {p["uvrai"]:.4f}')
    for J in vols:
        X = np.array(J['etats']); U = J['actions']
        Dd = bilan(f'contrôleur, départ {J["depart"]}', X, U)
        print('   10 premiers pas, distance état+poussées / état seul / poussées seules :',
              ' '.join(f'{a:.1f}/{b:.1f}/{c:.1f}' for a, b, c in Dd[:10]))
        env = D.banc(randomized_init=True, seed=J['depart'])
        for _ in range(100):
            s, info = env.reset(); s = np.asarray(s, float)
            if bool(((s >= np.asarray(D.LO)) & (s <= np.asarray(D.HI))).all()): break
        pilote.reset(); Xp, Up = [s], []
        for t in range(300):
            u = np.asarray(pilote.select_action(s, info), float); s, _, fini, info = env.step(u); s = np.asarray(s, float); Xp.append(s); Up.append(u)
            if fini: break
        bilan(f'pilote, même départ', np.array(Xp), Up)
