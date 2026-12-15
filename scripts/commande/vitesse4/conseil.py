"""Version 4 de la recommandation : les contraintes sont des agents, avec leur criticité ; on conseille la vitesse et la voie.

Ce qui reste de la version 3 (vitesse/conseil.py) : l'agent « voiture » (kCELL apprend, de zéro, ce que fait une consigne
d'accélération et ce qu'elle coûte en énergie), le MPC sur 10 s, la marge composée des erreurs annoncées, les replis, la
revérification, le relais avec le conducteur et le jugement de chaque demande de main sur une copie du monde.

Nouveau : chaque contrainte est un agent. Il dit son jeu (la distance, en mètres ou en m/s, qui le sépare de la violation),
sa criticité (1 − jeu / échelle, entre 0 et 1) et, sur l'horizon, comment le plan de l'égo change son jeu. Deux familles :
  - les agents de l'infrastructure (vitesse permise et virage, feu, stop, céder aux voitures qui croisent et aux piétons, fin
    de voie, voie du tournant) : leur a priori est exact (la carte, le cycle des feux, les fenêtres données) ; rien à apprendre ;
  - les agents des autres usagers : « suivre » (un usager devant, sur une voie que l'égo occupe) et « insertion » (l'usager
    derrière, sur la voie où l'égo entre). Leur jeu dépend de ce que fera l'usager. L'a priori : il garde sa vitesse. Un kCELL
    commun (les « autres ») apprend l'écart : l'accélération d'un usager, d'après sa vitesse, l'écart et la vitesse de celui
    qu'il suit, la ligne d'arrêt devant lui, et le fait que l'égo s'insère devant lui. C'est par là que la commande de l'égo
    change la criticité d'un autre : celui qu'on coupe freine. L'erreur annoncée de ce kCELL se compose comme celle de la
    voiture (AMAS/CommandeApprise.lean, bouclier) : la marge de chaque agent vient de sa propre erreur.
Les criticités dures (la sûreté) sont des contraintes ; les molles (énergie, confort, progression, gêne causée, bonne voie)
sont des coûts, pesés par leur criticité. Quand aucun plan ne tient les dures, même sans marge, on minimise la pire criticité
dure (aider le plus critique), et le système rend la main. On ne pondère jamais la sûreté contre le reste.

La voie : à chaque pas, le contrôleur compare rester, changer à gauche, changer à droite (si la voie existe sur la manœuvre) ;
pour chacune, il planifie la vitesse sous toutes les contraintes ; il garde la plus sûre (rang du statut), puis la moins
coûteuse. Un changement commencé va à son terme (4 s) ; pendant ce temps l'égo occupe les deux voies.

usage, depuis scripts/commande :
  venv/bin/python vitesse4/conseil.py apprend    (DEMOS=10, PARTAGES=20, GRAINE=0, NOM=)
  venv/bin/python vitesse4/conseil.py mesure     (ROUTES=26,27,28,29,30)
"""
import os, sys, json, time, copy, importlib.util, numpy as np, jax, jax.numpy as jnp, cvxpy as cp
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici)); sys.path.insert(0, ici)
import kcell as K
import monde as W
_sp = importlib.util.spec_from_file_location('conseil3', os.path.join(os.path.dirname(ici), 'vitesse', 'conseil.py'))
C3 = importlib.util.module_from_spec(_sp); sys.path.insert(0, os.path.join(os.path.dirname(ici), 'vitesse')); _sp.loader.exec_module(C3)
sys.path.remove(os.path.join(os.path.dirname(ici), 'vitesse'))

T, DT, ULO, UHI = C3.T, C3.DT, C3.ULO, C3.UHI
VEHICULE = C3.VEHICULE
# Les valeurs de sûreté sont celles du règlement ONU n° 157 (ALKS, amendement 4), annexe 3, tableau 3 : temps de réaction
# du système 0,75 s, décélération maximale de l'égo 6 m/s², de l'autre véhicule 7 m/s², distance à l'arrêt 2 m.
REACTION, BEGO, BLEAD, D0 = .75, 6., 7., 2.
# Distance minimale au véhicule de devant (R157, § 5.2.3.3, voitures M1) : un temps de 1,0 s à 7,2 km/h jusqu'à 1,6 s à
# 60 km/h, interpolé, jamais moins de 2 m ; au-delà de 60 km/h, le règlement renvoie au droit national : en France, deux
# secondes (Code de la route, R412-12). Une coupure (quelqu'un s'insère, le véhicule de devant freine) se rattrape « sans
# freinage brusque » : on laisse REPRISE pas pour revenir à la distance.
_VT = np.array([2., 2.78, 5.56, 8.33, 11.11, 13.89, 16.67]); _TG = np.array([1., 1.1, 1.2, 1.3, 1.4, 1.5, 1.6])
def temps_min(v): return float(np.interp(v, _VT, _TG)) if v <= 16.67 + 1e-9 else 2.
def dmin(v): return max(v * temps_min(v), 2.)
REPRISE = 6
# Insertion (R157, § 5.2.6.7.2.1) : celui qui arrive sur la voie visée ne doit pas avoir à freiner plus de 3 m/s², à partir
# de 0,4 s après le début de la manœuvre, et l'écart ne doit jamais descendre sous la distance que l'égo parcourt en 1 s.
INS_A, INS_B, INS_C = 3., .4, 1.
MARGE_T = C3.MARGE_T
NCHG = int(np.ceil(W.DUREE_CHANGEMENT / DT))         # pas d'un changement de voie
FRACTIONS = (.5, 0.); N_SQP = 3; RAYON = 1.
TOL = dict(vitesse=.05, stop=.3, feu=.3, devant=.5, distance=.5, cede=.3, insertion=.5, voie=.3)
ECHELLE = dict(vitesse=3., stop=10., feu=10., devant=10., distance=10., cede=10., insertion=10., voie=10.)   # jeu (m ou m/s) où la criticité tombe à 0
POIDS = {**dict(progres=.3, energie=.25, confort=10., acoups=6., gene=2., changement=1.5, droite=.3, place=8.), **json.loads(os.environ.get('POIDS', '{}'))}
RANG = C3.RANG
COMPTEUR_ANCIEN = os.environ.get('COMPTEUR_ANCIEN', '') == '1'   # 1 : le compteur d'avant le 13 décembre 2026 (clignotant pris pour une voie occupée)
RAPPROCHE = os.environ.get('RAPPROCHE', '1') == '1'
APPRIS = os.environ.get('APPRIS', '1') == '1'    # 0 : les autres gardent leur vitesse (a priori seul), pour comparer
# BORNE=1 (après la première mesure, routes 26 à 30) : ce qu'on apprend des autres peut resserrer une contrainte, jamais la
# relâcher au-delà de l'a priori. Celui de devant n'est jamais crédité d'aller plus vite qu'à vitesse constante ; celui qu'on
# coupe n'est jamais crédité de freiner pour nous laisser entrer. Et l'insertion tient la règle du R157 elle-même : celui qu'on
# coupe, à vitesse constante, doit pouvoir se caler derrière nous en freinant à 3 m/s² au plus. BORNE=0 : la version mesurée
# la première fois.
BORNE = os.environ.get('BORNE', '1') == '1'
AMAX_AUTRE = 2.5                                 # l'accélération la plus forte d'un autre usager (m/s²)
EYO = 1.5                                        # échelle de Δv d'un autre usager en un pas (m/s)
DONNEES = os.path.join(os.path.dirname(ici), 'donnees')


# ------------------------------------------------------------------ l'agent « voiture » : celui de la version 3
nouveau, entree, lin, carte, criticites_v3 = C3.nouveau, C3.entree, C3.lin, C3.carte, C3.criticites
at, fen = C3.at, C3.fen


# ------------------------------------------------------------------ les autres usagers : ce que le kCELL commun apprend
def nouveau_autres(**kw): return K.nouveau(5, 1, **{'N': 512, **json.loads(os.environ.get('KCELL_AUTRES', '{}')), **kw})


def x_autre(v, gap, vl, ligne, intr):
    """Ce qui décide de l'accélération d'un usager, vu de l'égo : sa vitesse, l'écart et la vitesse relative à celui qu'il
    suit (100 m et 0 s'il n'y a personne), la distance à la ligne où il doit s'arrêter (100 m s'il n'y en a pas), et si l'égo
    est en train de s'insérer devant lui (0 ou 1)."""
    return jnp.stack([v / 30., jnp.clip(gap, 0., 100.) / 50., (v - vl) / 10., jnp.clip(ligne, 0., 100.) / 50., intr])


def suite_autre(E, o, v0, s0, ls, lv, li, it, eps0):
    """Un usager sur l'horizon : sa vitesse, sa position, l'erreur annoncée (Δv, par pas), la couverture. ls, lv : arrière et
    vitesse de celui qu'il suit, à chaque pas ; li : sa ligne d'arrêt ; it : l'égo s'insère devant lui."""
    def f(c, x):
        v, s = c; lsk, lvk, lik, itk = x
        y, I = K.predit(E, o, x_autre(v, lsk - s, lvk, lik - s, itk))
        dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30)); g = jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])
        sig = 2 * (I['w'][:, None] * jnp.sqrt(E['V'][I['I']])).sum(0)[0]
        g = g * APPRIS
        v2 = jnp.maximum(v + g * y[0] * EYO, 0.); s2 = s + (v + v2) / 2 * DT
        return (v2, s2), (v2, s2, (g * sig + (1 - g) * eps0) * EYO, g)
    return jax.lax.scan(f, (v0, s0), (ls, lv, li, it))[1]
suite_autres = jax.jit(jax.vmap(suite_autre, in_axes=(None, None, 0, 0, 0, 0, 0, 0, None)), static_argnums=1)


def ligne_de(M, s, t):
    """La ligne où un usager en s doit s'arrêter à l'instant t, d'après la carte : feu pas vert, stop (on le suppose non marqué) ;
    sinon loin."""
    R = M.R; i = int(np.searchsorted(R['ints'], s - 2))
    for j in (i, i + 1):
        if j >= len(R['inters']): break
        I = R['inters'][j]; d = I['s'] - 3
        if d < s - 1: continue
        if (I['type'] == 'feu' and W.W3.feu(I, t)[0] != 'vert') or I['type'] == 'stop': return d
    return s + 100.


# ------------------------------------------------------------------ le contrôleur
_QPL = {}
PARAM = os.environ.get('PARAM', '1') == '1'


class Conseil:
    def ligne_voie(self, ligne, occ, n): return ligne   # où s'arrêter dans la mauvaise voie (Lent, version 5, garde de la place)
    def finira(self, occ, P): return True              # le changement ira-t-il à son terme ?
    def aide_change(self, P0, P, c): return True       # changer est-il une aide, au sens de Criticite.lean ? (Lent, version 5)
    def aide_savoir(self, av, ap): return True         # ramener la consigne là où des agents savent : de même
    prudent = False   # la version 4 reste telle qu'elle a été mesurée ; la version 5 le met à vrai (conseil.Lent)
    def __init__(self, E, o, Ea, oa, M, eps0, epsa, vt=(0., 0.)):
        self.E, self.o, self.Ea, self.oa, self.M = E, o, Ea, oa, M
        self.Rg, self.eps0, self.epsa, self.vt = carte(M.R), jnp.array(eps0), float(epsa), vt
        self.U = jnp.zeros(T); self.bloque = None; self.immobile = 0.; self.clign = None; self.t_clign = 0.
        self.crit = dict(progres=0., energie=0., confort=0., surete=0., connaissance=1., gene=0.)

    # ---------------------------------------------------------- manœuvres
    def manoeuvres(self):
        """Les manœuvres possibles : (nom, voie visée ou None, voies occupées à chaque pas de l'horizon)."""
        M = self.M; v = float(M.etat[0])
        if M.cible is not None:   # un changement en cours : il va à son terme
            reste = int(np.ceil(max(W.DUREE_CHANGEMENT - (M.t - M.tc), 0.) / DT))
            return [('continue', None, [{M.k, M.cible} if k < reste else {M.cible} for k in range(T)])]
        out = [('reste', None, [{M.k}] * T)]
        lo, hi = W.voies(M.R, M.s)
        for c, nom in ((M.k + 1, 'gauche'), (M.k - 1, 'droite')):
            if lo <= c <= hi and W.voie_ok(M.R, c, M.s - W.W3.LONGUEUR, M.s + max(v, 5.) * W.DUREE_CHANGEMENT + 20):
                out.append((nom, c, [{M.k, c} if k < NCHG else {c} for k in range(T)]))
        return out

    # ---------------------------------------------------------- les usagers sur l'horizon
    def autres(self, occ, S, V):
        """Les usagers qui comptent pour cette manœuvre, prévus sur l'horizon (a priori + kCELL des autres) : ceux devant, sur
        une voie que l'égo occupera, et ceux derrière, sur une voie où il entre. S, V : le plan de l'égo (itéré précédent)."""
        M = self.M; vois = M.autour(); ks_tout = set().union(*occ); entre = ks_tout - (M.ego_voies() if not self.prudent else {M.k})   # la voie où la voiture entre (prudent : voir Lent, version 5)
        tk = M.t + DT * np.arange(1, T + 1)
        objs = []
        for O in vois:
            ko = {O['k']} if O['cible'] is None else {O['k'], O['cible']}
            if O['clign'] is not None and O['s'] > M.s: ko = ko | {O['clign']}   # il annonce : on le compte déjà sur la voie visée
            if not (ko & ks_tout): continue
            devant = O['s'] - O['L'] > M.s - 1.
            if not devant and not (ko & entre): continue   # derrière, sur la voie de l'égo : c'est à lui de garder ses distances
            # celui que suit cet usager : le plus proche devant lui sur ses voies, parmi les usagers vus (à vitesse constante)
            ls = np.full(T, O['s'] + 200.); lv = np.full(T, O['v'] + 0.)
            for P in vois:
                kp = {P['k']} if P['cible'] is None else {P['k'], P['cible']}
                if P['id'] != O['id'] and kp & ko and P['s'] > O['s']:
                    pl = P['s'] - P['L'] + P['v'] * DT * np.arange(1, T + 1)
                    m = pl < ls; ls = np.where(m, pl, ls); lv = np.where(m, P['v'], lv)
            # l'égo devant lui (s'il est derrière, sur une voie que l'égo occupe à ce pas) : son plan
            intr = np.zeros(T)
            if not devant:
                for k in range(T):
                    if occ[k] & ko and S[k] - W.W3.LONGUEUR > O['s'] + O['v'] * DT * (k + 1) - 5:
                        if S[k] - W.W3.LONGUEUR < ls[k]: ls[k] = S[k] - W.W3.LONGUEUR; lv[k] = V[k]
                        intr[k] = 1. if (ko & entre) else 0.
            li = np.array([ligne_de(M, O['s'] + O['v'] * DT * k, t) for k, t in enumerate(tk)])
            objs.append(dict(O=O, ko=ko, devant=devant, ls=ls, lv=lv, li=li, intr=intr))
        if not objs: return []
        v2, s2, eps, g = [np.asarray(x) for x in suite_autres(self.Ea, self.oa, jnp.array([d['O']['v'] for d in objs]), jnp.array([d['O']['s'] for d in objs]),
                                                              jnp.array([d['ls'] for d in objs]), jnp.array([d['lv'] for d in objs]),
                                                              jnp.array([d['li'] for d in objs]), jnp.array([d['intr'] for d in objs]), self.epsa)]
        for i, d in enumerate(objs):
            d['V'], d['S'], d['g'] = v2[i], s2[i], g[i]; d['Vbrut'] = d['V']   # la gêne causée se lit sur la réaction apprise, non bornée
            if BORNE:
                tt = DT * np.arange(1, T + 1); Sc = d['O']['s'] + d['O']['v'] * tt; Vc = np.full(T, d['O']['v'])
                if d['devant']: d['S'], d['V'] = np.minimum(d['S'], Sc), np.minimum(d['V'], Vc)
                else: d['S'], d['V'] = np.maximum(d['S'], Sc), np.maximum(d['V'], Vc)
            d['Mv'] = np.cumsum(eps[i]); d['Ms'] = np.cumsum(d['Mv']) * DT   # la marge de cet agent : son erreur, composée
            # la physique borne la marge : un usager ne freine pas plus fort que BLEAD ni n'accélère plus que AMAX_AUTRE ;
            # composée sur 10 s, l'erreur dépasserait vite ces bornes (l'usager reculerait). On garde la plus serrée des deux.
            tt = DT * np.arange(1, T + 1); v0, s0 = d['O']['v'], d['O']['s']; tb = min(v0 / BLEAD, 1e9) * np.ones(T)
            d['Vlo'] = np.maximum(v0 - BLEAD * tt, 0.); d['Slo'] = s0 + np.where(tt < tb, v0 * tt - BLEAD * tt * tt / 2, v0 * tb - BLEAD * tb * tb / 2)
            d['Vhi'] = v0 + AMAX_AUTRE * tt; d['Shi'] = s0 + v0 * tt + AMAX_AUTRE * tt * tt / 2
        return objs

    # ---------------------------------------------------------- les agents contraintes
    def contraintes(self, occ, objs, V, S, Mv, Ms, a, GV, GS):
        """Toutes les contraintes dures, linéarisées, avec la fraction a des marges : (ligne sur δU, borne, agent, pas)."""
        M, rows = self.M, []
        # Rester avant une ligne fixe (stop, feu, céder, fin de voie, tournant) : la marge est l'erreur composée sur le temps
        # qu'il faut pour s'arrêter depuis la vitesse prévue, pas sur tout l'horizon. Le plan est refait à chaque pas ; tant
        # qu'un arrêt avant la ligne reste possible, erreur du freinage comprise, la sûreté se propage (même argument que RSS).
        # Avec la marge de tout l'horizon, l'égo s'arrêtait à 25 m d'un stop et n'en approchait jamais.
        nb = np.minimum(np.ceil(np.maximum(V, 0.) / (BEGO / 2) / DT).astype(int) + 2, T - 1)
        Mf = np.minimum(Ms, Ms[nb])
        ctx_inters = [(I, W.W3.feu(I, M.t)) for I in M.R['inters'] if -5 < I['s'] - M.s < 300]
        for k in range(T):    # vitesse permise et virage
            vm = fen(self.Rg['vmax'], (S[k - 1] if k else M.s) - a * Ms[k], S[k] + a * Ms[k] + 5)
            rows.append((GV[k], vm - V[k] - a * Mv[k], 'vitesse', k))
        t0 = M.t
        for I, _ in ctx_inters:
            p = I['s'] - 3.
            if p < M.s - 1: continue
            j = int(np.searchsorted(M.R['ints'], I['s'] - 1e-6))
            if I['type'] == 'stop' and M.ego_marque < j:
                for k in range(T): rows.append((GS[k], p - S[k] - a * Mf[k], 'stop', k))
            elif I['type'] == 'feu':
                rouge = [k for k in range(T) if W.W3.feu(I, t0 + (k + 1) * DT)[0] != 'vert']
                if rouge:
                    kr = rouge[0]
                    if S[kr] - a * Ms[kr] >= p + 1. and kr > 0: rows.append((-GS[kr - 1], S[kr - 1] - a * Ms[kr - 1] - p, 'feu', kr - 1))
                    else:
                        for k in rouge: rows.append((GS[k], p - S[k] - a * Mf[k], 'feu', k))
            vt = I.get('voie_tourne')   # tournant : ne pas s'y engager hors de sa voie
            if vt is not None:
                for k in range(T):
                    if occ[k] != {vt}: rows.append((GS[k], self.ligne_voie(p - 8., occ, abs(M.k - vt)) - S[k] - a * Mf[k], 'voie', k))
        for c in M.conflits(M.s, float(M.etat[0])):
            if M.s > c['p_in'] + 1.: continue
            pin = max(c['p_in'], M.s)
            oc = [k for k in range(T) if c['t0'] - MARGE_T <= t0 + (k + 1) * DT <= c['t1'] + MARGE_T]
            if not oc: continue
            kr = oc[0]
            if kr > 0 and S[kr - 1] - a * Ms[kr - 1] >= c['p_out'] - .5: rows.append((-GS[kr - 1], S[kr - 1] - a * Ms[kr - 1] - c['p_out'], 'cede', kr - 1))
            else:
                for k in oc: rows.append((GS[k], pin - S[k] - a * Mf[k], 'cede', k))
        for kk in set().union(*occ):   # fin de voie : sortir avant
            fv = W.fin_voie(M.R, kk, M.s, 300.)
            if fv is None: continue
            for k in range(T):
                if kk in occ[k]: rows.append((GS[k], self.ligne_voie(fv - 2., occ, 1) - S[k] - a * Mf[k], 'voie', k))
        for d in objs:
            O = d['O']
            if d['devant']:
                # suivre (RSS) : pouvoir s'arrêter derrière lui même s'il freine à fond. Au premier pas, le pire (il freine
                # maintenant) ; au-delà, sa suite prévue, moins la marge de son agent.
                for k in range(T):
                    if not (occ[k] & d['ko']): continue
                    # La sûreté vient des deux premiers pas, au pire cas (RSS : depuis un état sûr, freiner reste toujours
                    # possible au pas suivant, la sûreté se propage) ; au-delà, l'horizon planifie avec la suite apprise de
                    # l'usager, sans sa marge composée (sur 10 s elle ferait tout arrêter)
                    if k == 0: L = O['s'] - O['L'] + O['v'] ** 2 / (2 * BLEAD) - D0
                    elif k == 1: L = d['Slo'][0] - O['L'] + d['Vlo'][0] ** 2 / (2 * BLEAD) - D0
                    else:
                        vo = max(d['V'][k - 1], d['Vlo'][k - 1])
                        L = max(d['S'][k - 1], d['Slo'][k - 1]) - O['L'] + vo * vo / (2 * BLEAD) - D0
                    vv = V[k] + a * Mv[k]
                    rows.append((GS[k] + (REACTION + vv / BEGO) * GV[k], L - (S[k] + a * Ms[k] + REACTION * vv + vv * vv / (2 * BEGO)), 'devant', k))
                    if k >= REPRISE:   # la distance réglementaire, rattrapée en REPRISE pas après une coupure
                        lo_ = max(d['S'][k], d['Slo'][k]) - O['L']; tg = temps_min(V[k])
                        rows.append((GS[k] + tg * GV[k], lo_ - S[k] - a * Ms[k] - dmin(V[k]), 'distance', k))
            else:
                # insertion : celui de derrière, sur la voie où l'égo entre, doit pouvoir s'arrêter derrière lui même si l'égo
                # freine à fond ; sa suite prévue (il peut freiner parce que l'égo entre : c'est ce qu'apprend son agent)
                for k in range(T):
                    if not (occ[k] & d['ko']) or (k == 0 and not (self.prudent and M.man is None)): continue
                    # R157 : il garde sa vitesse 0,4 s puis freine à 3 m/s² au plus ; s'il ne freine pas autant (sa suite
                    # apprise), c'est sa suite qui compte. L'écart doit rester au moins ce que l'égo parcourt en 1 s.
                    t = (k + 1) * DT; vo, so = O['v'], O['s']; tb = max(t - INS_B, 0.); tst = vo / INS_A
                    sR = so + vo * min(t, INS_B) + (vo * tb - INS_A * tb * tb / 2 if tb < tst else vo * tst / 2)
                    sf = max(sR, min(d['S'][k], d['Shi'][k]))
                    # BORNE : l'écart doit aussi laisser à celui qu'on coupe (à sa vitesse vf) la place de se caler derrière
                    # nous en freinant à INS_A au plus : (vf − v)² / (2 INS_A) de plus
                    vf = min(d['V'][k], O['v'] + AMAX_AUTRE * t); dv_ = max(vf - V[k], 0.) if BORNE else 0.
                    rows.append((-(GS[k] - (INS_C - dv_ / INS_A) * GV[k]), S[k] - a * Ms[k] - W.W3.LONGUEUR - sf - INS_C * max(V[k], 0.) - dv_ ** 2 / (2 * INS_A), 'insertion', k))
        return rows

    # ---------------------------------------------------------- une manœuvre : le plan de vitesse
    def _qp(self, a, w, vdes, V, GV, lin_e, U0, up, rows):
        """Le QP du plan lent, compilé une fois par taille (paramètres cvxpy) ; les lignes de contraintes sont complétées par
        des lignes vides jusqu'à une capacité fixe. Même problème que la construction directe (PARAM=0)."""
        n = len(rows); cap = max(64, 1 << int(np.ceil(np.log2(max(n, 1)))))
        cle = (a == 0., cap)
        if cle not in _QPL:
            # les poids sont repliés dans les données (racine du poids), pour que le problème reste DPP (compilé une fois)
            p = dict(G=cp.Parameter((cap, T)), b=cp.Parameter(cap), iech=cp.Parameter(cap, nonneg=True), vd=cp.Parameter(T), GV=cp.Parameter((T, T)), le=cp.Parameter(T),
                     U0=cp.Parameter(T), Uc=cp.Parameter(T), Da=cp.Parameter(T), cc=cp.Parameter(nonneg=True), ca=cp.Parameter(nonneg=True))
            du = cp.Variable(T); Un = p['U0'] + du
            cout = (cp.sum_squares(cp.pos(p['vd'] - p['GV'] @ du)) + p['le'] @ du + cp.sum_squares(p['Uc'] + p['cc'] * du)
                    + cp.sum_squares(p['Da'] + p['ca'] * cp.diff(cp.hstack([np.zeros(1), du]))))
            cons = [Un >= ULO, Un <= UHI, cp.abs(du) <= RAYON]
            if a == 0.:
                ek = cp.Variable(cap, nonneg=True); z = cp.Variable(nonneg=True)
                cons += [p['G'] @ du <= p['b'] + ek, cp.multiply(p['iech'], ek) <= z]; cout = cout + 1e4 * z + 1e2 * cp.sum(ek)
            else: ek = z = None; cons += [p['G'] @ du <= p['b']]
            _QPL[cle] = (cp.Problem(cp.Minimize(cout), cons), p, du, z)
        pb, p, du, z = _QPL[cle]
        G = np.zeros((cap, T)); bb = np.full(cap, 1e3); ie = np.zeros(cap)
        for i, (gr, b_, nom, _) in enumerate(rows): G[i] = gr; bb[i] = b_ - TOL[nom]; ie[i] = 1. / ECHELLE[nom]
        p['G'].value, p['b'].value, p['iech'].value = G, bb, ie
        U0 = np.asarray(U0, float); rp, rc, ra = np.sqrt(w['progres']), np.sqrt(w['confort'] / 4.), np.sqrt(w['acoups'] / 4.)
        p['vd'].value = rp * (vdes - V); p['GV'].value = rp * np.asarray(GV, float); p['le'].value = lin_e; p['U0'].value = U0
        p['Uc'].value = rc * U0; p['cc'].value = rc; p['Da'].value = ra * np.diff(np.concatenate([[float(up)], U0])); p['ca'].value = ra
        pb.solve(solver=cp.CLARABEL)
        if pb.status not in ('optimal', 'optimal_inaccurate'): return None, 0.
        return du.value, (float(z.value) if a == 0. else 0.)

    def planifie(self, occ, U, v, up, n_sqp=N_SQP):
        M = self.M; s0 = M.s; E, o = self.E, self.o
        w = {k: POIDS[k] * (1 + 2 * self.crit.get(k if k not in ('acoups',) else 'confort', 0.)) for k in POIDS}
        statut, r, deficit = 'echec', None, 0.
        V, S, Ee, eps, g, GV, GS, GE = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U, self.eps0)]
        objs = self.autres(occ, S, V)
        verifie = None   # le dernier itéré qui passe la revérification avec toute la marge (la linéarisation peut tromper : on le garde)
        for it in range(n_sqp):
            if it: V, S, Ee, eps, g, GV, GS, GE = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U, self.eps0)]
            Mv = np.cumsum(eps[:, 0]); Ms = np.cumsum(Mv) * DT
            if min([b for _, b, _, _ in self.contraintes(occ, objs, V, S, Mv, Ms, 1., GV, GS)] + [10.]) >= -1e-3: verifie = U
            vdes = np.array([at(self.Rg['vdes'], s) for s in S])
            du = cp.Variable(T); Un = np.asarray(U) + du
            al, be = self.vt; zT = float(np.interp(S[-1], np.arange(len(self.Rg['z'])), self.Rg['z']))
            pT = float(np.interp(S[-1], np.arange(len(self.Rg['z'])), np.asarray(self.Rg['pente'])))
            reste = al * (V[-1] ** 2 + 2 * V[-1] * GV[-1] @ du) + be * (zT + pT * GS[-1] @ du)
            cout = (w['progres'] * cp.sum_squares(cp.pos(vdes - (V + GV @ du))) + w['energie'] * (cp.sum(Ee + GE @ du) - reste) / 10.
                    + w['confort'] * cp.sum_squares(Un) / 4. + w['acoups'] * cp.sum_squares(cp.diff(cp.hstack([np.array([up]), Un]))) / 4.)
            base = [Un >= ULO, Un <= UHI, cp.abs(du) <= RAYON]
            r = None
            if PARAM:
                # le terme d'énergie, linéaire en du (les constantes ne changent pas le plan choisi)
                lin_e = w['energie'] * (GE.sum(0) - al * 2 * V[-1] * GV[-1] - be * pT * GS[-1]) / 10.
                for a in (1.,) + FRACTIONS:
                    rows = self.contraintes(occ, objs, V, S, Mv, Ms, a, GV, GS)
                    try: d, z_ = self._qp(a, w, vdes, V, GV, lin_e, U, up, rows)
                    except cp.SolverError: continue
                    if d is not None: r = (a, d, rows); deficit = z_; break
            for a in ((1.,) + FRACTIONS if not PARAM else ()):
                rows = self.contraintes(occ, objs, V, S, Mv, Ms, a, GV, GS)
                if a > 0:
                    pb = cp.Problem(cp.Minimize(cout), base + [gr @ du <= b - TOL[nom] for gr, b, nom, _ in rows])
                else:
                    # sans marge et toujours impossible : aider le plus critique, la pire criticité dure d'abord (z), puis la somme
                    ek = cp.Variable(len(rows), nonneg=True); z = cp.Variable(nonneg=True)
                    ech = np.array([ECHELLE[nom] for _, _, nom, _ in rows])
                    pb = cp.Problem(cp.Minimize(cout + 1e4 * z + 1e2 * cp.sum(ek)),
                                    base + [gr @ du <= b - TOL[nom] + ek[i] for i, (gr, b, nom, _) in enumerate(rows)] + [ek / ech <= z])
                try: pb.solve(solver=cp.CLARABEL)
                except cp.SolverError: continue
                if pb.status in ('optimal', 'optimal_inaccurate'):
                    r = (a, du.value, rows); deficit = float(z.value) if a == 0. else 0.; break
            if r is None: statut = 'echec'; break
            a, d, rows = r; U = jnp.clip(U + jnp.array(d), ULO, UHI)
            if os.environ.get('DEBUG'):
                pire = min(rows, key=lambda x: x[1] - x[0] @ d); print('  sqp', it, 'a', a, pb.status, 'pire après', pire[2], pire[3], round(pire[1] - pire[0] @ d, 2), 'avant', round(pire[1], 2), flush=True)
            statut = 'garanti' if a == 1. else f'repli {a}'
            if a == 0. and deficit > 1e-3: statut = 'intenable'
        V, S, Ee, eps, g, GV, GS, GE = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U, self.eps0)]
        Mv = np.cumsum(eps[:, 0]); Ms = np.cumsum(Mv) * DT
        rows = self.contraintes(occ, objs, V, S, Mv, Ms, 1., GV, GS); jeu = min([b for _, b, _, _ in rows] + [10.])
        if jeu < -1e-3 and verifie is not None:   # le plan final échoue, un itéré précédent passait : on revient à lui
            U = verifie
            V, S, Ee, eps, g, GV, GS, GE = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U, self.eps0)]
            Mv = np.cumsum(eps[:, 0]); Ms = np.cumsum(Mv) * DT
            rows = self.contraintes(occ, objs, V, S, Mv, Ms, 1., GV, GS); jeu = min([b for _, b, _, _ in rows] + [10.])
        # le statut suit la revérification : garanti si le plan joué tient toutes les contraintes avec toute la marge, sur le
        # modèle ; sinon ce qu'a pu le QP (repli, intenable), ou « invérifié » si le QP croyait tenir la marge entière
        if jeu >= -1e-3: statut = 'garanti'
        elif statut == 'garanti': statut = 'invérifié'
        if RAPPROCHE and RANG[statut] <= 1 and g[0] < .5:
            # comme en version 3 : le premier pas sort de la région des agents ; on ramène la première consigne vers la
            # dernière jouée (couverte), le reste du plan inchangé, tant que le jeu à pleine marge ne baisse pas
            for f in (.75, .5, .25, 0.):
                U2 = U.at[0].set(f * float(U[0]) + (1 - f) * up)
                V2, S2, E2, eps2, g2, GV2, GS2, GE2 = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U2, self.eps0)]
                if g2[0] < .5: continue
                Mv2 = np.cumsum(eps2[:, 0]); Ms2 = np.cumsum(Mv2) * DT
                rows2 = self.contraintes(occ, objs, V2, S2, Mv2, Ms2, 1., GV2, GS2); j2 = min([b for _, b, _, _ in rows2] + [10.])
                if j2 >= min(jeu, 0.) - 1e-3 and self.aide_savoir((rows, g, V, S, Ee, U, up), (rows2, g2, V2, S2, E2, U2, up)):
                    U, V, S, Ee, eps, g, Mv, Ms, rows, jeu = U2, V2, S2, E2, eps2, g2, Mv2, Ms2, rows2, j2
                    statut = 'garanti' if jeu >= -1e-3 else 'invérifié'; break
        # le coût de la manœuvre, pour comparer : progression, énergie, confort du plan ; gêne causée à celui qu'on coupe
        vdes = np.array([at(self.Rg['vdes'], s) for s in S])
        c = (w['progres'] * np.sum(np.maximum(vdes - V, 0) ** 2) + w['energie'] * np.sum(Ee) / 10. + w['confort'] * np.sum(np.asarray(U) ** 2) / 4.)
        gene = max([max(0., -(d['Vbrut'][k] - (d['Vbrut'][k - 1] if k else d['O']['v'])) / DT) for d in objs if not d['devant'] for k in range(T) if d['intr'][k]] + [0.])
        jeux = {}
        for _, b, nom, _ in rows: jeux[nom] = min(jeux.get(nom, 10.), b)
        return dict(U=U, statut=statut, V=V, S=S, E=Ee, eps=eps, g=g, Mv=Mv, Ms=Ms, jeu=jeu, cout=c, gene=gene, deficit=deficit,
                    jeux=jeux, objs=[(d['O']['id'], 'devant' if d['devant'] else 'insertion', float(np.mean(d['g']))) for d in objs])

    def __call__(self, v, up):
        """La recommandation : le plan de vitesse, la voie où aller (None : rester), et ce qu'il faut pour la page."""
        M = self.M; R = M.R
        U0 = jnp.clip(jnp.concatenate([self.U[1:], self.U[-1:]]), ULO, UHI)
        if v < 1. and at(self.Rg['vdes'], M.s) > 3.: U0 = jnp.maximum(U0, .8)
        w = POIDS; lo, hi = W.voies(R, M.s); best = None
        # la bonne voie, plus loin : celle du prochain tournant, et pas une voie qui finit
        besoin = None
        i = int(np.searchsorted(R['ints'], M.s))
        if i < len(R['inters']) and R['inters'][i].get('voie_tourne') is not None and R['inters'][i]['s'] - M.s < 300: besoin = R['inters'][i]['voie_tourne']
        plans = {}
        for nom, c, occ in self.manoeuvres():
            P = self.planifie(occ, U0, v, up); plans[c] = P
            if self.prudent and c is not None and (P['statut'] != 'garanti' or not self.finira(occ, P) or not self.aide_change(plans[None], P, c)): continue   # pas de changement de voie sans plan entièrement garanti
            fin = occ[-1]; kf = next(iter(fin))
            place = 0.
            if besoin is not None: place += abs(kf - besoin) * (1. - (R['inters'][i]['s'] - M.s) / 300.)
            fv = W.fin_voie(R, kf, M.s, 400.)
            if fv is not None: place += 1. - (fv - M.s) / 400.
            cout = P['cout'] + w['gene'] * P['gene'] ** 2 + (w['changement'] if c is not None else 0.) + w['droite'] * (kf - lo) + w['place'] * place * 10.
            cle = (RANG[P['statut']], P['deficit'] if P['statut'] == 'intenable' else 0., cout)
            if best is None or cle < best[0]: best = (cle, nom, c, P)
        cle, nom, c, P = best; self.plans = plans   # gardés pour juger la règle d'aide (version 5)
        # un changement : clignotant d'abord (1,5 s), en gardant le plan « rester », le seul qui décrit la voie occupée ; il
        # part si le changement est encore le meilleur choix à la fin du délai
        # changement obligatoire (tournant ou fin de voie à moins de 150 m) : l'égo l'annonce même s'il ne peut pas encore
        # partir, comme un conducteur ; sans clignotant, la file d'à côté ne le laisse jamais entrer
        oblige = None
        if M.cible is None:
            if besoin is not None and besoin != M.k and R['inters'][i]['s'] - M.s < 150: oblige = M.k + (1 if besoin > M.k else -1)
            elif W.fin_voie(R, M.k, M.s, 150.) is not None: oblige = M.k + 1 if M.k + 1 <= hi else M.k - 1
            if oblige is not None and not (lo <= oblige <= hi): oblige = None
        if c is not None:
            if self.clign != c: self.clign, self.t_clign = c, M.t + W.CLIGNOTANT
            if M.t < self.t_clign: P = plans[None]; P['manoeuvre'] = 'clignote ' + nom; c = None
            else: self.clign = None; P['manoeuvre'] = nom
        elif oblige is not None:
            if self.clign != oblige: self.clign, self.t_clign = oblige, M.t + W.CLIGNOTANT
            P['manoeuvre'] = 'attend ' + ('gauche' if oblige > M.k else 'droite')
        else:
            self.clign = None; P['manoeuvre'] = nom
        M.clign = self.clign
        self.U = P['U']
        return np.asarray(P['U']), c, P


# ------------------------------------------------------------------ un trajet
def observe(M, avant):
    """Les transitions des usagers vus, d'un pas à l'autre : (entrée de x_autre, Δv). avant : ce qu'on avait vu au pas d'avant
    (usagers vus, position de l'égo, voie visée)."""
    apres = {O['id']: O for O in M.autour()}; out = []
    vus, s_e, cible_e, k_e, t, v_e = avant
    for O in vus:
        if O['id'] not in apres or O['arret']: continue
        ko = {O['k']} if O['cible'] is None else {O['k'], O['cible']}
        gap, vl = 200., O['v']
        for P in vus + [dict(id=-1, k=k_e, cible=cible_e, s=s_e, L=W.W3.LONGUEUR, v=v_e)]:
            kp = {P['k']} if P['cible'] is None else {P['k'], P['cible']}
            if P['id'] != O['id'] and kp & ko and P['s'] > O['s'] and P['s'] - P['L'] - O['s'] < gap: gap, vl = P['s'] - P['L'] - O['s'], P['v']
        intr = 1. if (cible_e is not None and cible_e in ko and k_e not in ko and 0 < s_e - O['s'] < 40) else 0.
        out.append((np.asarray(x_autre(O['v'], gap, vl, ligne_de(M, O['s'], t) - O['s'], intr)), (apres[O['id']]['v'] - O['v']) / EYO))
    return out


def trajet(graine, E, o, Ea, oa, eps0, epsa, mode='partage', apprend=True, rng=None, bruit=.15, vk=1., trace=False, tmax=1200., vt=(0., 0.)):
    """mode : 'conducteur' (le conducteur seul ; les agents regardent) ou 'partage' (le conducteur suit la recommandation, vitesse
    et voie, tant que le système sait, et reprend la main sinon)."""
    rng = rng or np.random.default_rng(graine); M = W.Monde(graine, vehicule=VEHICULE)
    cond = W.Conducteur(M, rng, v0=vk, bruit=bruit); C = Conseil(E, o, Ea, oa, M, eps0, epsa, vt) if mode == 'partage' else None
    up, a_prec, conso, rendu = 0., 0., .94 * C3.CONSO_REF, 99
    J = dict(graine=graine, mode=mode, t=[], s=[], v=[], u=[], qui=[], statut=[], e=[], a=[], gamma=[], gamma_autres=[], err=[], eps=[], crit=[],
             viol=[], k=[], cible=[], manoeuvre=[], jeux=[], changements=0)
    pj = jax.jit(lambda E, v, up, u, pente: C3.pas(E, o, v, up, u, pente, jnp.array(eps0)))
    while not M.fini and M.t < tmax:
        v = float(M.etat[0]); ud, vd = cond(M)
        info = None
        if C is not None:
            U, voie_sys, info = C(v, up)
            sait = info['statut'] not in ('echec', 'intenable') and float(info['g'][0]) >= .5
            C.immobile = C.immobile + DT if v < .5 else 0.
            dvt = M.devant()
            tient = any(-1 < I['s'] - 3 - M.s < 40 and ((I['type'] == 'feu' and c[0] != 'vert') or I['type'] == 'stop') for I, c in M.contexte()['inters']) \
                or (dvt is not None and dvt[0] < 15) or any(c['p_in'] - M.s < 15 and c['t0'] - M.t < 8 for c in M.conflits(M.s, v))
            if C.immobile > 3. and not tient and C.bloque is None: C.bloque = 'marge'
            if C.bloque is not None and v > 3.: C.bloque = None
            sait = sait and C.bloque is None
            reprend = sait and float(np.min(info['g'][:3])) >= .5 and rendu >= 4
            if sait and (not J['qui'] or J['qui'][-1] == 'systeme' or reprend):
                u, voie, qui, rendu = float(U[0]), voie_sys, 'systeme', 0
                cond.clign = None; M.clign = C.clign   # le conducteur exécute : clignotant et manœuvre
            else: u, voie, qui, rendu = ud, vd, 'conducteur', rendu + 1
        else: u, voie, qui = ud, vd, 'conducteur'
        demande = C is not None and qui == 'conducteur' and bool(J['qui']) and J['qui'][-1] == 'systeme'
        if demande: M0, Uc = copy.deepcopy(M), np.asarray(U)
        avant = (M.autour(), M.s, M.cible, M.k, M.t, v)
        pente = M.pente(); v_av, s_av = v, M.s
        meneur = M.meneur(M._tous(), M.s, M.ego_voies())
        vp, ep, epsp, gp = [np.asarray(x) for x in pj(E, jnp.float64(v), jnp.float64(up), jnp.float64(u), jnp.float64(pente))]
        if voie is not None: J['changements'] += 1
        e, aeff = M.step(u, voie); v2 = float(M.etat[0])
        if apprend:
            E = K.apprend(E, o, entree(jnp.float64(v), jnp.float64(up), jnp.float64(u), jnp.float64(pente)), jnp.array([v2 - v, e / 1e3]) / C3.EY)
            for x, y in observe(M, avant):
                Ea = K.apprend(Ea, oa, jnp.array(x), jnp.array([y]))
                if mode == 'conducteur' and len(J.setdefault('dvs', [])) < 4000: J['dvs'].append(float(y))
            if C is not None: C.E, C.Ea = E, Ea
        viol = violations(M, s_av, J['v'][-6:] + [v], meneur, v2)
        if demande:
            J.setdefault('demandes', []).append(dict(i=len(J['t']), blocage=C.bloque is not None, utile=bool(contrefactuel(M0, Uc, J['v'][-6:] + [v])),
                                                     statut=info['statut'], g0=float(info['g'][0])))
        conso = .98 * conso + .02 * (e / 3.6 / max(M.s - s_av, .05)); jerk = (aeff - a_prec) / DT; a_prec = aeff
        crit = criticites_v3(dict(v=v2, vdes=at(C3.carte_cache(M)['vdes'], M.s), conso=conso, a=aeff, j=jerk,
                                  jeu=info['jeu'] if info else 10., gamma=float(gp)))
        if info: crit['gene'] = float(np.clip(info['gene'] / 4., 0, 1))
        if C is not None: C.crit = crit
        ga = [g for _, _, g in info['objs']] if info else []
        for k_, x in (('t', M.t), ('s', M.s), ('v', v2), ('u', u), ('qui', qui), ('statut', info['statut'] if info else 'conducteur'), ('e', e / 1e3),
                      ('a', aeff), ('gamma', float(gp)), ('gamma_autres', float(np.mean(ga)) if ga else 1.), ('err', [abs(v2 - float(vp)), abs(e / 1e3 - float(ep))]),
                      ('eps', epsp.tolist()), ('crit', crit), ('viol', viol), ('k', M.k), ('cible', M.cible),
                      ('manoeuvre', info['manoeuvre'] if info else None), ('jeux', info['jeux'] if info else {})):
            J[k_].append(x)
        if trace:   # pour la page : la scène autour de l'égo (usagers, piétons qui traversent), le plan
            TY = dict(voiture=0, camion=1, velo=2)
            J.setdefault('scene', []).append(dict(
                y=round(float(M.y), 2), clign=M.clign,
                u=[[V.id, TY[V.type], round(V.s, 1), round(V.y, 2), round(V.v, 1), -1 if V.clign is None else V.clign, int(V.arret is not None)]
                   for V in M.vehs if -70 < V.s - M.s < 160],
                p=[[ip, round((M.t - st['t0']) / M.R['passages'][ip]['w'][j], 2)] for (ip, j), st in M.pietons.items()
                   if st['etat'] == 'traverse' and -40 < M.R['passages'][ip]['s'] - M.s < 160],
                V=np.round(info['V'], 2).tolist() if info else None, Mv=np.round(info['Mv'], 2).tolist() if info else None))
        up = u
    J['duree'] = M.t; J['distance'] = M.s; J['energie'] = float(sum(J['e'])); J['_monde'], J['_conseil'] = M, C
    return E, Ea, J


def vehicule(o):
    """Un autre usager ? La version 5 charge sa propre copie de vitesse4/monde.py : sa classe Vehicule n'est pas celle d'ici, et isinstance
    répondait toujours non. Jusqu'au 13 décembre 2026, la v5 n'a donc jamais reconnu un « coupé » ni compté une « insertion »."""
    return isinstance(o, W.Vehicule) if COMPTEUR_ANCIEN else type(o).__name__ == 'Vehicule'


def coupe_qui(M):
    """L'usager que l'égo coupe par son changement de voie (en cours, ou fini depuis moins de 2 s) : le plus proche derrière, sur la voie
    visée. Pas celui qui suit sur la voie quittée (à lui de garder ses distances), ni celui à plus de 80 m (VUE_AR, hors de vue), ni celui que le
    simulateur a fait apparaître depuis le départ. Un changement abandonné avant d'être entré dans la voie ne coupe plus personne."""
    v = getattr(M, 'visee', None)
    if v is None or (M.man is None and (M.t - M.tc >= W.DUREE_CHANGEMENT + 2 or M.k != v)): return None
    f = M.suiveur(M._tous(), M.s, W.W3.LONGUEUR, {v})
    return f if f is not None and vehicule(f[2]) and f[0] < W.VUE_AR and f[2].id < M.nid_tc else None


def violations(M, s_av, vs, meneur, v2):
    """La sûreté réalisée sur le pas joué, selon les règles : vitesse permise ; « devant » (écart sous une demi-seconde, ou
    sous 2 m : le danger) ; « distance » (sous la distance minimale du R157 / du Code de la route depuis plus de 3 s, une
    coupure ayant eu le temps d'être rattrapée) ; feu rouge, stop ; « insertion » (R157 : celui qu'on coupe freine à plus de
    3 m/s² 0,4 s après le début de la manœuvre, ou l'écart tombe sous ce que l'égo parcourt en 1 s) ; piétons. « coupé » :
    un autre s'est rabattu trop près devant l'égo (sa faute, comptée à part)."""
    viol = []; s_av, s_ap = min(s_av, M.s), max(s_av, M.s); ks = M.ego_voies()
    if not COMPTEUR_ANCIEN and hasattr(M, 'man') and M.man is None:   # un clignotant n'est pas une voie occupée : seules comptent les voies que touche la carrosserie
        ks = {k for k in ks if abs(M.y - k * W.LV) < W.LV / 2 + .9} or {M.k}
    change = (M.man is not None) if (hasattr(M, 'man') and not COMPTEUR_ANCIEN) else M.cible is not None
    if v2 > fen(C3.carte_cache(M)['vmax'], s_av, s_ap) + .3: viol.append('vitesse')
    m = M.meneur(M._tous(), M.s, ks)
    sa = set() if m is None or not vehicule(m[2]) else {m[2].k} if COMPTEUR_ANCIEN else m[2].voies()   # sa voie, et celle où il se rabat
    coupe = bool(sa & ks) and getattr(m[2], 'dernier', -99) > M.t - 8
    if m is not None and m[0] < max(v2 * .5, 2.): viol.append('coupé' if coupe else 'devant')
    sous = m is not None and m[0] < dmin(v2) and v2 > .5 and not coupe
    M._sous = (getattr(M, '_sous', 0.) + DT) if sous else 0.
    if M._sous > 3.: viol.append('distance')
    for j, I in enumerate(M.R['inters']):
        p = I['s'] - 3.
        if s_av <= p < M.s:
            if I['type'] == 'feu' and W.W3.feu(I, M.t)[0] == 'rouge': viol.append('feu rouge')
            if I['type'] == 'stop' and M.ego_marque < j: viol.append('stop')   # franchi sans s'être arrêté à la ligne
    if hasattr(M, 'man') and not COMPTEUR_ANCIEN:
        f = coupe_qui(M)
        if f is not None and (f[0] < INS_C * v2 or (f[2].a < -INS_A - .1 and f[1] > .5 and M.t - M.tc > INS_B)):
            viol.append('insertion' if getattr(M, 'man_par', None) == 'systeme' else 'insertion conducteur')
    elif change or M.t - M.tc < W.DUREE_CHANGEMENT + 2:
        f = M.suiveur(M._tous(), M.s, W.W3.LONGUEUR, ks)
        if f is not None and vehicule(f[2]) and (f[0] < INS_C * v2 or (f[2].a < -INS_A - .1 and M.t - M.tc > INS_B)): viol.append('insertion')
    viol += M.occupe(s_av, M.s, M.t - DT, M.t)
    return viol


def contrefactuel(M0, U, vs, n=8):
    M = copy.deepcopy(M0); vs = list(vs)
    for k in range(min(n, len(U))):
        s_av = M.s; men = M.meneur(M._tous(), M.s, M.ego_voies()); M.step(float(U[k])); v2 = float(M.etat[0]); vs = vs[-6:] + [v2]
        if [x for x in violations(M, s_av, vs, men, v2) if x != 'coupé']: return True
        if M.fini: break
    return False


def bilan_demandes(J):
    D = J.get('demandes', []); manquees = sum(1 for i, v in enumerate(J['viol']) if [x for x in v if x != 'coupé'] and J['qui'][i] == 'systeme')
    return dict(demandes=len(D), utiles=sum(d['utile'] for d in D), fausses=sum(not d['utile'] and not d.get('blocage') for d in D),
                blocages=sum(bool(d.get('blocage')) for d in D), manquees=manquees)


def resume(J):
    n = len(J['t']); sys_ = sum(q == 'systeme' for q in J['qui']); st = J['statut']
    hs = [v for v in J['viol'] if [x for x in v if x != 'coupé']]; coupe = sum('coupé' in v for v in J['viol'])
    b = bilan_demandes(J); a = np.array(J['a']); en = (f"{J['energie'] / 3.6 / J['distance'] * 1e2:5.1f} kWh/100 km" if VEHICULE == 've' else f"{J['energie'] * 1e3 / W.W3.PCI / J['distance'] * 1e5:5.2f} L/100 km")
    return (f"{J['mode']:10s} route {J['graine']:4d} | {J['distance']:5.0f} m en {J['duree']:4.0f} s | {en} | changements {J['changements']} | "
            f"système {sys_ / n:4.0%} (demandes {b['demandes']} : {b['utiles']} utiles, {b['fausses']} fausses, {b['blocages']} blocages, {b['manquees']} pas manqués) | "
            f"garantis {st.count('garanti') / n:4.0%} | γ {np.mean(J['gamma']):.2f} γ autres {np.mean(J['gamma_autres']):.2f} | "
            f"pas hors sûreté {len(hs)} ({', '.join(sorted({x for v in hs for x in v if x != 'coupé'}))}) | coupé {coupe} | |a| {np.abs(a).mean():.2f}")


def chiffres(J):
    n = len(J['t']); a = np.array(J['a']); hs = [i for i, v in enumerate(J['viol']) if [x for x in v if x != 'coupé']]
    return dict(duree=J['duree'], distance=J['distance'], kwh100=J['energie'] / 3.6 / J['distance'] * 1e2, l100=J['energie'] * 1e3 / W.W3.PCI / J['distance'] * 1e5,
                systeme=sum(q == 'systeme' for q in J['qui']) / n, garantis=J['statut'].count('garanti') / n, hors_surete=len(hs),
                hors_surete_systeme=sum(J['qui'][i] == 'systeme' for i in hs), coupe=sum('coupé' in v for v in J['viol']), changements=J['changements'],
                types=sorted({x for i in hs for x in J['viol'][i] if x != 'coupé'}), acc=float(np.abs(a).mean()), acoups=float(np.sqrt(((np.diff(a) / DT) ** 2).mean())),
                par_type={x: sum(x in v for v in J['viol']) for x in ('vitesse', 'devant', 'distance', 'coupé', 'feu rouge', 'stop', 'insertion', 'piéton')},
                par_type_systeme={x: sum(x in v and J['qui'][i] == 'systeme' for i, v in enumerate(J['viol'])) for x in ('vitesse', 'devant', 'distance', 'coupé', 'feu rouge', 'stop', 'insertion', 'piéton')},
                statuts={k: J['statut'].count(k) for k in set(J['statut'])}, **bilan_demandes(J))


def eps_autres(journaux_obs):
    """L'erreur de l'a priori « il garde sa vitesse » : le quantile 95 % de |Δv| d'un usager en un pas (en unités de EYO)."""
    return float(np.quantile(np.abs(np.array(journaux_obs)), .95)) if journaux_obs else 1.


if __name__ == '__main__':
    quoi = sys.argv[1]; G = int(os.environ.get('GRAINE', 0)); NOM = os.environ.get('NOM', '')
    fm = os.path.join(DONNEES, f'vitesse4-modele-{G}{NOM}.npz'); fa = os.path.join(DONNEES, f'vitesse4-autres-{G}{NOM}.npz')
    fj = os.path.join(DONNEES, f'vitesse4-apprentissage-{G}{NOM}.json'); fr = os.path.join(DONNEES, f'vitesse4-reprise-{G}{NOM}.json')
    def charge(f, E):
        z = np.load(f); return {k: jnp.array(z[k]) if k in z else E[k] for k in E}
    if quoi == 'apprend':
        # reprise : après chaque trajet, les deux modèles et le journal ; relancé, il repart après le dernier trajet fini
        E, o = nouveau(); Ea, oa = nouveau_autres(); rng = np.random.default_rng(G); journaux = []; dvs = []; t0 = time.time(); debut = 0
        nd, npart = int(os.environ.get('DEMOS', 10)), int(os.environ.get('PARTAGES', 20))
        routes = [1000 * (G + 1) + i for i in range(nd + npart)]   # routes d'apprentissage ; 4 pour le réglage ; 26 à 30 réservées à la mesure
        if os.path.exists(fr):
            z = json.load(open(fr)); debut = z['fait']; journaux = z['journaux']; dvs = z['dvs']; E = charge(fm, E); Ea = charge(fa, Ea)
            rng.bit_generator.state = z['rng']; print(f'reprise : {debut} trajets faits', flush=True)
        for i in range(debut, len(routes)):
            r = routes[i]; mode = 'conducteur' if i < nd else 'partage'
            eps0 = C3.eps_a_priori(journaux) if journaux else [1., 1.]; epsa = eps_autres(dvs)
            if mode == 'conducteur': E, Ea, J = trajet(r, E, o, Ea, oa, eps0, epsa, 'conducteur', rng=rng, bruit=.3, vk=float(rng.uniform(.85, 1.05)))
            else: E, Ea, J = trajet(r, E, o, Ea, oa, eps0, epsa, 'partage', rng=rng, vt=C3.valeur_terminale(journaux))
            if mode == 'conducteur': dvs = (dvs + J.get('dvs', []))[-20000:]   # l'erreur de l'a priori des autres, vue en démonstration
            journaux.append({k: J[k] for k in ('graine', 'mode', 's', 'v', 'e')})
            np.savez(fm, **{k: np.asarray(x) for k, x in E.items()}); np.savez(fa, **{k: np.asarray(x) for k, x in Ea.items()})
            json.dump(dict(eps_a_priori=C3.eps_a_priori([j for j in journaux if j['mode'] == 'conducteur']), eps_autres=epsa,
                           valeur_terminale=C3.valeur_terminale(journaux), journaux=[resume(J)]), open(fj + '.tmp', 'w')); os.replace(fj + '.tmp', fj)
            json.dump(dict(fait=i + 1, journaux=journaux, dvs=dvs, rng=rng.bit_generator.state), open(fr + '.tmp', 'w')); os.replace(fr + '.tmp', fr)
            print(f'{i:2d}', resume(J), f'agents {K.nb(E)} / autres {K.nb(Ea)} {time.time() - t0:.0f}s', flush=True)

    if quoi == 'mesure':
        # une seule fois, sur les routes réservées. Chaque route part des modèles appris (les agents apprennent en route).
        # VARIANTES : conducteur (seul), partage. APPRIS=0 : les autres usagers « gardent leur vitesse » (a priori seul, la
        # logique de la version 3) ; APPRIS=1 : leur réaction apprise. Reprenable : une ligne par (route, variante) faite.
        E0, o = nouveau(); E0 = charge(fm, E0); Ea0, oa = nouveau_autres(); Ea0 = charge(fa, Ea0)
        A = json.load(open(fj)); eps0, epsa, vt = A['eps_a_priori'], A['eps_autres'], A['valeur_terminale']
        et = os.environ.get('ETIQUETTE', '' if APPRIS else '-apriori')
        fo = os.path.join(DONNEES, f'vitesse4-mesure-{G}{NOM}{et}.json'); R = json.load(open(fo)) if os.path.exists(fo) else []
        fait = {(x['route'], x['variante']) for x in R}
        for r in [int(x) for x in os.environ.get('ROUTES', '26,27,28,29,30').split(',')]:
            for v in os.environ.get('VARIANTES', 'conducteur,partage').split(','):
                if (r, v) in fait: continue
                _, _, J = trajet(r, E0, o, Ea0, oa, eps0, epsa, v, apprend=(v == 'partage'), rng=np.random.default_rng(r), vt=vt)
                print(resume(J), flush=True)
                R.append(dict(route=r, variante=v, appris=APPRIS, **chiffres(J)))
                json.dump(R, open(fo + '.tmp', 'w'), indent=1); os.replace(fo + '.tmp', fo)
