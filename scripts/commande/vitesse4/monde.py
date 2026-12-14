"""Version 4 du monde : une route à plusieurs voies, tout le trafic simulé, des changements de voie.

Repris de la version 3 (vitesse/monde.py) sans changement : la géométrie de la route (virages, relief, limitations, feux,
stops, cédez-le-passage, tournants), les voitures qui croisent aux cédez-le-passage et aux stops, les passages piétons, la
physique des deux voitures (électrique, essence) et le conducteur IDM.

Nouveau :
- des voies : de une à trois par zone, numérotées de droite à gauche ; une voie peut commencer ou finir (on se rabat avant sa
  fin) ; avant un tournant, la voie de gauche (ou de droite) est réservée à ceux qui tournent avec la route ;
- tout le trafic de la route est simulé, pas seulement le véhicule de devant : voitures, camions, cyclistes (voie de droite,
  en ville), véhicules arrêtés (livraison) ; chacun a son caractère (vitesse voulue, temps inter-véhicules, politesse) ;
  ils suivent (IDM), changent de voie (MOBIL, Kesting 2007), respectent feux, stops, piétons et priorités, entrent aux
  intersections et en sortent ; de temps en temps, l'un d'eux freine fort ;
- la densité change par zone (fluide, chargé, saturé) ;
- l'égo change de voie : en 4 s, en occupant les deux voies pendant la manœuvre ; les autres le voient et réagissent.

Ce qui est donné au système (le contexte) : la carte (voies comprises), les feux et leur cycle, les voitures qui croisent
et les piétons vus, et les véhicules autour de lui (à 150 m devant, 80 m derrière, sur sa voie et les voisines), avec leur
position, leur vitesse, leur longueur et leur clignotant. Pas leur caractère, ni ce qu'ils vont faire.

Unités SI. Pas DT = 0,5 s. Positions : s le long de la route (avant du véhicule), y latéral (voie k : y = k · LV).
"""
import os, copy, importlib.util, numpy as np

_sp = importlib.util.spec_from_file_location('monde3', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'vitesse', 'monde.py'))
W3 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(W3)

DT, G = W3.DT, W3.G
LV = 3.5                 # largeur d'une voie (m)
RECOUVRE = 2.6           # deux véhicules se gênent si leurs axes sont à moins de 2,6 m (largeur 1,8 m et un peu d'air)
DUREE_CHANGEMENT = 4.2   # durée d'un changement de voie de l'égo (s) : accélération latérale au plus 1 m/s² (R157, § 5.2.6.6.1) ; les autres : de 3 à 5 s
CLIGNOTANT = 1.5         # on met le clignotant 1,5 s avant de bouger
VUE_AV, VUE_AR = 150., 80.
TMAX = W3.TMAX_TRAFIC

TYPES = dict(   # longueur, facteur de vitesse voulue, temps inter-véhicules, accélération, freinage confortable, vitesse max
    voiture=dict(L=4.5, vf=(.9, 1.12), T=(.8, 1.8), amax=(1.2, 2.2), b=(1.5, 2.5), vmax=50.),
    camion=dict(L=12., vf=(.85, .95), T=(1.6, 2.2), amax=(.6, .9), b=(1.2, 1.8), vmax=24.),
    velo=dict(L=1.8, vf=(.7, 1.), T=(1., 1.5), amax=(.6, 1.), b=(1.5, 2.), vmax=6.5),
)


CARTE_ANCIENNE = os.environ.get('CARTE_ANCIENNE', '') == '1'   # les mesures faites avant le 13 décembre 2026


# ------------------------------------------------------------------ la route à voies
def route(graine, longueur=4000.):
    """La route de la version 3 (même graine, même géométrie), plus ses voies, ses zones de densité, ses véhicules arrêtés."""
    R = W3.route(graine, longueur, dense=True); n = R['n']; rng = np.random.default_rng(70_000 + graine)
    vkmh = R['vlim'] * 3.6
    imin = np.zeros(n, int); imax = np.zeros(n, int); dens = np.zeros(n); zones = []
    lo, nv, z0 = 0, 0, 0
    while z0 < n:
        z1 = min(n, z0 + int(rng.uniform(600, 1500)))
        vz = float(np.median(vkmh[z0:z1]))
        nn = int(rng.choice([1, 2], p=[.45, .55]) if vz <= 50 else rng.choice([1, 2, 3], p=[.2, .65, .15]) if vz <= 70 else rng.choice([1, 2], p=[.3, .7]))
        lo0, nv0 = lo, nv
        if nv:   # on ajoute ou retire des voies d'un côté ou de l'autre
            if nn > nv: lo = lo - (nn - nv) if (rng.random() < .4 and lo >= nn - nv) else lo
            elif nn < nv: lo = lo + (nv - nn) if rng.random() < .5 else lo
        nv = nn; imin[z0:z1] = lo; imax[z0:z1] = lo + nv - 1
        if nv0 - nv == 2:   # deux voies en moins : l'une après l'autre, à 200 m d'écart, comme sur une vraie route
            zm = min(z1, z0 + 200); imin[z0:zm] = lo0 + (1 if lo > lo0 else 0); imax[z0:zm] = imin[z0] + nv0 - 2
        regime = str(rng.choice(['fluide', 'charge', 'sature'], p=[.45, .38, .17]))
        dens[z0:z1] = dict(fluide=7., charge=18., sature=32.)[regime] * rng.uniform(.8, 1.2)   # véhicules par km et par voie
        zones.append(dict(s0=z0, s1=z1, voies=nv, regime=regime)); z0 = z1
    # avant un tournant de la route, sur plusieurs voies : la voie du bord (gauche pour tourner à gauche) est réservée
    for I in R['inters']:
        i = int(I['s']); I['voie_tourne'] = None
        if I['tourne'] and imax[i] > imin[i]: I['voie_tourne'] = int(imax[i] if I['tourne'] > 0 else imin[i])
    # véhicules arrêtés (livraison, panne) : sur la voie de droite, là où il y en a au moins deux, en ville surtout
    arrets = []
    for c in np.arange(200., n - 200., 250.):
        c = float(c + rng.uniform(-80, 80)); i = int(c)
        if imax[i] == imin[i] or any(abs(I['s'] - c) < 80 for I in R['inters']) or abs(R['kappa'][i]) > 1 / 200: continue
        if rng.random() < (.35 if vkmh[i] <= 50 else .1):
            t0 = float(rng.uniform(0, 600)); arrets.append(dict(s=c, voie=int(imin[i]), t0=t0, t1=t0 + float(rng.uniform(60, 400))))
    # les passages piétons traversent toutes les voies : la durée d'une traversée suit la largeur
    for P in R['passages']:
        i = int(P['s']); nl = imax[i] - imin[i] + 1
        P['w'] = P['w'] * (nl * LV + 1.) / W3.LARGEUR
    # tourner à gauche depuis la voie k raccourcit le rayon de k · LV : avec 12 m sur la voie de droite, il restait 5 m, 1,5 m, ou moins
    # que zéro, sur la voie de gauche (braquage minimal de la voiture : environ 5 m). On élargit ces tournants-là (environ 6 % des routes)
    # pour que la voie de gauche garde 8,5 m, comme à deux voies ; les autres routes ne changent pas. CARTE_ANCIENNE=1 : comme avant.
    if not CARTE_ANCIENNE:
        for I in R['inters']:
            i = int(I['s']); g = int(imax[i:i + 45].max())
            if I['tourne'] > 0 and g >= 2:
                I['rayon'] = 12. + (g - 1) * LV; m = int(np.pi / 2 * I['rayon']); R['kappa'][i:i + m] = 1. / I['rayon']
                R['cap'] = np.concatenate([[0.], np.cumsum(R['kappa'][:-1])]); R['x'] = np.cumsum(np.cos(R['cap'])); R['y'] = np.cumsum(np.sin(R['cap']))
    R.update(imin=imin, imax=imax, dens=dens, zones=zones, arrets=arrets,
             vdes_droit=None, ints=np.array([I['s'] for I in R['inters']]), pass_s=np.array([P['s'] for P in R['passages']]))
    return R


def voies(R, s):
    i = int(np.clip(s, 0, R['n'] - 1)); return int(R['imin'][i]), int(R['imax'][i])


def voie_ok(R, k, s0, s1):
    """La voie k existe-t-elle de s0 à s1 ?"""
    i, j = int(np.clip(s0, 0, R['n'] - 1)), int(np.clip(s1, 0, R['n'] - 1))
    return bool(np.all(R['imin'][i:j + 1] <= k) and np.all(R['imax'][i:j + 1] >= k))


def fin_voie(R, k, s, portee=400.):
    """Où la voie k cesse d'exister devant s (dans la portée), ou None."""
    i = int(np.clip(s, 0, R['n'] - 1)); j = int(np.clip(s + portee, 0, R['n'] - 1))
    bad = np.nonzero((R['imin'][i:j + 1] > k) | (R['imax'][i:j + 1] < k))[0]
    return float(i + bad[0]) if len(bad) else None


_CARTES = {}
def vitesses(R):
    """Vitesse voulue le long de la route (virage à 2 m/s², anticipé en freinant à 1,5 m/s²), pour qui suit la route, et
    pour qui va tout droit aux tournants (il quitte la route)."""
    if _CARTES.get('R') is R: return _CARTES['v']   # la route elle-même, pas son id : Python réutilise les adresses
    def anticipe(kappa):
        v = np.minimum(R['vlim'], np.sqrt(2. / np.maximum(np.abs(kappa), 1e-9)))
        for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], np.sqrt(v[i + 1] ** 2 + 2 * 1.5))
        return v
    kd = R['kappa'].copy()
    for I in R['inters']:
        if I['tourne']: a = int(I['s']); kd[a:a + int(np.pi / 2 * I.get('rayon', 12)) + 2] = 0.
    _CARTES.update(R=R, v=(anticipe(R['kappa']), anticipe(kd))); return _CARTES['v']


# ------------------------------------------------------------------ les autres usagers
def idm(v, v0, gap, vl, T, s0, amax, b):
    a = amax * (1 - (v / max(v0, .1)) ** 4)
    if gap is not None:
        ss = s0 + max(v * T + v * (v - vl) / (2 * np.sqrt(amax * b)), 0.)
        a -= amax * (ss / max(gap, .1)) ** 2
    return a


class Vehicule:
    """Un usager simulé (pas l'égo). s : position de l'avant ; y : position latérale ; k : voie courante (celle où il est, ou
    celle qu'il quitte pendant un changement) ; cible : la voie visée pendant un changement."""
    __slots__ = ('id', 'type', 'L', 's', 'y', 'k', 'cible', 'tc', 'D', 'clign', 'v', 'a', 'vf', 'T', 'amax', 'b', 'pol', 'bsafe',
                 'suit', 'iI', 'marque', 'frein', 'arret', 't_fin', 'dernier')

    def __init__(self, i, typ, s, k, v, rng, R, arret=None):
        P = TYPES[typ]; u = lambda ab: float(rng.uniform(*ab))
        self.id, self.type, self.L, self.s, self.k, self.y, self.cible, self.tc, self.D, self.clign = i, typ, P['L'], s, k, k * LV, None, 0., 4., None
        self.v, self.a = v, 0.
        self.vf, self.T, self.amax, self.b = u(P['vf']), u(P['T']), u(P['amax']), u(P['b'])
        self.pol = float(rng.choice([0., .3, .6], p=[.25, .5, .25])); self.bsafe = float(rng.uniform(2.5, 4.5) if self.pol == 0. else rng.uniform(1.5, 3.))
        self.iI = int(np.searchsorted(R['ints'], s)); self.suit = self._tire_suit(rng, R); self.marque = -1; self.frein = 0.
        self.arret = arret; self.t_fin = None

    def _tire_suit(self, rng, R):
        if self.iI >= len(R['inters']): return True
        return bool(rng.random() < (.85 if R['inters'][self.iI]['tourne'] == 0 else .55))

    def voies(self): return {self.k} if self.cible is None else {self.k, self.cible}


# ------------------------------------------------------------------ le monde
class Monde:
    """Un trajet : l'égo, le trafic de toute la route, les feux, les voitures qui croisent, les piétons. step(u, voie) avance
    de DT ; voie : la voie visée par l'égo (None : rester)."""
    def __init__(self, graine, longueur=4000., vehicule='ve'):
        self.R = route(graine, longueur); self.ve = W3.VEHICULES[vehicule]; self.rng = np.random.default_rng(60_000 + graine)
        self.t, self.s, self.etat, self.fini = 0., 0., np.array([0., 0.]), False
        lo, hi = voies(self.R, 0.); self.k = lo; self.y = lo * LV; self.cible = None; self.tc = 0.; self.clign = None   # clignotant de l'égo : posé par qui conduit
        self.ego_marque = -1; self.pietons = {}; self.vehs = []; self.nid = 0; self.evenements = []
        self._peuple()

    def __deepcopy__(self, memo):
        c = Monde.__new__(Monde); memo[id(self)] = c; memo[id(self.R)] = self.R
        for k, x in self.__dict__.items(): setattr(c, k, copy.deepcopy(x, memo))
        return c

    # ---------------------------------------------------------- naissance des usagers
    def _nouveau(self, typ, s, k, v, arret=None):
        V = Vehicule(self.nid, typ, s, k, v, self.rng, self.R, arret); self.nid += 1; self.vehs.append(V); return V

    def _tire_type(self, s):
        i = int(np.clip(s, 0, self.R['n'] - 1)); ville = self.R['vlim'][i] * 3.6 <= 50
        return str(self.rng.choice(['voiture', 'camion', 'velo'], p=[.84, .08, .08] if ville else [.86, .14, 0.]))

    def _libre(self, s, k, avant=12., arriere=12.):
        if k == self.k or k == self.cible:
            if -arriere < self.s - s < avant + W3.LONGUEUR: return False
        return not any(k in V.voies() and -arriere < V.s - s < avant + V.L for V in self.vehs)

    def _peuple(self):
        """Au départ : la route remplie selon la densité de chaque zone, à une vitesse proche de la vitesse voulue."""
        vd, _ = vitesses(self.R); R = self.R
        for z in R['zones']:
            for k in range(int(R['imin'][z['s0']]), int(R['imax'][z['s0']]) + 1):
                s = z['s0'] + self.rng.exponential(1000. / R['dens'][z['s0']])
                while s < z['s1'] - 5:
                    if voie_ok(R, k, s - 15, s + 15) and abs(s) > 40:
                        typ = self._tire_type(s)
                        if typ != 'velo' or k == R['imin'][int(s)]:
                            if self._libre(s, k, 15, 15): self._nouveau(typ, s, k, float(vd[int(s)] * self.rng.uniform(.6, .9)))
                    s += max(self.rng.exponential(1000. / R['dens'][int(min(s, R['n'] - 1))]), 12.)
        for a in R['arrets']: pass   # ils apparaissent à leur heure (_entrees)

    def _entrees(self):
        """À chaque pas : des usagers entrent au début de la route (selon la densité), et juste après les intersections
        (ils arrivent d'une rue voisine, lentement) ; les véhicules arrêtés apparaissent et repartent à leur heure."""
        R, vd = self.R, vitesses(self.R)[0]
        lo, hi = voies(R, 5.)
        for k in range(lo, hi + 1):
            if self.rng.random() < R['dens'][5] * vd[5] / 1000. * DT * .8 and self._libre(0., k, 20, 0):
                typ = self._tire_type(0.)
                if typ != 'velo' or k == lo: self._nouveau(typ, 0., k, float(vd[5] * .8))
        for I in R['inters']:
            if self.rng.random() < DT / 25.:
                s = I['s'] + 8.; lo, hi = voies(R, s)
                if self._libre(s, lo, 25, 25): self._nouveau(self._tire_type(s), s, lo, 3.)
        for a in R['arrets']:
            if a['t0'] <= self.t < a['t0'] + DT:
                if self._libre(a['s'], a['voie'], 5, 5):
                    V = self._nouveau('voiture', a['s'], a['voie'], 0., arret=a)
                    V.t_fin = a['t1']

    # ---------------------------------------------------------- perception d'un usager
    def _tous(self):
        """Tout le monde comme des tuples (s, L, v, voies, est_ego, objet)."""
        L = [(V.s, V.L, V.v, V.voies(), False, V) for V in self.vehs]
        L.append((self.s, W3.LONGUEUR, float(self.etat[0]), {self.k} if self.cible is None else {self.k, self.cible}, True, None))
        return L

    @staticmethod
    def meneur(tous, s, ks, soi=None):
        """Le plus proche devant s sur l'une des voies ks : (écart pare-chocs, vitesse, objet) ou None."""
        best = None
        for (sj, Lj, vj, kj, ego, o) in tous:
            if (ego and soi is None) or (o is not None and o is soi): continue
            if sj > s and kj & ks:
                g = sj - Lj - s
                if best is None or g < best[0]: best = (g, vj, o if not ego else 'ego')
        return best

    @staticmethod
    def suiveur(tous, s, L, ks, soi=None):
        """Le plus proche derrière (l'arrière de soi en s − L) sur l'une des voies ks : (écart, vitesse, objet) ou None."""
        best = None
        for (sj, Lj, vj, kj, ego, o) in tous:
            if (ego and soi is None) or (o is not None and o is soi): continue
            if sj <= s and kj & ks:
                g = s - L - sj
                if best is None or g < best[0]: best = (g, vj, o if not ego else 'ego')
        return best

    def obstacle(self, s, v, k, suit, marque, iI, amax):
        """La ligne d'arrêt devant un usager en s, voie k : feu rouge, stop pas encore marqué, fin de sa voie, tournant pris
        dans la mauvaise voie, et céder (voitures qui croisent, piétons). Renvoie la distance, ou None."""
        R, d_min = self.R, None
        def prend(d):
            nonlocal d_min
            if d is not None and -1 <= d <= 200 and (d_min is None or d < d_min): d_min = d
        for j in (iI, iI + 1):
            if j >= len(R['inters']): break
            I = R['inters'][j]; d = I['s'] - 3 - s
            if d < -1 or d > 200: continue
            if I['type'] == 'feu':
                c, reste = W3.feu(I, self.t)
                if c == 'rouge' or (c == 'orange' and v * v / (2 * 3.) < d + .5) or (c == 'vert' and reste < 2 and d > v * reste + 5 and v * v / (2 * 3.) < d):
                    prend(d)
            elif I['type'] == 'stop' and marque < j: prend(d)
            if I.get('voie_tourne') is not None and suit and k != I['voie_tourne']: prend(d - 8.)   # il attend de pouvoir se placer
            if I['type'] in ('cedez', 'stop') and 'tc' in I and d < 60 and not (v * v / (2 * 4.) > d + 1):
                p_out = I['s'] + W3.LARGEUR / 2 + 6.; ta = d / max(v, 1.) if v > 3 else (np.sqrt(2 * max(d, 0) / amax)); tl = ta + (p_out - I['s'] + 3) / max(v, 3.)
                tc, vc = I['tc'], I['vc']
                for m in range(int(np.searchsorted(tc, self.t - 3)), int(np.searchsorted(tc, self.t + 20))):
                    t1 = tc[m] + (W3.LARGEUR + W3.LONGUEUR) / vc[m]
                    if tc[m] - 1. < self.t + tl and t1 + 1. > self.t + ta: prend(max(d, .1)); break
        fv = fin_voie(R, k, s, 250.)
        if fv is not None: prend(fv - s - 2.)
        # piétons : le prochain passage devant, s'il y a quelqu'un dessus ou au bord, et qu'on peut encore s'arrêter
        ip = int(np.searchsorted(R['pass_s'], s - 1))
        if ip < len(R['passages']):
            P = R['passages'][ip]; d = P['s'] - 1 - s
            if 0 <= d < 60 and not self.engage(P['s'], s, v):
                for m in range(int(np.searchsorted(P['ta'], self.t - 300)), int(np.searchsorted(P['ta'], self.t + 2, 'right'))):
                    st = self.pietons.get((ip, m))
                    if (st is None and P['ta'][m] <= self.t + 2) or (st is not None and st['etat'] in ('attente', 'traverse')):
                        prend(max(d, .1)); break
        return d_min

    @staticmethod
    def engage(c, s, v): return c - s < 0 or v * v / (2 * 2.5) > c - s - 1.

    # ---------------------------------------------------------- les usagers bougent
    def _bouge(self):
        R = self.R; vd, vdd = vitesses(R); tous = self._tous(); n = R['n']
        dec = []
        for V in self.vehs:
            if V.arret is not None: dec.append(0.); continue
            i = int(np.clip(V.s, 0, n - 1))
            v0 = TYPES['velo']['vmax'] * V.vf if V.type == 'velo' else min((vd if V.suit else vdd)[i] * V.vf, TYPES[V.type]['vmax'])
            m = self.meneur(tous, V.s, V.voies(), V)
            a = idm(V.v, v0, m[0] if m else None, m[1] if m else 0., V.T, 2., V.amax, V.b)
            if V.pol > 0 or V.v < 6.:   # il laisse s'insérer devant lui qui clignote vers sa voie (fermeture éclair dans une file)
                for (sj, Lj, vj, kj, ego, o) in tous:
                    cj = self.clign if ego else o.clign
                    if o is V or cj != V.k or not (0 < sj - V.s < 25) or sj - Lj - V.s < 1.5: continue   # déjà à sa hauteur : il passe devant
                    a = min(a, idm(V.v, v0, sj - Lj - V.s, vj, V.T, 1., V.amax, V.b))
            d = self.obstacle(V.s, V.v, V.k if V.cible is None else V.cible, V.suit, V.marque, V.iI, V.amax)
            if d is not None: a = min(a, idm(V.v, v0, d, 0., V.T, 1., V.amax, V.b))
            if V.frein > self.t: a = min(a, -5.)
            elif self.rng.random() < DT / 900.: V.frein = self.t + float(self.rng.uniform(1., 2.5)); self.evenements.append(('freinage', round(self.t, 1), V.id))
            dec.append(float(np.clip(a, -8., V.amax)))
        for V, a in zip(self.vehs, dec):
            if V.arret is not None: continue
            v2 = max(V.v + a * DT, 0.); V.s += (V.v + v2) / 2 * DT; V.v = v2; V.a = a
            if V.cible is not None:   # changement de voie en cours : y glisse de k vers cible
                f = min((self.t + DT - V.tc) / V.D, 1.); V.y = (V.k + (V.cible - V.k) * (1 - np.cos(np.pi * f)) / 2) * LV
                if f >= 1.: V.k, V.cible, V.y = V.cible, None, V.cible * LV
            # stop : marqué quand il s'est arrêté devant la ligne
            if V.iI < len(R['inters']):
                I = R['inters'][V.iI]
                if I['type'] == 'stop' and abs(I['s'] - 3 - V.s) < 6 and V.v < .5: V.marque = V.iI
                # mal placé au tournant, presque arrêté, à moins de 25 m : il change d'itinéraire et prend la direction de sa voie
                # (sinon deux files qui se croisent s'attendent sans fin)
                vt = I.get('voie_tourne')
                if vt is not None and V.cible is None and I['s'] - V.s < 25 and V.v < 2.:
                    if V.suit and V.k != vt: V.suit = False
                    elif not V.suit and V.k == vt: V.suit = True
                if V.s >= I['s']:
                    if not V.suit: V.t_fin = self.t   # il quitte la route
                    V.iI += 1; V.suit = V._tire_suit(self.rng, R)
        # les changements de voie (MOBIL), une fois par seconde pour chacun, décalés
        tous = self._tous()
        for V in self.vehs:
            if V.arret is not None or V.cible is not None: continue
            if V.type == 'velo' and fin_voie(self.R, V.k, V.s, 150.) is None:   # un vélo ne change de voie que si la sienne finit,
                m = self.meneur(tous, V.s, {V.k}, V)                               # ou pour contourner un véhicule arrêté
                if not (m and isinstance(m[2], Vehicule) and m[2].arret is not None and m[0] < 30): continue
            if V.clign is not None:   # clignotant mis : il part quand le délai est passé, si c'est sûr ; il attend tant qu'il le veut encore
                if self.t >= V.tc:
                    if self._sur(tous, V, V.clign, V): V.cible = V.clign; V.tc = V.dernier = self.t; V.D = float(self.rng.uniform(3., 5.)); V.clign = None
                    elif self._mobil(tous, V, V) != V.clign: V.clign = None
                    else: V.tc = self.t + .5
                continue
            if (V.id + int(self.t / DT)) % 2: continue
            c = self._mobil(tous, V, V)
            if c is not None: V.clign = c; V.tc = self.t + float(self.rng.uniform(.5, 2.))
        self.vehs = [V for V in self.vehs if V.s < n - 2 and (V.t_fin is None or V.t_fin > self.t)]

    def _sur(self, tous, V, c, soi):
        """Le changement de V vers la voie c est-il sûr pour le futur suiveur (il freine à moins de bsafe) ? soi : V, ou None
        pour l'égo."""
        if not voie_ok(self.R, c, V.s - V.L, V.s + 30): return False
        f = self.suiveur(tous, V.s, V.L, {c}, soi); m = self.meneur(tous, V.s, {c}, soi)
        lent = V.v < 3. and (f is None or f[1] < 1.)   # au pas, derrière un usager arrêté (qui laisse passer) : 1 m suffit
        if m and m[0] < (1. if lent else max(2., .5 * V.v)): return False
        if f:
            if f[0] < (1. if lent else 2.): return False
            if lent: return True
            obj = f[2]; T = obj.T if isinstance(obj, Vehicule) else 1.2; am = obj.amax if isinstance(obj, Vehicule) else 1.5
            if idm(f[1], f[1] + 3., f[0], V.v, T, 2., am, 2.) < -V.bsafe: return False
        return True

    def _mobil(self, tous, V, soi):
        """MOBIL : il change si l'avantage (son accélération, plus la politesse envers ses suiveurs) dépasse un seuil et si le
        futur suiveur n'a pas à freiner trop fort. Obligé : voie qui finit, tournant à prendre ou à éviter."""
        R = self.R; lo, hi = voies(R, V.s); vd = vitesses(R)[0][int(np.clip(V.s, 0, R['n'] - 1))] * V.vf
        oblige = None
        fv = fin_voie(R, V.k, V.s, 250.)
        if fv is not None: oblige = V.k + 1 if V.k + 1 <= hi and voie_ok(R, V.k + 1, V.s, fv + 30) else V.k - 1
        md = self.meneur(tous, V.s, {V.k}, soi)
        if md and isinstance(md[2], Vehicule) and md[2].arret is not None and md[0] < 40:
            oblige = V.k + 1 if V.k + 1 <= hi else V.k - 1 if V.k - 1 >= lo else None
        if V.iI < len(R['inters']):
            I = R['inters'][V.iI]; vt = I.get('voie_tourne')
            if vt is not None and I['s'] - V.s < 180:
                if V.suit and V.k != vt: oblige = V.k + (1 if vt > V.k else -1)
                if not V.suit and V.k == vt: oblige = V.k + (-1 if vt == hi else 1)
        if oblige is not None and lo <= oblige <= hi: return oblige   # obligé : il l'annonce tout de suite ; il ne partira que si c'est sûr
        if self.t - getattr(V, 'dernier', -99.) < (15. if soi is None else 10.): return None   # facultatif : pas trop souvent
        m = self.meneur(tous, V.s, {V.k}, soi); a0 = idm(V.v, vd, m[0] if m else None, m[1] if m else 0., V.T, 2., V.amax, V.b)
        meilleur, gain = None, 0.
        for c in (V.k - 1, V.k + 1):
            if c < lo or c > hi: continue
            if oblige is not None and c != oblige: continue
            if not self._sur(tous, V, c, soi): continue
            mc = self.meneur(tous, V.s, {c}, soi); ac = idm(V.v, vd, mc[0] if mc else None, mc[1] if mc else 0., V.T, 2., V.amax, V.b)
            g = ac - a0 + (.3 if c < V.k else -.3) + (5. if c == oblige else 0.)   # garder la droite ; l'obligation passe avant
            f = self.suiveur(tous, V.s, V.L, {c}, soi)
            if f and isinstance(f[2], Vehicule): g -= V.pol * max(0., -idm(f[1], f[1] + 2, f[0], V.v, f[2].T, 2., f[2].amax, f[2].b))
            if g > .2 + .1 * (1 - V.pol) and g > gain: meilleur, gain = c, g
        return meilleur

    # ---------------------------------------------------------- piétons
    def _pietons(self):
        t = self.t; R = self.R
        proches = [(self.s, float(self.etat[0]))] + [(V.s, V.v) for V in self.vehs]
        for ip, P in enumerate(R['passages']):
            c = P['s']
            for j in range(int(np.searchsorted(P['ta'], t - 300)), int(np.searchsorted(P['ta'], t, 'right'))):
                st = self.pietons.setdefault((ip, j), dict(etat='attente', t0=None))
                if st['etat'] == 'fini': continue
                if st['etat'] == 'traverse':
                    if t >= st['t0'] + P['w'][j]: st['etat'] = 'fini'
                    continue
                if st['etat'] == 'attente' and t < P['ta'][j] + 1.: continue
                if any(s < c + 4 + 4.5 and c - s < 150 and self.engage(c, s, v) for s, v in proches): st['etat'] = 'cede'
                else: st['t0'] = t; st['etat'] = 'traverse'

    def conflits(self, s, v):
        """Les zones à céder vues depuis l'égo, comme en version 3 (voitures qui croisent, piétons)."""
        t, out, R = self.t, [], self.R
        for I in R['inters']:
            if 'tc' not in I or I['type'] not in ('cedez', 'stop'): continue
            p_in, p_out = I['s'] - 3., I['s'] + W3.LARGEUR / 2 + W3.LONGUEUR + 1.
            if s >= p_out or I['s'] - s > 200: continue
            tc, vc = I['tc'], I['vc']
            for j in range(int(np.searchsorted(tc, t - 3)), int(np.searchsorted(tc, t + 16.))):
                t1 = tc[j] + (W3.LARGEUR + W3.LONGUEUR) / vc[j]
                if tc[j] - t <= 120. / vc[j] and t1 >= t: out.append(dict(p_in=p_in, p_out=p_out, t0=float(tc[j]), t1=float(t1), nature='priorité', s=I['s']))
        for ip, P in enumerate(R['passages']):
            c = P['s']; p_in, p_out = c - 1., c + 4. + W3.LONGUEUR
            if s >= p_out or c - s > 100: continue
            for j in range(int(np.searchsorted(P['ta'], t - 300)), int(np.searchsorted(P['ta'], t, 'right'))):
                st = self.pietons.get((ip, j), dict(etat='attente', t0=None))
                if st['etat'] == 'traverse': out.append(dict(p_in=p_in, p_out=p_out, t0=st['t0'], t1=st['t0'] + float(P['w'][j]), nature='piéton', s=c))
                elif st['etat'] == 'attente' and not self.engage(c, s, v):
                    t0 = max(float(P['ta'][j]) + 1., t); out.append(dict(p_in=p_in, p_out=p_out, t0=t0, t1=t0 + float(P['w'][j]), nature='piéton', s=c))
        return out

    def occupe(self, s_av, s, t0, t1):
        out = []
        for I in self.R['inters']:
            if 'tc' not in I or I['type'] not in ('cedez', 'stop'): continue
            a, b = I['s'] - 2., I['s'] + W3.LARGEUR / 2 + W3.LONGUEUR
            if not (s > a and s_av < b): continue
            tc, vc = I['tc'], I['vc']
            for j in range(int(np.searchsorted(tc, t0 - 3)), int(np.searchsorted(tc, t1, 'right'))):
                if tc[j] < t1 - 1e-6 and tc[j] + (W3.LARGEUR + W3.LONGUEUR) / vc[j] > t0 + 1e-6: out.append('priorité'); break
        for ip, P in enumerate(self.R['passages']):
            a, b = P['s'], P['s'] + 4. + W3.LONGUEUR
            if not (s > a and s_av < b): continue
            for (i, j), st in self.pietons.items():
                if i == ip and st['t0'] is not None and st['t0'] < t1 - 1e-6 and st['t0'] + P['w'][j] > t0 + 1e-6: out.append('piéton'); break
        return out

    # ---------------------------------------------------------- l'égo
    def ego_voies(self): return {self.k} if self.cible is None else {self.k, self.cible}

    def autour(self):
        """Les usagers que voit l'égo : sur sa voie et les voisines, de 80 m derrière à 150 m devant. Pour chacun : id, type,
        voie (et voie visée), y, s, longueur, vitesse, clignotant (voie annoncée, ou None)."""
        ks = self.ego_voies(); ks = ks | {min(ks) - 1, max(ks) + 1}
        return [dict(id=V.id, type=V.type, k=V.k, cible=V.cible, y=V.y, s=V.s, L=V.L, v=V.v, clign=V.clign, arret=V.arret is not None)
                for V in self.vehs if -VUE_AR < V.s - self.s < VUE_AV and (V.voies() & ks)]

    def devant(self, ks=None):
        m = self.meneur(self._tous(), self.s, ks or self.ego_voies()); return None if m is None else (m[0], m[1])

    def contexte(self):
        return dict(s=self.s, t=self.t, k=self.k, cible=self.cible, y=self.y, voies=voies(self.R, self.s), autour=self.autour(),
                    inters=[(I, W3.feu(I, self.t)) for I in self.R['inters'] if -5 < I['s'] - self.s < 300],
                    conflits=self.conflits(self.s, float(self.etat[0])))

    def change(self, c):
        """L'égo commence un changement vers la voie c (adjacente), s'il n'en fait pas déjà un."""
        if self.cible is None and c is not None and c != self.k and abs(c - self.k) == 1: self.cible = c; self.tc = self.t

    def pente(self, s=None): return float(self.R['pente'][int(np.clip(self.s if s is None else s, 0, self.R['n'] - 1))])

    def step(self, u, voie=None):
        if voie is not None: self.change(voie)
        v0 = self.etat[0]; self.etat, E, aeff = W3.voiture(self.etat, u, self.pente(), self.ve)
        self.s += (v0 + self.etat[0]) / 2 * DT
        if self.cible is not None:
            f = min((self.t + DT - self.tc) / DUREE_CHANGEMENT, 1.); self.y = (self.k + (self.cible - self.k) * (1 - np.cos(np.pi * f)) / 2) * LV
            if f >= 1.: self.k, self.cible, self.y = self.cible, None, self.cible * LV
        # l'égo a marqué le stop s'il s'est arrêté à la ligne (à moins de 6 m, comme les autres ; Code de la route, R415-6)
        iI = int(np.searchsorted(self.R['ints'], self.s - 6))
        for j in (iI, iI + 1):
            if j < len(self.R['inters']):
                I = self.R['inters'][j]
                if I['type'] == 'stop' and -1 < I['s'] - 3 - self.s < 6 and self.etat[0] < .5: self.ego_marque = max(self.ego_marque, j)
        self._bouge(); self._entrees(); self.t += DT; self._pietons()
        self.fini = self.s >= self.R['n'] - 5
        return E, aeff


# ------------------------------------------------------------------ le conducteur de l'égo
class Conducteur:
    """L'humain au volant de l'égo : le même IDM que les autres (il anticipe virages et limitations, s'arrête aux feux, aux
    stops, cède aux piétons et aux voitures qui croisent), et MOBIL pour changer de voie (clignotant, puis 4 s de manœuvre).
    Il se place dans la bonne voie avant un tournant, et quitte une voie qui finit. Un peu de bruit sur l'accélération."""
    def __init__(self, M, rng=None, v0=1., T=1.4, amax=1.5, b=2., bruit=.15, pol=.3, bsafe=3.):
        self.rng = rng or np.random.default_rng(0); self.pb = 0.; self.clign = None; self.t_clign = 0.
        self.vf, self.T, self.amax, self.b, self.bruit, self.pol, self.bsafe, self.L, self.suit = v0, T, amax, b, bruit, pol, bsafe, W3.LONGUEUR, True

    def _proxy(self, M):
        self.s, self.k, self.cible, self.v = M.s, M.k, M.cible, float(M.etat[0]); self.iI = int(np.searchsorted(M.R['ints'], M.s - 3))
        return self

    def voies(self): return {self.k} if self.cible is None else {self.k, self.cible}

    def acceleration(self, M, vdes=None):
        """L'accélération voulue ; vdes : une vitesse imposée (la recommandation, quand il la suit)."""
        R = M.R; s, v = M.s, float(M.etat[0]); i = int(np.clip(s, 0, R['n'] - 1))
        v0 = max(vitesses(R)[0][i] * self.vf if vdes is None else min(vdes, vitesses(R)[0][i] * self.vf), .1)
        m = M.meneur(M._tous(), s, M.ego_voies())
        a = idm(v, v0, m[0] if m else None, m[1] if m else 0., self.T, 2.5, self.amax, self.b)
        if self.pol > 0 or v < 6.:   # comme les autres : il laisse s'insérer devant lui qui clignote vers sa voie
            for V in M.vehs:
                if V.clign == M.k and M.cible is None and 0 < V.s - s < 25 and V.s - V.L - s >= 1.5: a = min(a, idm(v, v0, V.s - V.L - s, V.v, self.T, 1., self.amax, self.b))
        d = M.obstacle(s, v, M.k if M.cible is None else M.cible, True, M.ego_marque, int(np.searchsorted(R['ints'], s - 6)), self.amax)
        if d is not None: a = min(a, idm(v, v0, d, 0., self.T, 1., self.amax, self.b))
        self.pb = .8 * self.pb + self.rng.normal(0, self.bruit)
        return float(np.clip(a + self.pb, -W3.VE['freinmax'], 2.5))

    def voie(self, M):
        """La voie où il décide d'aller (au moment où il part), ou None."""
        if M.cible is not None: return None
        if self.clign is not None:
            c = self.clign
            if M.t >= self.t_clign:
                if M._sur(M._tous(), self._proxy(M), c, None): self.clign = M.clign = None; self.dernier = M.t; return c
                if M._mobil(M._tous(), self._proxy(M), None) != c: self.clign = M.clign = None
                else: self.t_clign = M.t + .5
            return None
        c = M._mobil(M._tous(), self._proxy(M), None)
        if c is not None: self.clign = M.clign = c; self.t_clign = M.t + CLIGNOTANT
        return None

    def __call__(self, M, vdes=None): return self.acceleration(M, vdes), self.voie(M)
