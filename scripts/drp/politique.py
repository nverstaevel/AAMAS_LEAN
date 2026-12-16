"""AMAS des drones par criticité, d'après `AMAS/Drones.lean` (D6, D7).

Criticité d'un drone (`reste`) : ce qui lui reste à parcourir, en pas, sur le réseau de
points, sans passer près du but d'un drone **engagé**. Un drone est engagé quand il est sur
la dernière arête vers son but, ou sur son but : il ne repartira plus (pas de demi-tour, D3).
Un drone coupé de son but reçoit la criticité K.

Un pas se décide ainsi, du plus critique au moins critique (à égalité, le numéro) :
  1. chaque drone vise le point suivant d'un plus court chemin, qui fait baisser sa criticité ;
  2. il réserve ce chemin jusqu'au prochain nœud, ou jusqu'au premier point occupé par un
     autre drone ; un drone moins critique n'entre pas dans
     une réservation, et s'il s'y trouve, il cède : il va au point voisin le moins coûteux
     hors des réservations ;
  3. une arête ne se parcourt que dans un sens à la fois (D4) ;
  4. l'ensemble des drones qui bougent doit être valide (D6) ;
  5. le pas doit respecter l'aide locale (D7) : toute hausse de criticité, celle d'un drone qui
     cède comme celle que cause un drone qui s'engage, reste sous la criticité d'un drone qui
     progresse pendant ce pas. Sinon on annule le mouvement en cause et on recommence.

À chaque pas, les conditions de `Drones.lean` sont vérifiées sur l'état réel :
propositions permises, ensemble valide, aide locale, absence de conflit.
"""
import random

from reseau import Reseau

K = 10 ** 6   # coupé de son but
import os
P = 10 ** 4   # route barrée par un moins critique ; K > P + tout reste
GENE = os.environ.get("GENE", "1") == "1"   # GENE=0 : criticité = reste seul


class Amas:
    def __init__(self, R: Reseau, but):
        self.R = R
        self.but = list(but)
        self.n = len(but)
        self._cache = {}
        # zone d'un nœud : les points en conflit avec lui
        self.zone = {g: frozenset(R.conf[("n", g)]) for g in R.G.nodes()}

    # --- criticité -------------------------------------------------------------------
    def engage(self, pos, d):
        p, g = pos[d], self.but[d]
        return p == ("n", g) or (p[0] == "e" and p[2] == g)

    def sens_interdits(self, pos, d):
        """Arêtes (a, b) qu'un autre drone parcourt en ce moment de b vers a."""
        return frozenset((p[2], p[1]) for e, p in enumerate(pos) if e != d and p[0] == "e")

    def dist_bloque(self, g, bloque, sens=frozenset()):
        cle = (g, bloque, sens)
        if cle not in self._cache:
            R = self.R
            interdit = set()
            for h in bloque:
                interdit |= self.zone[h]
            for (a, b) in sens:
                interdit |= {("e", a, b, k) for k in range(len(R.trace[(a, b)]) - 1)}
            dist = {("n", g): 0}
            file = [("n", g)]
            pred = R.H.reverse(copy=False)
            i = 0
            while i < len(file):
                q = file[i]
                i += 1
                for p in pred.neighbors(q):
                    if p not in dist and p not in interdit:
                        dist[p] = dist[q] + 1
                        file.append(p)
            self._cache[cle] = dist
        return self._cache[cle]

    def bloque_pour(self, pos, d):
        return frozenset(self.but[e] for e in range(self.n) if e != d and self.engage(pos, e))

    def dist_de(self, pos, d):
        sens = frozenset() if pos[d][0] == "e" else self.sens_interdits(pos, d)
        return self.dist_bloque(self.but[d], self.bloque_pour(pos, d), sens)

    def reste_de(self, pos, d, dist):
        if pos[d] == ("n", self.but[d]):
            return 0
        meilleurs = [1 + dist[s] for s in self.R.succ[pos[d]] if s in dist]
        return min(meilleurs) if meilleurs else K

    def reste(self, pos, d):
        return self.reste_de(pos, d, self.dist_de(pos, d))

    def route(self, pos, d, dist, noeuds=2):
        """Plus court chemin depuis pos[d], jusqu'au `noeuds`-ième nœud atteint."""
        out, p, vus = [], pos[d], 0
        while vus < noeuds and p != ("n", self.but[d]):
            cands = [s for s in self.R.succ[p] if s in dist]
            if not cands:
                break
            p = min(cands, key=lambda s: dist[s])
            out.append(p)
            if p[0] == "n":
                vus += 1
        return out

    def criticites(self, pos):
        """Reste à parcourir, plus P si un drone moins critique barre la route proche."""
        n, R = self.n, self.R
        dists = [self.dist_de(pos, d) for d in range(n)]
        base = [self.reste_de(pos, d, dists[d]) for d in range(n)]
        cr = list(base)
        for d in (range(n) if GENE else []):
            if base[d] == 0 or base[d] >= K:
                continue
            route = self.route(pos, d, dists[d])
            for e in range(n):
                if e == d or (base[e], e) >= (base[d], d):
                    continue
                if not any(pos[e] in R.conf[q] for q in route):
                    continue
                # un drone qui va dans le même sens sur la route ne la barre pas
                if pos[e][0] == "e" and any(q[0] == "e" and q[1:3] == pos[e][1:3] for q in route):
                    continue
                if pos[e][0] == "n" and base[e] > 0:
                    suite = [s for s in R.succ[pos[e]] if dists[e].get(s) == base[e] - 1]
                    if any(s in route for s in suite):
                        continue
                cr[d] = base[d] + P
                break
        return cr

    # --- un pas ----------------------------------------------------------------------
    def chemin(self, pos, d, dist):
        """Plus court chemin depuis pos[d] jusqu'au prochain nœud inclus."""
        out, p = [], pos[d]
        while True:
            cands = [s for s in self.R.succ[p] if s in dist]
            if not cands:
                return out
            p = min(cands, key=lambda s: dist[s])
            out.append(p)
            if p[0] == "n":
                return out

    def decide(self, pos):
        R, n = self.R, self.n
        cr = self.criticites(pos)
        ordre = sorted(range(n), key=lambda d: (-cr[d], d))
        rangp = {d: i for i, d in enumerate(ordre)}
        interdits = set()          # (drone, point) : mouvements annulés par l'aide locale
        annule_cede = set()
        for _ in range(4 * n + 4):
            prop = list(pos)
            reserve = {}            # point -> drone plus prioritaire qui le réserve
            cede = set()
            for d in ordre:
                if pos[d] == ("n", self.but[d]):
                    continue        # arrivé : il reste (Permise)
                dist = self.dist_de(pos, d)
                gene = [q for q in reserve if q in R.conf[pos[d]]]

                def libre(s, d=d):
                    if (d, s) in interdits:
                        return False
                    # les réservations qui touchent déjà sa position ne le retiennent pas :
                    # il les libère en partant
                    if any(q in R.conf[s] and q not in R.conf[pos[d]] for q in reserve):
                        return False
                    # sens unique, nœud d'arrivée libre
                    if pos[d][0] == "n" and s[0] == "e":
                        a, b = s[1], s[2]
                        for e in range(n):
                            if e == d:
                                continue
                            if pos[e][0] == "e" and pos[e][1] == b and pos[e][2] == a:
                                return False
                            if prop[e][0] == "e" and prop[e][1] == b and prop[e][2] == a \
                                    and rangp[e] < rangp[d]:
                                return False
                    return True

                cands = sorted((s for s in R.succ[pos[d]] if s in dist), key=lambda s: dist[s])
                if gene and d not in annule_cede:
                    # il gêne un plus critique : il cède, au besoin par un détour
                    tous = sorted(R.succ[pos[d]], key=lambda s: dist.get(s, K))
                    choix = next((s for s in tous if libre(s)), None)
                    if choix is not None:
                        prop[d] = choix
                        cede.add(d)
                else:
                    utiles = [s for s in cands if dist[s] == dist[cands[0]]] if cands else []
                    choix = next((s for s in utiles if libre(s)), None)
                    if choix is not None:
                        prop[d] = choix
                # réservation : son point visé et la suite jusqu'au prochain nœud ; un drone
                # gêné par un moins critique (criticité ≥ P) qui attend annonce sa route proche
                if prop[d] == pos[d] and cr[d] >= P and cr[d] < K:
                    for q in self.route(pos, d, dist):
                        reserve.setdefault(q, d)
                        if any(e != d and pos[e] in R.conf[q] for e in range(n)):
                            break
                if prop[d] != pos[d]:
                    reserve[prop[d]] = d
                    if d not in cede:
                        # jusqu'au prochain nœud, en s'arrêtant au premier point occupé
                        for q in self.chemin(pos, d, dist)[1:]:
                            reserve.setdefault(q, d)
                            if any(e != d and pos[e] in R.conf[q] for e in range(n)):
                                break
            # ensemble valide (D6) : retirer, du moins prioritaire au plus, ce qui ne l'est pas
            B = {d for d in range(n) if prop[d] != pos[d]}
            change = True
            while change:
                change = False
                for d in sorted(B, key=lambda d: -rangp[d]):
                    for e in range(n):
                        if e == d:
                            continue
                        cible = prop[e] if e in B else pos[e]
                        if cible in R.conf[prop[d]]:
                            # le moins prioritaire des deux renonce
                            perdant = d if (e not in B or rangp[e] < rangp[d]) else e
                            B.discard(perdant)
                            change = True
                            break
                    if change:
                        break
            y = [prop[d] if d in B else pos[d] for d in range(n)]
            if not B:
                return y, prop, B, cr
            cry = self.criticites(y)
            prog = [d for d in range(n) if cry[d] < cr[d]]
            seuil = max((cr[p] for p in prog), default=-1)
            fautifs = [b for b in range(n) if cry[b] > cr[b] and not cry[b] < seuil]
            if prog and not fautifs:
                return y, prop, B, cr
            # annuler la cause : un drone qui cède, sinon le moins critique qui s'engage
            causes = [b for b in fautifs if b in B and b in cede]
            if causes:
                for b in causes:
                    annule_cede.add(b)
                continue
            engages = [d for d in B if not self.engage(pos, d) and self.engage(y, d)]
            if engages:
                d = max(engages, key=lambda d: rangp[d])
                interdits.add((d, prop[d]))
                continue
            # sinon : le moins critique des drones qui bougent renonce
            d = max(B, key=lambda d: rangp[d])
            interdits.add((d, prop[d]))
        return list(pos), list(pos), set(), cr


def verifie(R, A, pos, prop, B, y, cr):
    """Les conditions de Drones.lean sur un pas réel ; renvoie la liste des écarts."""
    n = len(pos)
    ecarts = []
    for d in range(n):  # Permise
        if not (prop[d] == pos[d] or prop[d] in R.succ[pos[d]]):
            ecarts.append("permise")
        if pos[d] == ("n", A.but[d]) and prop[d] != pos[d]:
            ecarts.append("arrive")
    for d in B:  # EnsembleValide
        for e in range(n):
            if e != d and ((prop[e] if e in B else pos[e]) in R.conf[prop[d]]):
                ecarts.append("valide")
    for d in range(n):  # SansConflit
        for e in range(d + 1, n):
            if y[e] in R.conf[y[d]]:
                ecarts.append("conflit")
    if B:  # AideLocale
        cry = A.criticites(y)
        prog = [d for d in range(n) if cry[d] < cr[d]]
        if not prog:
            ecarts.append("aide:aucun_progres")
        for b in range(n):
            if cry[b] > cr[b] and not any(cry[b] < cr[p] for p in prog):
                ecarts.append("aide:hausse")
    return ecarts
