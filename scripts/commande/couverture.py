# Parmi les pas « garantis » de la mesure finale, combien ont leur premier pas couvert (γ ≥ ½ au (s, u) appliqué) ?
import os, sys, json, numpy as np, jax, jax.numpy as jnp
import chariot2 as C
B = np.array([2., 2., .18, 2.]); tot = {}
env = C.banc(randomized_init=False); pf = C.avec_gain(C.parametres(env, 1.5))
for cadre in ['banc', 'final']:
    for g in range(6, 11):
        E, o = C.nouveau(); z = np.load(f'donnees/chariot2-modele-{g}.npz'); E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
        ea = jnp.array(json.load(open(f'donnees/chariot2-apprentissage-{g}.json'))['eps_a_priori'])
        f = jax.jit(jax.vmap(lambda s, u: C.pas(E, o, pf, s, u, ea, 1.)[2]))
        for J in json.load(open(f'donnees/chariot2-bouclier-{g}-{cadre}.json')):
            X = np.array(J['etats']); U = np.array(J['actions']); n = len(U)
            gam = np.asarray(f(jnp.array(X[:n]), jnp.array(U)))
            for t in range(n):
                if J['statuts'][t] != 'garanti': continue
                cle = (cadre, 'couvert' if gam[t] >= .5 else 'NON couvert'); a = tot.setdefault(cle, [0, 0, 0])
                a[0] += 1; a[1] += bool((np.abs(X[t + 1]) > B).any()); a[2] += 1
            tot.setdefault((cadre, 'tous les pas'), [0, 0, 0])[0] += n
for k, v in sorted(tot.items()): print(k, 'pas', v[0], 'violations', v[1])
