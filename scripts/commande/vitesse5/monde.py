"""Version 5 du monde : celui de la version 4 (voies, intersections, feux, piétons, tout le trafic), et la voiture tient
son volant.

Repris de la version 4 sans changement : la route, ses voies, ses intersections, le trafic (IDM, MOBIL), les piétons, la
chaîne de traction des deux voitures.

Nouveau, pour l'égo seulement (les autres usagers restent ceux de la version 4) :
- la vérité latérale du volant (volant/monde.py) : modèle « bicyclette » dynamique, pneus de Fiala, direction avec retard
  et vitesse de braquage bornée ; vent de travers en rafales, dévers, plaques mouillées (adhérence 0,45 à 0,6) ;
- l'adhérence est partagée (cercle d'adhérence) : l'accélération longitudinale est bornée par √((μ g)² − ay²) (ABS et
  antipatinage), et freiner ou accélérer fort réduit la force latérale que les pneus peuvent donner ;
- la position latérale est continue : y, mesuré depuis le centre de la voie de droite (voie k : centre en k · LV) ; les
  autres voient l'égo sur les voies que touche sa carrosserie, et sur celle que son clignotant annonce ;
- le pas de l'égo est de 0,1 s (le volant) ; le trafic avance par pas de 0,5 s, comme en version 4.
"""
import os, copy, importlib.util, numpy as np

ici = os.path.dirname(os.path.abspath(__file__)); racine = os.path.dirname(ici)
def _charge(nom, chemin):
    sp = importlib.util.spec_from_file_location(nom, os.path.join(racine, chemin)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
W4 = _charge('monde4', 'vitesse4/monde.py'); W3 = W4.W3; WV = _charge('mondevolant', 'volant/monde.py')

DT4 = W4.DT; DT = WV.DT; DTI = WV.DTI; LV = W4.LV; G = WV.G; P = WV.P
DMAX, DRATE, TAU = WV.DMAX, WV.DRATE, WV.TAU
DEMI = WV.LARGEUR / 2                        # demi-largeur de la voiture


def environnement(R, graine):
    """Ce que la carte ne dit pas au système (sauf le dévers) : plaques mouillées, vent moyen par section."""
    rng = np.random.default_rng(70_000 + graine); n = R['n'] + 400
    d = np.zeros(n); s = 0
    while s < n:
        L = int(rng.uniform(150, 500)); d[s:s + L] = np.clip(rng.normal(0, .015), -.025, .025); s += L
    d = np.convolve(d, np.ones(40) / 40, 'same'); mu = np.ones(n)
    for _ in range(rng.poisson(R['n'] / 800)):
        a = int(rng.uniform(100, R['n'])); mu[a:a + int(rng.uniform(40, 200))] = rng.uniform(.45, .6)
    return dict(devers=d, mu=mu, vent_moy=rng.normal(0, 250, n // 600 + 2))


PANNE_ANCIENNE = os.environ.get('PANNE_ANCIENNE', '') == '1'


class Monde(W4.Monde):
    """step(u, dc) avance l'égo de DT = 0,1 s : u la consigne d'accélération, dc l'angle des roues voulu ; le trafic avance
    toutes les 0,5 s. Le clignotant de l'égo (self.clign) est posé par qui conduit."""
    def __init__(self, graine, longueur=4000., vehicule='ve'):
        super().__init__(graine, longueur, vehicule)
        self.Rv = environnement(self.R, graine); self.rngv = np.random.default_rng(80_000 + graine)
        self.epsi = 0.; self.vy = 0.; self.r = 0.; self.da = 0.; self.vent = 0.; self.ay = 0.; self.ax = 0.
        self.ay_hist = [0.] * 6; self.ax_hist = [0.] * 6; self.man = None; self.t4 = DT4; self.E_pas = 0.; self.sorties = 0

    def __deepcopy__(self, memo):
        c = Monde.__new__(Monde); memo[id(self)] = c; memo[id(self.R)] = self.R; memo[id(self.Rv)] = self.Rv
        for k, x in self.__dict__.items(): setattr(c, k, copy.deepcopy(x, memo))
        return c

    def _entrees(self):
        """Une panne ne surgit pas sous les roues de l'égo : si elle apparaîtrait dans sa voie à moins de sa distance d'arrêt
        confortable (3 m/s², 2 s de réaction, 15 m de plus), elle attend un pas de trafic. Avant (PANNE_ANCIENNE=1), une voiture
        arrêtée pouvait apparaître 12 m devant l'égo lancé à 13 m/s (route 910322) : un choc que personne ne pouvait éviter."""
        if PANNE_ANCIENNE: return super()._entrees()
        v = float(self.etat[0]); d = v * v / 6. + 2. * v + 15.; self.retard = getattr(self, 'retard', {}); vrai = self.R['arrets']; dec = []
        for i, a in enumerate(vrai):
            r = self.retard.get(i, 0.)
            if a['t0'] + r <= self.t < a['t0'] + r + DT4 and a['voie'] in self.ego_voies() and -5. < a['s'] - self.s < d: self.retard[i] = r = r + DT4
            dec.append({**a, 't0': a['t0'] + r, 't1': a['t1'] + r} if r else a)
        self.R['arrets'] = dec
        try: super()._entrees()
        finally: self.R['arrets'] = vrai

    def at(self, a, s=None): return float(a[int(np.clip(self.s if s is None else s, 0, len(a) - 1))])
    def kappa(self, s=None): return self.at(self.R['kappa'], s)
    def mu(self, s=None): return self.at(self.Rv['mu'], s)
    def devers(self, s=None): return self.at(self.Rv['devers'], s)

    def _occupation(self):
        """Ce que voient les autres. Pendant un changement de voie (self.man) : la voie de départ et la voie visée, comme en
        version 4 (k, cible, tc). Sinon : la voie la plus proche, et une voisine si la carrosserie y mord (cible) ou si le
        clignotant l'annonce."""
        lo, hi = W4.voies(self.R, self.s)
        if self.man is not None:
            k0, k1, t0, T = self.man
            if self.t >= t0 + T: self.man = None; self.clign = None; self.k = int(np.clip(k1, lo, hi)) if lo <= k1 <= hi else int(np.clip(round(self.y / LV), lo, hi))
            else: self.k, self.cible = k0, k1; return
        touche = {k for k in range(lo, hi + 1) if abs(self.y - k * LV) < LV / 2 + DEMI - .1}
        k = int(np.clip(round(self.y / LV), lo, hi)); autres = (touche - {k})
        if self.clign is not None and lo <= self.clign <= hi: autres |= {self.clign}
        self.k = k; self.cible = min(autres, key=lambda c: abs(c - k)) if autres else None

    def change(self, c, duree=None, par=None):
        """Un changement de voie commence, vers c (adjacente) : la consigne latérale suit une courbe douce (accélération
        latérale de 1 m/s² au plus pour la version 4, R157)."""
        if self.man is None and c is not None and abs(c - self.k) == 1:
            self.man = (self.k, c, self.t, duree or DUREE); self.visee, self.nid_tc, self.man_par = c, self.nid, par or ('conducteur' if duree else 'systeme'); self.tc = self.t; self.cible = c; self.clign = c

    def yref(self, t=None):
        """La position latérale visée : le centre de sa voie, ou la courbe du changement en cours."""
        t = self.t if t is None else t
        if self.man is None: return self.k * LV
        k0, k1, t0, T = self.man; f = float(np.clip((t - t0) / T, 0, 1)); return (k0 + (k1 - k0) * (1 - np.cos(np.pi * f)) / 2) * LV

    def voies_ok(self):
        """Les voies où la carrosserie a le droit d'être : la sienne, et pendant un changement, la voie visée."""
        return {self.k} if self.man is None else {self.man[0], self.man[1]}

    def step(self, u, dc):
        """Un pas de 0,1 s. Renvoie (énergie du pas en J, accélération longitudinale réelle)."""
        # le longitudinal : la chaîne de traction de la version 4, sur 0,1 s
        sauve = W3.DT, W3.SOUS; W3.DT, W3.SOUS = DT, 2
        try: etat, E, a_tr = W3.voiture(self.etat, u, self.pente(), self.ve)
        finally: W3.DT, W3.SOUS = sauve
        v0 = float(self.etat[0]); mu = self.mu(); g = G
        # l'adhérence partagée : ce qui reste après le virage (ABS, antipatinage)
        alim = np.sqrt(max((mu * g) ** 2 - self.ay ** 2, (.15 * mu * g) ** 2))
        ax = float(np.clip((etat[0] - v0) / DT, -alim, alim)); v1 = max(v0 + ax * DT, 0.)
        if v1 == 0.: ax = -v0 / DT
        self.etat = np.array([v1, etat[1] if abs(ax) < alim - 1e-6 else ax]); self.ax = ax
        # le latéral : la bicyclette, avec l'adhérence que laisse le longitudinal
        ays = []; mu_lat = mu * np.sqrt(max(1 - (ax / (mu * g)) ** 2, .05))
        n = int(round(DT / DTI))
        for i in range(n):
            vr = v0 + (v1 - v0) * (i + .5) / n; v = max(vr, 1.); k = self.kappa()   # v : pour les angles de dérive seulement ; la voiture avance à vr
            dd = np.clip((np.clip(dc, -DMAX, DMAX) - self.da) / TAU, -DRATE, DRATE); self.da += dd * DTI
            Fzf = P['m'] * g * P['lr'] / (P['lf'] + P['lr']); Fzr = P['m'] * g * P['lf'] / (P['lf'] + P['lr'])
            af = np.arctan2(self.vy + P['lf'] * self.r, v) - self.da; ar = np.arctan2(self.vy - P['lr'] * self.r, v)
            Ff = float(WV.fiala(af, P['Cf'], mu_lat, Fzf)); Fr = float(WV.fiala(ar, P['Cr'], mu_lat, Fzr))
            if v < 2.:   # à l'arrêt ou presque, les pneus ne glissent pas : la voiture suit ses roues (cinématique)
                self.r = vr * np.tan(self.da) / (P['lf'] + P['lr']); self.vy = self.r * P['lr']; ay = vr * self.r
            else:
                vm = self.Rv['vent_moy'][min(int(self.s // 600), len(self.Rv['vent_moy']) - 1)]
                self.vent += -(self.vent - vm) / 2. * DTI + 300. * np.sqrt(DTI) * self.rngv.normal()
                ay = (Ff * np.cos(self.da) + Fr + self.vent * min(v / 15., 1.) - P['m'] * g * self.devers()) / P['m']
                vy_dot = ay - v * self.r; r_dot = (P['lf'] * Ff * np.cos(self.da) - P['lr'] * Fr) / P['Iz']
                self.vy += vy_dot * DTI; self.r += r_dot * DTI
            sd = (vr * np.cos(self.epsi) - self.vy * np.sin(self.epsi)) / (1 - k * self.y)
            self.y += (vr * np.sin(self.epsi) + self.vy * np.cos(self.epsi)) * DTI
            self.epsi += (self.r - k * sd) * DTI; self.s += sd * DTI; ays.append(ay)
        self.ay = float(np.mean(ays)); self.ay_hist = self.ay_hist[1:] + [self.ay]; self.ax_hist = self.ax_hist[1:] + [ax]
        self.t += DT; self._occupation()
        # l'égo a marqué le stop (comme en version 4)
        iI = int(np.searchsorted(self.R['ints'], self.s - 6))
        for j in (iI, iI + 1):
            if j < len(self.R['inters']):
                I = self.R['inters'][j]
                if I['type'] == 'stop' and -1 < I['s'] - 3 - self.s < 6 and self.etat[0] < .5: self.ego_marque = max(self.ego_marque, j)
        # le trafic : toutes les 0,5 s
        if self.t >= self.t4 - 1e-9:
            t = self.t; self.t = self.t4 - DT4; self._bouge(); self._entrees(); self.t = self.t4; self._pietons(); self.t = t; self.t4 += DT4
        self.fini = self.s >= self.R['n'] - 5
        return E, ax

    def secousse(self): return (self.ay_hist[-1] - self.ay_hist[0]) / .5

    def couloir(self):
        """Les bords de la chaussée praticable ici : de la voie la plus à droite à la plus à gauche qui existent."""
        # une voie qui finit se termine en biseau sur 40 m : la chaussée y reste praticable
        v = [W4.voies(self.R, x) for x in (self.s, self.s - 20, self.s - 40)]
        return min(a for a, _ in v) * LV - LV / 2, max(b for _, b in v) * LV + LV / 2

    def adherence(self):
        """La part de l'adhérence utilisée (1 : à la limite)."""
        return float(np.hypot(self.ax, self.ay) / (self.mu() * G))

    def sortie(self):
        """Hors de la chaussée (une roue à plus de 1 m au-delà du bord) ou en travers : un accident. On le compte, et la
        voiture est remise au centre de la voie la plus proche, dans l'axe."""
        b0, b1 = self.couloir()
        if self.y - DEMI < b0 - 1. or self.y + DEMI > b1 + 1. or abs(self.epsi) > .6:
            lo, hi = W4.voies(self.R, self.s); self.y = float(np.clip(round(self.y / LV), lo, hi)) * LV
            self.epsi = self.vy = self.r = 0.; self.da = (P['lf'] + P['lr']) * self.kappa(); self.sorties += 1; self._occupation(); return True
        return False

    def lateral_viol(self, voie_ok):
        """La sûreté latérale réalisée à ce pas. voie_ok : les voies où la carrosserie a le droit d'être (sa voie, et pendant
        un changement annoncé, la voie visée)."""
        v = []; b0, b1 = self.couloir()
        if self.y - DEMI < b0 or self.y + DEMI > b1: v.append('chaussée')
        else:
            bas, haut = min(voie_ok) * LV - LV / 2, max(voie_ok) * LV + LV / 2
            if self.y - DEMI < bas or self.y + DEMI > haut: v.append('marquage')
        if abs(self.ay) > 3.: v.append('latéral')
        return v


# ------------------------------------------------------------------ le conducteur de l'égo
class Conducteur(W4.Conducteur):
    """Le conducteur de la version 4 (IDM, MOBIL, clignotant, voies des tournants), qui tient maintenant le volant comme
    celui du volant (volant/monde.py) : il vise un point à 0,8 s devant, sur le centre de sa voie, ou pendant un changement
    de voie sur une courbe douce de 4 à 5,5 s vers la voie visée ; temps de réaction, sous-virage compensé à sa façon,
    bruit, et des moments d'inattention où son volant reste figé (1,5 à 3 s, toutes les 15 à 40 s)."""
    def __init__(self, M, rng=None, **kw):
        super().__init__(M, rng, **kw)
        self.gain = self.rng.uniform(.8, 1.2); self.kus = .0037 * self.rng.uniform(.5, 1.1); self.tampon = []; self.d = 0.
        self.fige_jusqua = -1.; self.prochain = self.rng.uniform(15, 40); self.dec = 0.

    def lateral(self, M):
        L = P['lf'] + P['lr']; v = max(float(M.etat[0]), 1.); tp = .8; lp = max(v * tp, 4.)
        kp = M.kappa(M.s + lp * .6)
        ey_p = (M.y - M.yref(M.t + tp)) + lp * (M.epsi + M.vy / v)
        d = (L + self.kus * v * v) * kp + np.clip(self.gain * (-2 * ey_p / lp ** 2) * L, -.05 - .1 * (v < 8), .05 + .1 * (v < 8))
        d += .004 * self.rng.normal(); self.tampon.append(d); self.tampon = self.tampon[-3:]
        if M.t >= self.prochain: self.fige_jusqua = M.t + self.rng.uniform(1.5, 3.); self.prochain = M.t + self.rng.uniform(15, 40)
        if M.t < self.fige_jusqua: return self.d
        vit = .3 if v > 8 else .6   # en ville, au pas, on tourne le volant plus vite
        self.d = float(np.clip(self.tampon[0], self.d - vit * DT, self.d + vit * DT)); return self.d

    def decide(self, M):
        """Accélération, volant, et la voie où il part (ou None) ; les décisions de voie toutes les 0,5 s, comme en version 4."""
        c = None
        if M.man is None and M.t >= self.dec - 1e-9:
            self.dec = M.t + DT4; sauve = M.cible; M.cible = None
            try: c = self.voie(M)   # celle de la classe du conducteur (vitesse5/conducteur.py), qui retombe sur la version 4
            finally: M.cible = sauve
        return self.acceleration(M), self.lateral(M), c


DUREE = W4.DUREE_CHANGEMENT
