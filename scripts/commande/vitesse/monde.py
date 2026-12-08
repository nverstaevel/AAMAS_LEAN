"""Le monde de la recommandation de vitesse : une route générée d'après une graine, une voiture électrique (la vérité, que
les agents ne connaissent pas), un conducteur (un IDM qui anticipe virages, limitations, stops et feux), et le trafic devant.

Ce qui est donné au système, le « contexte de conduite » : la géométrie de la route devant (pente, courbure, vitesse
réglementaire), les intersections à venir avec leur type, la direction suivie, l'état des feux et le temps avant leur
changement (comme le donnerait une communication avec l'infrastructure), la distance et la vitesse du véhicule de devant.
Ce qui ne l'est pas : la masse, la traînée, le roulement, le moteur et son rendement, le retard de la chaîne de traction.

Deux voitures : électrique (récupération au freinage) ou essence (boîte à 5 rapports, ralenti, coupure d'injection au
lever de pied, frein moteur, pas de récupération). Le trafic : un véhicule devant à la fois ; aux intersections « cédez le
passage » et « stop », des voitures croisent, prioritaires ; sur les passages piétons, des piétons traversent. Les voitures
qui croisent ne réagissent pas à l'égo (leurs passages sont fixés par la graine) ; un piéton au bord du trottoir laisse passer
une voiture qui ne peut plus s'arrêter confortablement, et traverse sinon. Ce qui est donné au système, en plus : les voitures
qui approchent sur la route croisée (à moins de 120 m) et les piétons vus (à moins de 100 m), avec leurs fenêtres d'occupation.

Unités SI. Pas de temps DT = 0,5 s (le pas de la recommandation) ; la physique est intégrée en sous-pas de 0,05 s.
"""
import copy, numpy as np

DT, SOUS = 0.5, 10
G = 9.81
LARGEUR, LONGUEUR = 7., 4.5   # largeur de la chaussée, longueur d'une voiture (m)
ALAT = 2.0          # accélération latérale de confort (m/s²) : la vitesse d'un virage est √(ALAT / κ)
TYPES = ('priorite', 'stop', 'feu')     # et 'cedez' (cédez le passage), tiré à part pour garder la géométrie
TMAX_TRAFIC = 3600.                      # les passages de piétons et de voitures croisées sont tirés sur une heure


# ------------------------------------------------------------------ la route
def route(graine, longueur=4000., dense=True):
    """Une route échantillonnée au mètre : position 3D, cap, courbure, pente, vitesse réglementaire ; et ses intersections.
    Tout dépend de la graine. Les intersections sont sur des lignes droites ; on y tourne parfois (à gauche ou à droite, un
    quart de tour de rayon 12 m), ce qui impose de ralentir fort."""
    rng = np.random.default_rng(graine)
    kappa, inters = [], []
    s = 0.
    while s < longueur:
        L = rng.uniform(80, 300)                                   # ligne droite
        if rng.random() < .55 and s > 150 and s + L < longueur - 100:   # une intersection au milieu de la droite
            a = len(kappa) + int(L * rng.uniform(.35, .65))
            typ = TYPES[rng.choice(3, p=[.3, .3, .4])]
            tourne = rng.choice([0, -1, 1], p=[.6, .2, .2]) if typ != 'priorite' else 0
            kappa += [0.] * (a - len(kappa))
            inters.append(dict(s=float(a), type=typ, tourne=int(tourne),
                               cycle=float(rng.uniform(40, 70)), vert=float(rng.uniform(.4, .6)), decal=float(rng.uniform(0, 70))))
            if tourne:
                kappa += [tourne / 12.] * int(np.pi / 2 * 12)        # le quart de tour
            kappa += [0.] * max(int(L * .4), 20)
        else:
            kappa += [0.] * int(L)
        if rng.random() < .7:                                      # un virage de route
            R = rng.uniform(60, 400); ang = np.radians(rng.uniform(15, 80)); sg = rng.choice([-1, 1])
            kappa += [sg / R] * int(R * ang)
        s = len(kappa)
    n = len(kappa); kappa = np.array(kappa[:n])
    # le relief : quelques ondulations, pente bornée à 7 %
    ss = np.arange(n, dtype=float); z = np.zeros(n)
    for _ in range(4):
        lam = rng.uniform(300, 1500); amp = rng.uniform(3, 18) * lam / 1500; z += amp * np.sin(2 * np.pi * ss / lam + rng.uniform(0, 7))
    pente = np.clip(np.gradient(z), -.07, .07); z = np.concatenate([[0.], np.cumsum(pente[:-1])])
    # le plan : intégrer le cap
    cap = np.concatenate([[0.], np.cumsum(kappa[:-1])]); x = np.cumsum(np.cos(cap)); y = np.cumsum(np.sin(cap))
    # vitesse réglementaire par zones (km/h) ; 50 autour des intersections avec feu ou stop
    vlim = np.zeros(n); i = 0
    while i < n:
        L = int(rng.uniform(500, 1400)); vlim[i:i + L] = rng.choice([50, 70, 90], p=[.3, .4, .3]); i += L
    rng2 = np.random.default_rng(50_000 + graine)                  # le trafic dense : un tirage à part, la géométrie ne change pas
    if dense:
        for I in inters:
            if I['type'] == 'priorite' and rng2.random() < .6: I['type'] = 'cedez'
            # les voitures qui croisent : instants où elles atteignent la voie de l'égo, et vitesses
            flux = rng2.uniform(1 / 25, 1 / 8); tc = np.cumsum(rng2.exponential(1 / flux, int(TMAX_TRAFIC * flux * 1.5) + 10))
            I['tc'] = tc[tc < TMAX_TRAFIC]; I['vc'] = rng2.uniform(8, 14, len(I['tc']))
    for I in inters:
        if I['type'] != 'priorite': a = int(I['s']); vlim[max(a - 150, 0):a + 60] = np.minimum(vlim[max(a - 150, 0):a + 60], 50)
    # les passages piétons : en zone 50 (parfois 70), loin des intersections, hors des virages serrés ; des piétons y arrivent
    passages = []
    if dense:
        for c in np.arange(60., n - 60., 110.):
            c = float(c + rng2.uniform(-30, 30)); i = int(c)
            if any(abs(I['s'] - c) < 45 for I in inters) or abs(kappa[i]) > 1 / 150: continue
            if rng2.random() < (.5 if vlim[i] <= 50 else .12 if vlim[i] <= 70 else 0.):
                lam = rng2.uniform(1 / 40, 1 / 12); ta = np.cumsum(rng2.exponential(1 / lam, int(TMAX_TRAFIC * lam * 1.5) + 10))
                ta = ta[ta < TMAX_TRAFIC]
                passages.append(dict(s=c, ta=ta, w=LARGEUR / rng2.uniform(1., 1.6, len(ta)), cote=rng2.choice([-1, 1], len(ta))))
    return dict(n=n, x=x, y=y, z=z, cap=cap, kappa=kappa, pente=pente, vlim=vlim / 3.6, inters=inters, passages=passages, graine=graine)


def feu(I, t):
    """L'état d'un feu au temps t, et le temps avant le prochain changement : ('vert'|'orange'|'rouge', secondes)."""
    c, v = I['cycle'], I['vert'] * I['cycle']; o = 3.
    u = (t + I['decal']) % c
    if u < v: return 'vert', v - u
    if u < v + o: return 'orange', v + o - u
    return 'rouge', c - u


def vcourbe(R, s):
    """La vitesse de virage au point s (m/s), bornée par la vitesse réglementaire."""
    i = int(np.clip(s, 0, R['n'] - 1)); k = abs(R['kappa'][i])
    return min(R['vlim'][i], np.sqrt(ALAT / k) if k > 1e-6 else 1e9)


# ------------------------------------------------------------------ la voiture électrique (la vérité)
VE = dict(m=1650., cr=.011, cda=.62, rho=1.2, tau=.35,      # masse, roulement, traînée, densité de l'air, retard de traction (s)
          pmax=110e3, fmax=6000., pregen=60e3, fregen=3500., aux=400.,   # moteur : puissance, force aux roues ; récupération
          freinmax=8.5)                                       # décélération maximale au freinage (m/s²)


def rendement(F, v, ve=VE):
    """Rendement moteur + onduleur : bon à charge moyenne, mauvais à faible charge et à très forte charge."""
    P = abs(F * v); charge = abs(F) / ve['fmax']
    return np.clip(.93 - .25 * np.exp(-P / 6e3) - .08 * charge ** 2 - .02 * (v / 40.) ** 2, .55, .95)


def resistance(v, pente, ve=VE):
    return ve['m'] * G * (ve['cr'] * np.cos(np.arctan(pente)) + np.sin(np.arctan(pente))) + .5 * ve['rho'] * ve['cda'] * v * v


# ------------------------------------------------------------------ la voiture à essence (la vérité)
ESSENCE = dict(type='essence', m=1300., cr=.011, cda=.65, rho=1.2, tau=.45,
               pmax=90e3, fmax=5000., freinmax=8.5, aux=300.,
               rapports=(13.5, 8., 5.6, 4.3, 3.5), rayon=.3,     # rapports de démultiplication totaux, rayon de roue (m)
               eta_tr=.92, eta_ind=.38, ralenti=800., rpm_max=5500.)
VEHICULES = dict(ve=VE, essence=ESSENCE)
PCI = 32e6          # énergie d'un litre d'essence (J)


def frottement(rpm):
    """Les pertes du moteur (frottements, pompage), en W : c'est ce qu'il brûle au ralenti, et ce qui freine au lever de pied."""
    return 1500. + 1.5 * rpm + 2e-4 * rpm * rpm


def pdispo(rpm, ve=ESSENCE): return ve['pmax'] * min(max(rpm / 5000., .2), 1.)


def regime(v, P, ve=ESSENCE):
    """Le rapport engagé : le plus long qui donne la puissance demandée P avec 20 % de réserve, au-dessus de 1300 tr/min
    (1100 en décélération, pour garder la coupure d'injection). Renvoie (tr/min, embrayé)."""
    k = 60 / (2 * np.pi * ve['rayon']); rpms = [v * g * k for g in ve['rapports']]
    if rpms[0] < 1100: return max(rpms[0], 1200. if P > 0 else ve['ralenti']), False     # au démarrage : l'embrayage patine
    ok = [r for r in rpms if r <= ve['rpm_max']]
    if P <= 0:
        r = [x for x in ok if x >= 1100]; return (min(r), True) if r else (ve['ralenti'], False)
    for r in sorted(ok):
        if r >= 1300 and P <= .8 * pdispo(r, ve): return r, True
    return max(ok, key=lambda r: pdispo(r, ve)), True


RAPPORT = [1]       # le dernier rapport engagé (pour l'affichage)


def voiture_essence(etat, u, pente, ve=ESSENCE):
    v, a = etat; h = DT / SOUS; E = 0.; m, et, ei = ve['m'], ve['eta_tr'], ve['eta_ind']
    for _ in range(SOUS):
        a = a + (u - a) * h / ve['tau']
        Fr = resistance(v, pente, ve); F = m * a + Fr
        rpm, emb = regime(v, F * v, ve); fr = frottement(rpm) + ve['aux']
        RAPPORT[0] = int(np.argmin([abs(v * g * 60 / (2 * np.pi * ve['rayon']) - rpm) for g in ve['rapports']])) + 1 if emb else 1
        ftrac = min(ve['fmax'], pdispo(rpm, ve) * et / max(v, 1.))
        fmot = -fr * et / max(v, 1.) if emb else 0.                   # frein moteur (injection coupée), seulement embrayé
        Fm = np.clip(F, fmot, ftrac)
        Fb = min(F - Fm, 0.); Fb = max(Fb, -m * ve['freinmax'] - min(Fm, 0.))
        Fa = Fm + Fb
        if emb: Pb = Fm * v / et                                       # puissance au vilebrequin
        else:   Pb = max(Fm, 0.) * max(v, rpm / (ve['rapports'][0] * 60 / (2 * np.pi * ve['rayon']))) / et   # l'embrayage qui patine perd
        E += max(Pb + fr, 0.) / ei * h                                # la droite de Willans : carburant = (utile + pertes) / rendement
        vn = max(v + h * (Fa - Fr) / m, 0.)
        if vn == 0. and Fa <= Fr: a = min(a, 0.)
        a_eff = (vn - v) / h; v = vn
    return np.array([v, a]), E, a_eff


def voiture(etat, u, pente, ve=VE):
    """Un pas de DT. etat = (v, a) : vitesse et accélération réelle (la chaîne de traction suit la consigne u avec un retard).
    Renvoie le nouvel état et l'énergie tirée de la batterie pendant le pas (J ; négative si on récupère) ; pour l'essence,
    l'énergie du carburant brûlé (J ; jamais négative)."""
    if ve.get('type') == 'essence': return voiture_essence(etat, u, pente, ve)
    v, a = etat; h = DT / SOUS; E = 0.
    for _ in range(SOUS):
        a = a + (u - a) * h / ve['tau']
        Fr = resistance(v, pente, ve); F = ve['m'] * a + Fr          # force demandée aux roues
        ftrac = min(ve['fmax'], ve['pmax'] / max(v, 1.)); freg = min(ve['fregen'], ve['pregen'] / max(v, 1.))
        Fm = np.clip(F, -freg, ftrac)                                 # ce que fait le moteur ; au-delà, les freins
        Fb = min(F - Fm, 0.); Fb = max(Fb, -ve['m'] * ve['freinmax'] - min(Fm, 0.))
        Fa = Fm + Fb
        Pm = Fm * v; Pb = Pm / rendement(Fm, v, ve) if Pm > 0 else Pm * rendement(Fm, v, ve)
        E += (Pb + ve['aux']) * h
        vn = max(v + h * (Fa - Fr) / ve['m'], 0.)
        if vn == 0. and Fa <= Fr: a = min(a, 0.)
        a_eff = (vn - v) / h; v = vn
    return np.array([v, a]), E, a_eff


# ------------------------------------------------------------------ le conducteur (et les autres véhicules)
class Conducteur:
    """Un IDM (Treiber, 2000) qui anticipe : sa vitesse désirée en s est la plus petite des vitesses permises devant lui,
    atteignables en freinant à b (virages, limitations, tournants) ; il s'arrête au stop (2 s), au rouge et à l'orange s'il
    le peut ; il garde un temps inter-véhicules T. Un peu de bruit : il n'est pas parfait."""
    def __init__(self, R, rng=None, v0=1., T=1.4, s0=2.5, amax=1.5, b=2.0, bruit=.15, monde=None):
        self.R, self.rng = R, rng or np.random.default_rng(0)
        self.k, self.T, self.s0, self.amax, self.b, self.bruit = v0, T, s0, amax, b, bruit
        self.arret = {}; self.pb = 0.; self.monde = monde
        # la marge qu'il prend pour s'insérer entre deux voitures qui croisent (s) : tirée à part, son bruit ne change pas
        self.marge = float(np.random.default_rng(int(1e6 * (v0 + T))).uniform(.5, 2.)) if monde is not None else 1.

    def desiree(self, s):
        """La vitesse désirée en s : la limite la plus serrante devant, ramenée à s en freinant à b."""
        R, v = self.R, 1e9
        for d in range(0, 250, 5):
            j = s + d
            if j >= R['n']: break
            v = min(v, np.sqrt(vcourbe(R, j) ** 2 * self.k ** 2 + 2 * self.b * d))
        return v

    def obstacle(self, s, v, t):
        """La plus proche ligne d'arrêt à respecter devant : (distance, vitesse 0) ou None."""
        a, b = self.ligne(s, v, t), self.cede(s, v, t)
        return a if b is None else b if a is None else min(a, b)

    def ligne(self, s, v, t):
        for I in self.R['inters']:
            d = I['s'] - 3 - s
            if d < -1 or d > 200: continue
            if I['type'] == 'stop':
                k = id(I)
                if self.arret.get(k, 0) >= 2.: continue                 # déjà marqué l'arrêt
                if d < self.s0 + 2. and v < .5: self.arret[k] = self.arret.get(k, 0) + DT; return d, True
                return d, True
            if I['type'] == 'feu':
                c, reste = feu(I, t)
                if c == 'rouge' or (c == 'orange' and v * v / (2 * 3.) < d + .5) or (c == 'vert' and reste < 2 and d > v * reste + 5 and v * v / (2 * 3.) < d):
                    return d, True
        return None

    def cede(self, s, v, t):
        """Céder le passage : aux voitures qui croisent (cédez le passage, stop) et aux piétons. Il s'engage s'il a le temps de
        dégager la zone avant la prochaine fenêtre, avec sa marge ; sinon il s'arrête avant. S'il ne peut plus s'arrêter
        (4 m/s²), il passe."""
        if self.monde is None: return None
        best = None
        for c in self.monde.conflits(s, v):
            d = c['p_in'] - s
            if d < -.5 or v * v / (2 * 4.) > d + 1: continue
            t_arr = (-v + np.sqrt(v * v + 2 * self.amax * max(d, 0.))) / self.amax
            t_clr = (-v + np.sqrt(v * v + 2 * self.amax * max(c['p_out'] - s, 0.))) / self.amax
            if c['t0'] - self.marge < t + t_clr and c['t1'] + self.marge > t + t_arr:
                if best is None or d < best[0]: best = (max(d, .1), True)
        return best

    def __call__(self, s, v, t, devant=None, vdes=None):
        """L'accélération voulue. devant = (écart, vitesse) du véhicule de devant, ou None ; vdes : une vitesse imposée
        (la recommandation, quand le conducteur la suit)."""
        v0 = max(self.desiree(s) if vdes is None else min(vdes, self.desiree(s)), .1)
        a = self.amax * (1 - (v / v0) ** 4)
        cibles = []
        if devant is not None: cibles.append(devant)
        o = self.obstacle(s, v, t)
        if o is not None: cibles.append((max(o[0], .1), 0.))
        for gap, vl in cibles:
            ss = self.s0 + max(v * self.T + v * (v - vl) / (2 * np.sqrt(self.amax * self.b)), 0)
            a = min(a, self.amax * (1 - (v / v0) ** 4 - (ss / max(gap, .1)) ** 2))
        self.pb = .8 * self.pb + self.rng.normal(0, self.bruit)
        return float(np.clip(a + self.pb, -VE['freinmax'], 2.5))


def trafic(R, graine, dense=True):
    """Les véhicules qui roulent devant, un à la fois : chacun entre à une position, roule à sa façon (un IDM plus ou moins
    rapide), et sort à une intersection. Tirés d'après la graine."""
    rng = np.random.default_rng(10_000 + graine); L = []; s = rng.uniform(100, 400)
    while s < R['n'] - 300:
        sorties = [I['s'] for I in R['inters'] if I['s'] > s + 200]
        fin = float(rng.choice(sorties)) if sorties and rng.random() < .7 else float(R['n'])
        L.append(dict(entree=float(s), sortie=fin, v0=float(rng.uniform(.7, 1.05)), T=float(rng.uniform(1., 2.)), graine=int(rng.integers(1e9))))
        s = fin + rng.uniform(100, 600) * (.4 if dense else 1.)
    return L


class Monde:
    """Un trajet : l'égo (la voiture qu'on conseille), le véhicule de devant, les feux, les voitures qui croisent et les
    piétons. step(u) avance de DT."""
    def __init__(self, graine, longueur=4000., vehicule='ve', dense=True):
        self.R = route(graine, longueur, dense); self.vehs = trafic(self.R, graine, dense); self.ve = VEHICULES[vehicule]
        self.t, self.s, self.etat = 0., 0., np.array([0., 0.]); self.lead = None; self.li = 0; self.fini = False
        self.pietons = {}        # (passage, piéton) -> dict(etat='attente'|'cede'|'traverse'|'fini', t0)

    def __deepcopy__(self, memo):   # la route ne change pas : partagée
        c = Monde.__new__(Monde); memo[id(self)] = c; memo[id(self.R)] = self.R
        for k, x in self.__dict__.items(): setattr(c, k, copy.deepcopy(x, memo))
        return c

    def pente(self, s=None): return float(self.R['pente'][int(np.clip(self.s if s is None else s, 0, self.R['n'] - 1))])

    def devant(self):
        return None if self.lead is None else (self.lead['s'] - self.s - LONGUEUR, self.lead['v'])

    def _lead(self):
        # entrée : quand l'égo approche, le véhicule apparaît à 40–80 m devant (il s'insère) ; sortie : il tourne
        if self.lead is None and self.li < len(self.vehs) and self.s >= self.vehs[self.li]['entree']:
            V = self.vehs[self.li]; self.li += 1
            self.lead = dict(s=self.s + 60., v=max(self.etat[0], 5.), sortie=V['sortie'],
                             cond=Conducteur(self.R, np.random.default_rng(V['graine']), v0=V['v0'], T=V['T'], bruit=.1,
                                             monde=self if self.R['passages'] or any('tc' in I for I in self.R['inters']) else None),
                             etat=np.array([max(self.etat[0], 5.), 0.]))
        if self.lead is not None:
            L = self.lead
            if L['s'] >= L['sortie'] or L['s'] >= self.R['n'] - 1: self.lead = None; return
            u = L['cond'](L['s'], L['v'], self.t); e, _, _ = voiture(L['etat'], u, self.pente(L['s']))
            L['s'] += (L['v'] + e[0]) / 2 * DT; L['v'] = e[0]; L['etat'] = e

    # ---------------------------------------------------------- piétons et voitures qui croisent
    @staticmethod
    def engage(c, s, v):
        """Une voiture qui ne peut plus s'arrêter confortablement (2,5 m/s²) avant un passage en c : le piéton la laisse passer."""
        return c - s < 0 or v * v / (2 * 2.5) > c - s - 1.

    def _pietons(self):
        t = self.t; vs = [(self.s, float(self.etat[0]))] + ([(self.lead['s'], self.lead['v'])] if self.lead else [])
        for ip, P in enumerate(self.R['passages']):
            c = P['s']
            if not (self.s - 20 < c < self.s + 250): continue
            for j in range(int(np.searchsorted(P['ta'], t - 300)), int(np.searchsorted(P['ta'], t, 'right'))):
                st = self.pietons.setdefault((ip, j), dict(etat='attente', t0=None))
                if st['etat'] == 'fini': continue
                if st['etat'] == 'traverse':
                    if t >= st['t0'] + P['w'][j]: st['etat'] = 'fini'
                    continue
                if st['etat'] == 'attente' and t < P['ta'][j] + 1.: continue          # il regarde (1 s)
                if any(s < c + 4 + LONGUEUR and c - s < 150 and self.engage(c, s, v) for s, v in vs): st['etat'] = 'cede'
                else: st['t0'] = t; st['etat'] = 'traverse'

    def conflits(self, s, v):
        """Les zones à ne pas occuper, vues depuis une voiture en s à v : (p_in, p_out) en position de l'avant de la voiture
        (s'arrêter avant p_in, ou avoir dépassé p_out), et la fenêtre [t0, t1] où la zone est occupée. Voitures qui croisent
        à un cédez-le-passage ou un stop (vues à moins de 120 m), piétons (vus à moins de 100 m) : au bord du trottoir, il
        traversera, sauf si la voiture est engagée ; en train de traverser, jusqu'à ce qu'il ait fini."""
        t, L = self.t, []
        for I in self.R['inters']:
            if 'tc' not in I or I['type'] not in ('cedez', 'stop'): continue
            p_in, p_out = I['s'] - 3., I['s'] + LARGEUR / 2 + LONGUEUR + 1.
            if s >= p_out or I['s'] - s > 200: continue
            tc, vc = I['tc'], I['vc']
            for j in range(int(np.searchsorted(tc, t - 3)), int(np.searchsorted(tc, t + 16.))):
                t1 = tc[j] + (LARGEUR + LONGUEUR) / vc[j]
                if tc[j] - t <= 120. / vc[j] and t1 >= t: L.append(dict(p_in=p_in, p_out=p_out, t0=float(tc[j]), t1=float(t1), nature='priorité', s=I['s']))
        for ip, P in enumerate(self.R['passages']):
            c = P['s']; p_in, p_out = c - 1., c + 4. + LONGUEUR
            if s >= p_out or c - s > 100: continue
            for j in range(int(np.searchsorted(P['ta'], t - 300)), int(np.searchsorted(P['ta'], t, 'right'))):
                st = self.pietons.get((ip, j), dict(etat='attente', t0=None))
                if st['etat'] == 'traverse': L.append(dict(p_in=p_in, p_out=p_out, t0=st['t0'], t1=st['t0'] + float(P['w'][j]), nature='piéton', s=c))
                elif st['etat'] == 'attente' and not self.engage(c, s, v):
                    t0 = max(float(P['ta'][j]) + 1., t); L.append(dict(p_in=p_in, p_out=p_out, t0=t0, t1=t0 + float(P['w'][j]), nature='piéton', s=c))
        return L

    def occupe(self, s_av, s, t0, t1):
        """Les zones occupées que l'avant de l'égo a traversées entre s_av et s, entre t0 et t1 : la sûreté réalisée."""
        out = []
        for I in self.R['inters']:
            if 'tc' not in I or I['type'] not in ('cedez', 'stop'): continue
            a, b = I['s'] - 2., I['s'] + LARGEUR / 2 + LONGUEUR
            if not (s > a and s_av < b): continue
            tc, vc = I['tc'], I['vc']
            for j in range(int(np.searchsorted(tc, t0 - 3)), int(np.searchsorted(tc, t1, 'right'))):
                if tc[j] < t1 - 1e-6 and tc[j] + (LARGEUR + LONGUEUR) / vc[j] > t0 + 1e-6: out.append('priorité'); break
        for ip, P in enumerate(self.R['passages']):
            a, b = P['s'], P['s'] + 4. + LONGUEUR
            if not (s > a and s_av < b): continue
            for (i, j), st in self.pietons.items():
                if i == ip and st['t0'] is not None and st['t0'] < t1 - 1e-6 and st['t0'] + P['w'][j] > t0 + 1e-6: out.append('piéton'); break
        return out

    def scene(self):
        """Pour dessiner les piétons : [passage, avancement (−1 : au bord du trottoir), côté de départ]."""
        out = []
        for ip, P in enumerate(self.R['passages']):
            if not (self.s - 30 < P['s'] < self.s + 160): continue
            for j in range(int(np.searchsorted(P['ta'], self.t - 300)), int(np.searchsorted(P['ta'], self.t, 'right'))):
                st = self.pietons.get((ip, j))
                if st is None or st['etat'] == 'fini': continue
                out.append([round(P['s'], 1), round(min((self.t - st['t0']) / P['w'][j], 1.), 3) if st['etat'] == 'traverse' else -1, int(P['cote'][j])])
        return out

    def contexte(self):
        """Ce qui est donné au système : pente, courbure et vitesse réglementaire devant ; intersections et feux ; devant ;
        les zones à céder (voitures qui croisent, piétons)."""
        return dict(s=self.s, t=self.t, devant=self.devant(), inters=[(I, feu(I, self.t)) for I in self.R['inters'] if -5 < I['s'] - self.s < 300],
                    conflits=self.conflits(self.s, float(self.etat[0])))

    def step(self, u):
        v0 = self.etat[0]; self.etat, E, aeff = voiture(self.etat, u, self.pente(), self.ve)
        self.s += (v0 + self.etat[0]) / 2 * DT; self._lead(); self.t += DT; self._pietons()
        self.fini = self.s >= self.R['n'] - 5
        return E, aeff
