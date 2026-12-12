"""Calibrage hors ligne des alarmes d'O3 (PROTOCOLE.md, « Calibrage des alarmes »), sur les passages de conception
écrits par `CALIB=calib banc.py` (S1 et S2, graines 0 à 4).

- Agents (ctx, ctx-meca) : grille recul x rapport x naissances (x sommeils pour ctx-meca), relue sur le signal par
  région enregistré ; même définition du délai et des fausses alarmes que `banc.detection`.
- BOCPD : rejoué sur les résidus enregistrés du GP-fenêtre. LAMBDA change la loi a posteriori ; COURT et LONG ne
  lisent que la suite des longueurs de course les plus probables, calculée une fois par LAMBDA.
- Critère : sur les 10 passages mis en commun, réglages à au plus 2 fausses alarmes par 1e5 pas ; meilleur taux de
  détection ; à 0,05 près, délai médian le plus court. Sinon, le moins de fausses alarmes.
Usage : python calib.py   (écrit calib/choix.json et affiche le tableau)"""
import os, json, itertools, numpy as np
from multiprocessing import Pool
from scipy.special import gammaln
import systemes as SY
from banc import regions_touchees, SNAP, T_DEFAUT

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calib')
GRAINES, SYSTEMES, FENETRE, PAS_GP = range(5), ('S1', 'S2'), 20000, 5000
GRILLE_AGENTS = dict(recul=(5, 10, 20), rapport=(1.5, 2.0, 3.0), naissances=(1, 2, 3, 5))
SOMMEILS = (1, 2, 3, None)
GRILLE_BOCPD = dict(LAMBDA=(5000, 20000, 100000), COURT=(10, 20, 50), LONG=(100, 200, 500))


def verite(sys_, g):
    T = T_DEFAUT[sys_]; _, _, v = SY.SYSTEMES[sys_](T, g)
    ch = [int(c) for c in v['changements'] if c < T]
    return ch, [[str(r) for r in regions_touchees(sys_, v, i)] for i in range(len(ch))], T


# ------------------------------------------------------------------ agents ------------------------------------
def compte_agents(serie, ch, regs, recul, rapport, naissances, sommeils):
    al = lambda s: (s['rapport'] > rapport or s['naissances'] >= naissances
                    or (sommeils is not None and s.get('sommeils', 0) >= sommeils))
    S = [(t, s[str(recul)]) for t, s in serie]
    delais = [next((t - c for t, s in S if c < t <= c + FENETRE and any(al(s[r]) for r in rg if r in s)), None)
              for c, rg in zip(ch, regs)]
    fausses, tstable, haut = 0, 0, {}
    for t, s in S:
        stable = all(not (c <= t <= c + FENETRE) for c in ch)
        for r, val in s.items():
            a = al(val)
            if stable and a and not haut.get(r, False):
                fausses += 1
            haut[r] = a
        tstable += SNAP if stable else 0
    return delais, fausses, tstable


# ------------------------------------------------------------------ BOCPD -------------------------------------
def course_bocpd(args):
    """Suite des longueurs de course les plus probables (mêmes calculs que concurrents.BOCPD, vectorisés)."""
    chemin, LAMBDA, RMAX = args[0], args[1], 600
    z = np.load(chemin).astype(np.float64)[PAS_GP:]
    h = 1.0 / LAMBDA; mu0, k0, a0, b0 = 0.0, 1.0, 1.0, 1.0
    p = np.array([1.0]); mu = np.array([mu0]); k = np.array([k0]); a = np.array([a0]); b = np.array([b0])
    out = np.empty(len(z), np.int16)
    for i, x in enumerate(z):
        nu = 2 * a; sc2 = b * (k + 1) / (a * k)
        lpr = (gammaln((nu + 1) / 2) - gammaln(nu / 2) - 0.5 * np.log(nu * np.pi * sc2)
               - (nu + 1) / 2 * np.log1p((x - mu) ** 2 / (nu * sc2)))
        pr = np.exp(lpr)
        croit = p * pr * (1 - h); rupt = (p * pr * h).sum()
        p = np.r_[rupt, croit]; p /= p.sum()
        b = np.r_[b0, b + k * (x - mu) ** 2 / (2 * (k + 1))]; mu = np.r_[mu0, (k * mu + x) / (k + 1)]
        k = np.r_[k0, k + 1]; a = np.r_[a0, a + 0.5]
        if len(p) > RMAX:                           # même troncature corrigée que concurrents.BOCPD
            p[RMAX - 1] += p[RMAX]; mu[RMAX - 1], k[RMAX - 1], a[RMAX - 1], b[RMAX - 1] = mu[RMAX], k[RMAX], a[RMAX], b[RMAX]
            p, mu, k, a, b = p[:RMAX], mu[:RMAX], k[:RMAX], a[:RMAX], b[:RMAX]
        out[i] = p.argmax()
    return args, out


def alarmes_bocpd(r, COURT, LONG):
    arme, out = False, []
    for i, x in enumerate(r):
        if x >= LONG:
            arme = True
        elif x < COURT and arme:
            out.append(i + PAS_GP); arme = False
    return out


def compte_bocpd(alarmes, ch, T):
    delais = [next((a - c for a in alarmes if c < a <= c + FENETRE), None) for c in ch]
    hors = [a for a in alarmes if all(not (c <= a <= c + FENETRE) for c in ch)]
    return delais, len(hors), T - sum(min(FENETRE, T - c) for c in ch)


# ------------------------------------------------------------------ critère -----------------------------------
def resume(reglage, res):
    delais = [d for dl, _, _ in res for d in dl]; ok = [d for d in delais if d is not None]
    return dict(reglage=reglage, fa_1e5=round(1e5 * sum(f for _, f, _ in res) / max(sum(t for _, _, t in res), 1), 3),
                detection=round(len(ok) / max(len(delais), 1), 3), delai_median=float(np.median(ok)) if ok else None,
                par_passage=[dict(det=round(np.mean([d is not None for d in dl]), 2), fa=f) for dl, f, _ in res])


def choisit(L):
    ok = [r for r in L if r['fa_1e5'] <= 2]
    if not ok:
        return min(L, key=lambda r: (r['fa_1e5'], -r['detection'])), False
    best = max(r['detection'] for r in ok)
    proches = [r for r in ok if r['detection'] >= best - 0.05]
    return min(proches, key=lambda r: (r['delai_median'] if r['delai_median'] is not None else 1e18, -r['detection'])), True


if __name__ == '__main__':
    V = {(s, g): verite(s, g) for s in SYSTEMES for g in GRAINES}
    taches = [(os.path.join(D, f'{s}-gp-fenetre-{g}-residus.npy'), L) for s in SYSTEMES for g in GRAINES
              for L in GRILLE_BOCPD['LAMBDA']]
    with Pool(int(os.environ.get('NPROC', 4))) as pool:
        bocpd = pool.map_async(course_bocpd, taches)
        choix = {}
        for m in ('ctx', 'ctx-meca'):
            series = {(s, g): json.load(open(os.path.join(D, f'{s}-{m}-{g}-serie.json')))['serie']
                      for s in SYSTEMES for g in GRAINES}
            L = []
            for rec, rap, nes, som in itertools.product(*GRILLE_AGENTS.values(), SOMMEILS if m == 'ctx-meca' else (None,)):
                res = [compte_agents(series[k], V[k][0], V[k][1], rec, rap, nes, som) for k in series]
                L.append(resume(dict(recul=rec, rapport=rap, naissances=nes, sommeils=som), res))
            choix[m] = dict(zip(('choisi', 'sous_2_fa'), choisit(L)), grille=L)
            print(m, choix[m]['sous_2_fa'], {k: v for k, v in choix[m]['choisi'].items() if k != 'par_passage'}, flush=True)
        R = {(os.path.basename(c).split('-gp')[0], int(c.split('-')[-2]), L): r for (c, L), r in bocpd.get()}
    L = []
    for lam, court, lon in itertools.product(*GRILLE_BOCPD.values()):
        res = []
        for s in SYSTEMES:
            for g in GRAINES:
                ch, _, T = V[(s, g)]
                res.append(compte_bocpd(alarmes_bocpd(R[(s, g, lam)], court, lon), ch, T))
        L.append(resume(dict(LAMBDA=lam, COURT=court, LONG=lon), res))
    choix['bocpd'] = dict(zip(('choisi', 'sous_2_fa'), choisit(L)), grille=L)
    print('bocpd', choix['bocpd']['sous_2_fa'], {k: v for k, v in choix['bocpd']['choisi'].items() if k != 'par_passage'})
    json.dump(choix, open(os.path.join(D, 'choix.json'), 'w'), indent=1)
    for m, c in choix.items():
        print(f'\n{m} : 5 meilleurs réglages sous 2 fausses alarmes (détection, délai médian, fa/1e5)')
        for r in sorted([r for r in c['grille'] if r['fa_1e5'] <= 2], key=lambda r: (-r['detection'], r['delai_median'] or 1e18))[:5]:
            print('  ', r['reglage'], r['detection'], r['delai_median'], r['fa_1e5'])
