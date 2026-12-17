"""Politique temporelle : plans dans l'espace-temps, criticité = coût de céder (D17).

Chaque drone tient un plan : le point qu'il réserve à chaque pas, jusqu'à la limite de 100
pas. Les réservations sont lues dans une table commune, que l'on pense stockée aux nœuds du
réseau (stigmergie) ; ici la table est lue sans délai, ce qui n'est pas encore local.

Contraintes = théorèmes de D17 (`AMAS/Drones.lean`, section `Plans`) :

  - un plan est permis (attendre ou faire un pas ; sur son but, rester) — `PlanPermis` ;
  - les réservations ne sont jamais en conflit au même pas — `Compatibles` ; alors le pas
    exécuté est un ensemble valide sans conflit (`plans_valides`) ;
  - un drone n'arrive au pas T que si personne ne réserve son but à un pas ≥ T : il y restera
    (`arrivee_tenue`). Un but n'est un obstacle qu'à partir de l'arrivée ;
  - un drone change de plan seulement pour un plan qui évite les réservations des autres
    (`inserer`) ; il garde sinon son plan, toujours valide (`garder_plan`).

Choix = criticité temporelle. Le coût d'un plan est son pas d'arrivée, ou 100. Un drone dont
le plan coûte plus que son plan seul (sa criticité : ce que les autres lui font perdre) peut
demander aux autres de céder : il calcule son meilleur plan en ignorant leurs réservations,
ceux qu'il gêne replanifient autour de lui, et l'échange n'est retenu que s'il coûte moins au
total. C'est « le moins critique cède », avec pour criticité le coût de céder, en pas.

    POLITIQUE=temporelle venv/bin/python essai.py 30 2000

Table répartie (D18, `LOCALE=1`) : chaque drone décide sur une vue des réservations vieille de
`RETARD` pas, tous en même temps ; ses changements sont validés contre la table, comme le
protocole « écrire puis lire » (`ecrire_puis_lire`, `reservations_locales`). Un refus renvoie
les réservations en conflit, et le drone réessaie (`ESSAIS` fois par pas). Pas de première
planification à tour de rôle : chacun part de « rester ».
"""
import heapq
import os

from pousse import K, LIMITE, Pousse

CEDER = os.environ.get("CEDER", "1") == "1"   # 0 : sans demande de céder (étude seulement)
RESTE = os.environ.get("RESTE", "0") == "1"   # étude : criticité d'un drone qui n'arrivera pas : 100 + reste
ORDRE0 = os.environ.get("ORDRE0", "proche")   # ordre de la première planification
PRIX = os.environ.get("PRIX", "0") == "1"     # étude : l'arrivée paie ce qu'elle coûte aux autres
GROUPE = os.environ.get("GROUPE", "1") == "1"  # négociation de groupe : plusieurs ordres
POINT_FIXE = os.environ.get("POINT_FIXE", "1") == "1"   # recommencer jusqu'à ce que plus personne ne cède
ORDRES0 = int(os.environ.get("ORDRES0", "1"))  # étude : ordres essayés pour la première planification
ARBRE = int(os.environ.get("ARBRE", "0"))      # arbre de priorités au départ : nœuds au plus (0 : non)
LOCALE = os.environ.get("LOCALE", "0") == "1"   # table répartie (D18) : vues en retard, validation
RETARD = int(os.environ.get("RETARD", "1"))     # âge, en pas, de la vue que chacun a des autres
ESSAIS = int(os.environ.get("ESSAIS", "3"))     # essais par pas : un refus apprend la réservation en conflit


class Temporelle:
    def __init__(self, R, but):
        self.R, self.but, self.n = R, list(but), len(but)
        self.t = 0
        self.plan = None              # plan[d] : liste des points, indexée par le pas absolu
        self.version = 0              # change à chaque changement de plan
        self.tente = {}               # d -> version lors de sa dernière demande
        self.echanges = 0
        self.astar = 0
        self.aide = Pousse(R, but)
        self.hist = []                # plans au début de chaque pas (vues en retard, D18)
        self.refus = 0                # réservations refusées à la validation (D18)
        self.locale = LOCALE
        self.appris = {}              # d -> {e: (pas, plan)} : réservations apprises par un refus    # distances qui évitent les zones de buts occupés

    # --- plans et réservations -----------------------------------------------------------
    def ou(self, d, t):
        p = self.plan[d]
        return p[t] if t < len(p) else p[-1]

    def cout(self, d, plan=None):
        p = self.plan[d] if plan is None else plan
        g = ("n", self.but[d])
        if p[-1] != g:
            # pas d'arrivée avant la limite : le coût réel est 100 ; la criticité continue de
            # mesurer ce qu'il reste à faire, pour que le besoin du drone reste exprimé
            return LIMITE + (self.R.dist_vers(self.but[d]).get(p[-1], K) if RESTE else 0)
        T = len(p) - 1
        while T > 0 and p[T - 1] == g:
            T -= 1
        return min(T, LIMITE)

    def arrivee(self, d, plan=None):
        """Pas d'arrivée du plan, ou None."""
        p = self.plan[d] if plan is None else plan
        g = ("n", self.but[d])
        if p[-1] != g:
            return None
        T = len(p) - 1
        while T > 0 and p[T - 1] == g:
            T -= 1
        return T

    def reste(self, x, e, bloque):
        """Pas qu'il reste à e depuis x, en évitant les zones des buts de `bloque`."""
        g = self.but[e]
        if x == ("n", g):
            return 0
        dist = self.aide.dist(g, frozenset(b for b in bloque if b != g))
        v = [1 + dist[s] for s in self.R.succ[x] if s in dist]
        return min(v) if v else K

    def prix(self, d, T):
        """Ce que l'arrivée de d au pas T coûte aux autres : son but devient un obstacle pour
        toujours. Pour chaque drone e qui n'est pas arrivé au pas T (selon son plan), la hausse
        de son arrivée au plus tôt, depuis sa position prévue au pas T, plafonnée à 100."""
        if not PRIX:
            return 0
        arrives = {self.but[e] for e in range(self.n)
                   if e != d and (a := self.arrivee(e)) is not None and a <= T}
        total = 0
        for e in range(self.n):
            if e == d:
                continue
            a = self.arrivee(e)
            if a is not None and a <= T:
                continue
            x = self.ou(e, T)
            libre = self.reste(x, e, arrives)
            coupe = self.reste(x, e, arrives | {self.but[d]})
            total += min(LIMITE, T + coupe) - min(LIMITE, T + libre)
        return total

    def critique(self, d, plan=None):
        """Coût d'un plan pour les choix : son coût, plus le prix de son arrivée."""
        T = self.arrivee(d, plan)
        return self.cout(d, plan) + (self.prix(d, T) if T is not None else 0)

    def bloques(self, d, t0, ignores=()):
        """Points interdits à d au pas t (t0 ≤ t ≤ LIMITE), par les réservations des autres ;
        et, pour chaque pas t, les points réservés par quelqu'un à un pas ≥ t."""
        R = self.R
        autres = [e for e in range(self.n) if e != d and e not in ignores]
        B = {}
        for t in range(t0, LIMITE + 1):
            s = set()
            for e in autres:
                s |= R.conf[self.ou(e, t)]
            B[t] = s
        apres, acc = {}, set()
        for t in range(LIMITE, t0 - 1, -1):
            acc = acc | B[t]
            apres[t] = acc
        return B, apres

    def planifier(self, d, t0, p0, ignores=()):
        """Meilleur plan permis de d depuis p0 au pas t0, sans conflit avec les réservations
        des autres (sauf `ignores`). A* dans l'espace-temps ; s'il n'arrive pas avant la limite,
        le plan qui finit le plus près de son but. Renvoie (plan depuis t0, coût) ou None."""
        self.astar += 1
        R, g = self.R, ("n", self.but[d])
        B, apres = self.bloques(d, t0, ignores)
        if p0 in B[t0]:
            return None
        dist = R.dist_vers(self.but[d])
        depart = (p0, t0)
        pere = {depart: None}
        tas = [(t0 + dist.get(p0, K), t0, 0, p0)]
        num = 0
        meilleur_fin, meilleur_h = depart, dist.get(p0, K)
        while tas:
            f, t, _, p = heapq.heappop(tas)
            if p == "FIN":
                return self.reconstruire(pere, (g, t), t0), f
            if p == g:
                # arriver au pas t : coût t, plus ce que l'arrivée coûte aux autres
                num += 1
                heapq.heappush(tas, (t + self.prix(d, t), t, num, "FIN"))
                continue
            h = dist.get(p, K)
            if h < meilleur_h or (h == meilleur_h and t > meilleur_fin[1]):
                meilleur_fin, meilleur_h = (p, t), h
            if t == LIMITE:
                continue
            suivants = [p] + list(R.succ[p])
            for q in suivants:
                s = (q, t + 1)
                if s in pere or q in B[t + 1]:
                    continue
                if q == g and g in apres[t + 1]:
                    continue                   # arrivé, il y resterait : but réservé plus tard
                pere[s] = (p, t)
                num += 1
                heapq.heappush(tas, (t + 1 + dist.get(q, K), t + 1, num, q))
        # pas d'arrivée possible avant la limite : finir au plus près, et y rester
        p, t = meilleur_fin
        plan = self.reconstruire(pere, meilleur_fin, t0)
        # rester sur le dernier point jusqu'à la limite doit être libre
        if any(p in B[u] for u in range(t, LIMITE + 1)):
            plan = self.reconstruire(pere, self.rester_possible(pere, B, t0), t0)
        if plan is None:
            return None
        return plan, self.critique(d, self.plan[d][:t0] + plan)

    def rester_possible(self, pere, B, t0):
        """Un état atteint d'où l'on peut rester jusqu'à la limite ; le plus tardif."""
        for (p, t) in sorted(pere, key=lambda s: -s[1]):
            if all(p not in B[u] for u in range(t, LIMITE + 1)):
                return (p, t)
        return None

    @staticmethod
    def reconstruire(pere, fin, t0):
        if fin is None:
            return None
        chemin, s = [], fin
        while s is not None:
            chemin.append(s[0])
            s = pere[s]
        return chemin[::-1]

    def poser(self, d, t0, chemin):
        self.plan[d] = self.plan[d][:t0] + chemin
        self.version += 1

    # --- un pas --------------------------------------------------------------------------
    def decide(self, pos):
        n, t = self.n, self.t
        if self.plan is None:
            # au départ, chacun reste sur place (compatible : départs sans conflit), puis
            # planifie à son tour, en évitant les réservations des autres (`inserer`)
            self.plan = [[pos[d]] for d in range(n)]
            dist0 = {d: self.R.dist_vers(self.but[d]).get(pos[d], K) for d in range(n)}
            signe = -1 if ORDRE0 == "loin" else 1
            # en mode local, pas de première planification à tour de rôle sur la table
            # réelle : chacun part de « rester », et décide sur sa vue (decide_local)
            ordres = [sorted(range(n), key=lambda d: (signe * dist0[d], d))]
            if ORDRES0 > 1:
                ordres.append(sorted(range(n), key=lambda d: (-signe * dist0[d], d)))
                import random as _r
                g = _r.Random(n)
                while len(ordres) < ORDRES0:
                    o = list(range(n)); g.shuffle(o); ordres.append(o)
            meilleur = None
            for ordre in ([] if self.locale else ordres):
                self.plan = [[pos[d]] for d in range(n)]
                for d in ordre:
                    r = self.planifier(d, 0, pos[d])
                    if r and r[0]:
                        self.poser(d, 0, r[0])
                c = sum(self.cout(d) for d in range(n))
                if meilleur is None or c < meilleur[0]:
                    meilleur = (c, [list(p) for p in self.plan])
            if meilleur:
                self.plan = meilleur[1]
        if self.locale:
            return self.decide_local(pos)
        # 1. améliorer son plan, en respectant tous les autres (`inserer`, `garder_plan`)
        for d in range(n):
            if pos[d] == ("n", self.but[d]):
                continue
            r = self.planifier(d, t, pos[d])
            if r and r[0] and r[1] < self.critique(d):
                self.poser(d, t, r[0])
        # 2. demander aux autres de céder, par criticité (ce que les autres lui font perdre)
        seul = {}
        for d in range(n):
            if pos[d] != ("n", self.but[d]):
                seul[d] = t + self.R.dist_vers(self.but[d]).get(pos[d], K)
        # on recommence tant qu'un échange a eu lieu ; avec le prix des arrivées, le coût total
        # du groupe baisse mais pas forcément celui de tous : on borne à n tours (calcul)
        tours = 0
        while CEDER and tours < n:
            tours += 1
            avant = self.echanges
            crit = {d: self.cout(d) - min(seul[d], LIMITE) for d in seul}
            for d in sorted(crit, key=lambda d: (-crit[d], d)):
                if crit[d] <= 0 or self.tente.get(d) == self.version:
                    continue
                self.tente[d] = self.version
                self.ceder(d, t, pos)
            if self.echanges == avant or not POINT_FIXE:
                break
        # 3. au premier pas, l'arbre de priorités cherche mieux que la négociation
        if ARBRE and t == 0:
            sol = self.arbre(pos, 0, sum(self.cout(d) for d in range(n)))
            if sol is not None:
                self.plan = sol
                self.version += 1
        y = [self.ou(d, t + 1) for d in range(n)]
        self.t += 1
        return y, y, {d for d in range(n) if y[d] != pos[d]}, None

    # --- arbre de priorités (de type PBS) ---------------------------------------------------
    def arbre(self, pos, t, borne=None):
        """Arbre de priorités. Chaque nœud porte des priorités partielles (« a passe avant b »)
        et un plan par drone, calculé en évitant seulement les réservations des drones plus
        prioritaires. Au premier conflit entre a et b, deux branches : a avant b, ou b avant a ;
        on replanifie le moins prioritaire et ceux qui passent après lui. Chaque branche est un
        `par_rang` (D17) ; une feuille sans conflit est un ensemble de plans compatibles.
        Profondeur d'abord, la branche la moins coûteuse d'abord, ARBRE nœuds au plus. Ajouter
        une priorité ne fait que monter les coûts : une branche qui coûte déjà au moins la
        meilleure solution connue (ou `borne`) est abandonnée. C'est la criticité « coût de
        céder », calculée en essayant les deux réponses. Renvoie la meilleure solution sous
        `borne`, ou None."""
        n = self.n
        sauve = self.plan
        fixes = {e for e in range(n) if pos[e] == ("n", self.but[e])}

        def dessus(prio, a):
            vus, pile = set(), list(prio.get(a, ()))
            while pile:
                x = pile.pop()
                if x not in vus:
                    vus.add(x)
                    pile.extend(prio.get(x, ()))
            return vus

        def planifier_sous(plans, prio, a):
            self.plan = plans
            haut = dessus(prio, a) | fixes
            r = self.planifier(a, t, pos[a], set(range(n)) - haut - {a})
            return None if not r or not r[0] else plans[a][:t] + r[0]

        def premier_conflit(plans):
            self.plan = plans
            for u in range(t, LIMITE + 1):
                q = [self.ou(e, u) for e in range(n)]
                for a in range(n):
                    for b in range(a + 1, n):
                        if q[b] in self.R.conf[q[a]]:
                            return a, b
            return None

        racine = [list(p) for p in sauve]
        for a in range(n):
            if a not in fixes:
                p = planifier_sous(racine, {}, a)
                if p is None:
                    self.plan = sauve
                    return None
                racine[a] = p
        def total(pl):
            return sum(self.cout(e, pl[e]) for e in range(n))
        meilleur = borne if borne is not None else float("inf")
        pile, noeuds, sol = [({}, racine)], 0, None
        while pile and noeuds < ARBRE:
            prio, plans = pile.pop()
            if total(plans) >= meilleur:
                continue
            noeuds += 1
            c = premier_conflit(plans)
            if c is None:
                sol, meilleur = plans, total(plans)
                continue
            enfants = []
            for haut, bas in (c, c[::-1]):
                if bas in fixes or bas in dessus(prio, haut):
                    continue
                p2 = {k: set(v) for k, v in prio.items()}
                p2.setdefault(bas, set()).add(haut)
                a_refaire = [x for x in range(n) if x == bas or bas in dessus(p2, x)]
                a_refaire.sort(key=lambda x: len(dessus(p2, x)))
                pl = [list(p) for p in plans]
                ok = True
                for x in a_refaire:
                    p = planifier_sous(pl, p2, x)
                    if p is None:
                        ok = False
                        break
                    pl[x] = p
                if ok and total(pl) < meilleur:
                    enfants.append((total(pl), p2, pl))
            for cout, p2, pl in sorted(enfants, key=lambda e: -e[0]):
                pile.append((p2, pl))
        self.noeuds_arbre = noeuds
        self.plan = sauve
        return sol

    def decide_local(self, pos):
        """D18. Chaque drone décide sur une vue des réservations vieille de RETARD pas (les
        siennes sont à jour), comme s'ils décidaient tous en même temps. Ses changements (son
        plan, et ceux du groupe qui cède) sont ensuite validés contre la table réelle, comme le
        protocole « écrire puis lire » : refusés s'ils sont en conflit avec une réservation
        d'un autre ; il garde alors son plan (`garder_plan`)."""
        n, t = self.n, self.t
        self.hist.append([list(p) for p in self.plan])
        vue = self.hist[max(0, t - RETARD)]
        reel = self.plan
        seul = {d: t + self.R.dist_vers(self.but[d]).get(pos[d], K)
                for d in range(n) if pos[d] != ("n", self.but[d])}
        crit = {d: self.cout(d) - min(seul[d], LIMITE) for d in seul}
        age = max(0, t - RETARD)
        for d in sorted(seul, key=lambda d: (-crit[d], d)):
            appris = self.appris.setdefault(d, {})
            for _ in range(ESSAIS):
                travail = [list(p) for p in vue]
                for e, (s, p) in list(appris.items()):
                    if s > age:
                        travail[e] = list(p)       # plus récent que la vue
                    else:
                        del appris[e]
                travail[d] = list(reel[d])
                depart = [list(p) for p in travail]
                self.plan = travail
                r = self.planifier(d, t, pos[d])
                if r and r[0] and r[1] < self.critique(d):
                    self.poser(d, t, r[0])
                if CEDER and self.cout(d) - min(seul[d], LIMITE) > 0 \
                        and self.tente.get(d) != self.version:
                    self.ceder(d, t, pos)
                changes = {e: self.plan[e] for e in range(n) if self.plan[e] != depart[e]}
                self.plan = reel
                if not changes:
                    break
                gene = self.valider(changes, t, pos)
                if not gene:
                    break
                for e in gene:                     # le refus apprend ces réservations
                    appris[e] = (t, list(reel[e]))
            self.tente[d] = self.version
        y = [self.ou(d, t + 1) for d in range(n)]
        self.t += 1
        return y, y, {d for d in range(n) if y[d] != pos[d]}, None

    def valider(self, changes, t, pos):
        """Validation contre la table réelle : chaque nouveau plan part de la position réelle
        et n'est en conflit avec aucune réservation d'un drone hors du changement."""
        R = self.R
        for e, p in changes.items():
            if (p[t] if t < len(p) else p[-1]) != pos[e]:
                self.refus += 1
                return {e}
        avant = {e: self.plan[e] for e in changes}
        for e, p in changes.items():
            self.plan[e] = p
        autres = [f for f in range(self.n) if f not in changes]
        gene = set()
        for u in range(t, LIMITE + 1):
            for e in changes:
                q = self.ou(e, u)
                gene |= {f for f in autres if self.ou(f, u) in R.conf[q]}
        if gene or not self.compatibles(t):
            for e2, p2 in avant.items():
                self.plan[e2] = p2
            self.refus += 1
            return gene or set(changes)
        self.version += 1
        return set()

    def ceder(self, d, t, pos):
        """d calcule son meilleur plan en ignorant les autres drones non arrivés ; ceux qu'il
        gêne replanifient autour de lui, les plus critiques d'abord. Retenu si le coût total
        baisse ; sinon tout reste en l'état (`garder_plan`)."""
        n = self.n
        arrives = {e for e in range(n) if pos[e] == ("n", self.but[e])}
        ignores = set(range(n)) - arrives - {d}
        r = self.planifier(d, t, pos[d], ignores)
        if not r or not r[0] or r[1] >= self.critique(d):
            return
        nouveau = self.plan[d][:t] + r[0]
        gene = [e for e in ignores
                if any(self.ou(e, u) in self.R.conf[nouveau[u] if u < len(nouveau) else nouveau[-1]]
                       for u in range(t, LIMITE + 1))]
        avant = {e: list(self.plan[e]) for e in gene + [d]}
        cout_avant = sum(self.critique(e) for e in gene + [d])
        if GROUPE:
            self.negocier(d, gene, t, pos, avant, cout_avant)
            return
        # les gêneurs cèdent : leur plan devient « rester » le temps de replanifier
        self.plan[d] = nouveau
        for e in gene:
            self.plan[e] = self.plan[e][:t] + [pos[e]]
        ok = True
        for e in sorted(gene, key=lambda e: (-(self.cout(e, avant[e])), e)):
            r2 = self.planifier(e, t, pos[e])
            if not r2 or not r2[0]:
                ok = False
                break
            self.plan[e] = self.plan[e][:t] + r2[0]
        if ok and self.compatibles(t) and sum(self.critique(e) for e in gene + [d]) < cout_avant:
            self.version += 1
            self.echanges += 1
            return
        for e, p in avant.items():
            self.plan[e] = p

    def negocier(self, d, gene, t, pos, avant, cout_avant):
        """Négociation de groupe : le groupe G = d et ceux qu'il gêne replanifie ensemble, dans
        plusieurs ordres. Dans un ordre, chacun planifie en évitant les réservations des autres,
        sauf celles des membres qui viennent après lui (ils replanifieront autour). Chaque ordre
        est un `par_rang` ; on retient l'ordre de moindre coût total, s'il baisse."""
        G = [d] + list(gene)
        par_cout = sorted(gene, key=lambda e: (-self.cout(e, avant[e]), e))
        ordres = [
            [d] + par_cout,                                         # d passe d'abord
            par_cout + [d],                                         # d passe en dernier
            sorted(G, key=lambda e: (-self.cout(e, avant[e]), e)),  # le plus en retard d'abord
            sorted(G, key=lambda e: (self.cout(e, avant[e]), e)),   # le plus avancé d'abord
        ]
        meilleur, plans_meilleurs = cout_avant, None
        vus = set()
        for ordre in ordres:
            if tuple(ordre) in vus:
                continue
            vus.add(tuple(ordre))
            for e in G:
                self.plan[e] = avant[e][:t] + [pos[e]]
            ok = True
            for i, m in enumerate(ordre):
                r = self.planifier(m, t, pos[m], set(ordre[i + 1:]))
                if not r or not r[0]:
                    ok = False
                    break
                self.plan[m] = self.plan[m][:t] + r[0]
            if ok and self.compatibles(t):
                c = sum(self.critique(e) for e in G)
                if c < meilleur:
                    meilleur, plans_meilleurs = c, {e: list(self.plan[e]) for e in G}
        for e in G:
            self.plan[e] = (plans_meilleurs or avant)[e]
        if plans_meilleurs is not None:
            self.version += 1
            self.echanges += 1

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


class TemporelleLocale(Temporelle):
    """La table répartie (D18), avec la configuration par défaut (RETARD, ESSAIS)."""
    def __init__(self, R, but):
        super().__init__(R, but)
        self.locale = True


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
