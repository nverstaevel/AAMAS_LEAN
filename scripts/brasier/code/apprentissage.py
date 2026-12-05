# Outils communs aux criticités apprises : calibration croissante (PAV) et petit perceptron (numpy, Adam).
import numpy as np
rng = np.random.default_rng(0)

def iso(x, y):  # calibration croissante (PAV) : la meilleure fonction croissante de x pour prédire y
    o = np.argsort(x, kind='stable'); xs, ys = x[o], y[o]; v, w, b = [], [], []
    for xi, yi in zip(xs, ys):
        v.append(yi); w.append(1.); b.append(xi)
        while len(v) > 1 and v[-2] > v[-1]:
            t = w[-2] + w[-1]; v[-2] = (v[-2] * w[-2] + v[-1] * w[-1]) / t; w[-2] = t; v.pop(); w.pop(); b.pop()
    b, v = np.array(b), np.array(v)
    return lambda z: v[np.clip(np.searchsorted(b, z, side='right') - 1, 0, len(v) - 1)]

def entree(X): return np.log1p(np.maximum(X, 0))

class Reseau:  # petit perceptron : log1p(traits) -> log1p(perte), Adam, arrêt sur une part des cartes d'apprentissage
    def __init__(s, d, h=32): s.W1 = rng.normal(0, 1 / np.sqrt(d), (d, h)); s.b1 = np.zeros(h); s.W2 = rng.normal(0, 1 / np.sqrt(h), (h, h)); s.b2 = np.zeros(h); s.W3 = np.zeros(h); s.b3 = 0.
    def p(s): return [s.W1, s.b1, s.W2, s.b2, s.W3, s.b3]
    def f(s, Z):
        a1 = np.tanh(Z @ s.W1 + s.b1); a2 = np.tanh(a1 @ s.W2 + s.b2); return a2 @ s.W3 + s.b3, (a1, a2)
    def g(s, Z, y):
        o, (a1, a2) = s.f(Z); e = 2 * (o - y) / len(y)
        gW3 = a2.T @ e; gb3 = e.sum(); d2 = np.outer(e, s.W3) * (1 - a2 ** 2); gW2 = a1.T @ d2; gb2 = d2.sum(0); d1 = d2 @ s.W2.T * (1 - a1 ** 2)
        return [Z.T @ d1, d1.sum(0), gW2, gb2, gW3, gb3]
def entraine(Z, y, Zv, yv, ep=400):
    net = Reseau(Z.shape[1]); m = [np.zeros_like(np.asarray(q, float)) for q in net.p()]; v = [np.zeros_like(q) for q in m]; best = (1e9, None); t = 0
    for e in range(ep):
        o = rng.permutation(len(y))
        for k in range(0, len(y), 128):
            j = o[k:k + 128]; G = net.g(Z[j], y[j]); t += 1; P = net.p()
            for q in range(6):
                G[q] = G[q] + 1e-4 * P[q]; m[q] = .9 * m[q] + .1 * G[q]; v[q] = .999 * v[q] + .001 * G[q] ** 2
                P[q] = P[q] - 3e-3 * (m[q] / (1 - .9 ** t)) / (np.sqrt(v[q] / (1 - .999 ** t)) + 1e-8)
            net.W1, net.b1, net.W2, net.b2, net.W3, net.b3 = P
        ev = np.mean((net.f(Zv)[0] - yv) ** 2)
        if ev < best[0]: best = (ev, [np.copy(q) for q in net.p()])
    net.W1, net.b1, net.W2, net.b2, net.W3, net.b3 = best[1]; return net


def bilan_choix(nom, l, Y, app, mes, choix, dit, cal=True):  # écart au vrai gain, et qualité des choix entre foyers d'un même camion
    c = iso(l[app], Y[app]) if cal else (lambda z: z); e = np.abs(c(l[mes]) - Y[mes]); q = np.quantile(e, [.5, .9, .95])
    r = 1 - np.mean((c(l[mes]) - Y[mes]) ** 2) / np.var(Y[mes])
    bons, dl, reg = [], [], []
    for g in choix:
        g = np.array(g); reg.append(Y[g].max() - Y[g[np.argmax(l[g])]])
        for a in range(len(g)):
            for b in range(a + 1, len(g)):
                i, j = g[a], g[b]
                if Y[i] == Y[j]: continue
                dl.append(abs(Y[i] - Y[j])); bons.append(1. if (l[i] - l[j]) * (Y[i] - Y[j]) > 0 else .5 if l[i] == l[j] else 0.)
    bons, dl, reg = np.array(bons), np.array(dl), np.array(reg)
    tr = [100 * bons[(dl >= a) & (dl < b)].mean() for a, b in [(0, .5), (.5, 2), (2, 1e9)]]
    dit(f'{nom:<40} écart médian {q[0]:5.2f}  90 % {q[1]:5.2f}  95 % {q[2]:5.2f}  R² {r:5.2f}  paires bien rangées {bons.mean()*100:5.1f} % '
        f'(écart <0,5 : {tr[0]:.0f} %, 0,5-2 : {tr[1]:.0f} %, ≥2 : {tr[2]:.0f} %)  meilleur choix {np.mean(reg<=1e-9)*100:4.1f} %  regret moyen {reg.mean():.3f}')
    return dict(q50=q[0], q90=q[1], q95=q[2], R2=r, paires=bons.mean(), meilleur=float(np.mean(reg <= 1e-9)), regret=float(reg.mean()))
