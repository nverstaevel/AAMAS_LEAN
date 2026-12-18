"""Politique temporelle : la somme des criticités, potentiel de la dynamique (D17, D20).

Une seule criticité, une seule règle, un seul mécanisme de réparation.

Contraintes = théorèmes de D17 (`AMAS/Drones.lean`, section `Plans`) :

  - chaque drone tient un plan, le point qu'il réserve à chaque pas futur ; un plan est permis
    (attendre ou faire un pas ; sur son but, rester) — `PlanPermis` ;
  - les réservations ne sont jamais en conflit au même pas — `Compatibles` ; alors le pas
    exécuté est sans conflit (`plans_valides`) ;
  - la suite d'un plan valide reste valide au pas suivant (`garder_plan`).

Choix = criticité (D20, section `Somme`) :

  - la criticité d'un drone est son surcoût : le coût de son plan (son pas d'arrivée, ou 100)
    moins son coût seul (le pas où il arriverait sans personne) ; leur somme est le coût total
    à une constante près (`somme_criticites`) ;
  - une réparation : un groupe replanifie, les autres gardent leur plan, les plans restent
    valides, et elle n'est faite que si la somme des criticités baisse
    (`reparations_potentiel`) ;
  - le plus critique cherche une réparation, d'abord seul ; si aucun drone n'en trouve seul,
    le groupe du plus critique part de lui et grandit par ceux qui le gênent (ceux dont les
    réservations croisent le plan qu'il aurait seul), puis, s'il n'y en a plus, à tous les
    drones non arrivés, tant qu'il n'a pas trouvé ;
  - la réparation d'un groupe est son meilleur plan joint, sous les réservations des autres :
    une recherche par conflits (de type CBS), optimale pour le groupe dans son budget.

Si tout groupe peut se former et que chaque réparation trouve le meilleur plan joint, l'état
atteint est optimal (`optimum_atteint`). Hors théorème, et compté : le budget de la recherche
(`NOEUDS`) et la taille des groupes (`GROUPE_MAX`).

    POLITIQUE=temporelle venv/bin/python essai.py 30 2000
"""
import heapq
import os
from collections import Counter

from pousse import K, LIMITE

NOEUDS = int(os.environ.get("NOEUDS", "300"))          # budget d'une réparation (nœuds)
CARDINAL = os.environ.get("CARDINAL", "0") == "1"   # conflits inévitables d'abord, et dans la borne
COULOIR = os.environ.get("COULOIR", "0") == "1"     # branches de couloir (D21)
ZONE = os.environ.get("ZONE", "0") == "1"           # branche forte : toute la zone de conflit
GROUPE_MAX = int(os.environ.get("GROUPE_MAX", "0"))    # 0 : sans borne
LEXICO = os.environ.get("LEXICO", "1") == "1"       # D23 : moins de drones coupés, puis la somme
POIDS = os.environ.get("POIDS", "1") == "1"         # D23 : la recherche de groupe minimise la clé
MARGE = os.environ.get("MARGE", "1") == "1"         # rang : marge avant la limite pour qui n'arrive pas


class Temporelle:
    def __init__(self, R, but):
        self.R, self.but, self.n = R, list(but), len(but)
        self.t = 0
        self.plan = None              # plan[d] : liste des points, indexée par le pas absolu
        self.version = 0              # change à chaque réparation
        self.tente = {}               # d -> version lors de sa dernière recherche
        self.stats = Counter()

    # --- plans, coûts, criticités ----------------------------------------------------------
    def ou(self, d, t, plan=None):
        p = self.plan[d] if plan is None else plan
        return p[t] if t < len(p) else p[-1]

    @staticmethod
    def debut(plan, t):
        """Les pas 0 … t − 1 d'un plan, prolongé par son dernier point s'il est plus court : un
        nouveau plan qui part du pas t s'y raccorde sans décalage."""
        return plan[:t] + [plan[-1]] * (t - len(plan))

    def cout(self, d, plan=None):
        """Pas d'arrivée du plan (il reste ensuite sur son but), ou 100."""
        p = self.plan[d] if plan is None else plan
        g = ("n", self.but[d])
        if p[-1] != g:
            return LIMITE
        T = len(p) - 1
        while T > 0 and p[T - 1] == g:
            T -= 1
        return min(T, LIMITE)

    def interieur(self, x, y):
        """Les points intérieurs de l'arête orientée x → y."""
        cle = (x, y)
        if not hasattr(self, "_interieur"):
            self._interieur = {}
        if cle not in self._interieur:
            self._interieur[cle] = {p for p in self.R.points
                                    if p[0] == "e" and p[1] == x and p[2] == y}
        return self._interieur[cle]

    @staticmethod
    def sorte_conflit(qa, qb):
        """Pour le diagnostic : où a lieu un conflit."""
        if qa[0] == "n" and qb[0] == "n":
            return "noeud-noeud"
        if qa[0] == "n" or qb[0] == "n":
            e, nd = (qb, qa) if qa[0] == "n" else (qa, qb)
            return "noeud-extremite" if nd[1] in e[1:3] else "noeud-autre"
        if qa[1:3] == qb[1:3]:
            return "meme-arete-meme-sens"
        if qa[1:3] == (qb[2], qb[1]):
            return "meme-arete-sens-inverse"
        if set(qa[1:3]) & set(qb[1:3]):
            return "aretes-voisines"
        return "aretes-distinctes"

    def plus_tot(self, d, t0, p0, cible, autres, interdits):
        """Le premier pas où d peut être au nœud `cible`, en partant de p0 au pas t0, sans
        conflit avec les réservations de `autres` ni ses points interdits (K si jamais)."""
        R, g = self.R, ("n", cible)
        front, vus = {p0}, set()
        for u in range(t0, LIMITE + 1):
            if g in front:
                return u
            if not front:
                return K
            s = set()
            for e in autres:
                s |= R.conf[self.ou(e, u + 1)]
            if interdits and (u + 1) in interdits:
                s = s | interdits[u + 1]
            suivant = set()
            for p in front:
                for q in [p] + list(R.succ[p]):
                    if q not in s:
                        suivant.add(q)
            front = suivant
        return K

    # --- D23 : être coupé de son but -------------------------------------------------------
    def coupe(self, d, t, pos, plans):
        """d est coupé : son plan n'arrive pas, et il ne pourrait plus atteindre son but avant
        la limite même si tous les drones en route s'écartaient. Les seuls obstacles sont les
        buts des drones dont le plan arrive, chacun à partir de son pas d'arrivée (un drone
        arrivé ne bouge plus)."""
        if self.cout(d, plans[d]) < LIMITE:
            return False
        R = self.R
        arrivees = []                   # (pas d'arrivée, but) des autres drones dont le plan arrive
        for e in range(self.n):
            if e != d:
                a = self.cout(e, plans[e])
                if a < LIMITE:
                    arrivees.append((a, self.but[e]))
        cle = (d, t, pos[d], tuple(sorted(arrivees)))
        if not hasattr(self, "_coupe"):
            self._coupe = {}
        if cle in self._coupe:
            return self._coupe[cle]
        fermes = [(a, R.conf[("n", b)]) for a, b in arrivees]
        g, front = ("n", self.but[d]), {pos[d]}
        res = True
        for u in range(t, LIMITE + 1):
            if g in front:
                res = False
                break
            if not front:
                break
            s = set()
            for a, c in fermes:
                if a <= u + 1:
                    s |= c
            front = {q for p in front for q in [p] + list(R.succ[p]) if q not in s}
        self._coupe[cle] = res
        return res

    def coupes(self, t, pos, plans):
        """Les drones coupés de leur but, sous ces plans (relâchement : sert à savoir qui
        consulter)."""
        return {d for d in range(self.n) if self.coupe(d, t, pos, plans)}

    def cle(self, plans):
        """D23 : (drones dont le plan n'arrive pas, coût total). Céder sa place ne compte que
        si l'autre arrive vraiment : seul le plan réel de chacun entre dans la clé."""
        c = [self.cout(d, plans[d]) for d in range(self.n)]
        return (sum(x >= LIMITE for x in c), sum(c))

    def avec(self, nouveaux):
        plans = list(self.plan)
        for x, p in nouveaux.items():
            plans[x] = p
        return plans

    def accepte(self, G, t, pos, r):
        """La réparation r du groupe G, ou mieux. Sans LEXICO : r si elle baisse la somme
        (D20). Avec LEXICO (D23) : r si elle baisse la clé ; si elle coupe des drones de leur
        but, ceux-ci sont consultés : le groupe s'élargit à eux, et sa solution est prise si
        elle fait mieux encore (ils arrivent vraiment). Renvoie les nouveaux plans, ou None."""
        if r is None:
            return None
        if not LEXICO:
            return r[1] if r[0] < sum(self.cout(x) for x in G) else None
        if not self.cle(self.avec(r[1])) < self.cle(self.plan):
            return None
        coupes = self.coupes(t, pos, self.avec(r[1])) - self.coupes(t, pos, self.plan) - set(G)
        if coupes:
            r2 = self.reparer(set(G) | coupes, t, pos)
            if r2 is not None and self.cle(self.avec(r2[1])) < self.cle(self.avec(r[1])):
                self.stats["consultes"] += 1
                return r2[1]
        return r[1]

    def poids(self, c):
        """Le coût d'un drone dans la recherche de groupe. Avec LEXICO (D23), le potentiel
        démontré : M par drone qui n'arrive pas, plus son coût (M dépasse toute somme de coûts
        du groupe) ; la recherche minimise alors la clé de D23, et non la seule somme."""
        return c + (LIMITE * self.n + 1 if LEXICO and POIDS and c >= LIMITE else 0)

    def seul(self, d, pos, t):
        """Coût seul : le pas où il arriverait sans personne (borne inférieure du coût)."""
        return min(t + self.R.dist_vers(self.but[d]).get(pos[d], K), LIMITE)

    # --- planification d'un drone ---------------------------------------------------------
    def planifier(self, d, t0, p0, autres, interdits=None):
        """Meilleur plan permis de d depuis p0 au pas t0, sans conflit avec les réservations
        de `autres` ni les points `interdits[t]`. A* dans l'espace-temps ; s'il n'arrive pas
        avant la limite, le plan qui finit le plus près de son but, et y reste. Renvoie le plan
        (liste depuis t0) ou None."""
        R, g = self.R, ("n", self.but[d])
        B = {}
        for t in range(t0, LIMITE + 1):
            s = set()
            for e in autres:
                s |= R.conf[self.ou(e, t)]
            if interdits and t in interdits:
                s |= interdits[t]
            B[t] = s
        apres, acc = {}, set()
        for t in range(LIMITE, t0 - 1, -1):
            acc = acc | B[t]
            apres[t] = acc
        if p0 in B[t0]:
            return None
        self.stats["astar"] += 1
        dist = R.dist_vers(self.but[d])
        depart = (p0, t0)
        pere = {depart: None}
        tas = [(t0 + dist.get(p0, K), t0, 0, p0)]
        num = 0
        meilleur_fin, meilleur_h = depart, dist.get(p0, K)
        while tas:
            f, t, _, p = heapq.heappop(tas)
            if p == g:
                return self.reconstruire(pere, (g, t))
            h = dist.get(p, K)
            if h < meilleur_h or (h == meilleur_h and t > meilleur_fin[1]):
                meilleur_fin, meilleur_h = (p, t), h
            if t == LIMITE:
                continue
            for q in [p] + list(R.succ[p]):
                s = (q, t + 1)
                if s in pere or q in B[t + 1]:
                    continue
                if q == g and g in apres[t + 1]:
                    continue                   # arrivé, il y resterait : but réservé plus tard
                pere[s] = (p, t)
                num += 1
                heapq.heappush(tas, (t + 1 + dist.get(q, K), t + 1, num, q))
        fin = meilleur_fin
        if any(fin[0] in B[u] for u in range(fin[1], LIMITE + 1)):
            fin = next(((p, t) for (p, t) in sorted(pere, key=lambda s: -s[1])
                        if all(p not in B[u] for u in range(t, LIMITE + 1))), None)
        return self.reconstruire(pere, fin)

    @staticmethod
    def reconstruire(pere, fin):
        if fin is None:
            return None
        chemin, s = [], fin
        while s is not None:
            chemin.append(s[0])
            s = pere[s]
        return chemin[::-1]

    # --- la réparation d'un groupe ----------------------------------------------------------
    def reparer(self, G, t, pos, connu=None):
        """Meilleur plan joint du groupe G sous les réservations des autres.

        Une première solution sans conflit : chacun planifie à son tour, le plus critique
        d'abord, en évitant ceux qui ont déjà planifié (`par_rang`). Puis une recherche par
        conflits l'améliore : chaque nœud porte des points interdits par drone ; au premier
        conflit entre a (au point qa) et b (au point qb) au pas u, deux branches : a n'est pas
        en qa au pas u, ou b n'est pas en qb au pas u. Si b est déjà arrivé (qb est son but, il
        y reste), la seconde branche devient : a évite qb à partir du pas u. Toute solution
        sans conflit vérifie l'une des deux branches ; du moins coûteux au plus coûteux, une
        branche qui coûte autant que la meilleure solution connue est abandonnée. Si la
        recherche finit dans son budget, la solution rendue est optimale pour le groupe.
        `connu` : une solution déjà connue (coût, plans), qui sert de première solution. Après
        l'appel, `self.borne` est une borne inférieure du coût optimal du groupe (le moindre
        coût des branches encore ouvertes). Renvoie (coût total du groupe, plans), ou None si
        aucune solution n'est trouvée."""
        G = sorted(G)
        autres = [e for e in range(self.n) if e not in G]
        sauve = {x: self.plan[x] for x in G}

        def plan_de(x, inter):
            p = self.planifier(x, t, pos[x], autres, inter)
            return None if p is None else self.debut(sauve[x], t) + p

        # première solution, par rang de criticité
        meilleur = None
        if LEXICO and MARGE:
            # criticité anticipée : un drone dont le plan n'arrive pas est d'autant plus
            # critique qu'il lui reste peu de marge avant la limite (LIMITE − coût seul)
            ordre = sorted(G, key=lambda x: (self.cout(x) < LIMITE, LIMITE - self.seul(x, pos, t)
                                             if self.cout(x) >= LIMITE else
                                             -(self.cout(x) - self.seul(x, pos, t)), x))
        else:
            ordre = sorted(G, key=lambda x: (-(self.cout(x) - self.seul(x, pos, t)), x))
        faits = []
        for x in ordre:
            p = self.planifier(x, t, pos[x], autres + faits)
            if p is None:
                break
            self.plan[x] = self.debut(sauve[x], t) + p
            faits.append(x)
        if len(faits) == len(G):
            meilleur = (sum(self.poids(self.cout(x)) for x in G), {x: self.plan[x] for x in G})
        if connu is not None and (meilleur is None or connu[0] < meilleur[0]):
            meilleur = connu
        for x in G:
            self.plan[x] = sauve[x]
        # recherche par conflits
        racine = {}
        for x in G:
            p = plan_de(x, None)
            if p is None:
                return meilleur
            racine[x] = p
        def conflits(plans):
            """Le premier conflit de chaque paire, par pas croissant."""
            res = {}
            for u in range(t, LIMITE + 1):
                q = {x: self.ou(x, u, plans[x]) for x in G}
                for i, a in enumerate(G):
                    for b in G[i + 1:]:
                        if (a, b) not in res and q[b] in self.R.conf[q[a]]:
                            res[(a, b)] = (a, b, u, q[a], q[b])
                if not CARDINAL and res:
                    break
            return sorted(res.values(), key=lambda k: k[2])

        def branches_de(k, plans):
            a, b, u, qa, qb = k
            self.stats["sorte:" + self.sorte_conflit(qa, qb)] += 1
            arrive = {x: self.cout(x, plans[x]) <= u for x in (a, b)}
            if arrive[b] and not arrive[a]:
                return [(b, {u: {qb}}), (a, {v: self.R.conf[qb] for v in range(u, LIMITE + 1)})]
            if arrive[a] and not arrive[b]:
                return [(a, {u: {qa}}), (b, {v: self.R.conf[qa] for v in range(u, LIMITE + 1)})]
            if COULOIR and qa[0] == "e" and qb[0] == "e" and qa[1:3] == (qb[2], qb[1]):
                # couloir (D21) : a et b sont dans la même arête, en sens inverse. Si a
                # traverse avant que b n'entre, b n'est pas dans l'arête avant la première
                # sortie possible de a (ea) ; et inversement. Pour que chaque branche exclue
                # les plans courants, il faut u ≤ ea et u ≤ eb.
                x, y = qa[1], qa[2]
                # au plus tôt où chacun peut atteindre l'autre bout, sous ses contraintes :
                # elles ne font que s'ajouter plus bas, c'est donc une borne pour la branche
                ea = self.plus_tot(a, t, pos[a], y, autres, inter_courant[a])
                eb = self.plus_tot(b, t, pos[b], x, autres, inter_courant[b])
                if u <= min(ea, eb, LIMITE):
                    self.stats["couloirs"] += 1
                    return [(b, {v: self.interieur(y, x) for v in range(t, min(ea, LIMITE) + 1)}),
                            (a, {v: self.interieur(x, y) for v in range(t, min(eb, LIMITE) + 1)})]
            if ZONE:
                # a évite toute la zone de conflit de qb, ou b n'est pas en qb : toute
                # solution sans conflit vérifie l'une des deux (si a est dans la zone, b
                # n'est pas en qb)
                return [(a, {u: self.R.conf[qb]}), (b, {u: {qb}})]
            return [(a, {u: {qa}}), (b, {u: {qb}})]

        inter_courant = {}

        def enfants_de(k, inter, plans):
            inter_courant.clear()
            inter_courant.update(inter)
            res = []
            for x, ajout in branches_de(k, plans):
                inter2 = dict(inter)
                inter2[x] = {v: set(s) for v, s in inter[x].items()}
                for v, s in ajout.items():
                    inter2[x].setdefault(v, set()).update(s)
                p = plan_de(x, inter2[x])
                if p is None:
                    res.append(None)
                    continue
                plans2 = dict(plans)
                plans2[x] = p
                res.append((sum(self.poids(self.cout(y, plans2[y])) for y in G), inter2, plans2))
            return res

        num = 0
        c0 = sum(self.poids(self.cout(x, racine[x])) for x in G)
        tas = [(c0, c0, num, {x: {} for x in G}, racine, None)]
        noeuds = 0
        while tas and noeuds < NOEUDS:
            f, c, _, inter, plans, choisis = heapq.heappop(tas)
            if meilleur is not None and f >= meilleur[0]:
                tas = []
                break
            noeuds += 1
            if choisis is None:
                ks = conflits(plans)
                if not ks:
                    meilleur = (c, plans)
                    tas = []
                    break
                if not CARDINAL:
                    choisis = enfants_de(ks[0], inter, plans)
                else:
                    # conflits inévitables (cardinaux) : chaque branche coûte au moins 1 ;
                    # des conflits cardinaux sans drone commun coûtent chacun au moins 1 à
                    # toute solution sous ce nœud : leur nombre s'ajoute à la borne
                    pris, h, choix_semi = set(), 0, None
                    for k in ks:
                        ens = enfants_de(k, inter, plans)
                        hausses = [e is None or e[0] > c for e in ens]
                        if all(hausses):
                            if choisis is None:
                                choisis = ens
                            if k[0] not in pris and k[1] not in pris:
                                pris |= {k[0], k[1]}
                                h += 1
                        elif any(hausses) and choix_semi is None:
                            choix_semi = ens
                    if choisis is None:
                        choisis = choix_semi if choix_semi is not None else enfants_de(ks[0], inter, plans)
                    if h > 0:
                        num += 1
                        heapq.heappush(tas, (c + h, c, num, inter, plans, choisis))
                        continue
            for e in choisis:
                if e is None:
                    continue
                num += 1
                heapq.heappush(tas, (e[0], e[0], num, e[1], e[2], None))
        self.stats["noeuds"] += noeuds
        self.stats["optimale" if not tas else "budget"] += 1
        self.borne = tas[0][0] if tas else (meilleur[0] if meilleur else None)
        return meilleur

    def geneurs(self, G, t, pos, fixes):
        """Ceux qui gênent le groupe : leurs réservations croisent le plan qu'aurait seul (sous
        les seuls drones arrivés) un membre du groupe."""
        R, gene = self.R, set()
        for x in G:
            p = self.planifier(x, t, pos[x], fixes)
            if p is None:
                continue
            p = self.debut(self.plan[x], t) + p
            for e in range(self.n):
                if e in G or e in fixes or e in gene:
                    continue
                if any(self.ou(e, u) in R.conf[self.ou(x, u, p)] for u in range(t, LIMITE + 1)):
                    gene.add(e)
        return gene

    # --- un pas ----------------------------------------------------------------------------
    def decide(self, pos):
        n, t = self.n, self.t
        if self.plan is None:
            # au départ, chacun reste sur place : des plans valides (départs sans conflit)
            self.plan = [[pos[d]] for d in range(n)]
        fixes = {d for d in range(n) if pos[d] == ("n", self.but[d])}
        # réparations, tant qu'un drone en trouve une : chacune fait baisser la somme des
        # criticités (entière, positive) ; il y en a donc un nombre fini
        # les plus petits groupes d'abord : seul, puis en grandissant
        while True:
            crit = {d: self.cout(d) - self.seul(d, pos, t) for d in range(n) if d not in fixes}
            repare = False
            for d in sorted(crit, key=lambda d: (-crit[d], d)):
                if crit[d] <= 0:
                    continue
                nouveaux = self.accepte({d}, t, pos, self.reparer({d}, t, pos))
                if nouveaux is not None:
                    for x, p in nouveaux.items():
                        self.plan[x] = p
                    self.version += 1
                    self.stats["reparations_seul"] += 1
                    repare = True
                    break
            if repare:
                continue
            for d in sorted(crit, key=lambda d: (-crit[d], d)):
                if crit[d] <= 0 or self.tente.get(d) == self.version:
                    continue
                self.tente[d] = self.version
                G = {d}
                while True:
                    nouv = self.accepte(G, t, pos, self.reparer(G, t, pos))
                    if nouv is not None:
                        for x, p in nouv.items():
                            self.plan[x] = p
                        self.version += 1
                        self.stats["reparations"] += 1
                        self.stats["taille_groupe"] += len(G)
                        repare = True
                        break
                    if GROUPE_MAX and len(G) >= GROUPE_MAX:
                        break
                    nouveaux = self.geneurs(G, t, pos, fixes)
                    if not nouveaux:
                        # plus de gêneur direct : le groupe s'étend à tous (D20 : tout groupe
                        # doit pouvoir se former)
                        nouveaux = set(range(n)) - fixes - G
                    if not nouveaux:
                        break
                    G |= nouveaux
                if repare:
                    break
            if not repare:
                break
        y = [self.ou(d, t + 1) for d in range(n)]
        self.t += 1
        return y, y, {d for d in range(n) if y[d] != pos[d]}, None

    def compatibles(self, t):
        """`Compatibles` à partir du pas t."""
        R, n = self.R, self.n
        for u in range(t, LIMITE + 1):
            q = [self.ou(e, u) for e in range(n)]
            for a in range(n):
                for b in range(a + 1, n):
                    if q[b] in R.conf[q[a]]:
                        return False
        return True


def verifie(R, A, pos, prop, B, y, _):
    """Vérification d'en haut : conflits, pas permis, plans compatibles (D17)."""
    n, ecarts = len(pos), []
    for d in range(n):
        for e in range(d + 1, n):
            if y[e] in R.conf[y[d]]:
                ecarts.append("conflit")
        if y[d] != pos[d] and y[d] not in R.succ[pos[d]]:
            ecarts.append("D17:pas_non_permis")
        if pos[d] == ("n", A.but[d]) and y[d] != pos[d]:
            ecarts.append("D17:quitte_son_but")
    if not A.compatibles(A.t):
        ecarts.append("D17:incompatibles")
    return ecarts
