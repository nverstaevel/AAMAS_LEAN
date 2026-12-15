"""Un conducteur simulé plus réaliste pour la version 5 (13 décembre 2026). Même conduite longitudinale, mêmes choix de voie, même
point de visée que W.Conducteur ; seule l'inattention change.

L'ancien conducteur figeait son volant 1,5 à 3 s toutes les 15 à 40 s, n'importe où, même en plein virage : il sortait de la route
une trentaine de fois par 100 km. Ici, il quitte la route des yeux comme on l'a mesuré en conduite réelle (Morando, Victor et Dozza, 2019,
figure 4, conduite manuelle) :
- regard hors de la route : loi lognormale, médiane 0,8 s, 95 % sous 1,9 s (4 % dépassent 2 s) ; la médiane varie d'un conducteur à l'autre (0,7 à 0,9) ;
- regard sur la route : loi gaussienne inverse, moyenne 3,58 s (2,36 à 5,58 selon le conducteur), médiane 1,7 s.
Pendant un regard ailleurs, le volant reste où il est. Les conducteurs regardent davantage la route quand ils tournent (Tivesten et Dozza,
2014), et n'utilisent en aveugle qu'une part du temps qui les sépare de la ligne (Godthelp, Milgram et Blaauw, 1984). Notre façon de le traduire est une hypothèse :
il ne détourne les yeux que hors changement de voie, les roues à peu près droites, et si, volant tenu, il ne doit pas mordre la ligne avant TLC secondes."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
W = C.W
P, DT, LV = W.P, W.DT, W.LV

class Conducteur(W.Conducteur):
    CONTEXTE, REGARD, BRUIT = True, True, .004
    def __init__(self, M, rng=None, **kw):
        super().__init__(M, rng, **kw); self.prochain = 1e9                       # l'ancienne inattention est coupée
        self.ailleurs = float(self.rng.uniform(.7, .9)); self.route = float(self.rng.uniform(2.36, 5.58))
        self.fin_route = float(self.rng.wald(self.route, LAMBDA)); self.fin_ailleurs = -1.; self.regards = []

    def acceleration(self, M, vdes=None):
        """Il ralentit pour le virage de sa propre voie (2 m/s² de côté, freinage à 1,5 m/s², comme la carte des vitesses)."""
        i = int(M.s); k = M.R['kappa'][i:i + 80]; k = np.abs(k / np.maximum(1 - k * M.yref(), .3))
        v = float(np.sqrt(2. / np.maximum(k, 1e-6) + 3. * np.arange(len(k))).min()) if len(k) else 1e9
        vis, occ = M.cible, M.ego_voies()   # les voies que sa voiture occupe : il regarde toujours devant dans chacune
        if not BLOCAGE_ANCIEN and M.man is None: M.cible = None   # à cheval sans changer de voie, il vise sa propre voie (voir BLOCAGE_ANCIEN)
        M.ego_voies = lambda: occ; ob = M.obstacle
        if self.renonce(M): M.obstacle = lambda s, v, k, suit, *a: ob(s, v, k, False, *a)   # il ne cherche plus à se placer
        try: return super().acceleration(M, v if vdes is None else min(v, vdes))
        finally: M.cible = vis; del M.ego_voies; M.obstacle = ob

    def renonce(self, M):
        """Arrêté plus de RENONCE secondes à moins de 15 m de la ligne, hors de la voie de son tournant : il renonce à s'y placer et
        continue dans sa voie (le parcours simulé est le même ; seule la voie demandée change). Sans cela, à l'arrêt, son changement
        de voie n'avançait pas et il recommençait sans fin (routes 910300, 910303)."""
        if BLOCAGE_ANCIEN: return False
        i = int(np.searchsorted(M.R['ints'], M.s - 3)); I = M.R['inters'][i] if i < len(M.R['inters']) else {}
        if getattr(self, 'renonce_i', None) == i: return True
        vt = I.get('voie_tourne')
        if vt is None or I['s'] - 3 - M.s > 15 or M.k == vt or float(M.etat[0]) > .5: self.arret_mauvaise = None; return False
        if getattr(self, 'arret_mauvaise', None) is None: self.arret_mauvaise = M.t
        if M.t - self.arret_mauvaise < RENONCE: return False
        self.renonce_i = i; self.renoncements = getattr(self, 'renoncements', 0) + 1; return True

    def voie(self, M):
        """Il ne quitte pas, par confort, la voie de son prochain tournant à moins de 180 m (la distance où il s'y place)."""
        if self.renonce(M):   # plus de changement de voie avant ce carrefour
            if M.man is None and self.clign is not None: self.clign = M.clign = None
            return None
        c = super().voie(M)
        if BLOCAGE_ANCIEN or (c is None and self.clign is None): return c
        m = M.meneur(M._tous(), M.s, {M.k})
        if m and getattr(m[2], 'arret', None) is not None and m[0] < 40: return c   # un véhicule en panne devant : il faut le contourner
        i = int(np.searchsorted(M.R['ints'], M.s - 3)); I = M.R['inters'][i] if i < len(M.R['inters']) else {}
        if I.get('voie_tourne') == M.k and I['s'] - M.s < 180 and W.W4.fin_voie(M.R, M.k, M.s, 250.) is None: self.clign = M.clign = None; return None
        return c

    def franchit(self, M, horizon):
        """S'il garde le volant où il est, sa voiture mord-elle la ligne avant `horizon` secondes ? (son estimation, bicyclette stable)"""
        v = max(float(M.etat[0]), 1.); L = P['lf'] + P['lr']; y, e, s = M.y - M.k * LV, M.epsi + M.vy / v, M.s; r = v * self.d / (L + self.kus * v * v)
        for _ in range(int(round(horizon / .1))):
            e += (r - M.kappa(s) * v) * .1; y += v * np.sin(e) * .1; s += v * .1
            if abs(y) > LV / 2 - W.DEMI: return True
        return False

    def calme(self, M):
        """Peut-il quitter la route des yeux ? Pas de changement de voie, roues à peu près droites, et au moins TLC secondes avant de mordre la ligne."""
        return not self.CONTEXTE or (M.man is None and M.clign is None and max(abs(self.d), abs(self.tampon[-1])) < BRAQUE and not self.franchit(M, TLC))

    def lateral(self, M):
        L = P['lf'] + P['lr']; v = max(float(M.etat[0]), 1.); tp = .8; lp = max(v * tp, 4.)
        yr = M.yref(M.t + tp); kp = M.kappa(M.s + lp * .6 / max(1 - M.kappa() * M.y, .3)); kp /= max(1 - kp * yr, .3)   # la distance et la courbure le long de sa voie, pas de l'axe
        ey_p = (M.y - M.yref(M.t + tp)) + lp * (M.epsi + M.vy / v)
        d = (L + self.kus * v * v) * kp + np.clip(self.gain * (-2 * ey_p / lp ** 2) * L, -.05 - .1 * (v < 8), .05 + .1 * (v < 8))
        d += self.BRUIT * self.rng.normal(); self.tampon.append(d); self.tampon = self.tampon[-3:]
        if self.REGARD:
            if M.t < self.fin_ailleurs: return self.d
            if M.t >= self.fin_route and self.calme(M):
                t = float(self.ailleurs * np.exp(.526 * self.rng.normal())); self.regards.append((M.t, t)); self.fin_ailleurs = M.t + t
                self.fin_route = self.fin_ailleurs + float(self.rng.wald(self.route, LAMBDA)); return self.d
        vit = .3 if v > 8 else .6
        self.d = float(np.clip(self.tampon[0], self.d - vit * DT, self.d + vit * DT)); return self.d

# BLOCAGE_ANCIEN=1 : le conducteur d'avant le 14 décembre 2026 au soir. Arrêté à cheval sur deux voies, il se croyait dans la voie voisine, donc
# dans la mauvaise voie pour tourner : il attendait sans fin, 8 m avant la ligne (route 910290).
RENONCE = 10.   # s : notre choix
BLOCAGE_ANCIEN = os.environ.get('BLOCAGE_ANCIEN', '') == '1'
TLC = 2.3        # s : un regard ailleurs dure en moyenne 0,93 s, pour 2,3 s disponibles ; notre choix (Godthelp, Milgram et Blaauw, 1984, montrent le lien, pas ce nombre)
BRAQUE = .04     # rad aux roues : au-delà, il tourne (rayon de moins de 70 m environ) ; notre choix
LAMBDA = 1.52   # forme de la gaussienne inverse : donne la médiane publiée (1,7 s) pour la moyenne publiée (3,58 s)
