"""AMAS des drones, forme de l'entrepôt et de la brigade (`AMAS/Drones.lean`, D6 et D8).

Un drone, le **servi**, est le plus critique : celui qui a le plus de chemin à faire, parmi
ceux dont le but ne coupe la route d'aucun autre drone (D5). Il est servi jusqu'à son
arrivée, comme une commande de l'entrepôt :
  * à chaque pas, il avance d'un point sur un plus court chemin ; les drones qui le gênent
    s'écartent pendant le même pas, de proche en proche (poussée, D8) ;
  * les autres avancent quand ils ne gênent ni le servi ni un plus critique qu'eux : ils
    n'entrent pas sur sa route proche, ne prennent pas une arête occupée en sens inverse, et
    ne s'engagent vers leur but que si ce but ne coupe personne et n'est pas sur la route du
    servi.

À chaque pas sont vérifiés, sur l'état réel : propositions permises, ensemble valide (D6),
absence de conflit, et l'hypothèse de D8 (le servi a avancé d'un point sur un plus court
chemin). Un pas où la poussée est impossible est compté : D8 ne couvre pas ces pas.
"""
import os
from reseau import Reseau

K = 10 ** 6
FENETRE = 2          # route proche du servi : jusqu'au 2e nœud
ORDRE = os.environ.get("ORDRE", "1") == "1"   # D9 : garder un ordre sûr des arrivées
PERDUS = os.environ.get("PERDUS", "1") == "1"  # écarter ceux qui ne peuvent plus arriver
LIMITE = 100         # pas de l'épisode (hors théorie)
D10 = os.environ.get("D10", "0") == "1"       # une seule criticité (D10) : essai, non retenu par défaut
ENGAGE = os.environ.get("ENGAGE", "0") == "1"  # D10 : s'engager seulement après ceux qui précèdent
D11 = D10 and os.environ.get("D11", "0") == "1"  # D11 : traverser un but avant son propriétaire
ARR_ENGAGES = os.environ.get("ARR_ENGAGES", "1") == "1"  # D11 : les engagés comptent parmi les arrivants
D12 = D11 and os.environ.get("D12", "0") == "1"  # D12 : dégager la chaîne de gêne du servi
PROFONDEUR = 8       # longueur maximale d'une chaîne de poussée


class Pousse:
    def __init__(self, R: Reseau, but):
        self.R = R
        self.but = list(but)
        self.n = len(but)
        self.servi = None
        self._cache = {}
        self._ordres = {}
        self.t = 0
        self.zone = {g: frozenset(R.conf[("n", g)]) for g in R.G.nodes()}
        self.pred = R.H.reverse(copy=False)
        self.noeuds_de = {q: [g for g in R.G.nodes() if q in self.zone[g]] for q in R.points}

    # --- distances ---------------------------------------------------------------------
    def arrive(self, pos, d):
        return pos[d] == ("n", self.but[d])

    def engage(self, pos, d):
        p, g = pos[d], self.but[d]
        return p == ("n", g) or (p[0] == "e" and p[2] == g)

    def dist(self, g, bloque=frozenset(), sens=frozenset(), engages=frozenset()):
        """Distance au but g. Un but occupé (`bloque`) interdit toute sa zone ; un but vers
        lequel un drone est engagé interdit le nœud et les points d'approche, pas les départs."""
        cle = (g, bloque, sens, engages)
        if cle not in self._cache:
            R = self.R
            interdit = set()
            for h in bloque:
                interdit |= self.zone[h]
            for h in engages:
                interdit |= {q for q in self.zone[h] if q == ("n", h) or (q[0] == "e" and q[2] == h)}
            for (a, b) in sens:
                interdit |= {("e", a, b, k) for k in range(len(R.trace[(a, b)]) - 1)}
            dist = {("n", g): 0}
            file = [("n", g)]
            i = 0
            while i < len(file):
                q = file[i]
                i += 1
                for p in self.pred.neighbors(q):
                    if p not in dist and p not in interdit:
                        dist[p] = dist[q] + 1
                        file.append(p)
            self._cache[cle] = dist
        return self._cache[cle]

    def sens_occupes(self, pos, d):
        """Arêtes (a, b) qu'un autre drone parcourt en ce moment de b vers a."""
        return frozenset((p[2], p[1]) for e, p in enumerate(pos) if e != d and p[0] == "e")

    def dist_de(self, pos, d, extra=frozenset(), statique=False, pousse=False, sens_plus=frozenset()):
        arrives = frozenset(self.but[e] for e in range(self.n) if e != d and self.arrive(pos, e)) | extra
        engages = frozenset(self.but[e] for e in range(self.n)
                            if e != d and not self.arrive(pos, e)
                            and ((self.engage(pos, e) or e == self.servi)
                                 and not (pousse and e == self.servi))
                            and not self.devant(pos, d, e)) - arrives
        sens = frozenset() if (pos[d][0] == "e" or statique) else self.sens_occupes(pos, d)
        if pos[d][0] == "n":
            sens = sens | sens_plus
        g = self.but[d]
        return self.dist(g, arrives - {g}, sens, engages - {g})

    def dist_sure(self, pos, d):
        """Distance du servi en évitant aussi les buts des autres, qui seront tous occupés pour
        toujours : une route sûre, qu'aucune arrivée ne coupera (forme de l'entrepôt). À défaut,
        la distance ordinaire."""
        if os.environ.get("SURE", "1") == "0":
            return self.dist_de(pos, d)
        autres = frozenset(self.but[e] for e in range(self.n)
                           if e != d and not self.arrive(pos, e)
                           and self.but[e] != self.but[d] and pos[d] not in self.zone[self.but[e]])
        dist = self.dist_de(pos, d, extra=autres)
        if self.reste(pos, d, dist) < K:
            return dist
        return self.dist_de(pos, d)

    def perdu(self, pos, d):
        """d ne peut plus arriver avant la limite, même seul sur la carte avec les buts déjà
        occupés : il coûtera 100 quoi qu'on fasse. Il sort de `V` (D9 restreint)."""
        if not PERDUS or self.arrive(pos, d):
            return False
        occ = frozenset(self.but[e] for e in range(self.n) if e != d and self.arrive(pos, e))
        return self.reste(pos, d, self.dist(self.but[d], occ - {self.but[d]})) > LIMITE - self.t

    def devant(self, pos, d, e):
        """d précède e sur la même arête : il atteint le nœud avant lui."""
        p, q = pos[e], pos[d]
        return p[0] == "e" and q[0] == "e" and q[1:3] == p[1:3] and q[3] > p[3]

    def reste(self, pos, d, dist=None):
        if self.arrive(pos, d):
            return 0
        dist = dist if dist is not None else self.dist_de(pos, d)
        v = [1 + dist[s] for s in self.R.succ[pos[d]] if s in dist]
        return min(v) if v else K

    def coupe(self, pos, g, sauf, sens_plus=frozenset()):
        """Le but g, occupé pour toujours, couperait-il un drone non engagé de son but ?
        `sens_plus` : arêtes interdites en plus (l'arête d'arrivée, à sens unique pendant la
        traversée)."""
        for e in range(self.n):
            if e in sauf or self.engage(pos, e):
                continue
            if self.reste(pos, e, self.dist_de(pos, e, frozenset([g]), statique=True,
                                               sens_plus=sens_plus)) >= K:
                return True
        return False

    def coupes(self, y):
        """Drones coupés de leur but sur la carte seule, si les buts des drones arrivés,
        engagés, et celui du servi, sont occupés pour toujours. Un drone déjà dans la zone d'un
        de ces buts peut la traverser (il y est avant celui qui l'occupera)."""
        pris = {}
        for e in range(self.n):
            if self.arrive(y, e) or self.engage(y, e) or e == self.servi:
                pris[self.but[e]] = e
        out = set()
        for d in range(self.n):
            if self.arrive(y, d):
                continue
            devant = y[d] in self.route_servi_set     # poussé devant le servi : il passe avant
            bloque = frozenset(h for h, e in pris.items()
                               if e != d and h != self.but[d] and y[d] not in self.zone[h]
                               and not (e == self.servi and devant and not self.engage(y, e)))
            dist = self.dist(self.but[d], bloque)
            if y[d] not in dist:
                out.add(d)
        return out

    # --- D9 : ordre sûr des arrivées ------------------------------------------------------
    def accessible(self, p, g, bloque):
        """`Accessible` de D9 : depuis p, atteindre g sans entrer dans un point en conflit avec
        un but de `bloque` (le point de départ est permis)."""
        if p == ("n", g):
            return True
        dist = self.dist(g, bloque)
        return any(s in dist for s in self.R.succ[p])

    def ordre_sur(self, y):
        """Un ordre sûr des drones restants, construit par la fin : le dernier atteint son but
        en évitant les buts de tous les autres ; on le retire, et on recommence. Les drones arrivés
        et engagés (qui ne peuvent plus que finir) passent avant tous : c'est plus prudent
        que D9, donc couvert (`accessible_mono`). Renvoie la liste
        des restants du premier au dernier, ou None s'il n'y a pas d'ordre sûr."""
        cle = (tuple(y), self.t)
        if cle in self._ordres:
            return self._ordres[cle]
        engages = [e for e in range(self.n) if self.engage(y, e)]
        S = [d for d in range(self.n) if not self.engage(y, d) and not self.perdu(y, d)]

        def avant(d):
            # buts des drones arrivés ou engagés ; un drone qui précède un engagé sur sa
            # dernière arête atteint le nœud avant lui et peut le traverser
            out = set()
            for e in engages:
                if self.devant(y, d, e):
                    continue
                out.add(self.but[e])
            return frozenset(out)
        fin = []
        while S:
            c = []
            for d in S:
                bloque = (avant(d) | frozenset(self.but[e] for e in S if e != d)) - {self.but[d]}
                if self.accessible(y[d], self.but[d], bloque):
                    c.append(d)
            if not c:
                self._ordres[cle] = None
                return None
            # le plus loin de son but passe en dernier
            d = max(c, key=lambda d: (self.reste(y, d, self.dist(self.but[d], frozenset())), -d))
            fin.append(d)
            S.remove(d)
        self._ordres[cle] = fin[::-1]
        return self._ordres[cle]

    def ordre_garde(self, pos, fixe):
        """Le pas fixé garde un ordre sûr, s'il y en avait un."""
        if not ORDRE or self.ordre_sur(pos) is None:
            return True
        return self.ordre_sur([fixe.get(i, pos[i]) for i in range(self.n)]) is not None

    def engagement_ok(self, pos, fixe, e, s):
        """Un pas de e vers s ne doit couper personne de plus (invariant de la poussée) ; s'il
        engage e vers un but sur la route du servi, il est refusé."""
        y = [fixe.get(i, pos[i]) for i in range(self.n)]
        if ORDRE:
            sur_avant = self.ordre_sur(y) is not None
        else:
            avant = self.coupes(y)
        y[e] = s
        if not self.engage(pos, e) and self.engage(y, e) and e != self.servi \
                and any(q in self.zone[self.but[e]] for q in self.route_servi):
            return False
        if ORDRE:
            return self.ordre_sur(y) is not None or not sur_avant
        return self.coupes(y) <= avant

    def route(self, pos, d, dist, noeuds=FENETRE):
        out, p, vus = [], pos[d], 0
        while vus < noeuds and p != ("n", self.but[d]):
            c = [s for s in self.R.succ[p] if s in dist]
            if not c:
                break
            p = min(c, key=lambda s: dist[s])
            out.append(p)
            if p[0] == "n":
                vus += 1
        return out

    # --- choix du servi ----------------------------------------------------------------
    def choisir_servi(self, pos):
        restants = [d for d in range(self.n) if not self.arrive(pos, d)]
        if not restants:
            return None
        vivants = [d for d in restants if not self.perdu(pos, d)]
        if not vivants:
            return None
        restants = vivants
        if ORDRE:
            eng = [d for d in restants if self.engage(pos, d)]
            if eng:                            # les engagés passent avant tous (D9)
                return min(eng, key=lambda d: (self.reste(pos, d), d))
            o = self.ordre_sur(pos)
            if o:
                return o[0]                    # le premier à devoir arriver
        crit = {d: self.reste(pos, d, self.dist_de(pos, d, statique=True)) for d in restants}
        ordre = sorted(restants, key=lambda d: (-crit[d], d))
        ordre = [d for d in ordre if crit[d] < K] or ordre
        for d in ordre:
            if not self.coupe(pos, self.but[d], {d}):
                return d
        return ordre[0]

    # --- poussée -----------------------------------------------------------------------
    def mouvements(self, pos, e):
        return list(self.R.succ[pos[e]])

    def sens_ok(self, pos, cible, e, fixe):
        """Pas d'entrée sur une arête occupée, ou visée, en sens inverse, ni sur une arête
        que le servi prendra en sens inverse."""
        if pos[e][0] != "n" or cible[0] != "e":
            return True
        a, b = cible[1], cible[2]
        if e != self.servi and (b, a) in self.aretes_servi:
            return False
        for f in range(self.n):
            if f == e:
                continue
            q = fixe.get(f, pos[f])
            if (pos[f][0] == "e" and pos[f][1:3] == (b, a)) or (q[0] == "e" and q[1:3] == (b, a)):
                return False
        return True

    def pousser(self, pos, fixe, eviter, prof):
        """Écarter tous les drones en conflit avec un point fixé ; renvoie le nouveau `fixe`."""
        R = self.R
        gene = [e for e in range(self.n) if e not in fixe
                and any(pos[e] in R.conf[q] for q in fixe.values())]
        if not gene:
            return fixe
        if prof == 0:
            return None
        e = gene[0]
        if self.arrive(pos, e):
            return None                        # un drone arrivé ne bouge plus (D3)
        # poussé devant le servi, il peut traverser le but du servi avant lui
        dist = self.dist_de(pos, e, statique=True, pousse=True)
        cands = sorted(self.mouvements(pos, e),
                       key=lambda s: (s in eviter, dist.get(s, K)))
        for s in cands:
            if any(s in R.conf[q] for q in fixe.values()):
                continue
            if not self.sens_ok(pos, s, e, fixe):
                continue
            if not self.engagement_ok(pos, fixe, e, s):
                continue
            if D10 and not (self.d11_ok(pos, fixe, e, s) if D11 else self.poussee_d10(pos, e, s)):
                continue
            f2 = dict(fixe)
            f2[e] = s
            r = self.pousser(pos, f2, eviter, prof - 1)
            if r is not None:
                return r
        return None

    def verrou_ok(self, pos, d, s, fixe, dist):
        """Entrer dans la zone d'un nœud seulement si personne d'autre n'y est ou n'y entre,
        et si l'arête par laquelle on en sortira n'est pas occupée en sens inverse."""
        for b in self.noeuds_de[s]:
            if pos[d] in self.zone[b]:
                continue                       # déjà dedans
            for e in range(self.n):
                if e == d:
                    continue
                if pos[e] in self.zone[b] or (e in fixe and fixe[e] in self.zone[b]):
                    return False
            if ("n", b) == ("n", self.but[d]):
                continue
            # arête de sortie après b
            q, vu = s, False
            for _ in range(200):
                c = [t for t in self.R.succ[q] if t in dist]
                if not c:
                    break
                q = min(c, key=lambda t: dist[t])
                if vu and q[0] == "e":
                    sortie = q[1:3]
                    for e in range(self.n):
                        if e != d and pos[e][0] == "e" and pos[e][1:3] == (sortie[1], sortie[0]):
                            return False
                    break
                if q == ("n", b):
                    vu = True
        return True

    # --- D10 : une seule criticité ------------------------------------------------------
    def rangs(self, pos):
        """Criticité de D10 : le rang dans l'ordre sûr (0 = le plus critique). Arrivés d'abord,
        puis engagés (ils ne peuvent plus que finir), puis l'ordre sûr des autres, puis les
        perdus (hors de V)."""
        arr = [d for d in range(self.n) if self.arrive(pos, d)]
        eng = sorted((d for d in range(self.n) if self.engage(pos, d) and not self.arrive(pos, d)),
                     key=lambda d: (self.reste(pos, d), d))
        per = [d for d in range(self.n) if self.perdu(pos, d) and d not in eng]
        reste = [d for d in range(self.n) if d not in arr and d not in eng and d not in per]
        o = self.ordre_sur(pos)
        if o is None:                          # pas d'ordre sûr : le plus court d'abord
            o = sorted(reste, key=lambda d: (self.reste(pos, d, self.dist(self.but[d], frozenset())), d))
        liste = arr + eng + o + per
        return {d: i for i, d in enumerate(liste)}, set(per)

    def bloque_d10(self, pos, d, rang):
        """Buts à éviter pour d (`ProposeSurPour`) : ceux des drones qui le précèdent. Seule
        exception, hors de D9 : un drone qui précède un engagé sur la même arête traverse son
        but avant lui."""
        return frozenset(self.but[e] for e in range(self.n)
                         if e != d and rang[e] < rang[d] and self.but[e] != self.but[d]
                         and not self.devant(pos, d, e))

    def propose_d10(self, pos, d, rang, perdus):
        """Proposition de d : un pas sur un plus court chemin qui évite les buts des drones
        qui le précèdent (donc sûr pour l'ordre), et le but seulement si tous ceux qui le
        précèdent sont arrivés (`ArriveeEnOrdre`). Sinon, attendre."""
        g = self.but[d]
        if self.arrive(pos, d):
            return pos[d]
        if d in perdus:                        # hors de V : aucune condition d'ordre
            occ = frozenset(self.but[e] for e in range(self.n) if e != d and self.arrive(pos, e))
            dist = self.dist(g, occ - {g})
        else:
            dist = self.dist(g, self.bloque_d10(pos, d, rang))
        r = self.reste(pos, d, dist)
        if r >= K:
            return pos[d]
        self.dist_d10[d] = dist
        y = list(pos)
        for s in sorted((s for s in self.R.succ[pos[d]] if dist.get(s) == r - 1), key=str):
            y[d] = s
            # s'engager vers son but (ou y entrer) : seulement une fois arrivés ou engagés tous
            # ceux qui précèdent (ArriveeEnOrdre ; l'engagé passe devant les autres)
            if ENGAGE and d not in perdus and not self.engage(pos, d) and self.engage(y, d) and \
                    not all(self.engage(pos, e) for e in range(self.n) if rang[e] < rang[d]):
                continue
            if s == ("n", g) and d not in perdus and \
                    not all(self.arrive(pos, e) for e in range(self.n) if rang[e] < rang[d]):
                continue                       # ArriveeEnOrdre, à la lettre
            return s
        return pos[d]

    def poussee_d10(self, pos, e, s):
        """Un drone poussé obéit aussi à D10 : son point garde son accès à son but en évitant
        les buts de ceux qui le précèdent, et il n'entre sur son but qu'après eux."""
        rang, perdus = self.rang_d10, self.perdus_d10
        if e in perdus or s == pos[e]:
            return True
        g = self.but[e]
        if s == ("n", g):
            return all(self.arrive(pos, a) for a in range(self.n) if rang[a] < rang[e])
        return self.accessible(s, g, self.bloque_d10(pos, e, rang))

    # --- D11 : traverser un but avant son propriétaire ----------------------------------
    def arrivants(self, pos, fixe):
        """Arrivants de D11, élargis aux engagés (sur leur dernière arête, ou y entrant) : un
        engagé ne peut plus que finir, et un drone qui traverse son but par l'arête opposée
        resterait face à lui (D4). Plus prudent que D11 : couvert par `accessible_mono`."""
        if ARR_ENGAGES:
            return {a for a in range(self.n)
                    if self.engage(pos, a) or (a in fixe and self.engage(
                        [fixe[a] if i == a else pos[i] for i in range(self.n)], a))}
        return {a for a in range(self.n)
                if self.arrive(pos, a) or fixe.get(a) == ("n", self.but[a])}

    def libre_de(self, p, d, arr):
        """`Accessible` de D11 : depuis p, d atteint son but en évitant les buts des
        arrivants autres que lui."""
        g = self.but[d]
        if p == ("n", g):
            return True
        return self.accessible(p, g, frozenset(self.but[a] for a in arr
                                               if a != d and self.but[a] != g))

    def d11_ok(self, pos, fixe, e, s):
        """Fixer e en s garde `PasSansPiege` sur ce qui est déjà décidé : si s est le but de e
        (arrivée annoncée), aucun drone de V n'est coupé, ni depuis son point ni depuis son
        point fixé ; sinon, s lui-même garde l'accès de e. Chaque couple (point, arrivant) est
        vérifié au plus tard des deux décisions, donc le pas entier vérifie `PasSansPiege`."""
        perdus = self.perdus_d10
        fixe = {k: v for k, v in fixe.items() if k >= 0}
        arr = self.arrivants(pos, fixe)
        y = [s if i == e else pos[i] for i in range(self.n)]
        if (s == ("n", self.but[e]) or (ARR_ENGAGES and self.engage(y, e))) and e not in arr:
            arr = arr | {e}
            for d in range(self.n):
                if d in perdus or d in arr:
                    continue
                for p in {pos[d], fixe.get(d, pos[d])}:
                    if not self.libre_de(p, d, arr):
                        return False
            return True
        if e in perdus:
            return True
        return self.libre_de(s, e, arr)

    def propose_d11(self, pos, d):
        """Proposition de d : un pas sur un plus court chemin qui évite seulement les buts
        occupés (D5). Les buts libres se traversent ; l'arrivée est soumise au veto (d11_ok)."""
        g = self.but[d]
        occ = frozenset(self.but[e] for e in range(self.n)
                        if e != d and self.arrive(pos, e) and self.but[e] != g)
        dist = self.dist(g, occ)
        r = self.reste(pos, d, dist)
        if r >= K:
            return pos[d]
        self.dist_d10[d] = dist
        for s in sorted((s for s in self.R.succ[pos[d]] if dist.get(s) == r - 1), key=str):
            return s
        return pos[d]

    # --- D12 : dégager la chaîne de gêne du servi ----------------------------------------
    def chaine_gene(self, pos, p):
        """Plus petit groupe fermé pour la gêne (`FermeGene`) contenant p, avec la profondeur
        de chaque drone dans la chaîne. `e` gêne `d` (non arrivé) si un pas possible de `d`
        mène à un point en conflit avec la position de `e`."""
        R, prof, file = self.R, {p: 0}, [p]
        while file:
            d = file.pop(0)
            if self.arrive(pos, d):
                continue
            for q in R.succ[pos[d]]:
                if q == pos[d]:
                    continue
                for e in range(self.n):
                    if e != d and e not in prof and pos[e] in R.conf[q]:
                        prof[e] = prof[d] + 1
                        file.append(e)
        return prof

    def degager(self, pos, fixe):
        """D12 : le drone le plus proche du servi dans sa chaîne de gêne qui a un pas libre
        (en conflit avec la position d'aucun autre drone, `degager`) le fait seul
        (`seul_avance`). Le pas doit aussi respecter D11, et ne pas prendre une arête occupée
        en sens inverse. Parmi ses pas libres : hors de la route du servi d'abord, puis vers
        son but."""
        R, p = self.R, self.servi
        prof = self.chaine_gene(pos, p)
        self.fige = True
        for d in sorted(prof, key=lambda d: (prof[d], d)):
            if self.arrive(pos, d) or d in fixe and fixe[d] != pos[d]:
                continue
            dist = self.dist_de(pos, d, statique=True, pousse=True)
            libres = [q for q in R.succ[pos[d]] if q != pos[d]
                      and not any(e != d and pos[e] in R.conf[q] for e in range(self.n))]
            if libres:
                self.fige = False
            for q in sorted(libres, key=lambda q: (q in self.route_servi_set, dist.get(q, K), str(q))):
                f = {k: v for k, v in fixe.items() if k != d}
                if any(q in R.conf[v] for v in f.values()):
                    continue
                if not self.sens_ok(pos, q, d, f) or not self.d11_ok(pos, f, d, q):
                    continue
                f[d] = q
                return f
        return None

    def autres_d10(self, pos, fixe):
        """Les drones hors de la poussée : chacun propose (D10), et les conflits se règlent
        par la règle de D1 avec le rang de criticité, après les points fixés par la poussée."""
        R, n = self.R, self.n
        rang, perdus = self.rang_d10, self.perdus_d10
        autres = [d for d in range(n) if d not in fixe and not self.arrive(pos, d)]
        self.dist_d10 = {}
        if D11:
            prop = {d: self.propose_d11(pos, d) for d in autres}
        else:
            prop = {d: self.propose_d10(pos, d, rang, perdus) for d in autres}
        self.prop_d10 = dict(prop)
        for d in sorted(autres, key=lambda d: rang[d]):   # du plus critique au moins critique
            s = prop[d]
            if s == pos[d]:
                continue
            if any(s in R.conf[q] for q in fixe.values()):
                continue
            # NCS « face-à-face à venir » (D4) : ne pas entrer sur une arête occupée en sens
            # inverse, ni visée en sens inverse par un plus critique déjà retenu, ni prise en
            # sens inverse par la route du servi (le plus critique)
            if not self.sens_ok(pos, s, d, fixe):
                continue
            # NCS « carrefour » (D4 sur un nœud) : n'entrer dans la zone d'un nœud que si
            # personne n'y est ni n'y entre avant soi, et si l'arête de sortie n'est pas
            # occupée en sens inverse
            if d in self.dist_d10 and not self.verrou_ok(pos, d, s, fixe, self.dist_d10[d]):
                continue
            if any(pos[e] in R.conf[s] for e in range(n) if e != d):
                continue                       # D1 : point libre
            if any(e != d and prop[e] != pos[e] and prop[e] in R.conf[s] and rang[e] < rang[d]
                   for e in autres):
                continue                       # D1 : perd contre un plus critique
            if D11 and not self.d11_ok(pos, fixe, d, s):
                continue                       # NCS « arrivée qui coupe » : refusée, d attend
            fixe[d] = s

    # --- un pas ------------------------------------------------------------------------
    def decide(self, pos):
        R, n = self.R, self.n
        if D10:
            self.rang_d10, self.perdus_d10 = self.rangs(pos)
            vivants = [d for d in range(n) if not self.arrive(pos, d) and d not in self.perdus_d10]
            self.servi = min(vivants, key=lambda d: self.rang_d10[d]) if vivants else None
        elif self.servi is None or self.arrive(pos, self.servi) or self.perdu(pos, self.servi) or \
                (ORDRE and not self.engage(pos, self.servi)
                 and any(self.engage(pos, d) and not self.arrive(pos, d) for d in range(n))):
            self.servi = self.choisir_servi(pos)
        fixe, pousse_ok, p = {}, True, self.servi
        route_servi = []
        self.route_servi = []
        self.route_servi_set = set()
        self.aretes_servi = set()
        if p is not None:
            dist = self.dist_sure(pos, p)
            route_servi = self.route(pos, p, dist, noeuds=99)
            self.route_servi = route_servi
            self.route_servi_set = set(route_servi)
            self.aretes_servi = {q[1:3] for q in route_servi if q[0] == "e"}
            if pos[p][0] == "e":
                self.aretes_servi.add(pos[p][1:3])
            r = self.reste(pos, p, dist)
            eviter = set()
            for q in self.route(pos, p, dist):
                eviter |= R.conf[q]
            pousse_ok = False
            for s in sorted((s for s in R.succ[pos[p]] if dist.get(s) == r - 1), key=str):
                if not self.sens_ok(pos, s, p, {}):
                    continue
                if D11 and not self.d11_ok(pos, {}, p, s):
                    continue
                f = self.pousser(pos, {p: s}, eviter, PROFONDEUR)
                if f is not None and not self.ordre_garde(pos, f):
                    f = None
                if f is not None:
                    fixe, pousse_ok = f, True
                    break
            if not pousse_ok:
                # poussée en deux temps : le servi attend un pas, et l'on écarte de son point
                # visé ceux qui l'occupent (clé -1 : le point visé, réservé sans être occupé)
                for s in sorted((s for s in R.succ[pos[p]] if dist.get(s) == r - 1), key=str):
                    if not self.sens_ok(pos, s, p, {}):
                        continue
                    f = self.pousser(pos, {p: pos[p], -1: s}, eviter, PROFONDEUR)
                    if f is None:
                        # sinon, ceux qui occupent le point visé avancent d'un pas, même
                        # s'ils ne le libèrent qu'au pas suivant
                        f = {p: pos[p]}
                        for e in range(n):
                            if e == p or e in f or self.arrive(pos, e) or pos[e] not in R.conf[s]:
                                continue
                            de = self.dist_de(pos, e, statique=True, pousse=True)
                            for m in sorted(R.succ[pos[e]], key=lambda m: de.get(m, K)):
                                if any(m in R.conf[q] for q in f.values()):
                                    continue
                                if not self.sens_ok(pos, m, e, f) or not self.engagement_ok(pos, f, e, m):
                                    continue
                                if D10 and not (self.d11_ok(pos, f, e, m) if D11
                                                else self.poussee_d10(pos, e, m)):
                                    continue
                                g = dict(f)
                                g[e] = m
                                g = self.pousser(pos, g, eviter, PROFONDEUR)
                                if g is not None:
                                    f = g
                                    break
                        if len(f) == 1:
                            f = None
                        else:
                            f[-1] = s
                    if f is not None:
                        f.pop(-1)
                        if not self.ordre_garde(pos, f):
                            continue
                        fixe, pousse_ok = f, "attente"
                        break
        self.fige = False
        if D12 and p is not None and not pousse_ok:
            f = self.degager(pos, fixe)
            if f is not None:
                fixe, pousse_ok = f, "degage"
        if D10:
            self.autres_d10(pos, fixe)
            prop = [fixe.get(d, pos[d]) for d in range(n)]
            B = {d for d in fixe if fixe[d] != pos[d]}
            y = [prop[d] if d in B else pos[d] for d in range(n)]
            self.t += 1
            return y, prop, B, pousse_ok
        # zone de la route proche du servi, que les autres évitent
        proche = set()
        if p is not None and not self.arrive(pos, p):
            for q in self.route(pos, p, self.dist_sure(pos, p)):
                proche |= R.conf[q]
        loin = set()
        for q in route_servi:
            loin.add(q)
        # les autres, du plus critique au moins critique
        autres = [d for d in range(n) if d not in fixe and not self.arrive(pos, d)]
        crit = {d: self.reste(pos, d) for d in autres}
        for d in sorted(autres, key=lambda d: (-crit[d], d)):
            dist = self.dist_de(pos, d)
            r = crit[d]
            for s in [s for s in R.succ[pos[d]] if dist.get(s) == r - 1]:
                if any(s in R.conf[q] for q in fixe.values()):
                    continue
                if any(pos[e] in R.conf[s] for e in range(n) if e != d and e not in fixe):
                    continue
                if s in proche and pos[d] not in proche:
                    continue
                if not self.sens_ok(pos, s, d, fixe):
                    continue
                if not self.verrou_ok(pos, d, s, fixe, dist):
                    continue
                if not self.engagement_ok(pos, fixe, d, s):
                    continue
                fixe[d] = s
                break
        prop = [fixe.get(d, pos[d]) for d in range(n)]
        B = {d for d in fixe if fixe[d] != pos[d]}
        y = [prop[d] if d in B else pos[d] for d in range(n)]
        self.t += 1
        return y, prop, B, pousse_ok


def verifie(R, A, pos, prop, B, y, pousse_ok):
    n = len(pos)
    ecarts = []
    for d in range(n):
        if not (prop[d] == pos[d] or prop[d] in R.succ[pos[d]]):
            ecarts.append("permise")
        if pos[d] == ("n", A.but[d]) and prop[d] != pos[d]:
            ecarts.append("arrive")
    for d in B:
        for e in range(n):
            if e != d and ((prop[e] if e in B else pos[e]) in R.conf[prop[d]]):
                ecarts.append("valide")
    for d in range(n):
        for e in range(d + 1, n):
            if y[e] in R.conf[y[d]]:
                ecarts.append("conflit")
    if D11:
        # PasSansPiege sur le pas réel (prop = y) : garde_sans_piege donne SansPiege y
        fixe = {d: y[d] for d in range(n)}
        arr = A.arrivants(pos, fixe)
        for d in range(n):
            if d in A.perdus_d10 or d in arr:
                continue
            if any(not A.libre_de(p, d, arr) for p in {pos[d], y[d]}):
                ecarts.append("D11:piege")
    elif D10:
        rang, perdus = A.rang_d10, A.perdus_d10
        for d in B:
            if d in perdus or y[d] == ("n", A.but[d]):
                continue
            if not A.accessible(y[d], A.but[d], A.bloque_d10(pos, d, rang)):
                ecarts.append("D10:proposition_non_sure")
        for d in B:
            if y[d] == ("n", A.but[d]) and d not in perdus and \
                    not all(pos[e] == ("n", A.but[e]) for e in range(n) if rang[e] < rang[d]):
                ecarts.append("D10:arrivee_hors_ordre")
    if ORDRE and A.ordre_sur(list(y)) is None:
        ecarts.append("D9:sans_ordre_sur")
    if D12 and A.servi is not None and pousse_ok == "degage":
        ecarts.append("D12:degage")
    elif D12 and A.servi is not None and not pousse_ok and A.fige:
        ecarts.append("D12:chaine_figee")
    if A.servi is not None and pousse_ok == "attente":
        ecarts.append("D8:attente_un_pas")
    elif A.servi is not None and not pousse_ok:
        ecarts.append("D8:poussee_impossible")
    return ecarts
