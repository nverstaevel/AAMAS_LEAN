"""Version 5 : la vitesse, la voie et le volant, ensemble. Deux groupes d'agents qui coopèrent par leurs criticités.

- Le plan lent (celui de la version 4, toutes les 0,5 s, 10 s d'horizon) : l'agent « voiture » (kCELL de la vitesse et de
  l'énergie), les agents des autres usagers (kCELL commun), les agents contraintes de l'infrastructure et des usagers, les
  coûts multi-objectifs (progrès, énergie, confort, gêne causée, bonne voie). Il choisit la consigne d'accélération et la
  manœuvre (rester, à gauche, à droite).
- Le plan rapide (celui du volant, toutes les 0,1 s, 2,5 s d'horizon) : l'agent « direction » (kCELL de la réponse au
  volant), les agents contraintes du règlement n° 79 (rester dans le couloir : sa voie, ou les deux voies pendant un
  changement annoncé ; 3 m/s² latéraux ; à-coup ≤ 5 m/s³), la marge à tube. Il suit la position latérale que suppose le
  plan lent (le centre de la voie, ou la courbe du changement), à la vitesse que prévoit le plan lent.

Coopération par criticité (AMAS/Criticite.lean, AideLePlusCritiqueDuVoisinage). Chaque agent porte une criticité entre 0
et 1. Le voisinage des deux agents de commande : l'accélérateur voit les agents contraintes longitudinaux, les coûts, et
l'agent « tenue » du volant ; le volant voit les agents latéraux. Quand le volant ne peut pas garantir son couloir (son
plan n'est pas garanti, et l'agent le plus critique est latéral), sa criticité « tenue » monte ; l'accélérateur l'aide :
il ajoute à son plan une vitesse plafond sur les 2,5 s qui viennent (10 % sous la vitesse prévue), ce qui fait baisser
l'accélération latérale ; la hausse qu'il cause (progrès, une criticité molle) reste sous celle qu'il aide. Si c'est un
changement de voie que le volant ne peut pas tenir, l'agent « manœuvre » y renonce tant qu'il n'a pas commencé.
L'agent « adhérence » (cercle d'adhérence : √(ax² + ay²) / (μ g), μ supposé sec, le système ne voit pas le mouillé) est
montré ; il n'agit pas encore.

Le relais avec le conducteur : le système conduit (pédales et volant) tant que les deux plans savent (leur premier pas est
couvert par leurs agents, et un plan existe) ; sinon il rend tout au conducteur.

usage, depuis scripts/commande :
  venv/bin/python vitesse5/conseil.py apprend    (DEMOS=2, PARTAGES=6, GRAINE=0)
  venv/bin/python vitesse5/conseil.py mesure     (ROUTES=36,37,38,39,40)
"""
import os, sys, json, time, copy, importlib.util, numpy as np, jax, jax.numpy as jnp, cvxpy as cp
ici = os.path.dirname(os.path.abspath(__file__)); racine = os.path.dirname(ici)
sys.path.insert(0, racine)
import kcell as K
def _charge(nom, chemin, chemins=()):
    # chaque version a son « monde » et son « conseil » : on les charge sans que l'un masque l'autre
    sys.modules.pop('monde', None)
    for c in chemins: sys.path.insert(0, os.path.join(racine, c))
    sp = importlib.util.spec_from_file_location(nom, os.path.join(racine, chemin)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    for c in chemins: sys.path.remove(os.path.join(racine, c))
    return m
W = _charge('monde5', 'vitesse5/monde.py')
C4 = _charge('conseil4', 'vitesse4/conseil.py', ('vitesse4',))
CV = _charge('conseilvolant', 'volant/conseil.py', ('volant',))

DT, DTL, T, TL = W.DT, C4.DT, CV.T, C4.T
NL = int(round(DTL / DT))                     # pas rapides par pas lent
LV, DEMI = W.LV, W.DEMI
ALAT, SECOUSSE, DMAX = CV.ALAT, CV.SECOUSSE, W.DMAX
C4.TOL['tenue'] = .05; C4.ECHELLE['tenue'] = 3.
POIDS_V = {**dict(centrage=1., confort=.05, volant=200.), **json.loads(os.environ.get('POIDS_V', '{}'))}
TOL_V = dict(couloir=.02, lateral=.05)
DONNEES = C4.DONNEES


# ------------------------------------------------------------------ la borne conforme adaptative (AMAS/Conforme.lean)
# Chaque groupe d'agents (la voiture : Δv et énergie ; les autres usagers : Δv ; la direction : vy, r, angle) garde une
# échelle q par composante, en logarithme : la marge est l'erreur annoncée × exp(q). Après chaque pas, le score
# log(|erreur réelle| / erreur annoncée) est comparé à q : raté → q monte de γ(1 − α), sinon baisse de γα (borneC). Le
# taux de ratés tend vers α sur toute suite d'erreurs (rates_proches). Désactivée si CONFORME est vide.
CONFORME = os.environ.get('CONFORME', ''); ALPHA_C = float(CONFORME or 0.); GAMMA_C = float(os.environ.get('GAMMA_C', .2))


class Conf:
    def __init__(self, n): self.q = np.zeros(n); self.n = 0; self.r = np.zeros(n)
    def ech(self): return np.exp(self.q) if CONFORME else np.ones_like(self.q)
    def maj(self, err, eps):
        if not CONFORME: return
        sc = np.log(np.maximum(np.abs(np.asarray(err, float)) / np.maximum(np.asarray(eps, float), 1e-12), 1e-6))
        rate = sc > self.q; self.q = self.q + GAMMA_C * np.where(rate, 1 - ALPHA_C, -ALPHA_C); self.n += 1; self.r += rate


CF = dict(voiture=Conf(2), autres=Conf(1), volant=Conf(3))


def cf_etat(): return {k: dict(q=c.q.tolist(), n=c.n, rates=c.r.tolist()) for k, c in CF.items()}


def cf_charge():   # le départ des échelles : 0 (log), ou celles d'une calibration (CONF0 : fichier json) ; compteurs à zéro
    for k, c in CF.items():
        c.q = np.array(json.load(open(os.environ['CONF0']))[k]['q']) if os.environ.get('CONF0') else np.zeros_like(c.q); c.n = 0; c.r = np.zeros_like(c.q)


_lin4, _autres4 = C4.lin, C4.suite_autres
def _lin_conf(*a):
    r = list(_lin4(*a)); r[3] = r[3] * jnp.asarray(CF['voiture'].ech()); return tuple(r)
def _autres_conf(*a):
    r = list(_autres4(*a)); r[2] = r[2] * float(CF['autres'].ech()[0]); return tuple(r)
if CONFORME: C4.lin, C4.suite_autres = _lin_conf, _autres_conf


# ------------------------------------------------------------------ le plan lent : celui de la version 4
# CHANGE_ANCIEN=1 : le comportement d'avant le 14 décembre 2026. Le clignotant comptait comme une voie occupée (Monde._occupation) : la
# contrainte « insertion » (la voiture de derrière, sur la voie visée) disparaissait juste avant le départ, et « garanti » ne la couvrait pas.
# Depuis : elle tient du clignotant à la fin du changement, dès le premier pas au départ ; un changement ne part, et ne s'annonce de plein
# gré, que si son plan est entièrement garanti ; à l'arrêt trop loin d'un stop, la voiture avance au pas si ce plan-là est garanti.
CHANGE_ANCIEN = os.environ.get('CHANGE_ANCIEN', '') == '1'
# PLACE=0 : sans les trois règles ajoutées ensuite (14 décembre 2026), car exiger un départ garanti laissait la voiture au bout de la
# mauvaise voie, sans place pour un changement garanti. Les valeurs sont des choix, pas des mesures.
# 1. Dans la mauvaise voie (tournant, fin de voie), s'arrêter PLACE_M mètres plus tôt par voie à traverser. Une contrainte de plus ; la ligne
#    dure reste celle d'avant pendant le changement. Si la voiture ne peut plus s'arrêter si tôt, la ligne recule d'autant (ligne_voie).
# 2. Ne commencer un changement que si le plan parcourt au moins CHANGE_M mètres pendant sa durée ; sous 1,5 m/s il dure plus longtemps.
# 3. L'agent « attente » : sa criticité monte avec le temps passé arrêté, et atteint 1 au bout de ATTENTE s sans raison, ou de ATTENTE_VOIE s
#    dans la mauvaise voie sans pouvoir en changer (criticite_attente). Au-delà, aucun plan garanti ne l'aide : le relais rend la main jusqu'à 3 m/s.
# La règle de coopération (Criticite.lean, testée comme aideVerifiee de Tube.lean) :
# - avancer au pas est une aide à l'agent « progrès » ; elle n'est jouée que s'il est le plus critique et si le test réussit (avance) ;
# - un changement de voie est jugé de la même façon, contre le plan « rester », mais seulement compté (regle_change) : il est choisi par le coût,
#   parmi les plans garantis. Rendre la main sort du système : la règle et sa convergence n'en disent rien.
PLACE = os.environ.get('PLACE', '1') != '0' and not CHANGE_ANCIEN
PLACE_M, CHANGE_M, ATTENTE, ATTENTE_VOIE = 20., 12., 10., 20.
# REGLE=1 (défaut) : les aides respectent les hypothèses de Criticite.lean. REGLE=0 : la version publiée le 14 décembre 2026.
# - nul_ssi_coop : une criticité est nulle si et seulement si l'agent n'est en aucune situation non coopérative. Avant, une règle de sûreté tenue
#   avec toute sa marge affichait jusqu'à 0,98, parce que le plan roule au plus près de ce qui est permis. Maintenant : 0 tant qu'elle est tenue
#   avec toute la marge, puis ce qui lui manque ÷ son échelle.
# - Les niveaux sont des entiers (Criticite.cr) : 0 à 100 pour les molles, 101 à 200 pour les dures. Une dure en défaut passe avant toute molle.
#   Une molle sous 1 % compte comme servie : c'est notre seuil de situation non coopérative.
# - AideCritique : il existe un agent aidé, strictement moins critique après, et tout agent dont la criticité monte reste sous celle qu'il avait (aide).
REGLE = os.environ.get('REGLE', '1') != '0' and PLACE
DROITE = .1   # la criticité de l'agent « droite » (Code de la route, R412-9), par voie d'écart : un choix
DURES = {'vitesse', 'stop', 'feu', 'devant', 'distance', 'cede', 'insertion', 'voie', 'tenue', 'couloir', 'lateral', 'surete', 'savoir'}
def manque(jeu, ech): return 0. if jeu >= -1e-3 else float(min(-jeu / ech, 1.))
def niveau(nom, c): return 0 if c <= 0. else 100 + int(np.ceil(100 * min(c, 1.))) if nom in DURES else int(np.floor(100 * min(c, 1.) + 1e-9))
def aide(avant, apres, a=None):
    """La règle AideCritique, testée comme aideVerifiee (Tube.lean). Renvoie l'agent aidé, ou None. Sans a : le plus critique de ceux qui vont
    mieux (s'il échoue, tous échouent : les autres offrent une barre plus basse)."""
    x = {k: niveau(k, c) for k, c in avant.items()}; y = {k: niveau(k, c) for k, c in apres.items()}; tous = set(x) | set(y)
    mieux = [k for k in tous if y.get(k, 0) < x.get(k, 0) and (a is None or k == a)]
    if not mieux: return None
    a = max(sorted(mieux), key=lambda k: x[k])
    return a if all(y.get(b, 0) <= x.get(b, 0) or y.get(b, 0) < x[a] for b in tous) else None
def duree_change(v): return float(np.clip(-v + np.sqrt(v * v + 30.), W.DUREE, 8.)) if PLACE else W.DUREE   # 15 m en accélérant à 1 m/s²
class Lent(C4.Conseil):
    """Le plan de la version 4, avec la manœuvre lue sur le monde (self.M.man) et la vitesse plafond que demande le volant."""
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw); self.vcap = None; self.prudent = not CHANGE_ANCIEN; self.lignes = {}

    def __call__(self, v, up):
        U, c, P = super().__call__(v, up)
        if self.prudent and c is None and v < .1 and P['statut'] == 'garanti' and float(U[0]) < .2 and self.stop_devant():
            Q = self.avance(P, v, up)
            if Q is not None: P = Q; self.U = P['U']; U = np.asarray(P['U'])
        if c is not None and self.plans.get(None) is not None:   # le comptage seulement : changer aide-t-il le plus critique, sans rendre personne aussi critique ?
            av, ap = self.crits_plan(self.plans[None]), self.crits_plan(P); a = max(av, key=av.get)
            self.regle_change = (P.get('aide'), None, P.get('aide') is not None) if REGLE else (a, round(av[a], 3), aide_verifiee(av, {**dict.fromkeys(av, 0.), **ap}, a, 100))
        return U, c, P

    def molles(self, V, S, E, U, gene=0., kf=None):
        """Les criticités molles d'un plan, en moyenne sur l'horizon : progrès, confort, énergie (moyenne glissante prolongée par le plan, la vitesse et
        l'altitude acquises déduites), gêne causée ; et, pour la voie kf où il finit, la place (la bonne voie plus loin) et la droite (rouler à droite)."""
        M = self.M; borne = lambda x: float(np.clip(x, 0., 1.)); V, S, E, U = [np.asarray(x, float) for x in (V, S, E, U)]; v0 = float(M.etat[0])
        vd = np.array([max(float(C4.at(self.Rg['vdes'], s)), .1) for s in S]); al, be = self.vt; z = lambda s: float(np.interp(s, np.arange(len(self.Rg['z'])), np.asarray(self.Rg['z'])))
        net = (E.sum() - al * (V[-1] ** 2 - v0 ** 2) - be * (z(S[-1]) - z(M.s))) * 1e3 / 3.6 / max(S[-1] - M.s, 5.); q = .98 ** TL
        out = dict(progres=borne(np.mean(np.clip(1. - V / vd, 0., 1.))), confort=borne(np.mean(np.abs(U)) / 2.), gene=borne(gene / 4.),
                   energie=borne(q * (self.crit.get('energie', 0.) + .5) + (1 - q) * net / C4.C3.CONSO_REF - .5))
        if kf is not None:
            lo, hi = W.W4.voies(M.R, M.s); i = int(np.searchsorted(M.R['ints'], M.s)); pl = 0.; fv = W.W4.fin_voie(M.R, kf, M.s, 400.)
            if i < len(M.R['inters']) and M.R['inters'][i].get('voie_tourne') is not None and M.R['inters'][i]['s'] - M.s < 300: pl = abs(kf - M.R['inters'][i]['voie_tourne']) * (1. - (M.R['inters'][i]['s'] - M.s) / 300.)
            if fv is not None: pl = max(pl, 1. - (fv - M.s) / 400.)
            out.update(place=borne(pl), droite=borne(DROITE * (kf - lo)))
        return out

    def aide_change(self, P0, P, c):
        """Un changement de voie n'est proposé que s'il est une aide, jugée contre le plan « rester »."""
        if not REGLE: return True
        n = lambda P, kf: {**{n: manque(j, C4.ECHELLE.get(n, 3.)) for n, j in P['jeux'].items()}, **self.molles(P['V'], P['S'], P['E'], P['U'], P['gene'], kf)}
        a = aide(n(P0, self.M.k), n(P, c)); self.M.juges = getattr(self.M, 'juges', 0) + 1
        if a is None: self.M.refuses = getattr(self.M, 'refuses', 0) + 1
        P['aide'] = a; return a is not None

    def aide_savoir(self, av, ap):
        if not REGLE: return True
        def n(x):
            rows, g, V, S, E, U, up = x; j = {}
            for _, b, nom, _ in rows: j[nom] = min(j.get(nom, 10.), b)
            return {**{n: manque(b, C4.ECHELLE.get(n, 3.)) for n, b in j.items()}, 'savoir': manque(float(g[0]) - .5, .5), **self.molles(V, S, E, U)}
        return aide(n(av), n(ap), 'savoir') is not None

    def crits_plan(self, P, k=-1):
        """Les criticités que prévoit un plan : les dures (1 − jeu ÷ échelle, marge comprise, sur l'horizon), le progrès au pas k (la fin du
        plan par défaut), le confort du premier pas, la gêne. L'énergie, moyenne lente, ne change pas d'un pas à l'autre : elle est laissée égale."""
        borne = lambda x: float(np.clip(x, 0., 1.)); vd = max(float(C4.at(self.Rg['vdes'], float(P['S'][k]))), .1); u = float(P['U'][0])
        return {**{n: manque(j, C4.ECHELLE.get(n, 3.)) if REGLE else borne(1. - j / C4.ECHELLE.get(n, 3.)) for n, j in P['jeux'].items()}, 'progres': borne(1. - float(P['V'][k]) / vd),
                'confort': borne(abs(u) / 2.), 'gene': borne(P['gene'] / 4.)}

    def ligne_voie(self, ligne, occ, n):
        M = self.M; v = float(M.etat[0])
        if not PLACE or M.man is not None or n == 0 or any(o != {M.k} for o in occ): return ligne
        c = (round(ligne), M.k); L = self.lignes.get(c)
        if L is None or M.s + v * v / 6. > L: L = self.lignes[c] = min(ligne, max(ligne - n * PLACE_M, M.s + v * v / 3. + 2.))   # retenue, pour ne pas glisser quand on tarde à freiner
        return L

    def finira(self, occ, P):
        n = sum(len(o) > 1 for o in occ); return not PLACE or float(P['S'][n - 1]) - self.M.s >= CHANGE_M

    def criticite_attente(self, v, P):
        """L'agent « attente ». Il ne compte pas le temps passé arrêté pour une bonne raison (feu, stop, usager devant ou qui croise), sauf si c'est
        la contrainte « voie » qui retient la voiture : elle est alors dans la mauvaise voie, et attendre ne l'aidera pas. Plus de 1 : à bout."""
        M = self.M; self.immobile = self.immobile + DTL if v < .3 else 0.
        voie = bool(P['jeux']) and 'voie' in P['jeux'] and min(P['jeux'], key=P['jeux'].get) == 'voie'; d = M.devant()
        tient = any(-1 < I['s'] - 3 - M.s < 40 and ((I['type'] == 'feu' and W.W3.feu(I, M.t)[0] != 'vert') or (I['type'] == 'stop' and M.ego_marque < j)) for j, I in enumerate(M.R['inters'])) \
            or (d is not None and d[0] < 15) or any(c['p_in'] - M.s < 15 and c['t0'] - M.t < 8 for c in M.conflits(M.s, v))
        return self.immobile / ATTENTE if not tient else self.immobile / ATTENTE_VOIE if voie else 0.

    def attend_trop(self, v, P):
        """Appelé à chaque pas lent quand le système conduit : l'agent « attente » est-il à bout ? Alors le relais rend la main jusqu'à 3 m/s."""
        if not PLACE: return False
        if self.bloque is not None:
            if v > 3.: self.bloque = None
            return self.bloque is not None
        if self.criticite_attente(v, P) > 1.: self.bloque, self.immobile = 'attente', 0.; self.M.blocages = getattr(self.M, 'blocages', 0) + 1
        return self.bloque is not None

    def stop_devant(self):
        M = self.M; return any(I['type'] == 'stop' and M.ego_marque < j and 1. < I['s'] - 3. - M.s < 20. for j, I in enumerate(M.R['inters']))

    def avance(self, P, v, up):
        """À l'arrêt avant un stop, trop loin de la ligne : avancer au pas. Le QP remettait toujours l'avance à plus tard. Deux pas d'accélération
        puis l'arrêt ; accepté seulement si toutes les contraintes tiennent avec toute la marge, comme n'importe quel plan garanti, et si c'est une
        aide au sens de Criticite.lean."""
        M = self.M; occ = [{M.k}] * TL
        for u0, fin in [(u0, fin) for u0 in (1., .8, .6, .4) for fin in (0., .2, .5, 1.)]:   # fin : le frein qui tient la voiture arrêtée ensuite
            U = jnp.array([u0, u0] + [-u0] * 2 + [-fin] * (TL - 4))
            V, S, Ee, eps, g, GV, GS, _ = [np.asarray(x) for x in C4.lin(self.E, self.o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(M.s), U, self.eps0)]
            Mv = np.cumsum(eps[:, 0]); Ms = np.cumsum(Mv) * DTL; rows = self.contraintes(occ, self.autres(occ, S, V), V, S, Mv, Ms, 1., GV, GS); jeu = min([b for _, b, _, _ in rows] + [10.])
            if jeu < -1e-3 or g[0] < .5: continue
            jeux = {}
            for _, b, nom, _ in rows: jeux[nom] = min(jeux.get(nom, 10.), b)
            Q = {**P, 'U': U, 'V': V, 'S': S, 'E': Ee, 'eps': eps, 'g': g, 'Mv': Mv, 'Ms': Ms, 'jeu': jeu, 'jeux': jeux}
            # la règle de coopération : le progrès est le plus critique, il le devient strictement moins, et personne ne devient aussi critique que lui
            av, ap = {**self.crits_plan(P, 0), 'progres': 1. - v / max(float(C4.at(self.Rg['vdes'], M.s)), .1)}, self.crits_plan(Q, 0)
            if (aide(av, ap, 'progres') is None) if REGLE else (max(av, key=av.get) != 'progres' or not aide_verifiee(av, ap, 'progres', 100)): M.avances_refusees = getattr(M, 'avances_refusees', 0) + 1; continue
            M.avances = getattr(M, 'avances', 0) + 1
            return Q
        return None

    def manoeuvres(self):
        M = self.M; v = float(M.etat[0])
        if M.man is not None:
            k0, k1, t0, Tm = M.man; reste = int(np.ceil(max(t0 + Tm - M.t, 0.) / DTL))
            return [('continue', None, [{k0, k1} if k < reste else {k1} for k in range(TL)])]
        out = [('reste', None, [{M.k}] * TL)]
        lo, hi = W.W4.voies(M.R, M.s)
        if self.interdit is None or M.t > self.interdit:
            for c, nom in ((M.k + 1, 'gauche'), (M.k - 1, 'droite')):
                if lo <= c <= hi and W.W4.voie_ok(M.R, c, M.s - W.W3.LONGUEUR, M.s + max(v, 5.) * W.DUREE + 20):
                    n = int(np.ceil(duree_change(v) / DTL)); out.append((nom, c, [{M.k, c} if k < n else {c} for k in range(TL)]))
        return out
    interdit = None

    aide = {}   # AIDE : usager devenu critique (il vient de surprendre) -> instant jusqu'où on l'aide

    def contraintes(self, occ, objs, V, S, Mv, Ms, a, GV, GS):
        if AIDE and self.aide:
            # aider l'agent critique : pour un usager qui vient de sortir de sa marge, le pire cas (il freine à fond) sur les
            # AIDE_K premiers pas lents, au lieu du seul premier ; au-delà, sa suite prévue, comme les autres
            objs = [d if self.aide.get(d['O']['id'], -1.) < self.M.t else
                    {**d, 'S': np.concatenate([d['Slo'][:AIDE_K], d['S'][AIDE_K:]]), 'V': np.concatenate([d['Vlo'][:AIDE_K], d['V'][AIDE_K:]])} for d in objs]
        rows = super().contraintes(occ, objs, V, S, Mv, Ms, a, GV, GS)
        if self.vcap is not None:   # l'agent « tenue » du volant : la vitesse plafond qu'il demande, sur les pas qu'il couvre
            for k, vc in enumerate(self.vcap):
                if k < TL and np.isfinite(vc): rows.append((GV[k], vc - V[k] - a * Mv[k], 'tenue', k))
        if self.frein is not None:   # AIDE_V : le freinage demandé par le volant, à heure fixe, sur son horizon (2,5 s) ; il s'éteint seul
            t0, v0, b = self.frein
            for k in range(TL):
                tau = self.M.t - t0 + DTL * (k + 1)
                if tau <= H_VOLANT + 1e-6: rows.append((GV[k], max(v0 - b * max(tau - AIDE_V_DELAI, 0.), 1.) + C4.TOL['tenue'] - V[k] + (1. - a) * Mv[k], 'tenue', k))
        return rows
    frein = None


# ------------------------------------------------------------------ le plan rapide : le volant, dans le couloir
# FIGE=1 : la marge du volant se sert de la dérivée du modèle à poids entre agents et couverture figés. Le théorème erreur_corrigee
# (Tube.lean) demande la sensibilité de la vraie boucle corrigée ; celle du mélange y ajoute la variation des poids, énorme quand deux
# agents voisins se contredisent, et que la voiture n'a pas. Reste une estimation, pas une borne prouvée (juge_derivee.py : plus
# proche de la vraie voiture dans 121 pertes bien couvertes sur 128, mais marge plus petite que la vraie dans 28). Le plan et
# l'optimiseur, eux, gardent la dérivée complète.
FIGE = os.environ.get('FIGE', '') == '1'
def pas_fige(E, o, v, vy, r, da, dc, eps0):
    """CV.pas : mêmes valeurs, mais la dérivée ignore la variation des poids et de la couverture."""
    y, I = K.predit(E, o, CV.entree(v, vy, r, da, dc)); dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30)); fige = jax.lax.stop_gradient
    g = fige(jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])); w = fige(I['w'])
    sig = 2 * (w[:, None] * jnp.sqrt(E['V'][I['I']])).sum(0); d = g * (w[:, None] * I['yi']).sum(0) * CV.EY
    return vy + d[0], r + d[1], da + d[2], (g * sig + (1 - g) * eps0) * CV.EY, g


def un_pas(E, o, z, v, kap, dc, eps0, pas=None):
    """Un pas du volant depuis z = (vy, r, angle, y, cap) : la réponse de la voiture (apprise), puis la géométrie (donnée) :
    y la position latérale (centre de la voie de droite en 0), d'après la courbure de la route."""
    vy, r, da, y, ep = z
    vy2, r2, da2, eps, g = (pas or CV.pas)(E, o, v, vy, r, da, dc, eps0)
    ep2 = ep + ((r + r2) / 2 - kap * v) * DT
    y2 = y + (v * jnp.sin((ep + ep2) / 2) + (vy + vy2) / 2) * DT
    ay = (vy2 - vy) / DT + v * (r + r2) / 2
    return jnp.stack([vy2, r2, da2, y2, ep2]), ay, eps, g


def plan_v(E, o, z0, Vk, Kk, U, eps0):
    def f(z, x):
        dc, v, kap = x
        z2, ay, eps, g = un_pas(E, o, z, v, kap, dc, eps0)
        q = pas_fige if FIGE else None
        A = jax.jacfwd(lambda z: un_pas(E, o, z, v, kap, dc, eps0, q)[0])(z); B = jax.jacfwd(lambda u: un_pas(E, o, z, v, kap, u, eps0, q)[0])(dc)
        return z2, (z2[3], z2[4], ay, eps, g, A, B)
    return jax.lax.scan(f, z0, (U, Vk, Kk))[1]


def lin_v(E, o, z0, Vk, Kk, U, eps0):
    y, ep, ay, eps, g, A, B = plan_v(E, o, z0, Vk, Kk, U, eps0)
    J = jax.jacfwd(lambda U: plan_v(E, o, z0, Vk, Kk, U, eps0)[:3])(U)
    return y, ep, ay, eps, g, A, B, J[0], J[1], J[2]
lin_v = jax.jit(lin_v, static_argnums=1)


class QPVolant:
    """Le problème du volant, construit et compilé une seule fois (cvxpy, paramètres DPP) : à chaque pas, seules les valeurs
    changent. Deux versions : stricte (contraintes dures, pour les fractions de marge 1 et 0,5) et souple (écarts payés,
    fraction 0). Même problème que la construction pas à pas d'avant (PARAM=0 pour la retrouver)."""
    def __init__(self):
        self.p = p = dict(Gy=cp.Parameter((T, T)), Ga=cp.Parameter((T, T)), gp=cp.Parameter(T), y=cp.Parameter(T), ay=cp.Parameter(T), yr=cp.Parameter(T),
                          ep=cp.Parameter(), U0=cp.Parameter(T), da0=cp.Parameter(1), hist=cp.Parameter(5),
                          bhi=cp.Parameter(T), blo=cp.Parameter(T), blh=cp.Parameter(T), bll=cp.Parameter(T), umax=cp.Parameter(T))
        self.pb = {}
        for souple in (False, True):
            du = cp.Variable(T); esec = cp.Variable(5, nonneg=True); Un = p['U0'] + du; ayn = p['ay'] + p['Ga'] @ du; yn = p['y'] + p['Gy'] @ du
            ays = cp.hstack([p['hist'], ayn]); sec = (ays[5:] - ays[:-5]) / .5; dU = cp.diff(cp.hstack([p['da0'], Un]))
            cout = (POIDS_V['centrage'] * cp.sum_squares(yn - p['yr']) + POIDS_V['confort'] * cp.sum_squares(ayn) + POIDS_V['volant'] * cp.sum_squares(dU)
                    + 2. * cp.square(p['ep'] + p['gp'] @ du) + 1e2 * cp.sum(esec))
            e = [cp.Variable(T, nonneg=True) for _ in range(4)] if souple else [0.] * 4
            cons = [cp.abs(du) <= CV.RAYON, cp.abs(dU) <= W.DRATE * DT * 1.5, cp.abs(sec[5:]) <= SECOUSSE, cp.abs(sec[:5]) <= SECOUSSE + esec,
                    Un <= p['umax'], Un >= -p['umax'],
                    p['Gy'] @ du <= p['bhi'] + e[0], -p['Gy'] @ du <= p['blo'] + e[1], p['Ga'] @ du <= p['blh'] + e[2], -p['Ga'] @ du <= p['bll'] + e[3]]
            if souple: cout = cout + 1e3 * sum(cp.sum(x) for x in e)
            self.pb[souple] = (cp.Problem(cp.Minimize(cout), cons), du, e)

    def resout(self, a, y, ep, ay, Gy, Gp, Ga, Mey, May, Mu, ylo, yhi, yr, U0, da0, hist):
        p = self.p; tc, tl = TOL_V['couloir'], TOL_V['lateral']
        for k, v in (('Gy', Gy), ('Ga', Ga), ('gp', Gp[-1]), ('y', y), ('ay', ay), ('yr', yr), ('ep', float(ep[-1])), ('U0', U0), ('da0', np.array([da0])), ('hist', np.array(hist[1:6])),
                     ('bhi', yhi - y - a * Mey - tc), ('blo', y - ylo - a * Mey - tc), ('blh', ALAT - ay - a * May - tl), ('bll', ALAT + ay - a * May - tl), ('umax', DMAX - a * Mu)):
            p[k].value = np.asarray(v, dtype=float)
        pb, du, e = self.pb[a == 0.]
        pb.solve(solver=cp.CLARABEL)
        if pb.status not in ('optimal', 'optimal_inaccurate'): return None, None
        return du.value, (float(sum(np.sum(x.value) for x in e)) if a == 0. else 0.)
_QP = None
def qp_volant():
    global _QP
    if _QP is None: _QP = QPVolant()
    return _QP
# Clarabel garde sa mise à l'échelle et sa dernière solution d'un problème au suivant : sans remise à neuf, un trajet dépend de ceux joués
# avant lui dans le même processus. SOLVEUR_GARDE=1 : comme avant le 14 décembre 2026, pour rejouer les mesures faites ainsi.
SOLVEUR_GARDE = os.environ.get('SOLVEUR_GARDE', '') == '1'
def solveurs_neufs():
    global _QP
    if not SOLVEUR_GARDE: _QP = None; C4._QPL.clear()
PARAM = os.environ.get('PARAM', '1') == '1'


# RAPPROCHE_V : quand la première consigne du volant sort de ce que les agents connaissent, la ramener vers la consigne connue la plus
# proche. 1 : seulement si le plan obtenu est garanti à pleine marge. 2 : aussi si aucune marge ne baisse (la règle du plan de vitesse ;
# le plan n'est alors pas garanti). Vide : rendre la main, comme dans toutes les mesures jusqu'au 13 décembre 2026.
RAPPROCHE_V = os.environ.get('RAPPROCHE_V', '')
couverture = jax.jit(lambda E, o, v, vy, r, da, dcs, eps0: jax.vmap(lambda dc: CV.pas(E, o, v, vy, r, da, dc, eps0)[4])(dcs), static_argnums=1)


class Volant:
    """L'agent « direction » et ses agents contraintes : rester dans le couloir, ≤ 3 m/s² latéraux, à-coup ≤ 5 m/s³."""
    def __init__(self, E, o, M, eps0):
        self.E, self.o, self.M, self.eps0 = E, o, M, jnp.array(eps0); self.U = jnp.zeros(T)

    def horizon(self, Vl, Sl):
        """La vitesse et la position prévues par le plan lent, ramenées au pas du volant ; la courbure ; le couloir et la
        position visée à chaque pas."""
        M = self.M; tl = DTL * np.arange(0, TL + 1); tk = DT * np.arange(1, T + 1)
        Vk = np.interp(tk, tl, np.concatenate([[float(M.etat[0])], Vl])); Sk = np.interp(tk, tl, np.concatenate([[M.s], Sl]))
        Kk = np.array([M.kappa(s) for s in Sk]); ok = M.voies_ok(); lo_b, hi_b = [], []
        for k, s in enumerate(Sk):
            lo, hi = W.W4.voies(M.R, s); lo2, hi2 = W.W4.voies(M.R, max(s - 40, 0))   # le biseau d'une voie qui finit
            a, b = max(min(ok), min(lo, lo2)), min(max(ok), max(hi, hi2))
            if a > b: a = b = int(np.clip(M.k, min(lo, lo2), max(hi, hi2)))
            lo_b.append(a * LV - LV / 2 + DEMI); hi_b.append(b * LV + LV / 2 - DEMI)
        yr = np.array([M.yref(M.t + t) for t in tk])
        return Vk, Kk, np.array(lo_b), np.array(hi_b), yr

    def __call__(self, Vl, Sl, Mvl=None):
        M = self.M; E, o = self.E, self.o
        Vk, Kk, ylo, yhi, yr = self.horizon(Vl, Sl)
        Mvk = None if Mvl is None else np.interp(DT * np.arange(1, T + 1), DTL * np.arange(0, TL + 1), np.concatenate([[0.], np.asarray(Mvl)]))
        z0 = jnp.array([M.vy, M.r, M.da, M.y, M.epsi], dtype=jnp.float64)
        U = jnp.clip(jnp.concatenate([self.U[1:], self.U[-1:]]), -DMAX, DMAX)
        if abs(float(U[0]) - M.da) > .03: U = jnp.clip(U - float(U[0]) + M.da, -DMAX, DMAX)   # le plan d'avant est loin des roues (le conducteur conduisait) : on part d'elles
        hist = list(M.ay_hist); statut, ek = 'echec', None
        args = lambda U: (E, o, z0, jnp.array(Vk), jnp.array(Kk), U, self.eps0)
        for it in range(CV.N_SQP):
            y, ep, ay, eps, g, A, B, Gy, Gp, Ga = [np.asarray(x) for x in lin_v(*args(U))]
            (Mey, May, Mu), quelle = marges_v(eps, Vk, A, B, ay, ep, Mvk)
            if PARAM:
                r = None
                for a in (1.,) + CV.FRACTIONS:
                    try: d, ecart = qp_volant().resout(a, y, ep, ay, Gy, Gp, Ga, Mey, May, Mu, ylo, yhi, yr, np.asarray(U), float(M.da), hist)
                    except cp.SolverError: continue
                    if d is not None: r = (a, d, ecart); break
                if r is None: statut = 'echec'; break
                a, d, ecart = r; U = jnp.clip(U + jnp.array(d), -DMAX, DMAX)
                statut = 'garanti' if a == 1. else f'repli {a}'
                if a == 0. and ecart > 1e-2: statut = 'intenable'
                continue
            du = cp.Variable(T); Un = np.asarray(U) + du; ayn = ay + Ga @ du; yn = y + Gy @ du
            # l'à-coup sur 0,5 s : les 5 premières fenêtres mêlent le passé mesuré (déjà joué, parfois au-delà) ; elles sont
            # tenues au mieux (un écart payé), les suivantes strictement
            ays = cp.hstack([np.array(hist[1:]), ayn]); sec = (ays[5:] - ays[:-5]) / .5; esec = cp.Variable(5, nonneg=True)
            cout = (POIDS_V['centrage'] * cp.sum_squares(yn - yr) + POIDS_V['confort'] * cp.sum_squares(ayn)
                    + POIDS_V['volant'] * cp.sum_squares(cp.diff(cp.hstack([np.array([float(M.da)]), Un]))) + 2. * cp.square(ep[-1] + Gp[-1] @ du))
            cout = cout + 1e2 * cp.sum(esec)
            base = [cp.abs(du) <= CV.RAYON, cp.abs(cp.diff(cp.hstack([np.array([float(M.da)]), Un]))) <= W.DRATE * DT * 1.5,
                    cp.abs(sec[5:]) <= SECOUSSE, cp.abs(sec[:5]) <= SECOUSSE + esec]
            r = None
            for a in (1.,) + CV.FRACTIONS:
                rows = self.contraintes(y, ay, Mey, May, a, Gy, Ga, ylo, yhi)
                ek = cp.Variable(len(rows), nonneg=True) if a == 0. else None
                cons = base + [Un <= DMAX - a * Mu, Un >= -DMAX + a * Mu] + [gr @ du <= b - TOL_V[nom] + (ek[i] if a == 0. else 0.) for i, (gr, b, nom, _) in enumerate(rows)]
                pb = cp.Problem(cp.Minimize(cout + (1e3 * cp.sum(ek) if a == 0. else 0.)), cons)
                try: pb.solve(solver=cp.CLARABEL)
                except cp.SolverError: continue
                if pb.status in ('optimal', 'optimal_inaccurate'): r = (a, du.value, rows); break
            if r is None: statut = 'echec'; break
            a, d, rows = r; U = jnp.clip(U + jnp.array(d), -DMAX, DMAX)
            statut = 'garanti' if a == 1. else f'repli {a}'
            if a == 0. and float(np.sum(ek.value)) > 1e-2: statut = 'intenable'
        y, ep, ay, eps, g, A, B, Gy, Gp, Ga = [np.asarray(x) for x in lin_v(*args(U))]
        (Mey, May, Mu), quelle = marges_v(eps, Vk, A, B, ay, ep, Mvk)
        rows = self.contraintes(y, ay, Mey, May, 1., Gy, Ga, ylo, yhi)
        jeux = {}
        for _, b, nom, _ in rows: jeux[nom] = min(jeux.get(nom, 10.), b)
        if min(jeux.values()) >= -1e-3: statut = 'garanti'
        elif statut == 'garanti': statut = 'invérifié'
        if RAPPROCHE_V and g[0] < .5 and float(M.etat[0]) > 1. and statut not in ('echec', 'intenable'):
            # la première consigne sort de la région des agents. Le théorème (Tube.lean, hc : Couvert) demande un plan couvert : on prend la
            # consigne connue la plus proche, le reste du plan inchangé à la vitesse de braquage près, et on revérifie tout à pleine marge.
            U1, da = np.asarray(U, float), float(M.da); dcs = np.clip(da + np.linspace(-.09, .09, 61), -DMAX, DMAX)
            ok = np.asarray(couverture(E, o, jnp.float64(M.etat[0]), z0[0], z0[1], z0[2], jnp.array(dcs), self.eps0)) >= .5
            if ok.any():
                U2 = U1.copy(); U2[0] = dcs[ok][np.argmin(np.abs(dcs[ok] - U1[0]))]
                for k in range(1, T): U2[k] = np.clip(U1[k], U2[k - 1] - W.DRATE * DT * 1.5, U2[k - 1] + W.DRATE * DT * 1.5)
                y2, ep2, ay2, eps2, g2, A2, B2, Gy2, Gp2, Ga2 = [np.asarray(x) for x in lin_v(*args(jnp.array(U2)))]
                (Mey2, May2, Mu2), q2 = marges_v(eps2, Vk, A2, B2, ay2, ep2, Mvk); j2 = {}
                for _, b, nom, _ in self.contraintes(y2, ay2, Mey2, May2, 1., Gy2, Ga2, ylo, yhi): j2[nom] = min(j2.get(nom, 10.), b)
                ays = np.concatenate([hist[1:], ay2]); sec2 = np.abs(ays[5:] - ays[:-5]) / .5
                tient = min(j2.values()) >= -1e-3 and np.all(np.abs(U2) <= DMAX - Mu2 + 1e-6) and np.all(sec2[5:] <= SECOUSSE + 1e-2)
                if g2[0] >= .5 and (tient or (RAPPROCHE_V == '2' and min(j2.values()) >= min(min(jeux.values()), 0.) - 1e-3)):
                    statut = 'garanti' if tient else 'invérifié'; U = jnp.array(U2); self.rapproches = getattr(self, 'rapproches', 0) + 1
                    y, ay, g, Mey, May, jeux, quelle = y2, ay2, g2, Mey2, May2, j2, q2
        self.U = U
        return np.asarray(U), dict(statut=statut, y=y, ay=ay, g=g, Mey=Mey, May=May, jeux=jeux, marge=quelle, Vk=Vk, ylo=ylo, yhi=yhi, yr=yr)

    def contraintes(self, y, ay, Mey, May, a, Gy, Ga, ylo, yhi):
        rows = []
        for k in range(T):
            rows.append((Gy[k], yhi[k] - y[k] - a * Mey[k], 'couloir', k)); rows.append((-Gy[k], y[k] - ylo[k] - a * Mey[k], 'couloir', k))
            rows.append((Ga[k], ALAT - ay[k] - a * May[k], 'lateral', k)); rows.append((-Ga[k], ALAT + ay[k] - a * May[k], 'lateral', k))
        return rows


AY_CIBLE, B_AIDE = 2.5, 2.
def vitesse_plafond(M, info_l):
    """L'aide de l'accélérateur au volant : une vitesse plafond sur les pas lents, celle qui ramène l'accélération latérale
    due à la courbure à 2,5 m/s², mais jamais plus vite à atteindre qu'en freinant à 2 m/s² (elle doit rester tenable)."""
    v0 = float(M.etat[0]); S = np.asarray(info_l['S']); cap = np.full(TL, np.inf)
    for k in range(TL):
        kap = max(abs(M.kappa(s)) for s in np.linspace(S[k - 1] if k else M.s, S[k], 4))
        if kap > 1e-4: cap[k] = max(np.sqrt(AY_CIBLE / kap), v0 - B_AIDE * DTL * (k + 1))
    return cap


def marges_v(eps, Vk, A, B, ay=None, ep=None, Mvk=None):
    """La marge du volant : celle du tube (l'écart corrigé par le correcteur) ou celle de la boucle ouverte (personne ne
    corrige), la plus petite en bout d'horizon. Chacune est une borne pour sa propre politique de secours ; on en choisit
    une par plan (jamais pas par pas), donc la garantie tient. Le tube peut diverger là où le modèle appris, linéarisé,
    rend le correcteur instable (en ville, à basse vitesse, là où les agents ont peu appris)."""
    eps = eps * CF['volant'].ech()[None, :]   # la borne conforme de la direction (1 si CONFORME est vide)
    Mt = CV.marges(eps, Vk, A, B); CV.TUBE = False; Mo = CV.marges(eps, Vk); CV.TUBE = True
    if np.all(np.isfinite(Mt[0])) and np.all(np.isfinite(Mt[1])) and Mt[0][-1] <= Mo[0][-1]: (Mey, May, Mu), quelle = Mt[:3], 'tube'
    else: (Mey, May, Mu), quelle = Mo[:3], 'ouverte'
    if Mvk is not None:
        # garanties croisées (Tube.lean, garanties_croisees) : le volant ne suppose pas la vitesse prévue, mais toute vitesse
        # dans la marge Mv que garantit le plan lent. ay ≈ v r : un écart δv change ay de (ay / v) δv ; il change la position
        # latérale de sin(cap) δv par seconde.
        May = May + np.abs(ay) / np.maximum(Vk, 1.) * Mvk
        Mey = Mey + np.cumsum(np.abs(np.sin(ep)) * Mvk * DT)
    return (Mey, May, Mu), quelle


NIVEAUX = 10
# Préavis (PREAVIS=1) : quand le plan lent ou celui du volant n'est plus garanti, le système ne conduit pas sur un plan non
# garanti. Il suit ses derniers plans garantis (le bouclier : un plan garanti tient sur tout son horizon, 10 s et 2,5 s) et
# prévient le conducteur. Il lui rend la main au bout de PREAVIS_TR secondes (le temps qu'on lui laisse pour reprendre), ou
# plus tôt si l'un des deux plans arrive au bout de son horizon. Si les plans redeviennent garantis avant, l'alerte est levée.
PREAVIS = os.environ.get('PREAVIS', '') == '1'; PREAVIS_TR = float(os.environ.get('PREAVIS_TR', 2.))
# PREAVIS_MODE : 'ancien' (suivre les derniers plans garantis, en boucle ouverte : essayé, fait pire sur la route 4, les plans
# cessent d'être garantis justement quand le monde sort des prévisions) ; 'courant' (continuer à replanifier, sur le meilleur plan
# en repli, en prévenant, et rendre la main au bout de PREAVIS_TR ; un plan en échec ou intenable est rendu tout de suite).
PREAVIS_MODE = os.environ.get('PREAVIS_MODE', 'courant')
H_LENT, H_VOLANT = DTL * TL, DT * T   # 10 s et 2,5 s par défaut
# AIDE=1 : un usager dont la surprise (|Δv réel − prévu| ÷ erreur annoncée) dépasse AIDE_Z devient critique pendant AIDE_DUREE
# secondes ; le plan lent l'aide en prenant son pire cas (freinage à fond) sur AIDE_K pas lents (0,5 s chacun) au lieu d'un seul.
AIDE = os.environ.get('AIDE', '') == '1'; AIDE_Z = float(os.environ.get('AIDE_Z', 1.)); AIDE_DUREE = float(os.environ.get('AIDE_DUREE', 3.))
AIDE_K = int(os.environ.get('AIDE_K', 4))
JRN = bool(os.environ.get('JOURNAL'))   # journal de diagnostic : jeux du plan lent, usagers en cause, surprise de chacun
def aide_verifiee(avant, apres, a, niveaux=None):
    """Le test aideVerifiee de Tube.lean, sur les criticités ramenées à des niveaux entiers (0 à 10, ou 0 à niveaux) : l'agent aidé est
    strictement moins critique après, et tout agent est au plus aussi critique qu'avant, ou moins critique que l'aidé ne
    l'était. (Les agents de l'adhérence sont regardés comme les autres.)"""
    n = lambda c: int(np.floor((niveaux or NIVEAUX) * min(max(c, 0.), 1.) + 1e-9))
    ca = n(avant[a])
    return bool(n(apres[a]) < ca and all(n(apres[b]) <= n(avant.get(b, 0.)) or n(apres[b]) < ca for b in apres))


def regle_reelle(avant, apres, a):
    if not REGLE: return aide_verifiee(avant, apres, a)
    sans = lambda d: {k: c for k, c in d.items() if k != 'adherence'}; return aide(sans(avant), sans(apres), a) is not None


def aide_agit(cap, V, tol=.1):
    """Le plafond demandé touche-t-il le plan ? Oui si la vitesse prévue l'atteint (à tol m/s près) sur un pas au moins ; un plan déjà
    ralenti par une demande précédente compte donc aussi. Sert au comptage, pas à la conduite."""
    V = np.asarray(V)[:len(cap)]; return bool(np.any(np.isfinite(cap) & (V > np.asarray(cap)[:len(V)] - tol)))


# AIDE_V=1 : l'aide vérifiée avant d'agir, dans le cadre de Tube.lean et Criticite.lean.
# - Quand : à un pas lent (0,5 s), le pas de coopération. Les deux plans partent du même instant, avant que rien ne soit joué ; la
#   borne d'erreur du modèle de vitesse, qui vaut pour un pas lent entier, reste donc celle des théorèmes.
# - Qui : l'agent aidé est le plus critique de tous (AideLePlusCritiqueDuVoisinage), et c'est un agent du volant.
# - Quoi : le freinage le plus léger (AIDE_V_FREINS, m/s²) qui rend sa garantie au volant ; l'accélérateur refait son plan avec.
# - Accepté si : les deux plans sont garantis, le volant prenant la marge Mv du nouveau plan (garanties_croisees), et si les
#   criticités prévues à la fin du pas passent aideVerifiee. Sinon rien ne change. Le plafond non vérifié (vitesse_plafond) est coupé.
# Ce qui n'est pas prouvé : les criticités testées ici sont prévues. Le même test est refait 0,5 s plus tard sur les criticités réelles.
# Réglage (routes 4 et 5000–5007, 18 trajets par version, resume_regle.py) : sans délai, 15 aides, toutes conformes après coup ; délai 0,5 s,
# 30 aides, 23 conformes sur 27 testées. Effet sur la conduite : non établi. Avec REGLE=1 elle remplace le plafond non vérifié, qui agissait sans test.
AIDE_V = os.environ.get('AIDE_V', '1' if REGLE else '') == '1'; AIDE_V_FREINS = [float(x) for x in os.environ.get('AIDE_V_FREINS', '0.5,1,2,3').split(',')]
AIDE_V_DELAI = float(os.environ.get('AIDE_V_DELAI', 0.))   # s : le freinage demandé commence après ce délai (le temps que l'accélération change)
def aide_volant(L, Vo, M, info_l, U_avant, u_l, refus, avant, qui_aide, prevoit):
    """Renvoie (b, Ul, info_l, Uv, info_v) si une aide rend les deux plans garantis, sinon None (tout est remis en l'état).
    refus : où chaque essai a échoué (le volant, le plan lent refait, ou le volant sur ce plan), pour le diagnostic."""
    v0 = float(M.etat[0]); t = DTL * np.arange(1, TL + 1); U_apres = Vo.U; Vl = np.asarray(info_l['V'])
    garde = {k: getattr(L, k) for k in ('U', 'clign', 't_clign', 'bloque', 'immobile', 'interdit', 'frein')}; cligne = M.clign
    for b in AIDE_V_FREINS:
        V = np.minimum(Vl, np.maximum(v0 - b * np.maximum(t - AIDE_V_DELAI, 0.), 1.)); S = M.s + np.cumsum((np.concatenate([[v0], V[:-1]]) + V) / 2 * DTL)
        Vo.U = U_avant; essai = Vo(V, S, info_l['Mv'])[1]
        if essai['statut'] != 'garanti' or float(essai['g'][0]) < .5: refus.append([b, 'volant', essai['statut']]); continue
        # le plan lent, refait maintenant (il décale son plan précédent d'un pas : on le lui rend décalé) ; pas de nouveau changement de voie
        L.frein = (M.t, v0, b); L.interdit = M.t + 1.; L.U = jnp.concatenate([garde['U'][:1], garde['U'][:-1]])
        Ul, _, il = L(v0, u_l); L.clign, L.t_clign, L.interdit, M.clign = garde['clign'], garde['t_clign'], garde['interdit'], cligne
        if il['statut'] == 'garanti' and float(il['g'][0]) >= .5:
            Vo.U = U_avant; Uv, iv = Vo(il['V'], il['S'], il['Mv'])
            if iv['statut'] == 'garanti' and float(iv['g'][0]) >= .5:
                apres = prevoit(il, iv)
                if (aide(avant, apres, qui_aide) is not None) if REGLE else aide_verifiee(avant, apres, qui_aide): return b, Ul, il, Uv, iv
                refus.append([b, 'règle', max((k for k in apres if apres[k] > avant.get(k, 0.)), key=apres.get, default=None)])
            else: refus.append([b, 'volant sur le plan refait', iv['statut']])
        else: refus.append([b, 'plan lent', il['statut'], min(il['jeux'], key=il['jeux'].get) if il.get('jeux') else None])
        for k, x in garde.items(): setattr(L, k, x)
    Vo.U = U_apres; return None


def criticite_volant(info):
    """La criticité « tenue » du volant : 1 − (jeu du couloir ÷ 0,5 m), et celle du latéral : 1 − (jeu ÷ 1 m/s²)."""
    j = info['jeux']
    if REGLE: return dict(couloir=manque(j.get('couloir', 1.), .5), lateral=manque(j.get('lateral', 1.), 1.))
    return dict(couloir=float(np.clip(1 - j.get('couloir', 1.) / .5, 0, 1)), lateral=float(np.clip(1 - j.get('lateral', 1.) / 1., 0, 1)))


# ------------------------------------------------------------------ un trajet
def trajet(graine, mod, mode='partage', apprend=True, rng=None, trace=False, tmax=1200.):
    """mod : les agents (E, o, Ea, oa, Ev, ov, eps0, epsa, epsv, vt). mode : 'conducteur' (le conducteur seul ; les agents
    regardent) ou 'partage'. Renvoie les agents et le journal, au pas de 0,1 s (le plan lent toutes les 0,5 s)."""
    E, o, Ea, oa, Ev, ov = mod['E'], mod['o'], mod['Ea'], mod['oa'], mod['Ev'], mod['ov']
    solveurs_neufs(); rng = rng or np.random.default_rng(graine); M = W.Monde(graine, vehicule=C4.VEHICULE); cond = W.Conducteur(M, rng)
    L = Lent(E, o, Ea, oa, M, mod['eps0'], mod['epsa'], mod['vt']) if mode == 'partage' else None
    Vo = Volant(Ev, ov, M, mod['epsv']) if mode == 'partage' else None
    if L is not None: L.aide = {}   # propre à ce trajet
    J = dict(graine=graine, mode=mode, t=[], s=[], v=[], y=[], epsi=[], da=[], ay=[], ax=[], adh=[], mu=[], vent=[], k=[], clign=[], man=[], u=[], dc=[], qui=[],
             statut=[], statut_v=[], jeux_v=[], verif_aide=[], aide_reelle=[], viol=[], crit=[], gamma_v=[], lent=[], sorties=0, changements=0, aides=0)
    pjv = jax.jit(lambda E, v, vy, r, da, dc: CV.pas(E, ov, v, vy, r, da, dc, jnp.array(mod['epsv'])))
    pjl = jax.jit(lambda E, v, up, u, pe: C4.C3.pas(E, o, v, up, u, pe, jnp.array(mod['eps0'])))
    def _pa(Ea, xx):   # la prédiction d'un usager et l'erreur annoncée, comme dans suite_autre (unités de Δv / EYO, puis m/s)
        y, I = K.predit(Ea, oa, xx); dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
        g = jnp.exp(-jnp.maximum(dmin - oa['seuil'], 0.) / oa['seuil']) * C4.APPRIS; sig = 2 * (I['w'][:, None] * jnp.sqrt(Ea['V'][I['I']])).sum(0)[0]
        return g * y[0], (g * sig + (1 - g) * mod['epsa']) * C4.EYO
    pja = jax.jit(_pa)
    qui, rendu, u_l, up, info_l, info_v = 'conducteur', 99, 0., 0., None, None
    sl_av, vl_av, el, avant, vs = M.s, float(M.etat[0]), 0., None, []
    crit_l = dict(progres=0., energie=0., confort=0., surete=0., connaissance=1., gene=0.); conso = .94 * C4.C3.CONSO_REF; a_prec = 0.
    lent_pas = True; viol_slot = []; sys_slot = False; aide = None; n_pas = 0; u_som = 0.; e_tot = 0.
    PG = dict(l=None, v=None); alerte = None   # derniers plans garantis appliqués (plan, instant) ; alerte en cours (début, préavis possible)
    while not M.fini and M.t < tmax:
        v = float(M.etat[0])
        ud, dd, cd = cond.decide(M); clign_cond = M.clign
        if lent_pas:   # ---- le pas lent : toutes les 0,5 s
            avant = (M.autour(), M.s, M.cible, M.k, M.t, v); meneur = M.meneur(M._tous(), M.s, M.ego_voies()); sl_av, vl_av, el = M.s, v, 0.
            if L is not None:
                Ul, c_sys, info_l = L(v, up)
                u_l = float(Ul[0])
                sait_l = info_l['statut'] not in ('echec', 'intenable') and float(info_l['g'][0]) >= .5
                if (qui == 'systeme' or L.bloque is not None) and L.attend_trop(v, info_l): sait_l = False
        # ---- le pas rapide : le volant, toutes les 0,1 s
        if Vo is not None:
            if v > 1.:
                U_avant = Vo.U; Uv, info_v = Vo(info_l['V'], info_l['S'], info_l['Mv'])
                sait_v = info_v['statut'] not in ('echec', 'intenable') and float(info_v['g'][0]) >= .5
                cv = criticite_volant(info_v)
                cr_ = {**crit_l, **cv, **({} if REGLE else {'adherence': float(np.clip(M.adherence(), 0, 1))})}   # l'adhérence est montrée, ce n'est pas un agent du système
                niv = (lambda k: niveau(k, cr_[k])) if REGLE else cr_.get; a_ = max(cr_, key=niv)
                if AIDE_V and lent_pas and c_sys is None and qui == 'systeme' and info_v['statut'] != 'garanti' and a_ in cv:
                    def prevoit(il, iv):   # les criticités à la fin du pas lent, d'après les deux plans (consommation et adhérence : inchangées)
                        v1 = float(il['V'][0]); a1 = (v1 - v) / DTL
                        c1 = C4.criticites_v3(dict(v=v1, vdes=C4.at(C4.C3.carte_cache(M)['vdes'], float(il['S'][0])), conso=conso, a=a1, j=(a1 - a_prec) / DTL, jeu=il['jeu'], gamma=1.))
                        if REGLE: c1['surete'] = manque(il['jeu'], 10.)
                        return {**c1, 'gene': float(np.clip(il['gene'] / 4., 0, 1)), **criticite_volant(iv), **({} if REGLE else {'adherence': cr_['adherence']})}
                    refus = []; r_ = aide_volant(L, Vo, M, info_l, U_avant, up, refus, cr_, a_, prevoit)
                    J.setdefault('aide_v', []).append(dict(i=len(J['t']), b=r_[0] if r_ else None, aide=a_, statut=info_v['statut'], lent=info_l['statut'], man=M.man is not None, refus=refus))
                    if r_:
                        aide = [a_, cr_, len(J['t']), True]
                        _, Ul, info_l, Uv, info_v = r_; u_l = float(Ul[0]); sait_l = sait_v = True; cv = criticite_volant(info_v); J['aides'] += 1
                # coopération : le volant ne tient pas son couloir (ou son latéral) avec garantie → l'accélérateur l'aide
                if info_v['statut'] != 'garanti' and (a_ in cv if REGLE else max(cv.values()) > max(crit_l.values())):
                    agit = False   # comptage seulement : cette aide touche-t-elle le plan ?
                    if M.man is None and L.clign is not None and cv['couloir'] >= cv['lateral']:   # l'agent « manœuvre » renonce au changement annoncé
                        L.interdit = M.t + 3.; L.clign = None; M.clign = None; agit = True
                    if cv['lateral'] >= cv['couloir'] and not AIDE_V: L.vcap = vitesse_plafond(M, info_l); J['aides'] += 1; agit = agit or aide_agit(L.vcap, info_l['V'])
                    if AIDE_V: J['annulations'] = J.get('annulations', 0) + agit   # un veto sur un changement annoncé, pas une aide : aucun plan en cours ne change
                    elif aide is None: aide = [max(cv, key=cv.get), None, len(J['t']), False]   # qui est aidé ; ses criticités, notées ci-dessous ; aide réelle ?
                    if not AIDE_V and len(J['t']) - aide[2] < NL: aide[3] = aide[3] or agit
                    J.setdefault('aide_i', []).append((len(J['t']), max(cv, key=cv.get)))   # qui est aidé, et les criticités avant
                elif info_v['statut'] == 'garanti': L.vcap = None
                if L.interdit is not None and M.t > L.interdit: L.interdit = None
            else:   # à l'arrêt : le volant reste où il est. Il n'est garanti que si la voiture est dans son couloir : à l'arrêt,
                # il ne peut pas l'y ramener (correctif après la mesure 36–40, où il se disait garanti sur le marquage)
                hors = [x for x in M.lateral_viol(M.voies_ok()) if x != 'latéral']
                Uv, info_v, cv = np.full(T, M.da), dict(statut='intenable' if hors else 'garanti', g=np.ones(T), jeux={}, y=np.full(T, M.y), Mey=np.zeros(T)), dict(couloir=1. if hors else 0., lateral=0.)
                sait_v = not hors
            sait = sait_l and sait_v
            suivre = False
            if PREAVIS and qui == 'systeme' and info_l is not None:
                gar_l = info_l['statut'] == 'garanti' and float(info_l['g'][0]) >= .5
                gar_v = info_v['statut'] == 'garanti' and float(info_v['g'][0]) >= .5
                if gar_l and gar_v and sait:
                    if alerte is not None: J.setdefault('alertes', []).append(dict(t=alerte[0], duree=M.t - alerte[0], possible=alerte[1], issue='levee'))
                    alerte = None
                else:
                    reste = 0. if (PG['l'] is None or PG['v'] is None) else min(H_LENT - (M.t - PG['l'][1]), H_VOLANT - (M.t - PG['v'][1]))
                    if alerte is None: alerte = (M.t, max(reste, 0.))
                    if PREAVIS_MODE == 'courant':
                        if not (sait and M.t - alerte[0] < PREAVIS_TR - 1e-9): sait = False   # préavis écoulé, ou plan en échec
                    elif reste > DT / 2 and M.t - alerte[0] < PREAVIS_TR - 1e-9:
                        suivre = True
                        kl = min(int((M.t - PG['l'][1]) / DTL + 1e-6), len(PG['l'][0]) - 1); kv = min(int(round((M.t - PG['v'][1]) / DT)), len(PG['v'][0]) - 1)
                        u_suivi, dc_suivi = float(PG['l'][0][kl]), float(PG['v'][0][kv])
                    else: sait = False   # préavis écoulé ou plans au bout : on rend la main
            # reprendre la main : seulement avec un volant garanti, sur une voiture dans son couloir (correctif après la mesure 36–40)
            reprend = (sait and float(np.min(info_v['g'][:5])) >= .5 and rendu >= 20 and info_v['statut'] == 'garanti'
                       and not [x for x in M.lateral_viol(M.voies_ok()) if x != 'latéral'])
            if suivre:   # le système suit ses derniers plans garantis pendant le préavis (ni changement de voie, ni nouveau plan)
                u, dc = u_suivi, dc_suivi; cond.d = dc; J['suivi'] = J.get('suivi', 0) + 1
            elif sait and (qui == 'systeme' or reprend):
                qui, rendu, u, dc = 'systeme', 0, u_l, float(Uv[0])
                if PREAVIS and info_l is not None:   # les plans garantis qu'on applique : ceux qu'on pourra suivre ensuite
                    if lent_pas and info_l['statut'] == 'garanti' and float(info_l['g'][0]) >= .5: PG['l'] = (np.asarray(Ul).ravel(), M.t)
                    if info_v['statut'] == 'garanti' and float(info_v['g'][0]) >= .5: PG['v'] = (np.asarray(Uv).ravel(), M.t)
                if lent_pas and c_sys is not None: M.change(c_sys, duree_change(v), 'systeme'); J['changements'] += 1; J.setdefault('regle_change', []).append(getattr(L, 'regle_change', None))
                cond.d = dc   # les mains sur le volant : il le sent tourner
            else:
                if qui == 'systeme':
                    J.setdefault('demandes', []).append(dict(i=len(J['t']), lent=info_l['statut'], volant=info_v['statut'], preavis=(M.t - alerte[0]) if alerte else 0., possible=alerte[1] if alerte else 0.))
                    if alerte is not None: J.setdefault('alertes', []).append(dict(t=alerte[0], duree=M.t - alerte[0], possible=alerte[1], issue='reprise'))
                    alerte = None; PG = dict(l=None, v=None)
                qui, rendu, u, dc = 'conducteur', rendu + 1, ud, dd; M.clign = clign_cond if M.man is None else M.man[1]
                if cd is not None: M.change(cd, W.DUREE * cond.rng.uniform(1., 1.3)); J['changements'] += 1
        else:
            u, dc = ud, dd
            if cd is not None: M.change(cd, W.DUREE * cond.rng.uniform(1., 1.3)); J['changements'] += 1
        # ---- le monde avance
        x = (v, M.vy, M.r, M.da)
        if apprend or Vo is not None: pvy, pr, pda, peps, gv = [np.asarray(z) for z in pjv(Ev, *[jnp.float64(z) for z in x], jnp.float64(dc))]
        else: gv = 0.
        e, ax = M.step(u, dc); el += e; e_tot += e; u_som += u; n_pas += 1
        if Vo is not None and v > 1.: CF['volant'].maj([M.vy - pvy, M.r - pr, M.da - pda], peps)   # la direction tient-elle sa borne ?
        if apprend and v > 1.:
            Ev = K.apprend(Ev, ov, CV.entree(*[jnp.float64(z) for z in x], jnp.float64(dc)), jnp.array([M.vy - x[1], M.r - x[2], M.da - x[3]]) / CV.EY)
            if Vo is not None: Vo.E = Ev
        vl = M.lateral_viol(M.voies_ok())
        if M.sortie(): vl = vl + ['sortie']; J['sorties'] += 1
        viol_slot += vl; sys_slot = sys_slot or (bool(vl) and qui == 'systeme')   # un écart latéral : à qui conduisait à ce pas de 0,1 s
        lent_pas = n_pas % NL == 0
        if lent_pas:   # ---- fin du pas lent : apprendre, la sûreté longitudinale de la version 4
            v2 = float(M.etat[0])
            if L is not None and CONFORME:   # la voiture et les autres usagers tiennent-ils leur borne ? (avant d'apprendre)
                pv, pe, peps, _ = [np.asarray(z) for z in pjl(E, jnp.float64(vl_av), jnp.float64(up), jnp.float64(u_som / NL), jnp.float64(M.pente(sl_av)))]
                CF['voiture'].maj([v2 - pv, el / 1e3 - pe], peps)
                for xx, yy in C4.observe(M, avant):
                    pa, ea = [float(z) for z in pja(Ea, jnp.array(xx))]; CF['autres'].maj([(yy - pa) * C4.EYO], [ea])
            if (JRN or AIDE) and L is not None:   # la surprise de chaque usager vu : |Δv réel − prévu| ÷ erreur annoncée (avant d'apprendre)
                apres_ = {O['id'] for O in M.autour()}; ids = [O['id'] for O in avant[0] if O['id'] in apres_ and not O['arret']]
                sur = {}
                for id_, (xx, yy) in zip(ids, C4.observe(M, avant)):
                    pa, ea = [float(z) for z in pja(Ea, jnp.array(xx))]; sur[id_] = round(abs(yy - pa) * C4.EYO / max(ea, 1e-6), 2)
                J.setdefault('surprise', []).append(dict(i=len(J['t']), z=sur))
                if AIDE:
                    for id_, z in sur.items():
                        if z > AIDE_Z: L.aide[id_] = M.t + AIDE_DUREE; J['aides_usager'] = J.get('aides_usager', 0) + 1
                if info_l: J.setdefault('lent_j', []).append(dict(i=len(J['t']), statut=info_l['statut'], jeux={k: round(float(x), 2) for k, x in info_l['jeux'].items()},
                                                              objs=[[int(a), b, round(c, 2)] for a, b, c in info_l.get('objs', [])]))
            if apprend:
                E = K.apprend(E, o, C4.entree(jnp.float64(vl_av), jnp.float64(up), jnp.float64(u_som / NL), jnp.float64(M.pente(sl_av))), jnp.array([v2 - vl_av, el / 1e3]) / C4.C3.EY)
                for xx, yy in C4.observe(M, avant): Ea = K.apprend(Ea, oa, jnp.array(xx), jnp.array([yy]))
                if L is not None: L.E, L.Ea = E, Ea
            vlong = C4.violations(M, sl_av, vs[-6:] + [vl_av], meneur, v2); viol = vlong + sorted(set(viol_slot)); vs.append(vl_av)
            # à qui imputer ce pas de 0,5 s : les règles longitudinales (vérifiées en fin de pas) à qui conduit en fin de pas, les
            # écarts latéraux à qui conduisait au pas de 0,1 s où ils ont eu lieu
            J.setdefault('imp_sys', {})[len(J['t'])] = bool((vlong and qui == 'systeme') or sys_slot); viol_slot = []; sys_slot = False
            conso = .98 * conso + .02 * (el / 3.6 / max(M.s - sl_av, .05)); jerk = (ax - a_prec) / DTL; a_prec = ax
            crit_l = C4.criticites_v3(dict(v=v2, vdes=C4.at(C4.C3.carte_cache(M)['vdes'], M.s), conso=conso, a=ax, j=jerk, jeu=info_l['jeu'] if info_l else 10., gamma=1.))
            if info_l: crit_l['gene'] = float(np.clip(info_l['gene'] / 4., 0, 1))
            if REGLE: crit_l['surete'] = manque(info_l['jeu'], 10.) if info_l else 0.
            if L is not None: L.crit = crit_l
            up = u_som / NL; u_som = 0.
        else: viol = None
        cr = {**crit_l, **(cv if Vo is not None else {}), 'adherence': float(np.clip(M.adherence(), 0, 1))}
        # la règle d'aide de Criticite.lean, testée comme dans Tube.lean (aideVerifiee). Un pas de coopération dure un pas lent
        # (0,5 s) : l'aide de l'accélérateur passe par le plan lent suivant. On compare les criticités au moment de l'aide et
        # 0,5 s plus tard ; une aide demandée pendant ce temps est la même aide. Une demande n'est une aide réelle que si le système
        # conduit tout du long et si elle touche le plan (aide_agit, ou un changement de voie annulé) : seules celles-là jugent la règle.
        if aide is not None:
            if aide[1] is None: aide[1] = cr
            elif len(J['t']) - aide[2] >= NL - AIDE_V: J['verif_aide'].append(regle_reelle(aide[1], cr, aide[0])); J['aide_reelle'].append(bool(aide[3] and all(q == 'systeme' for q in J['qui'][aide[2]:] + [qui]))); aide = None
        for k_, z in (('t', M.t), ('s', M.s), ('v', float(M.etat[0])), ('y', M.y), ('epsi', M.epsi), ('da', M.da), ('ay', M.ay), ('ax', ax),
                      ('adh', M.adherence()), ('mu', M.mu()), ('vent', M.vent), ('k', M.k), ('clign', -1 if M.clign is None else int(M.clign)), ('man', list(M.man[:2]) if M.man else None), ('u', u), ('dc', dc),
                      ('qui', qui), ('statut', info_l['statut'] if (L is not None and info_l) else 'conducteur'),
                      ('statut_v', info_v['statut'] if (Vo is not None and info_v) else 'conducteur'), ('jeux_v', {k: round(float(x), 2) for k, x in info_v['jeux'].items()} if (Vo is not None and info_v) else {}), ('viol', viol), ('crit', cr), ('gamma_v', float(gv)), ('lent', lent_pas)):
            J[k_].append(z)
        if trace:
            if lent_pas or not J.get('scene'):
                TY = dict(voiture=0, camion=1, velo=2)
                J.setdefault('scene', []).append(dict(i=len(J['t']) - 1, u=[[V.id, TY[V.type], round(V.s, 1), round(V.y, 2), round(V.v, 1), -1 if V.clign is None else V.clign, int(V.arret is not None)]
                                                     for V in M.vehs if -70 < V.s - M.s < 160],
                                                     p=[[ip, round((M.t - st['t0']) / M.R['passages'][ip]['w'][j], 2)] for (ip, j), st in M.pietons.items()
                                                        if st['etat'] == 'traverse' and -40 < M.R['passages'][ip]['s'] - M.s < 160],
                                                     V=np.round(info_l['V'], 2).tolist() if info_l else None, jeux={k: round(float(x), 2) for k, x in info_l['jeux'].items()} if info_l else {}))
            if info_v is not None: J.setdefault('plan_v', []).append(dict(y=np.round(info_v['y'], 3).tolist(), Mey=np.round(info_v['Mey'], 3).tolist()))
    J['rapproches'] = getattr(Vo, 'rapproches', 0)
    J['duree'] = M.t; J['distance'] = M.s; J['energie'] = e_tot / 1e3
    if CONFORME: J['conforme'] = cf_etat()
    mod = {**mod, 'E': E, 'Ea': Ea, 'Ev': Ev}
    return mod, J


def chiffres(J):
    lents = [i for i, l in enumerate(J['lent']) if l]; n = len(J['t'])
    viol = [J['viol'][i] for i in lents]; qui = [J['qui'][i] for i in lents]
    par = lambda nom: sum(nom in v for v in viol)
    lat = ('marquage', 'chaussée', 'latéral', 'sortie')
    return dict(duree=J['duree'], distance=J['distance'], systeme=sum(q == 'systeme' for q in J['qui']) / n,
                garantis=sum(J['statut'][i] == 'garanti' for i in lents) / max(len(lents), 1),
                garantis_v=J['statut_v'].count('garanti') / n,
                hors_surete=sum(bool(v) for v in viol), hors_surete_systeme=sum(J.get('imp_sys', {}).get(i, False) for i in lents),
                regles_systeme={r: sum(r in v for v, i in zip(viol, lents) if J.get('imp_sys', {}).get(i, False)) for r in sorted({x for v in viol for x in v})},   # quelles règles, quand le système conduisait
                longitudinal=sum(any(x not in lat for x in v) for v in viol), lateral_pas=sum(any(x in lat for x in v) for v in viol),
                marquage=par('marquage'), chaussee=par('chaussée'), lateral=par('latéral'), sorties=J['sorties'],
                demandes=len(J.get('demandes', [])), changements=J['changements'], aides=J['aides'], aides_conformes=(sum(J['verif_aide']), len(J['verif_aide'])),   # toutes les demandes, réelles ou non
                aides_reelles=(sum(v and r for v, r in zip(J['verif_aide'], J['aide_reelle'])), sum(J['aide_reelle'])),   # (conformes, aides qui touchent le plan)
                y_ecart=float(np.mean(np.abs(np.array(J['y']) - LV * np.array(J['k'])))), adh_max=float(np.max(J['adh'])),
                preavis=[round(d.get('preavis', 0.), 2) for d in J.get('demandes', [])],   # temps entre l'alerte et la remise de main
                alertes_levees=sum(a['issue'] == 'levee' for a in J.get('alertes', [])), suivi=J.get('suivi', 0) / max(n, 1),
                aides_usager=J.get('aides_usager', 0))


def resume(J):
    c = chiffres(J); viol = sorted({x for v in J['viol'] if v for x in v})
    return (f"{J['mode']:10s} route {J['graine']:3d} | {c['distance']:5.0f} m en {c['duree']:4.0f} s | système {c['systeme']:4.0%} (demandes {c['demandes']}) | "
            f"garantis lent {c['garantis']:4.0%} volant {c['garantis_v']:4.0%} | pas (0,5 s) hors sûreté {c['hors_surete']} dont système {c['hors_surete_systeme']} "
            f"(longitudinal {c['longitudinal']}, latéral {c['lateral_pas']} ; {', '.join(viol)}) | sorties {c['sorties']} | changements {c['changements']} | plafonds demandés {c['aides']} | aides réelles {c['aides_reelles'][1]} sur {c['aides_conformes'][1]} demandes testées (conformes {c['aides_reelles'][0]}) | adhérence max {c['adh_max']:.2f}")


def charge_agents(G=0):
    """Les agents de départ : ceux de la version 4 (vitesse, autres usagers) et ceux du volant ; ils continuent d'apprendre."""
    D = DONNEES
    E, o = C4.nouveau(); z = np.load(f'{D}/vitesse4-modele-{G}.npz'); E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
    Ea, oa = C4.nouveau_autres(); z = np.load(f'{D}/vitesse4-autres-{G}.npz'); Ea = {k: jnp.array(z[k]) if k in z else Ea[k] for k in Ea}
    Ev, ov = CV.nouveau(); z = np.load(f'{D}/volant-modele-{G}.npz'); Ev = {k: jnp.array(z[k]) if k in z else Ev[k] for k in Ev}
    A4 = json.load(open(f'{D}/vitesse4-apprentissage-{G}.json')); AV = json.load(open(f'{D}/volant-apprentissage-{G}.json'))
    return dict(E=E, o=o, Ea=Ea, oa=oa, Ev=Ev, ov=ov, eps0=A4['eps_a_priori'], epsa=A4['eps_autres'], epsv=AV['eps_a_priori'], vt=A4['valeur_terminale'])


def sauve_agents(mod, G=0):
    D = DONNEES
    for nom, cle in (('modele', 'E'), ('autres', 'Ea'), ('volant', 'Ev')): np.savez(f'{D}/vitesse5-{nom}-{G}.npz', **{k: np.asarray(x) for k, x in mod[cle].items()})


def charge_v5(G=0):
    mod = charge_agents(G); D = DONNEES
    for nom, cle, o in (('modele', 'E', 'o'), ('autres', 'Ea', 'oa'), ('volant', 'Ev', 'ov')):
        z = np.load(f'{D}/vitesse5-{nom}-{G}.npz'); mod[cle] = {k: jnp.array(z[k]) if k in z else mod[cle][k] for k in mod[cle]}
    return mod


if __name__ == '__main__':
    quoi = sys.argv[1]; G = int(os.environ.get('GRAINE', 0))
    if quoi == 'apprend':
        # reprise : si un apprentissage a déjà commencé, on repart des agents sauvés après le dernier trajet fini
        fa = f'{DONNEES}/vitesse5-apprentissage-{G}.json'; res = json.load(open(fa))['journaux'] if os.path.exists(fa) and os.path.exists(f'{DONNEES}/vitesse5-volant-{G}.npz') else []
        mod = charge_v5(G) if res else charge_agents(G); t0 = time.time(); demos = int(os.environ.get('DEMOS', 2))
        if res: print(f'reprise après {len(res)} trajets', flush=True)
        for i in range(len(res), demos + int(os.environ.get('PARTAGES', 6))):
            r = 5000 * (G + 1) + i; mode = 'conducteur' if i < demos else 'partage'
            mod, J = trajet(r, mod, mode, rng=np.random.default_rng(r)); sauve_agents(mod, G); res.append(resume(J))
            json.dump(dict(journaux=res), open(f'{DONNEES}/vitesse5-apprentissage-{G}.json', 'w'))
            print(f'{i:2d}', resume(J), f'{time.time() - t0:.0f}s', flush=True)
    if quoi == 'mesure':
        fm = f'{DONNEES}/vitesse5-mesure-{G}{os.environ.get("ETIQUETTE", "")}.json'
        R = json.load(open(fm)) if os.path.exists(fm) else []   # reprise : les routes déjà mesurées sont gardées, pas refaites
        for r in [int(x) for x in os.environ['ROUTES'].split(',')]:
            if any(q['route'] == r for q in R): print(f'route {r} déjà mesurée', flush=True); continue
            mod = charge_v5(G); cf_charge()
            _, Jc = trajet(r, mod, 'conducteur', apprend=False, rng=np.random.default_rng(r)); print(resume(Jc), flush=True)
            _, Jp = trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r)); print(resume(Jp), flush=True)
            R.append(dict(route=r, conducteur=chiffres(Jc), partage=chiffres(Jp), **({'conforme': Jp['conforme']} if CONFORME else {})))
            if os.environ.get('JOURNAL'):   # diagnostic : les pas du trajet partagé (statuts, qui conduit, règles enfreintes)
                json.dump({**{x: Jp[x] for x in ('t', 's', 'v', 'qui', 'statut', 'statut_v', 'viol', 'lent', 'demandes', 'surprise', 'lent_j', 'alertes') if x in Jp},
                           'imp_sys': {str(i): bool(b) for i, b in Jp.get('imp_sys', {}).items()}},
                          open(f'{DONNEES}/journal-vitesse5{os.environ.get("ETIQUETTE", "")}-{r}.json', 'w'))
            if CONFORME: json.dump(cf_etat(), open(f'{DONNEES}/vitesse5-conf-{G}{os.environ.get("ETIQUETTE", "")}-{r}.json', 'w'))
            json.dump(R, open(fm, 'w'), indent=1)
