"""Pourquoi la marge du volant s'élargit-elle d'un coup ? À chaque passage de « garanti » à « non garanti » (et sur un échantillon de
pas garantis, pour comparer), on enregistre ce dont la marge est faite, au pas d'avant et au pas de la perte : erreurs annoncées eps,
couverture g, dérivées A et B du modèle, et les mêmes dérivées à poids et couverture figés (sans la variation des poids entre agents).
La conduite n'est pas changée. usage : ROUTE=4 venv/bin/python vitesse5/diag_marge.py -> donnees/diag-marge-<route>.npz"""
import os, sys, json, numpy as np, jax, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
CV, K, DT, LV = C.CV, C.K, C.DT, C.LV
def pas_fige(E, o, v, vy, r, da, dc, eps0):
    """CV.pas, avec les poids entre agents et la couverture figés dans la dérivée (même valeur)."""
    y, I = K.predit(E, o, CV.entree(v, vy, r, da, dc)); dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
    g = jax.lax.stop_gradient(jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])); w = jax.lax.stop_gradient(I['w'])
    d = g * (w[:, None] * I['yi']).sum(0) * CV.EY; return vy + d[0], r + d[1], da + d[2], g
def geo(p, E, o, z, v, kap, dc, eps0):
    vy, r, da, y, ep = z; s = p(E, o, v, vy, r, da, dc, eps0); vy2, r2, da2 = s[:3]; ep2 = ep + ((r + r2) / 2 - kap * v) * DT
    return jnp.stack([vy2, r2, da2, y + (v * jnp.sin((ep + ep2) / 2) + (vy + vy2) / 2) * DT, ep2])
def detail(E, o, z0, Vk, Kk, U, eps0):
    def f(z, x):
        dc, v, kap = x; F = lambda p: (jax.jacfwd(lambda z: geo(p, E, o, z, v, kap, dc, eps0))(z), jax.jacfwd(lambda u: geo(p, E, o, z, v, kap, u, eps0))(dc))
        _, _, _, eps, g = CV.pas(E, o, v, z[0], z[1], z[2], dc, eps0); xx = CV.entree(v, z[0], z[1], z[2], dc); _, I = K.predit(E, o, xx)
        (A, B), (Af, Bf) = F(CV.pas), F(pas_fige)
        sig = jnp.sqrt(E['V'][I['I']])
        return geo(CV.pas, E, o, z, v, kap, dc, eps0), dict(z=z, x=xx, eps=eps, g=g, A=A, B=B, Af=Af, Bf=Bf, id=I['I'], w=I['w'], d2=I['d2'], yi=I['yi'], sig=sig, n=E['n'][I['I']])
    return jax.lax.scan(f, z0, (U, Vk, Kk))[1]
detail = jax.jit(detail, static_argnums=1)
PREC, LOG, N = {}, [], [0]; _appel = C.Volant.__call__
def prend(e):
    d = {k: np.asarray(x) for k, x in detail(*e['args']).items()}; return dict(**d, Vk=e['Vk'], Kk=e['Kk'], U=np.asarray(e['args'][5]), Mvk=e['Mvk'], ay=e['ay'], ep=e['ep'], ylo=e['ylo'], yhi=e['yhi'], y=e['y'], Mey=e['Mey'], May=e['May'])
def appel(self, Vl, Sl, Mvl=None):
    M = self.M; E = self.E; U, info = _appel(self, Vl, Sl, Mvl); N[0] += 1
    if 'ay' not in info: PREC.clear(); return U, info
    Kk = self.horizon(Vl, Sl)[1]; z0 = jnp.array([M.vy, M.r, M.da, M.y, M.epsi], dtype=jnp.float64)
    Mvk = np.interp(DT * np.arange(1, C.T + 1), C.DTL * np.arange(0, C.TL + 1), np.concatenate([[0.], np.asarray(Mvl)]))
    e = dict(t=M.t, statut=info['statut'], marge=info['marge'], jeux=info['jeux'], v=float(M.etat[0]), man=M.man is not None, Vk=info['Vk'], Kk=Kk, Mvk=Mvk, ay=info['ay'], ep=0, ylo=info['ylo'], yhi=info['yhi'], y=info['y'], Mey=info['Mey'], May=info['May'],
             args=(E, self.o, z0, jnp.array(info['Vk']), jnp.array(Kk), jnp.array(self.U), self.eps0))
    perte = e['statut'] != 'garanti' and PREC.get('statut') == 'garanti'
    if perte or N[0] % 40 == 0 and PREC.get('statut') == 'garanti':
        LOG.append((dict(perte=perte, **{k: e[k] for k in ('t', 'statut', 'marge', 'jeux', 'v', 'man')}, marge_av=PREC['marge'], jeux_av=PREC['jeux']), prend(PREC), prend(e)))
    PREC.clear(); PREC.update(e); return U, info
C.Volant.__call__ = appel
r = int(os.environ['ROUTE']); mod = C.charge_v5(0); C.cf_charge()
_, J = C.trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r)); print(C.resume(J), flush=True)
t = np.array(J['t']); out = {}
for m, a, b in LOG:
    i = int(np.argmin(np.abs(t - m['t'] - DT))); m['sys'] = i > 0 and J['qui'][i - 1] == 'systeme'
for q, j in (('av', 1), ('ap', 2)):
    for k in LOG[0][j]: out[f'{q}_{k}'] = np.stack([e[j][k] for e in LOG])
np.savez_compressed(f'{C.DONNEES}/diag-marge-{r}.npz', meta=json.dumps([e[0] for e in LOG], default=float), **out)
