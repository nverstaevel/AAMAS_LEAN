"""Suite A : les agents contexte de la v2 des séries (scripts/series/agents2.py, classe Contexte, telle quelle) coordonnent deux
sources sur le flux SARCOS, point par point (chaque couple prédit, puis appris) :
  - la persistance (le dernier couple observé) ; - le noyau gaussien réajusté à chaque trajectoire (sources.py).
Comme pour les séries : cible = couple − persistance ; entrées de l'agent ψ = (situation, noyau − persistance, 1) ; criticité =
erreur de l'agent / erreur de la meilleure source dans sa zone ; repli = la source à la plus faible erreur récente.
Les 7 articulations partagent le même collectif ; chaque couple est normalisé par l'écart type de son articulation (trajectoire 0).

Situation d'une articulation j à l'instant k (connue avant de voir le couple k) :
  erreur récente |persistance| et |noyau| (moyennes glissantes), biais récent du noyau, |variation de l'accélération commandée|,
  |vitesse|. La 1re trajectoire amorce le noyau ; la 2e fixe l'échelle des situations ; le score commence à la 3e.
usage : ../series/venv/bin/python cooperation.py reglage|reserve      (réglages par variables d'environnement, comme agents2)"""
import os, sys, json, time, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'series'))
import agents2 as A2
from donnees import charge, nmse, L, NT
P = A2.P; AS = float(os.environ.get('AS', 0.1))        # lissage des erreurs récentes (situation, repli, références simples)


def situations(X, T, S):
    """X entrées, T couples normalisés, S (2, n, 7) sources normalisées [noyau, persistance] → (n, 7, 5), erreurs récentes (2, n, 7)."""
    n = len(T); E = T[None] - S; ab = np.zeros((2, n, 7)); sg = np.zeros((n, 7))
    for k in range(1, n):                                             # moyennes glissantes des erreurs jusqu'à k − 1
        ab[:, k] = (1 - AS) * ab[:, k - 1] + AS * np.abs(E[:, k - 1]); sg[k] = (1 - AS) * sg[k - 1] + AS * E[0, k - 1]
    dacc = np.abs(np.vstack([np.zeros((1, 7)), np.diff(X[:, 14:21], axis=0)])); vit = np.abs(X[:, 7:14])
    sq = np.zeros((2, n, 7))
    for k in range(1, n): sq[:, k] = (1 - AS) * sq[:, k - 1] + AS * E[:, k - 1] ** 2
    return np.stack([ab[1], ab[0], sg, dacc, vit], -1), sq


def flux(n_traj, score):
    X, Y = charge(); X, Y = X[:n_traj * L], Y[:n_traj * L]; s = np.load(os.path.join('resultats', 'sources.npz'))
    sy = Y[:L].std(0); T = Y / sy; S = np.stack([s['noyau'][:len(Y)], s['persistance'][:len(Y)]]) / sy
    C, sq = situations(X, T, S); ech = C[L:2 * L].reshape(-1, 5).std(0) + 1e-9
    ag = A2.Contexte(5, 1, P['CAP'], ech); t = lambda a: torch.as_tensor(np.ascontiguousarray(a), dtype=A2.T)
    pred = S[1].copy(); statut = np.full((len(T), 7), 2)
    for k in range(L, len(T)):                                        # la 2e trajectoire : apprentissage seul
        for j in range(7):
            c = t(C[k, j]); dif = S[0, k, j] - S[1, k, j]; psi = ag.psi(c, t([dif]))
            if k >= 2 * L:
                a = ag.avis(c, psi)
                if a is not None: pred[k, j] = S[1, k, j] + float(a[0][0]); statut[k, j] = A2.STATUTS.index(a[2])
                else: pred[k, j] = S[int(sq[0, k, j] > sq[1, k, j]), k, j]
            ag.apprendre(c, psi, t([T[k, j] - S[1, k, j]]), t([[T[k, j] - S[0, k, j]], [T[k, j] - S[1, k, j]]]))
    m = score(len(T)); Yr = Y[m]; r = {}
    r['agents contexte'] = nmse(pred[m] * sy, Yr)[0]
    r['persistance'] = nmse(S[1][m] * sy, Yr)[0]; r['noyau'] = nmse(S[0][m] * sy, Yr)[0]
    b = (sq[0] > sq[1]).astype(int); sw = np.where(b == 0, S[0], S[1]); r['bascule sur la source la plus juste récemment'] = nmse(sw[m] * sy, Yr)[0]
    w = 1 / np.maximum(sq, 1e-12); w /= w.sum(0); r['mélange pondéré par 1/erreur récente'] = nmse((w * S).sum(0)[m] * sy, Yr)[0]
    det = dict(agents=int(ag.vivant.sum()), nes=ag.nes, morts=ag.morts)
    for i, st in enumerate(A2.STATUTS[:3]): det[f'part_{st}'] = float((statut[m] == i).mean())
    return r, det


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'reglage': n, score = 53, lambda N: np.arange(2 * L, N)                 # score : trajectoires 2 à 52
    else: n, score = NT, lambda N: np.arange(53 * L, N)                               # score : trajectoires réservées 53 à 65
    t0 = time.time(); r, det = flux(n, score)
    out = dict(mode=mode, nmse={k: round(v, 4) for k, v in r.items()}, detail=det, secondes=round(time.time() - t0), reglages=dict(P, AS=AS))
    print(json.dumps(out, ensure_ascii=False))
    if os.environ.get('SORTIE'): json.dump(out, open(os.environ['SORTIE'], 'w'), indent=1, ensure_ascii=False)
