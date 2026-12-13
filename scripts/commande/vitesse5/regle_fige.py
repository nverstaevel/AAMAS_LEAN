"""Réglage de la marge à poids figés (FIGE) sur les routes 4 et 5000–5007, avec un juge des promesses. Toutes les JUGE_PAS décisions où
le volant est garanti et où le système conduit, une copie du monde joue le plan du volant avec son correcteur (celui du tube) pendant
2,5 s, sans replanifier : c'est la boucle corrigée du théorème erreur_corrigee. On note si l'écart au plan dépasse la marge annoncée,
et si la voiture sort du couloir ou dépasse 3 m/s² latéraux. La conduite n'est pas changée.
usage : FIGE=1 ROUTE=4 TIRAGE=0 venv/bin/python vitesse5/regle_fige.py"""
import os, sys, json, copy, numpy as np, jax, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
W, DT, T = C.W, C.DT, C.T; JUGE_PAS = int(os.environ.get('JUGE_PAS', 7)); N = [0]; LOG = []; DER = {}
def etats(E, o, z0, Vk, Kk, U, eps0):
    def f(z, x): z2 = C.un_pas(E, o, z, x[1], x[2], x[0], eps0)[0]; return z2, z2
    return jax.lax.scan(f, z0, (U, Vk, Kk))[1]
etats = jax.jit(etats, static_argnums=1)
_m = C.marges_v
def marges_v(eps, Vk, A, B, *a, **k): r = _m(eps, Vk, A, B, *a, **k); DER.update(A=A, B=B, q=r[1]); return r
C.marges_v = marges_v; _appel = C.Volant.__call__
def juge(vo, Ul, info, E):
    M = copy.deepcopy(vo.M); K_, _ = C.CV.correcteur(DER['A'], DER['B']) if DER['q'] == 'tube' else (np.zeros(5), 0)
    z0 = np.array([M.vy, M.r, M.da, M.y, M.epsi], float); U = np.asarray(vo.U)
    Z = np.concatenate([z0[None], np.asarray(etats(E, vo.o, jnp.array(z0), jnp.array(info['Vk']), jnp.array(info['Kk']), vo.U, vo.eps0))]); ey, hors, lat, v_ok = 0., 0., 0., 0.
    for k in range(T):
        if M.fini: break
        z = np.array([M.vy, M.r, M.da, M.y, M.epsi], float); ay_prevu = info['ay'][k]
        M.step(float(Ul[min(k // C.NL, len(Ul) - 1)]), float(np.clip(U[k] + K_ @ (z - Z[k]), -C.DMAX, C.DMAX)))
        ey = max(ey, abs(M.y - info['y'][k]) - info['Mey'][k]); hors = max(hors, M.y - info['yhi'][k], info['ylo'][k] - M.y); lat = max(lat, abs(M.ay) - C.ALAT); v_ok = max(v_ok, abs(float(M.etat[0]) - info['Vk'][k]))
    return dict(t=round(vo.M.t, 2), v=round(float(vo.M.etat[0]), 1), marge=DER['q'], depasse=round(ey, 4), hors=round(hors, 4), lat=round(lat, 3), dv=round(v_ok, 2), mu=float(min(vo.M.mu(), M.mu())), Mey=round(float(np.max(info['Mey'])), 3), g=round(float(np.min(info['g'])), 3))
PLAN = {}; _lent = C.Lent.__call__
def lent(self, v, up): r = _lent(self, v, up); PLAN['U'], PLAN['t'] = np.asarray(r[0]), self.M.t; return r
C.Lent.__call__ = lent
def appel(self, Vl, Sl, Mvl=None):
    E = self.E; r = _appel(self, Vl, Sl, Mvl); info = r[1]; N[0] += 1
    # seulement au pas lent : là, la vitesse prévue et la consigne jouée partent du même instant
    if info['statut'] == 'garanti' and PLAN.get('t') == self.M.t and 'ay' in info:
        N.append(0)
        if len(N) % JUGE_PAS == 0: info = {**info, 'Kk': self.horizon(Vl, Sl)[1]}; LOG.append(juge(self, PLAN['U'], info, E))
    return r
C.Volant.__call__ = appel
if __name__ == '__main__':
    r, k = int(os.environ['ROUTE']), int(os.environ.get('TIRAGE', 0)); mod = C.charge_v5(0); C.cf_charge()
    _, J = C.trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r if k == 0 else [r, k])); print(C.resume(J), flush=True); t = np.array(J['t'])
    for e in LOG: i = int(np.argmin(np.abs(t - e['t'] - DT))); e['sys'] = J['qui'][i] == 'systeme'
    json.dump(dict(route=r, tirage=k, chiffres=C.chiffres(J), juge=LOG, imp=J.get('imp_sys', {}), **{x: J[x] for x in ('t', 'qui', 'statut', 'statut_v', 'v', 'viol', 'lent')}), open(f"{C.DONNEES}/regle-fige-{'avec' if C.FIGE else 'sans'}-{r}-{k}.json", 'w'), default=lambda x: x.tolist() if hasattr(x, 'tolist') else str(x))
