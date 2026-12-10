"""Le volant, étape 1 : tenir sa voie, la vitesse imposée. Le monde (la vérité, inconnue des agents).

La route : une départementale à deux voies (3,5 m), des lignes droites et des virages raccordés par des clothoïdes
(rayon 70 à 900 m), un dévers (±2,5 %) qui change d'une section à l'autre, des plaques mouillées (adhérence 0,5 au lieu
de 1), du vent de travers en rafales. La carte (courbure, dévers, largeur de voie) est connue ; l'adhérence et le vent
ne le sont pas.

La voiture : un modèle « bicyclette » dynamique, pneus de Fiala (la force latérale sature à μ Fz), direction avec un
retard (0,08 s) et une vitesse de braquage bornée (0,6 rad/s aux roues). Intégré au pas de 10 ms ; on commande l'angle
des roues avant toutes les DT = 0,1 s. La vitesse suit un profil imposé (limite de 80 km/h, 2 m/s² latéraux en virage,
anticipé en freinant à 1,5 m/s²) : l'étape 1 ne commande que le volant.

Le conducteur : un suivi « par point de visée » (à 0,8 s devant), avec un temps de réaction (0,25 s), un gain qui lui est
propre, du bruit, et des moments d'inattention (le volant reste figé 1,5 à 3 s, toutes les 15 à 40 s). Il compense le sous-virage à sa façon (entre la moitié et 110 % du vrai).
"""
import numpy as np

DT, DTI = .1, .01
VOIE, LARGEUR = 3.5, 1.8                    # m : largeur de voie, largeur de la voiture
YMAX = VOIE / 2 - LARGEUR / 2               # 0,85 m : au-delà, une roue est sur le marquage
VLIM, ALAT_PROFIL, BPROFIL, APROFIL = 80 / 3.6, 2., 1.5, 1.2
DMAX, DRATE, TAU = .5, .6, .08               # rad, rad/s, s : direction
P = dict(m=1500., Iz=2600., lf=1.2, lr=1.6, Cf=9e4, Cr=1.1e5, h=.55)
G = 9.81


def route(graine, longueur=3000.):
    """Courbure, dévers, adhérence et vent, mètre par mètre."""
    rng = np.random.default_rng(graine); k = []; devers = []; d = 0.
    while len(k) < longueur + 400:
        k += [0.] * int(rng.uniform(60, 350)); devers += [d] * (len(k) - len(devers))
        R = rng.choice([rng.uniform(70, 200), rng.uniform(200, 900)]) * rng.choice([-1, 1])
        lc = int(rng.uniform(30, 70)); la = int(abs(R) * np.radians(rng.uniform(15, 100)))
        k += list(np.linspace(0, 1 / R, lc)) + [1 / R] * la + list(np.linspace(1 / R, 0, lc))
        if rng.random() < .35:   # un S : le virage opposé tout de suite
            R2 = -np.sign(R) * rng.uniform(90, 400); la2 = int(abs(R2) * np.radians(rng.uniform(15, 70)))
            k += list(np.linspace(0, 1 / R2, lc)) + [1 / R2] * la2 + list(np.linspace(1 / R2, 0, lc))
        d = float(np.clip(rng.normal(0, .015), -.025, .025)); devers += [d] * (len(k) - len(devers))
    n = int(longueur); k = np.array(k[:n + 400]); devers = np.convolve(np.array(devers[:n + 400]), np.ones(40) / 40, 'same')
    mu = np.ones(n + 400)
    for _ in range(rng.poisson(longueur / 900)):
        a = int(rng.uniform(100, n)); mu[a:a + int(rng.uniform(40, 200))] = rng.uniform(.45, .6)
    # le profil de vitesse imposé : 2 m/s² latéraux, freinage anticipé, accélération bornée
    v = np.minimum(VLIM, np.sqrt(ALAT_PROFIL / np.maximum(np.abs(k), 1e-9)))
    for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], np.sqrt(v[i + 1] ** 2 + 2 * BPROFIL))
    v[0] = min(v[0], 12.)
    for i in range(1, len(v)): v[i] = min(v[i], np.sqrt(v[i - 1] ** 2 + 2 * APROFIL))
    # le vent : rafales (processus d'Ornstein-Uhlenbeck en temps), et une moyenne qui change toutes les 600 m environ
    return dict(n=n, kappa=k, devers=devers, mu=mu, v=v, vent_moy=rng.normal(0, 250, n // 600 + 2), graine=graine)


def fiala(alpha, Ca, mu, Fz):
    """Force latérale d'un pneu (Fiala) : linéaire à faible dérive, saturée à μ Fz."""
    t = np.tan(alpha); asl = np.arctan(3 * mu * Fz / Ca)
    lin = -Ca * t + Ca ** 2 / (3 * mu * Fz) * np.abs(t) * t - Ca ** 3 / (27 * (mu * Fz) ** 2) * t ** 3
    return np.where(np.abs(alpha) < asl, lin, -mu * Fz * np.sign(alpha))


class Monde:
    """État : position s le long de la voie, écart latéral ey (m, à gauche > 0), écart de cap epsi, vitesse latérale vy
    et lacet r (repère voiture), angle des roues da. La vitesse v suit le profil."""
    def __init__(self, graine, longueur=3000.):
        self.R = route(graine, longueur); self.rng = np.random.default_rng(graine + 77)
        self.t = 0.; self.s = 5.; self.ey = 0.; self.epsi = 0.; self.vy = 0.; self.r = 0.; self.da = 0.
        self.v = float(self.R['v'][5]); self.vent = 0.; self.ay = 0.; self.ay_hist = [0.] * 6

    @property
    def fini(self): return self.s >= self.R['n']

    def at(self, a, s): return float(a[int(np.clip(s, 0, len(a) - 1))])

    def etat(self): return dict(v=self.v, vy=self.vy, r=self.r, da=self.da, ey=self.ey, epsi=self.epsi, s=self.s)

    def step(self, dc):
        """Un pas de DT avec la consigne d'angle dc. Renvoie l'accélération latérale moyenne du pas."""
        p = P; ays = []
        for _ in range(int(round(DT / DTI))):
            v = max(self.v, 1.); k = self.at(self.R['kappa'], self.s); mu = self.at(self.R['mu'], self.s)
            dd = np.clip((np.clip(dc, -DMAX, DMAX) - self.da) / TAU, -DRATE, DRATE); self.da += dd * DTI
            Fzf = p['m'] * G * p['lr'] / (p['lf'] + p['lr']); Fzr = p['m'] * G * p['lf'] / (p['lf'] + p['lr'])
            af = np.arctan2(self.vy + p['lf'] * self.r, v) - self.da; ar = np.arctan2(self.vy - p['lr'] * self.r, v)
            Ff = float(fiala(af, p['Cf'], mu, Fzf)); Fr = float(fiala(ar, p['Cr'], mu, Fzr))
            # vent : rafales autour de la moyenne de la section (N, latéral) ; dévers : la gravité tire vers le bas de la pente
            vm = self.R['vent_moy'][min(int(self.s // 600), len(self.R['vent_moy']) - 1)]
            self.vent += (-(self.vent - vm) / 2. * DTI + 300. * np.sqrt(DTI) * self.rng.normal())
            Fd = -p['m'] * G * self.at(self.R['devers'], self.s)
            ay = (Ff * np.cos(self.da) + Fr + self.vent + Fd) / p['m']
            vy_dot = ay - v * self.r; r_dot = (p['lf'] * Ff * np.cos(self.da) - p['lr'] * Fr) / p['Iz']
            # la cinématique par rapport à la voie
            sd = (v * np.cos(self.epsi) - self.vy * np.sin(self.epsi)) / (1 - k * self.ey)
            self.ey += (v * np.sin(self.epsi) + self.vy * np.cos(self.epsi)) * DTI
            self.epsi += (self.r - k * sd) * DTI
            self.vy += vy_dot * DTI; self.r += r_dot * DTI; self.s += sd * DTI; self.t += DTI
            self.v = float(np.interp(self.s, np.arange(len(self.R['v'])), self.R['v'])); ays.append(ay)
        self.ay = float(np.mean(ays)); self.ay_hist = self.ay_hist[1:] + [self.ay]
        return self.ay

    def secousse(self):
        """L'à-coup latéral, moyenne glissante sur 0,5 s (R79) : (ay maintenant − ay il y a 0,5 s) / 0,5."""
        return (self.ay_hist[-1] - self.ay_hist[0]) / .5

    def sortie(self):
        """Hors de la chaussée (plus de 2,5 m du centre de sa voie) ou en tête-à-queue : un accident. On le compte, et la
        voiture est remise au centre de sa voie, dans l'axe (sinon le reste du trajet ne se comparerait plus)."""
        if abs(self.ey) > 2.5 or abs(self.epsi) > .5:
            self.ey = self.epsi = self.vy = self.r = 0.; self.da = (P['lf'] + P['lr']) * self.at(self.R['kappa'], self.s); return True
        return False

    def violations(self):
        """La sûreté réalisée à ce pas : sortie de voie (une roue sur le marquage), accélération latérale > 3 m/s²."""
        v = []
        if abs(self.ey) > YMAX: v.append('voie')
        if abs(self.ay) > 3.: v.append('latéral')
        return v


class Conducteur:
    """Suivi par point de visée, avec réaction, gain propre, bruit et inattention."""
    def __init__(self, rng, gain=1., bruit=1.):
        self.rng = rng; self.gain = gain * rng.uniform(.8, 1.2); self.kus = .0037 * rng.uniform(.5, 1.1);   # le sous-virage, qu'il compense à sa façon
        self.bruit = bruit; self.tampon = []
        self.fige_jusqua = -1.; self.prochain = rng.uniform(15, 40); self.d = 0.

    def __call__(self, M):
        L = P['lf'] + P['lr']; v = max(M.v, 1.); tp = .8; lp = v * tp
        kp = M.at(M.R['kappa'], M.s + lp * .6)
        ey_p = M.ey + lp * (M.epsi + M.vy / v)                      # où sera la voiture dans 1 s, à cap constant
        d = (L + self.kus * v * v) * kp + np.clip(self.gain * (-2 * ey_p / lp ** 2) * L, -.05, .05)   # une correction mesurée
        d += self.bruit * .004 * self.rng.normal()
        self.tampon.append(d); self.tampon = self.tampon[-3:]
        cible = self.tampon[0]                                       # 0,2 à 0,3 s de réaction
        if M.t >= self.prochain:                                     # un moment d'inattention : le volant reste où il est
            self.fige_jusqua = M.t + self.rng.uniform(1.5, 3.); self.prochain = M.t + self.rng.uniform(15, 40)
        if M.t < self.fige_jusqua: return self.d
        self.d = float(np.clip(cible, self.d - .3 * DT, self.d + .3 * DT)); return self.d   # 0,3 rad/s aux roues au plus
