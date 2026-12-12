"""Sensibilité apprise (ctxlearn, moteur Rust) : chaque agent apprend une longueur par dimension sur sa propre mémoire
(gradient de la vraisemblance marginale toutes les 20 additions ; la boîte suit). Deux variantes à grilles IDENTIQUES :
  ctx      : adapt_every = 0 (une seule longueur, réglée) — les agents contexte à noyau de ctxlearn ;
  ctx-sens : adapt_every = 20 (sensibilité apprise).
Trois bancs, réglage sur validation seulement, puis mesure unique :
  derive  : Friedman avec dérive (../derive), prequentiel, source = linéaire récursif ; réglage graines 0 et 1 ;
            mesure sur des graines NEUVES 20 à 24, avec les références (lineaire, noyau-fenetre, agents) aux réglages figés ;
  regimes : ../uci/regimes.py, réglage graines 100+g ; mesure sur des tirages de test NEUFS (graines 300+g, sans bruit),
            avec les références aux réglages figés ;
  uci     : les 9 jeux, réglage sur les validations des découpes 0 à 4 ; mesure sur les découpes de test : RELECTURE déclarée
            (ces tests ont déjà servi). Source = linéaire (ridge) sur l'apprentissage, comme agents_noyau.
usage : ../series/venv/bin/python campagne.py derive|regimes|uci reglage|mesure"""
import os, sys, json, time, itertools, numpy as np
from concurrent.futures import ProcessPoolExecutor
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, '..', 'uci')); sys.path.insert(0, os.path.join(ICI, '..', 'derive'))
import ctxlearn as cl
VARIANTES = {'ctx': 0, 'ctx-sens': 20}
# Variante ajoutée après la démo (la boîte qui suit la sensibilité fait osciller les agents aux sauts, en 1D) :
# ctx-sens-fixe = ctx-sens avec zone_follows=False. Lancée seule avec FIXE=1 ; fichiers suffixés « -fixe ».
FIXE = os.environ.get('FIXE') == '1'
if FIXE:
    VARIANTES = {'ctx-sens-fixe': 20}
SUFFIXE = '-fixe' if FIXE else ''
# Reprise V2=1 (2026-12-12), dérive seulement : la source linéaire récursive divergeait (P non symétrisé), les résultats des
# agents sur la dérive étaient faux. On rerègle et on remesure sur des graines NEUVES 30 à 34 (20 à 24 ont déjà servi) :
#   ctx (longueur unique), ctx-sens-fixe (sensibilité apprise, zone fixe), ctx-meca (ctx-sens-fixe + coupure aux frontières
#   cachées + mise en sommeil, réglages des mécanismes figés sur les graines de conception du banc vie longue).
# ctx-sens (la zone suit la sensibilité) est abandonné : il oscille aux sauts et ctx-sens-fixe le remplace. Les anciens agents
# Python (../uci/agents_noyau) sont abandonnés comme référence (même source fautive, remplacés par ctxlearn). Références :
# lineaire rerèglé (même grille), noyau-fenetre aux réglages figés (n'utilise pas la source).
V2 = os.environ.get('V2') == '1'
EXTRA = {}
if V2:
    VARIANTES = {'ctx': 0, 'ctx-sens-fixe': 20, 'ctx-meca': 20}
    EXTRA = {'ctx-sens-fixe': dict(zone_follows=False), 'ctx-meca': dict(zone_follows=False, boundary_split=0.05, dormancy=True)}
    SUFFIXE = '-v2'
TEST_DERIVE = tuple(range(30, 35)) if V2 else tuple(range(20, 25))


def params(reg, adapt, variante=None, **fixe):
    if FIXE:
        fixe['zone_follows'] = False
    fixe.update(EXTRA.get(variante, {}))
    return cl.Params(**dict(dict(destroy=100.0, n_min=10, capacity=2000), **fixe, **reg, adapt_every=adapt))


# ------------------------------------------------------------------ dérive (prequentiel) ---------------
def derive_une(d, m, reg, g):
    import derive as D
    X, y = D.flux(d, g); t = time.time()
    if m in VARIANTES:
        src = D.Lineaire(10, LAM=0.999); S = np.zeros(len(y))
        for i in range(len(y)): S[i] = src.predire(X[i]); src.apprendre(X[i], y[i])
        P, st, info = cl.prequential(X, y, S, params(reg, VARIANTES[m], m, overflow='forget', capacity=256), backend='rust')
        det = dict(info, secondes=round(time.time() - t, 1))
    else:
        return D.une(d, m, reg, g)
    e2 = (P - y) ** 2; rec = np.concatenate([e2[p:p + D.REC] for p in D.POS[d]])
    return float(np.sqrt(e2.mean())), float(np.sqrt(rec.mean())), det

GR_DERIVE = [dict(radius=r, length_scale=l, memory=m, tau=3.0, noise=0.01) for r in (1.0, 2.0) for l in (0.3, 0.6) for m in (300, 600)]


# ------------------------------------------------------------------ régimes et UCI (lot) -----------------
def ctx_lot(Z, y, Ze, adapt=0, overflow='split', **reg):
    import banc as B
    S = B.lineaire(Z, y, Z); Se = B.lineaire(Z, y, Ze)
    P, st, info = cl.fit_predict(Z, y, S, Ze, Se, params(reg, adapt, overflow=overflow), backend='rust')
    return P, dict(info, repli=float(np.mean(st == 2)))

GR_REGIMES = [dict(length_scale=l, noise=s, radius=r, tau=t, memory=300) for l in (0.03, 0.1, 0.3, 1.0) for s in (1e-3, 1e-2)
              for r in (0.5, 2.0) for t in (2.0, 5.0)]


def regimes_une(cas, m, reg, g, mode):
    import regimes as R, banc as B
    if m in VARIANTES:
        B.METHODES[m] = lambda Z, y, Ze, **kw: ctx_lot(Z, y, Ze, adapt=VARIANTES[m], **kw)
    if mode == 'mesure':        # test neuf : graines 300+g, sans bruit
        X, y = R.tirage(cas, g); Xe, ye = R.tirage(cas, 300 + g, bruit=False)
        mx, sx, my, sy = X.mean(0), X.std(0), y.mean(), y.std()
        out = B.METHODES[m]((X - mx) / sx, (y - my) / sy, (Xe - mx) / sx, **reg); P = out[0] if isinstance(out, tuple) else out
        return float(np.sqrt(np.mean((P * sy + my - ye) ** 2)) / ye.std())
    return R.une(cas, m, reg, g, 'reglage')[0]


def gr_uci(jeu, ech):
    if jeu == 'protein-tertiary-structure':
        return [dict(length_scale=ech, noise=s, radius=8.0, tau=5.0, memory=m) for s in (1e-3, 1e-2) for m in (300, 500)]
    return [dict(length_scale=ech, noise=s, radius=r, tau=t, memory=m) for s in (1e-3, 1e-2) for r in (4.0, 8.0)
            for t in (3.0, 5.0) for m in (300, 500)]


def uci_une(jeu, m, reg, validation):
    import banc as B
    B.METHODES[m] = lambda Z, y, Ze, **kw: ctx_lot(Z, y, Ze, adapt=VARIANTES[m], **kw)
    dec = range(5) if validation else range(int(open(os.path.join(ICI, '..', 'uci', 'brut', jeu, 'n_splits.txt')).read()))
    r = [B.une(jeu, i, m, reg, validation)[0] for i in dec]
    return float(np.mean(r)), float(np.std(r, ddof=1) / np.sqrt(len(r))), [round(x, 5) for x in r]


# ------------------------------------------------------------------ pilotage ----------------------------
def tache(a):
    banc, args = a[0], a[1:]
    t = time.time()
    if banc == 'derive':
        d, m, reg, graines = args; R = [derive_une(d, m, reg, g) for g in graines]
        return a, dict(rmse=float(np.mean([r[0] for r in R])), et=float(np.std([r[0] for r in R]) / np.sqrt(len(R))),
                       recuperation=float(np.mean([r[1] for r in R])), et_rec=float(np.std([r[1] for r in R]) / np.sqrt(len(R))),
                       detail=R[0][2], secondes=round(time.time() - t))
    if banc == 'regimes':
        cas, m, reg, mode = args; v = [regimes_une(cas, m, reg, g, mode) for g in range(5 if mode == 'mesure' else 2)]
        return a, dict(rmse=float(np.mean(v)), et=float(np.std(v) / np.sqrt(len(v))), secondes=round(time.time() - t))
    jeu, m, reg, validation = args; v, e, par = uci_une(jeu, m, reg, validation)
    return a, dict(rmse=v, et=e, par_decoupe=par, secondes=round(time.time() - t))


def taches(banc, mode, best):
    if banc == 'derive':
        if mode == 'reglage':
            T = [(banc, d, m, r, (0, 1)) for d in ('lea', 'gra', 'gsg') for m in VARIANTES for r in GR_DERIVE]
            if V2:
                T += [(banc, d, 'lineaire', dict(LAM=l), (0, 1)) for d in ('lea', 'gra', 'gsg') for l in (0.99, 0.999, 1.0)]
            return sorted(T, key=lambda a: -a[3].get('memory', 0))      # les plus longues d'abord
        ref = json.load(open(os.path.join(ICI, '..', 'derive', 'resultats', 'reglages.json')))
        T = [(banc, d, m, b['reglages'], TEST_DERIVE) for k, b in best.items() for d, m in [k.split('|')]]
        refs = ('noyau-fenetre',) if V2 else ('lineaire', 'noyau-fenetre', 'agents')
        T += [(banc, d, m, ref[f'{d}|{m}']['reglages'], TEST_DERIVE) for d in ('lea', 'gra', 'gsg') for m in refs]
        if V2:                       # une tâche par graine (sinon 5 courses de 2 h à la suite), regroupées ensuite
            T = sorted([(*a[:4], (g,)) for a in T for g in a[4]], key=lambda a: -a[3].get('memory', 0))
        return T
    if banc == 'regimes':
        import regimes as R
        if mode == 'reglage':
            return [(banc, c, m, r, 'reglage') for c in R.CAS for m in VARIANTES for r in GR_REGIMES]
        ref = json.load(open(os.path.join(ICI, '..', 'uci', 'resultats', 'regimes-reglages.json')))
        return ([(banc, *k.split('|'), b['reglages'], 'mesure') for k, b in best.items()]
                + [(banc, *k.split('|'), b['reglages'], 'mesure') for k, b in ref.items()])
    ref = json.load(open(os.path.join(ICI, '..', 'uci', 'resultats', 'reglages2.json')))
    jeux = sorted({k.split('|')[0] for k in ref})
    if mode == 'reglage':
        return [(banc, j, m, r, True) for j in jeux for m in VARIANTES for r in gr_uci(j, ref[f'{j}|noyau']['reglages']['ech'])]
    return [(banc, *k.split('|'), b['reglages'], False) for k, b in best.items()]


if __name__ == '__main__':
    banc, mode = sys.argv[1:3]; F = os.path.join(ICI, 'resultats', f'{banc}-reglages{SUFFIXE}.json')
    best = json.load(open(F)) if mode == 'mesure' else {}
    T = taches(banc, mode, best)
    T.sort(key=lambda a: not str(a[1]).startswith('protein'))
    out = {}
    with ProcessPoolExecutor(int(os.environ.get('TACHES', 6))) as ex:
        for a, r in ex.map(tache, T):
            k = f'{a[1]}|{a[2]}'; print(mode, k, a[3], round(r['rmse'], 4), r.get('recuperation', ''), r['secondes'], 's', flush=True)
            if mode == 'reglage':
                if r['rmse'] < best.get(k, {}).get('rmse', np.inf): best[k] = dict(reglages=a[3], rmse=r['rmse'])
            elif V2 and banc == 'derive':
                out.setdefault(k, dict(reglages=a[3], par_graine={}))['par_graine'][a[4][0]] = r
            else:
                out[k] = dict(r, reglages=a[3])
    if mode == 'reglage':
        json.dump(best, open(F, 'w'), indent=1)
    else:
        if V2 and banc == 'derive':
            for k, o in out.items():
                v = [o['par_graine'][g]['rmse'] for g in sorted(o['par_graine'])]
                rc = [o['par_graine'][g]['recuperation'] for g in sorted(o['par_graine'])]
                o.update(rmse=float(np.mean(v)), et=float(np.std(v) / np.sqrt(len(v))), recuperation=float(np.mean(rc)),
                         et_rec=float(np.std(rc) / np.sqrt(len(rc))), graines=len(v))
                print('mesure', k, round(o['rmse'], 4), '±', round(o['et'], 4), 'récup', round(o['recuperation'], 4), flush=True)
        json.dump(out, open(os.path.join(ICI, 'resultats', f'{banc}-mesure{SUFFIXE}.json'), 'w'), indent=1)
