"""Le vent : une force horizontale constante sur le pendule (perturbation « step » du banc, sur la dynamique), qui se lève
au pas DEBUT du premier épisode et ne retombe plus. Le contrôleur avec bouclier enchaîne les épisodes sur les départs de
réglage ; ses agents partent du modèle appris sans vent (graine 0).
Variantes : fige (les agents n'apprennent plus), apprend (ils apprennent, sans oubli), oubli (ils apprennent et oublient
quand leur criticité dit que le monde a changé : kcell, reveil > 0).
usage : python vent.py VARIANTE   (VENT=0.1 N, DEBUT=20, DEPARTS=500,...,509, REVEIL=3)
Écrit donnees/vent-VARIANTE.json : par pas, statut, violation, erreur réelle et erreur annoncée au pas appliqué."""
import os, sys, json, numpy as np, jax, jax.numpy as jnp
import chariot2 as C, kcell as K

ici = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[1]; F = float(os.environ.get('VENT', .1)); DEBUT = int(os.environ.get('DEBUT', 20))
DEPARTS = [int(d) for d in os.environ.get('DEPARTS', ','.join(str(i) for i in range(500, 510))).split(',')]
REVEIL = float(os.environ.get('REVEIL', 3.))
E, o = K.nouveau(5, 4, N=256, reveil=REVEIL if v == 'oubli' else 0.); C.o_seuil[0] = o['seuil']
z = np.load(os.path.join(ici, 'donnees/chariot2-modele-0.npz')); E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
ea = jnp.array(json.load(open(os.path.join(ici, 'donnees/chariot2-apprentissage-0.json')))['eps_a_priori'])
pas_j = jax.jit(lambda E, s, u: C.pas(E, o, pf, s, u, ea, 1.))
cle = jax.random.PRNGKey(0); sortie = []
for n, dep in enumerate(DEPARTS):
    env = C.banc(randomized_init=True, seed=dep, disturbances={'dynamics': [dict(disturbance_func='step', magnitude=[F, 0.], step_offset=DEBUT if n == 0 else 0)]})
    if n == 0: pf = C.avec_gain(C.parametres(env, 1.5)); qp = C.QP(pf['P'])
    obs, _ = env.reset(); s = np.asarray(obs, float); U = jnp.zeros((C.T, 1))
    J = dict(depart=dep, etats=[s.tolist()], statuts=[], viol=[], err=[], eps=[], gam=[], reveils=[])
    for t in range(150):
        cle, k = jax.random.split(cle)
        U, info = C.commande(E, o, pf, qp, s, U, k, ea, 1., 1.)
        u = np.asarray(U[0]); s_pred, eps, g = pas_j(E, jnp.array(s), jnp.array(u))
        obs, _, fini, info2 = env.step(u); s2 = np.asarray(obs, float)
        if v != 'fige':
            y = s2 - np.asarray(C.symbolique(pf, jnp.array(s), jnp.array(u)))
            E = K.apprend(E, o, C.entree(jnp.array(s), jnp.array(u)), jnp.array(y))
        J['statuts'].append(info['statut']); J['viol'].append(int(info2.get('constraint_violation', 0)))
        J['err'].append(np.abs(s2 - np.asarray(s_pred)).round(5).tolist()); J['eps'].append(np.asarray(eps).round(5).tolist())
        J['gam'].append(round(float(g), 3)); J['reveils'].append(int(E['reveils'])); J['etats'].append(s2.tolist())
        s = s2; U = jnp.concatenate([U[1:], U[-1:]])
        if fini: break
    st = J['statuts']; nb = len(st)
    print(f"{v} épisode {n} départ {dep} pas {nb} violations {sum(J['viol'])} garantis {sum(x == 'garanti' for x in st) / nb:.0%} "
          f"erreur annoncée dépassée {np.mean([(np.array(e) > np.array(p)).any() for e, p in zip(J['err'], J['eps'])]):.0%} "
          f"réveils {J['reveils'][-1]} agents {K.nb(E)}", flush=True)
    sortie.append(J)
json.dump(sortie, open(os.path.join(ici, f'donnees/vent-{v}-{F}{os.environ.get("SUFFIXE", "")}.json'), 'w'))
