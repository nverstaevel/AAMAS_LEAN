# python3 apprend-fenetre.py : apprend la criticité « gain » depuis la perception brute (fenêtre 15 × 15 autour de la case visée), en JAX.
# Apprend sur la graine 505 et les cartes 0-159 de la 404, s'arrête d'après les cartes 160-199, mesure sur les cartes 200-299 de la 404.
# Écrit ../resultats/gain-fenetre.txt et gain-fenetre.json (lu par classique.js, gain:'gain-fenetre.json').
import json, os, sys, time, base64, numpy as np, jax, jax.numpy as jnp, optax
from apprentissage import entree, bilan_choix
ici = os.path.dirname(os.path.abspath(__file__)); RF = 7; PF = 2 * RF + 1; NC = 9
def lit(g):
    L = open(os.path.join(ici, f'../donnees/gain-{g}.jsonl')).read().splitlines(); R = [json.loads(l) for l in L[1:]]
    F = np.stack([np.frombuffer(base64.b64decode(r['fen']), np.uint8) for r in R]).astype(np.float32).reshape(-1, NC, PF, PF).transpose(0, 2, 3, 1) / 255
    return json.loads(L[0]), R, F
tete, R4, F4 = lit('404'); _, R5, F5 = lit('505')
def tab(R): return (np.array([r['x'] for r in R], float), np.array([r['G'] for r in R]), np.array([r['v'] for r in R]), np.array([r['c'] for r in R]), np.array([r['c'] * 100000 + r['s'] for r in R]))
X4, Y4, V4, c4, g4 = tab(R4); X5, Y5, V5, c5, g5 = tab(R5)
ap4, va4, me4 = c4 < 160, (c4 >= 160) & (c4 < 200), c4 >= 200
Z4, Z5 = entree(X4), entree(X5); ZA = np.r_[Z5, Z4[ap4]]; mu, sg = ZA.mean(0), ZA.std(0) + 1e-9
YA = np.r_[Y5, Y4[ap4]]; ym, ys = YA.mean(), YA.std()
def prepare(F, Z, V, Y): return dict(f=jnp.asarray(F), t=jnp.asarray(((Z - mu) / sg).astype(np.float32)), v=jax.nn.one_hot(V, 8), y=jnp.asarray(((Y - ym) / ys).astype(np.float32)))
A = prepare(np.r_[F5, F4[ap4]], ZA, np.r_[V5, V4[ap4]], YA); Vd = prepare(F4[va4], Z4[va4], V4[va4], Y4[va4]); T4 = prepare(F4, Z4, V4, Y4)
c1, c2, c3, h = 16, 16, 16, 64; nt = X4.shape[1]
def init(k):
    k = jax.random.split(k, 5); n = lambda k, s, f: jax.random.normal(k, s) * np.sqrt(2 / f)
    return dict(K1=n(k[0], (3, 3, NC, c1), 9 * NC), b1=jnp.zeros(c1), K2=n(k[1], (3, 3, c1, c2), 9 * c1), b2=jnp.zeros(c2), K3=n(k[2], (3, 3, c2, c3), 9 * c2), b3=jnp.zeros(c3),
                D1=n(k[3], ((PF // 2) ** 2 * c3 + nt + 8, h), (PF // 2) ** 2 * c3 + nt + 8), d1=jnp.zeros(h), D2=jnp.zeros((h, 1)), d2=jnp.zeros(1))
cv = lambda x, K, b: jax.nn.relu(jax.lax.conv_general_dilated(x, K, (1, 1), 'SAME', dimension_numbers=('NHWC', 'HWIO', 'NHWC')) + b)
def f(p, d):
    a = cv(cv(d['f'], p['K1'], p['b1']), p['K2'], p['b2'])
    a = jax.lax.reduce_window(a[:, :PF // 2 * 2, :PF // 2 * 2], -jnp.inf, jax.lax.max, (1, 2, 2, 1), (1, 2, 2, 1), 'VALID'); a = cv(a, p['K3'], p['b3'])
    u = jax.nn.relu(jnp.concatenate([a.reshape(a.shape[0], -1), d['t'], d['v']], 1) @ p['D1'] + p['d1']); return (u @ p['D2'] + p['d2'])[:, 0]
perte = lambda p, d: jnp.mean((f(p, d) - d['y']) ** 2)
opt = optax.adamw(1e-3, weight_decay=1e-4); p = init(jax.random.PRNGKey(0)); s = opt.init(p)
@jax.jit
def pas(p, s, d): l, g = jax.value_and_grad(perte)(p, d); u, s = opt.update(g, s, p); return optax.apply_updates(p, u), s, l
ev = jax.jit(perte); pr = jax.jit(f)
n = len(A['y']); rng = np.random.default_rng(0); best = (1e9, p); t0 = time.time()
for e in range(40):
    o = rng.permutation(n)
    for k in range(0, n - 255, 256): j = o[k:k + 256]; p, s, _ = pas(p, s, {q: v[j] for q, v in A.items()})
    lv = float(ev(p, Vd))
    if lv < best[0]: best = (lv, p)
    print(f'époque {e+1:2d}  validation {lv:.3f}  {time.time()-t0:.0f} s', flush=True)
p = best[1]; P = np.concatenate([np.asarray(pr(p, {q: v[i:i + 2048] for q, v in T4.items()})) for i in range(0, len(Y4), 2048)]) * ys + ym
out = []
def dit(*a): s = ' '.join(str(x) for x in a); print(s); out.append(s)
G = {}
for i in np.where(me4)[0]: G.setdefault(g4[i], []).append(i)
choix = [g for g in G.values() if len(g) > 1]
dit(f'Criticité « gain » apprise depuis la perception brute : {n} options pour apprendre (graine 505, cartes 0-159 de la 404), mesure sur les {me4.sum()} options des cartes 200-299 de la 404. Durée {time.time()-t0:.0f} s, processeur du MacBook Air M4.')
r = bilan_choix('gain appris, fenêtre 15 × 15 (convolutions)', P, Y4, ap4, me4, choix, dit, cal=False)
open(os.path.join(ici, '../resultats/gain-fenetre.txt'), 'w').write('\n'.join(out) + '\n'); json.dump(r, open(os.path.join(ici, '../resultats/gain-fenetre.json'), 'w'), indent=1)
L = lambda a: np.asarray(a).tolist()
json.dump({'traits': tete['traits'], 'mu': mu.tolist(), 'sg': sg.tolist(), 'ym': float(ym), 'ys': float(ys), **{k: L(v) for k, v in p.items()}}, open(os.path.join(ici, 'gain-fenetre.json'), 'w'))
