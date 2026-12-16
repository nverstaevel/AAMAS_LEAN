"""Politique locale : chaque drone ne voit que son voisinage sur le réseau, et ce qu'il sait
d'ailleurs lui arrive par messages, de drone en drone.

Ce que chaque drone stocke :
  * son **registre** (s'il est propriétaire d'un but) : les drones inscrits chez lui (D15) ;
  * ses **croyances** : les propriétaires chez qui il a reçu un accusé d'inscription (D15) ;
  * ses demandes en cours, et les buts qu'il sait occupés (refus reçus, ou vus) ;
  * les messages qu'il relaie.

Un pas :
  1. **Messages** (TOURS tours) : un message passe d'un drone à ses voisins de communication
     (à moins de COMM points sur le réseau) à chaque tour. Inscription, accusé, refus, retrait.
     Un propriétaire inscrit seulement s'il n'est pas arrivé (`Protocole.inscrit`), répond après
     avoir stocké (`Protocole.accuse`), ne retire qu'à réception du retrait (`Protocole.retrait`).
  2. **Croyances** : un drone se désinscrit d'un but qu'il ne compte plus traverser, et demande
     l'inscription chez les propriétaires des buts sur son chemin.
  3. **Criticité** (D16) : clé = ce qu'il reste à faire (plus il est près de finir, plus il est
     critique), puis numéro ; TOURS tours d'héritage le long des blocages (un drone hérite de
     celui dont il gêne le pas voulu, s'il est son voisin, ou du propriétaire chez qui il est
     inscrit ; ce dernier lien passe par le registre). À valeur égale, celui qui a hérité passe
     avant celui dont il hérite.
  4. **Proposition** : le pas voulu (plus court chemin vers son but) ; un drone qui a hérité
     d'un drone dont il gêne le pas cherche d'abord un pas qui libère ce point (D12). Toujours
     sous la règle « dépendre » de D15 : depuis le point visé, atteindre son but en évitant le
     but de tout drone chez qui il ne se croit pas inscrit. Un propriétaire n'entre sur son but
     qu'avec un registre vide (« arriver », D15).
  5. **Arbitrage** : règle de réservation (D1) avec le rang hérité (`rang_herite`), locale
     (`avance_locale`).
  6. **D13** : un drone qui se découvre condamné par le pas (et ne l'était pas) fait annuler le
     pas du moins critique des drones de son groupe ; on recommence jusqu'à ce que personne ne
     le soit. Annuler un
     pas de D1 reste sûr.

Hors théorie : la limite de 100 pas (les drones perdus sortent de `V` et se désinscrivent),
les bornes de D13 (celles de `minimale.py`), les rayons COMM et le nombre de TOURS.
Hypothèse de D15 : les buts de tous sont connus de tous au départ.
"""
import os
from collections import deque

from pousse import Pousse, K, LIMITE
from minimale import Minimale

COMM = int(os.environ.get("COMM", "10"))     # rayon de communication, en points du réseau
STOCKAGE = os.environ.get("STOCKAGE", "drone")  # "drone" : registre chez le propriétaire ;
                                             # "noeud" : registre au nœud-but, relais par les nœuds
INSCRIPTION = os.environ.get("INSCRIPTION", "chemin")  # "chemin" : tous les buts du plus court
                                             # chemin ; "necessaire" : le moins de buts possible ;
                                             # "critique" : détour ou inscription par criticité
PERC = 8                                     # rayon de perception, en points du réseau
VOISINS13 = 2                                # voisins dans le groupe de D13
TOURS = int(os.environ.get("TOURS", "3"))    # tours de messages par pas


class Locale:
    def __init__(self, R, but):
        self.R = R
        self.but = list(but)
        self.n = len(but)
        self.aide = Pousse(R, but)      # distances et accessibilité sur la carte (calculs)
        self.mini = Minimale(R, but)    # test de D13
        self.t = 0
        self.servi = None
        adj = {p: set() for p in R.points}
        for p, qs in R.succ.items():
            for q in qs:
                adj[p].add(q)
                adj[q].add(p)
        self.adj = adj
        n = self.n
        self.reg = [set() for _ in range(n)]       # registre du propriétaire
        self.crois = [set() for _ in range(n)]     # croyances du dépendant
        self.demandes = [set() for _ in range(n)]  # inscriptions demandées, sans réponse
        self.occupes = [set() for _ in range(n)]   # propriétaires que l'on sait arrivés
        self.decl = [set() for _ in range(n)]      # déclarations reçues par le propriétaire
        self.acquis = [set() for _ in range(n)]    # accusés reçus par le dépendant
        self._necessaires = {}
        self.marques = {}                          # marques déposées : porteur -> {a: (r, t)}
        self.vol = []                              # messages en vol : [src, dst, genre, porteurs, cible]
        self.messages = 0

    # --- perception et communication ---------------------------------------------------------
    def arrive(self, pos, d):
        return pos[d] == ("n", self.but[d])

    def proches(self, pos, d):
        """Points à moins de COMM pas du réseau (dans les deux sens) de la position de d."""
        vus, file = {pos[d]: 0}, deque([pos[d]])
        while file:
            p = file.popleft()
            if vus[p] == COMM:
                continue
            for q in self.adj[p]:
                if q not in vus:
                    vus[q] = vus[p] + 1
                    file.append(q)
        return vus

    def groupe13(self, x, y, d):
        """Groupe de D13 pour d, le même avant et après le pas : d et ses VOISINS13 voisins non
        arrivés les plus proches sur le réseau (perçus à moins de PERC points, avant ou après).
        D13 vaut pour tout groupe."""
        proche = {}
        for etat in (x, y):
            vus, file = {etat[d]: 0}, deque([etat[d]])
            while file:
                p = file.popleft()
                if vus[p] == PERC:
                    continue
                for q in self.adj[p]:
                    if q not in vus:
                        vus[q] = vus[p] + 1
                        file.append(q)
            for e in range(self.n):
                if e != d and not self.arrive(etat, e) and etat[e] in vus:
                    proche[e] = min(proche.get(e, K), vus[etat[e]])
        autres = sorted(proche, key=lambda e: (proche[e], e))[:VOISINS13]
        return (d,) + tuple(autres)

    def ne_condamne_pas(self, pos, y, bouge):
        """D13 : aucun drone de V, dont le groupe contient un drone qui bouge (ou quand
        quelqu'un arrive), ne devient condamné."""
        arrivees = any(y[e] == ("n", self.but[e]) and pos[e] != y[e] for e in bouge)
        for d in self.V:
            G = self.groupe13(pos, y, d)
            if not ((bouge & set(G)) or arrivees):
                continue
            if self.mini.condamne(y, d, G) and not self.mini.condamne(pos, d, G):
                return False
        return True

    def voisins(self, pos):
        pts = [self.proches(pos, d) for d in range(self.n)]
        return [{e for e in range(self.n) if e != d and pos[e] in pts[d]} for d in range(self.n)]

    # Messages au propriétaire (inscription, déclaration, retrait) et ses réponses (accusé,
    # refus) : avec STOCKAGE=noeud, c'est le nœud-but qui les reçoit et y répond, car le
    # registre y est stocké (`Protocole` ne dit pas où). Les autres porteurs ne font que relayer.
    AU_PROPRIETAIRE = ("inscription", "declaration_oui", "declaration_non", "retrait")

    def lieu(self, a):
        """Où est stocké le registre du propriétaire a."""
        return ("g", self.but[a]) if STOCKAGE == "noeud" else a

    def envoyer(self, src, dst, genre):
        depart = self.lieu(src) if genre in ("accuse", "refus") else src
        cible = self.lieu(dst) if genre in self.AU_PROPRIETAIRE else dst
        self.vol.append([src, dst, genre, {depart}, cible])
        self.messages += 1

    def liens(self, pos, vois, pts):
        """Graphe de communication. Drones : voisins à moins de COMM. Avec STOCKAGE=noeud, s'y
        ajoutent les nœuds du réseau : un nœud parle à ses nœuds voisins sur le graphe, et aux
        drones à moins de COMM de lui."""
        L = {d: set(vois[d]) for d in range(self.n)}
        if STOCKAGE != "noeud":
            return L
        for v in self.R.G.nodes:
            L[("g", v)] = {("g", u) for u in self.R.G.neighbors(v)}
        for d in range(self.n):
            for v in self.R.G.nodes:
                if ("n", v) in pts[d]:
                    L[d].add(("g", v))
                    L[("g", v)].add(d)
        return L

    def distribuer(self, pos, L):
        """Un tour : chaque message passe aux voisins de ses porteurs ; livré s'il atteint sa
        cible. Les réponses partent au tour suivant."""
        reste, livres = [], []
        for m in self.vol:
            src, dst, genre, porteurs, cible = m
            nouveaux = set(porteurs)
            for h in porteurs:
                nouveaux |= L[h]
            m[3] = nouveaux
            (livres if cible in nouveaux else reste).append(m)
        self.vol = reste
        for src, dst, genre, _, _ in livres:
            if genre == "inscription":
                if self.arrive(pos, dst):
                    self.envoyer(dst, src, "refus")
                else:
                    self.reg[dst].add(src)              # stocker, puis accuser
                    self.envoyer(dst, src, "accuse")
            elif genre in ("declaration_oui", "declaration_non"):
                self.decl[dst].add(src)                 # D15 au départ
                if genre == "declaration_oui":
                    self.reg[dst].add(src)              # stocker, puis accuser
                    self.envoyer(dst, src, "accuse")
            elif genre == "accuse":
                self.demandes[dst].discard(src)
                self.acquis[dst].add(src)
                self.crois[dst].add(src)
            elif genre == "refus":
                self.demandes[dst].discard(src)
                self.occupes[dst].add(src)
            elif genre == "retrait":
                self.reg[dst].discard(src)

    def ferme(self, a):
        """Le propriétaire ne peut pas arriver : quelqu'un est inscrit, ou une déclaration
        manque (`ArriverDeclare`)."""
        return bool(self.reg[a]) or len(self.decl[a]) < self.n - 1

    # --- ce que chaque drone calcule seul ----------------------------------------------------
    def connus_arrives(self, pos, d, pts):
        """Propriétaires que d sait arrivés : refus reçus, ou vus sur leur but."""
        return self.occupes[d] | {e for e in range(self.n)
                                  if e != d and pos[e] in pts and self.arrive(pos, e)}

    def dist_plan(self, d, arr):
        g = self.but[d]
        return self.aide.dist(g, frozenset(self.but[a] for a in arr if self.but[a] != g))

    def evite(self, d):
        """Buts à éviter pour « dépendre » : ceux des drones chez qui d ne se croit pas inscrit."""
        g = self.but[d]
        return frozenset(self.but[a] for a in range(self.n)
                         if a != d and a not in self.crois[d] and self.but[a] != g)

    def depend_ok(self, d, p):
        g = self.but[d]
        return p == ("n", g) or self.aide.accessible(p, g, self.evite(d))

    def reste(self, pos, d, dist):
        if self.arrive(pos, d):
            return 0
        v = [1 + dist[s] for s in self.R.succ[pos[d]] if s in dist]
        return min(v) if v else K

    def proprietaires_sur(self, pos, d, dist):
        """Propriétaires dont le but est sur le chemin prévu de d."""
        out = set()
        for q in self.aide.route(pos, d, dist, noeuds=99):
            for a in range(self.n):
                if a != d and self.but[a] != self.but[d] and q in self.aide.zone[self.but[a]]:
                    out.add(a)
        return out

    def necessaires(self, pos, d, arr):
        """Propriétaires chez qui d doit s'inscrire pour garder `Dependre` : ceux dont la zone
        est traversée par un chemin qui en traverse le moins possible (puis le plus court),
        hors buts que d sait occupés."""
        import heapq
        g = self.but[d]
        cle = (pos[d], d, frozenset(arr))
        if cle in self._necessaires:
            return self._necessaires[cle]
        interdit = set()
        for a in arr:
            if self.but[a] != g:
                interdit |= self.aide.zone[self.but[a]]
        autres = [a for a in range(self.n)
                  if a != d and a not in arr and self.but[a] != g]
        zones = {q: frozenset(a for a in autres if q in self.aide.zone[self.but[a]])
                 for q in self.R.points}
        depart = pos[d]
        meilleur = {depart: (0, 0)}
        pere = {depart: None}
        tas = [(0, 0, 0, depart)]
        i = 0
        fin = None
        while tas:
            k, l, _, p = heapq.heappop(tas)
            if (k, l) != meilleur.get(p):
                continue
            if p == ("n", g):
                fin = p
                break
            for q in self.R.succ[p]:
                if q in interdit:
                    continue
                nk = k + len(zones[q] - zones[p])         # entrées dans une zone de but
                c = (nk, l + 1)
                if q not in meilleur or c < meilleur[q]:
                    meilleur[q], pere[q] = c, p
                    i += 1
                    heapq.heappush(tas, (nk, l + 1, i, q))
        out = set()
        p = fin
        while p is not None and p != depart:
            out |= zones[p]
            p = pere[p]
        self._necessaires[cle] = out
        return out

    def diffuser(self, L):
        """Stigmergie : chaque porteur (drone, ou nœud avec STOCKAGE=noeud) garde la marque la
        plus récente de chaque propriétaire et la passe à ses voisins, un saut par tour. Une
        marque lointaine est donc vieille : la distance entre nœuds entre dans la criticité."""
        nouv = {}
        for h, voisins in L.items():
            m = dict(self.marques.get(h, {}))
            for u in voisins:
                for a, (r, ta) in self.marques.get(u, {}).items():
                    if a not in m or m[a][1] < ta:
                        m[a] = (r, ta)
            nouv[h] = m
        self.marques = nouv

    def reste_estime(self, d, a):
        """Ce qu'il reste à a, selon les marques que d a reçues (vieillies) ; inconnu : 0, au
        plus prudent pour a."""
        m = self.marques.get(d, {}).get(a)
        if m is None:
            return 0
        r, ta = m
        return max(0, r - (self.t - ta))

    def par_criticite(self, pos, d, arr):
        """Détour ou inscription, par criticité. Traverser la zone du but de a, et en sortir au
        pas l, retarde a de max(0, l - r_a) pas, s'il lui reste r_a pas : c'est la criticité que
        d lui inflige. Le détour coûte à d sa longueur. d prend le chemin du moindre coût total
        et s'inscrit chez les propriétaires des zones qu'il traverse."""
        import heapq
        g = self.but[d]
        interdit = set()
        for a in arr:
            if self.but[a] != g:
                interdit |= self.aide.zone[self.but[a]]
        autres = [a for a in range(self.n) if a != d and a not in arr and self.but[a] != g]
        ra = {a: self.reste_estime(d, a) for a in autres}
        zones = {q: frozenset(a for a in autres if q in self.aide.zone[self.but[a]])
                 for q in self.R.points}
        depart = pos[d]
        meilleur, pere, longueur = {depart: 0}, {depart: None}, {depart: 0}
        tas, i, fin = [(0, 0, depart)], 0, None
        while tas:
            c, _, p = heapq.heappop(tas)
            if c != meilleur.get(p):
                continue
            if p == ("n", g):
                fin = p
                break
            l = longueur[p] + 1
            for q in self.R.succ[p]:
                if q in interdit:
                    continue
                sortis = zones[p] - zones[q]
                if q == ("n", g):
                    sortis = zones[p] | zones[q]       # d reste sur son but : il en sort au bout
                nc = c + 1 + sum(max(0, l - ra[a]) for a in sortis)
                if q not in meilleur or nc < meilleur[q]:
                    meilleur[q], pere[q], longueur[q] = nc, p, l
                    i += 1
                    heapq.heappush(tas, (nc, i, q))
        out, p = set(), fin
        while p is not None and p != depart:
            out |= zones[p]
            p = pere[p]
        return out

    def inscrits_voulus(self, pos, d, dist, arr):
        if INSCRIPTION == "necessaire":
            return self.necessaires(pos, d, arr)
        if INSCRIPTION == "critique":
            return self.par_criticite(pos, d, arr)
        return self.proprietaires_sur(pos, d, dist)

    def dist_pas(self, d, dist, arr):
        """Distances que suit le pas voulu. En mode « nécessaire », hors des zones des buts
        chez qui d ne se croit pas inscrit, pour que le pas respecte `Dependre`."""
        if INSCRIPTION not in ("necessaire", "critique"):
            return dist
        g = self.but[d]
        return self.aide.dist(g, self.evite(d) | frozenset(self.but[a] for a in arr
                                                            if self.but[a] != g))

    def pas_voulu(self, pos, d, dist):
        """Pas sur un plus court chemin prévu qui respecte « dépendre » (D15) ; sinon attendre."""
        r = self.reste(pos, d, dist)
        for s in sorted(self.R.succ[pos[d]], key=lambda s: (dist.get(s, K), str(s))):
            if dist.get(s, K) >= r:
                break
            if self.depend_ok(d, s):
                return s
        return pos[d]

    # --- un pas ------------------------------------------------------------------------------
    def decide(self, pos):
        R, n = self.R, self.n
        self.aide.t = self.t
        vois = self.voisins(pos)
        pts = [self.proches(pos, d) for d in range(n)]
        # 0. au départ, chacun déclare à chaque propriétaire s'il compte passer par son but, et
        #    se croit inscrit chez ceux-là dès l'envoi (croyance optimiste, `ProtocoleDeclare`)
        if self.t == 0:
            for d in range(n):
                if self.arrive(pos, d):
                    continue
                sur = self.inscrits_voulus(pos, d, self.dist_plan(d, set()), set())
                for a in range(n):
                    if a == d:
                        continue
                    if a in sur:
                        self.crois[d].add(a)
                        self.envoyer(d, a, "declaration_oui")
                    else:
                        self.envoyer(d, a, "declaration_non")
        # 1. messages
        L = self.liens(pos, vois, pts)
        for _ in range(TOURS):
            self.distribuer(pos, L)
            self.diffuser(L)
        # 2. croyances et demandes ; V (les perdus en sortent)
        dist, cle, self.V, arrives = {}, {}, set(), {}
        for d in range(n):
            if self.arrive(pos, d):
                continue
            arr = self.connus_arrives(pos, d, pts[d])
            dist[d] = self.dist_plan(d, arr)
            r = self.reste(pos, d, dist[d])
            perdu = r > LIMITE - self.t
            sur = set() if perdu else self.inscrits_voulus(pos, d, dist[d], arr)
            arrives[d] = arr
            for a in list(self.crois[d]):
                if a in sur or a not in self.acquis[d]:
                    continue                           # retirer seulement après l'accusé
                self.crois[d].discard(a)
                if not perdu and not self.depend_ok(d, pos[d]):
                    self.crois[d].add(a)           # sa position dépend encore de ce but
                    continue
                self.envoyer(d, a, "retrait")
            for a in sur - self.crois[d] - self.demandes[d] - arr:
                self.demandes[d].add(a)
                self.envoyer(d, a, "inscription")
            if not perdu:
                self.V.add(d)
            cle[d] = 0 if perdu else LIMITE + 1 - min(r, LIMITE)
            # stigmergie : d dépose ce qu'il lui reste à faire là où il est (son propre porteur)
            self.marques.setdefault(d, {})[d] = (K if perdu else r, self.t)
        for d in range(n):
            cle.setdefault(d, 0)
        # 3. pas voulu, blocages, héritage (D16)
        voulu = {d: (self.pas_voulu(pos, d, self.dist_pas(d, dist[d], arrives[d]))
                     if d in dist else pos[d]) for d in range(n)}
        bloque = {d: set() for d in range(n)}     # bloque[d] : ceux que d bloque
        for e in dist:
            w = voulu[e]
            for d in range(n):
                if d == e:
                    continue
                # `Bloque` : d gêne le pas voulu de e (voisins), ou d est inscrit chez e
                if (d in vois[e] and w != pos[e] and pos[d] in R.conf[w]) or d in self.reg[e]:
                    bloque[d].add(e)
        h = dict(cle)
        for _ in range(TOURS):
            h = {d: max([h[d]] + [h[e] for e in bloque[d]]) for d in range(n)}
        # rang_herite : valeur héritée, puis départage sans ex aequo ; à valeur égale, celui qui
        # a hérité (il débloque) passe avant celui dont il hérite
        M = (LIMITE + 2) * (n + 1)
        rang = {d: h[d] * M + (h[d] - cle[d]) * (n + 1) + d for d in range(n)}
        self.rang = rang
        self.servi = max(self.V, key=lambda d: rang[d]) if self.V else None
        # 4. propositions
        prop = list(pos)
        for d in dist:
            s = voulu[d]
            if s == ("n", self.but[d]) and self.ferme(d):
                s = pos[d]                         # arriver : registre vide (D15)
            gene = [e for e in bloque[d] if voulu[e] != pos[e] and pos[d] in R.conf[voulu[e]]
                    and h[e] > cle[d]]
            if gene:
                # D12 : libérer le point voulu par celui dont on a hérité
                W = [voulu[e] for e in gene]
                cands = [q for q in R.succ[pos[d]]
                         if not any(q in R.conf[w] for w in W)
                         and not any(e != d and pos[e] in R.conf[q] for e in vois[d])
                         and self.depend_ok(d, q)
                         and not (q == ("n", self.but[d]) and self.ferme(d))]
                if cands:
                    s = min(cands, key=lambda q: (dist[d].get(q, K), str(q)))
            prop[d] = s
        # 5. arbitrage : ensemble valide (D6), du plus critique au moins critique (rang hérité,
        #    D16). Un drone ne dépend que de la décision de ses voisins en conflit plus
        #    critiques. Un pas n'est retenu que s'il ne condamne personne de nouveau (D13).
        bouge = set()
        for d in sorted(range(n), key=lambda d: -rang[d]):
            s = prop[d]
            if s == pos[d]:
                continue
            y = [prop[e] if e in bouge else pos[e] for e in range(n)]
            if any(e != d and y[e] in R.conf[s] for e in range(n)):
                continue                           # D6 : ni position qui reste, ni pas retenu
            y[d] = s
            if not self.ne_condamne_pas(pos, y, bouge | {d}):
                continue
            bouge.add(d)
        # 6. D12 : un drone resté sur place qui gêne le pas voulu d'un autre fait un pas libre
        #    qui le dégage (`degager`, `seul_avance`), sous les mêmes contrôles (D6, D13, D15)
        for d in sorted(range(n), key=lambda d: -rang[d]):
            if d in bouge or d not in dist:
                continue
            W = [voulu[e] for e in bloque[d] if voulu[e] != pos[e] and pos[d] in R.conf[voulu[e]]]
            if not W:
                continue
            y = [prop[e] if e in bouge else pos[e] for e in range(n)]
            cands = [q for q in R.succ[pos[d]]
                     if not any(q in R.conf[w] for w in W)
                     and not any(e != d and y[e] in R.conf[q] for e in range(n))
                     and self.depend_ok(d, q)
                     and not (q == ("n", self.but[d]) and self.ferme(d))]
            for q in sorted(cands, key=lambda q: (dist[d].get(q, K), str(q))):
                y2 = list(y)
                y2[d] = q
                if self.ne_condamne_pas(pos, y2, bouge | {d}):
                    prop[d] = q
                    bouge.add(d)
                    break
        y = [prop[d] if d in bouge else pos[d] for d in range(n)]
        self.t += 1
        self.pos_avant = list(pos)
        return y, prop, bouge, None


def verifie(R, A, pos, prop, B, y, _):
    """Vérification d'en haut, sur l'état réel : conflits, invariants et règles de D15, règle de
    D11 qui en découle, et D13."""
    n, ecarts = len(pos), []
    for d in range(n):
        for e in range(d + 1, n):
            if y[e] in R.conf[y[d]]:
                ecarts.append("conflit")
    for d in range(n):
        for a in A.crois[d]:
            if d not in A.reg[a] and d in A.decl[a]:
                ecarts.append("D15:croyance_non_couverte")      # InvDeclare.couverte
        if y[d] == ("n", A.but[d]) and pos[d] != y[d] and A.ferme(d):
            ecarts.append("D15:arrive_ferme")                   # ArriverDeclare
        if y[d] == ("n", A.but[d]) and len(A.decl[d]) < n - 1:
            ecarts.append("D15:arrive_sans_declarations")       # InvDeclare.arrive_declare
    for d in A.V:
        for p in {pos[d], y[d]}:
            if not A.depend_ok(d, p):
                ecarts.append("D15:dependance_non_inscrite")
    # D11 (PasSansPiege), sur l'état réel
    arr = {a for a in range(n) if pos[a] == ("n", A.but[a]) or y[a] == ("n", A.but[a])}
    for d in A.V:
        g = A.but[d]
        bloque = frozenset(A.but[a] for a in arr if a != d and A.but[a] != g)
        for p in {pos[d], y[d]}:
            if p != ("n", g) and not A.aide.accessible(p, g, bloque):
                ecarts.append("D11:piege")
    for d in A.V:
        G = A.groupe13(pos, y, d)
        if A.mini.condamne(y, d, G) and not A.mini.condamne(pos, d, G):
            ecarts.append("D13:condamne")
    return ecarts
