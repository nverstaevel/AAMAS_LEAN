"""Valide une définition de la couverture, sans voler : sur des vols déjà enregistrés, pour chaque réglage de kCELL
(bloc, ularg), recalcule les ellipses du modèle appris, puis mesure à chaque pas la couverture (γ ≥ ½) et l'honnêteté de
l'erreur annoncée (erreur réelle ≤ ε, sur toutes les composantes à la fois, et sur la variable choisie).
Deux familles de vols : ceux du contrôleur (qui sortent de la couverture) et ceux du pilote, jamais appris.
Une bonne définition couvre plus de pas du contrôleur sans perdre l'honnêteté sur les pas couverts.
usage, depuis scripts/commande :
  PRIOR=aucun MODELE=-demo30 venv/bin/python valide_couverture.py donnees/drone-fige-0-pess0-0.0.json
  (REGLAGES='[{}, {"bloc": 6, "ularg": 0.1}]', DEPARTS_PILOTE=600,601,602,900,901,902,903,904, VAR=5)
"""
import os, sys, json, numpy as np, jax, jax.numpy as jnp
import drone as D, kcell as K

ici = os.path.dirname(os.path.abspath(__file__)); G = 0
REGLAGES = json.loads(os.environ.get('REGLAGES', '[{}, {"bloc": 6, "ularg": 0.0}, {"bloc": 6, "ularg": 0.05}, {"bloc": 6, "ularg": 0.1}, {"bloc": 6, "ularg": 0.2}]'))
DEPARTS = [int(x) for x in os.environ.get('DEPARTS_PILOTE', '600,601,602,900,901,902,903,904').split(',')]
VAR = int(os.environ.get('VAR', 5))


def vols_pilote(p):
    pil = D.le_pilote(); R = []
    for d in DEPARTS:
        env = D.banc(randomized_init=True, seed=d)
        for _ in range(100):
            s, info = env.reset(); s = np.asarray(s, float)
            if bool(((s >= np.asarray(D.LO)) & (s <= np.asarray(D.HI))).all()): break
        pil.reset(); X, U = [s], []
        for t in range(300):
            u = np.clip(np.asarray(pil.select_action(s, info), float), np.asarray(p['ulo']), np.asarray(p['uhi']))
            s, _, fini, info = env.step(u); s = np.asarray(s, float); X.append(s); U.append(u)
            if fini: break
        R.append((np.array(X), np.array(U)))
    return R


def mesure(E, o, p, eps0, vols):
    f = jax.jit(jax.vmap(lambda s, u: D.pas(E, o, p, s, u, eps0, 1.)))
    S = jnp.array(np.concatenate([X[:-1] for X, _ in vols])); U = jnp.array(np.concatenate([U for _, U in vols]))
    S2 = np.concatenate([X[1:] for X, _ in vols]); y, e, g = f(S, U); err = np.abs(S2 - np.asarray(y)); e = np.asarray(e); g = np.asarray(g)
    c = g >= .5; ok = (err <= e + 1e-12)
    return dict(pas=len(g), couverts=c.mean(), honnete_couverts=ok[c].all(1).mean() if c.any() else np.nan,
                honnete_var_couverts=ok[c, VAR].mean() if c.any() else np.nan, honnete=ok.all(1).mean(),
                err_var_couverts=np.median(err[c, VAR]) if c.any() else np.nan)


if __name__ == '__main__':
    env0 = D.banc(randomized_init=True, seed=0); p = D.parametres(env0, D.COEF)
    eps0 = jnp.array(json.load(open(os.path.join(ici, f'donnees/{D.NOMF}-apprentissage-{G}{D.MODELE}.json')))['eps_a_priori'])
    controleur = [(np.array(J['etats']), np.array(J['actions'])) for f in sys.argv[1:] for J in json.load(open(f))]
    pilote = vols_pilote(p)
    nom = ['x', 'ẋ', 'z', 'ż', 'θ', 'θ̇'] if D.DIM == 2 else ['x', 'ẋ', 'y', 'ẏ', 'z', 'ż', 'φ', 'θ', 'ψ', 'p', 'q', 'r']
    print(f'modèle {D.NOMF}{D.MODELE} ; variable suivie : {nom[VAR]} ; vols du contrôleur : {len(controleur)} ; vols du pilote : {len(pilote)}')
    print(f'{"réglage":28s} | {"contrôleur":^52s} | {"pilote (jamais appris)":^52s}')
    print(f'{"":28s} | {"couverts":>9s} {"honnête/couv":>13s} {"honnête " + nom[VAR]:>13s} {"err " + nom[VAR]:>12s} | {"couverts":>9s} {"honnête/couv":>13s} {"honnête " + nom[VAR]:>13s} {"err " + nom[VAR]:>12s}')
    for r in REGLAGES:
        E, o = D.charge(G, **r)
        a, b = mesure(E, o, p, eps0, controleur), mesure(E, o, p, eps0, pilote)
        lig = lambda m: f'{m["couverts"]:9.0%} {m["honnete_couverts"]:13.0%} {m["honnete_var_couverts"]:13.0%} {m["err_var_couverts"]:12.4f}'
        print(f'{json.dumps(r):28s} | {lig(a)} | {lig(b)}', flush=True)
