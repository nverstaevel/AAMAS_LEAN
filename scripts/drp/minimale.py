"""Politique minimale : la théorie de `AMAS/Drones.lean`, et rien d'autre.

Deux parties bien séparées.

**Contraintes** (`admissible`) : un pas n'est joué que s'il est admissible au sens de D14
(`PasAdmissible`). Chaque contrainte est un théorème :
  * permise : un drone arrivé ne bouge plus, un drone fait un pas ou attend (D3) ;
  * valide : aucun drone qui bouge ne vise un point en conflit avec le point visé par un autre,
    ni avec la position d'un drone qui reste (D6, donc aucune collision) ;
  * sans piège : depuis sa position comme depuis son nouveau point, chaque drone de `V` atteint
    son but en évitant les buts des engagés et des arrivés (D11, `pas_admissible`) ;
  * ne condamne personne : aucun drone de `V` ne devient condamné (D13), pour le groupe de sa
    chaîne de gêne.
Attendre est toujours admissible (`attendre_admissible`) : la politique est toujours définie.

**Choix** (`decide`), par criticité, parmi les pas admissibles. Ils ne touchent à aucune
garantie (D14) :
  * criticité = rang dans l'ordre sûr (D10) ; le servi est le plus critique de `V` ;
  * le servi avance d'un point sur un plus court chemin, en poussant ceux qui le gênent (D8) ;
  * sinon, le drone le plus proche du servi dans sa chaîne de gêne fait un pas libre (D12) ;
  * puis chacun des autres, du plus critique au moins critique, fait un pas sur un plus court
    chemin si le pas reste admissible.

Hors théorie : `V` exclut les drones perdus (qui ne peuvent plus arriver avant la limite de 100
pas, D9 restreint) ; la profondeur des poussées et la taille des groupes de D13 sont bornées
(une borne atteinte ne refuse rien de plus, attendre restant admissible).
"""
import heapq
import itertools

from pousse import Pousse, K

PROFONDEUR = 8      # longueur maximale d'une chaîne de poussée
FEUILLES = 40       # poussées complètes essayées au plus, par pas du servi
MEMBRES = 2         # drones mobiles par groupe de D13 (le drone et un gêneur)
ETATS = 400         # configurations explorées au plus par test de D13


class Minimale:
    def __init__(self, R, but):
        self.R = R
        self.but = list(but)
        self.n = len(but)
        self.aide = Pousse(R, but)      # distances, ordre sûr, perdus (calculs, pas des règles)
        self.t = 0
        self.servi = None
        self._condamne = {}

    # --- outils --------------------------------------------------------------------------
    def arrive(self, pos, d):
        return pos[d] == ("n", self.but[d])

    def engage(self, pos, d):
        return self.aide.engage(pos, d)

    def dist_libre(self, pos, d):
        """Distances au but de d en évitant les buts occupés (D5)."""
        g = self.but[d]
        occ = frozenset(self.but[e] for e in range(self.n)
                        if e != d and self.arrive(pos, e) and self.but[e] != g)
        return self.aide.dist(g, occ)

    def pas_courts(self, pos, d):
        dist = self.dist_libre(pos, d)
        r = min((1 + dist[s] for s in self.R.succ[pos[d]] if s in dist), default=K)
        return sorted((s for s in self.R.succ[pos[d]] if dist.get(s) == r - 1), key=str)

    # --- contraintes (D14) ---------------------------------------------------------------
    def gene(self, y, d):
        """Groupe de D13 pour d dans l'état y : d et les premiers drones de sa chaîne de gêne
        (`Gene`), au plus MEMBRES drones mobiles ; les drones arrivés y sont des obstacles."""
        R, groupe, file = self.R, [d], [d]
        while file and len(groupe) < MEMBRES:
            a = file.pop(0)
            if self.arrive(y, a):
                continue
            for q in R.succ[y[a]]:
                for e in range(self.n):
                    if e not in groupe and not self.arrive(y, e) and y[e] in R.conf[q] \
                            and len(groupe) < MEMBRES:
                        groupe.append(e)
                        file.append(e)
        return tuple(groupe)

    def condamne(self, y, d, groupe=None):
        """`Condamne` (D13) : aucune configuration joignable par le groupe, ses membres
        bougeant entre eux sans conflit (`PasDans`), ne met d sur son but. Exploration au
        plus ETATS configurations, d'abord celles où d est le plus près de son but ; si la
        borne est atteinte, d n'est pas déclaré condamné."""
        if self.arrive(y, d):
            return False
        groupe = tuple(groupe) if groupe is not None else self.gene(y, d)
        fixes = [y[e] for e in range(self.n) if self.arrive(y, e)]
        cle = (tuple(y[e] for e in groupe), groupe, tuple(fixes))
        if cle in self._condamne:
            return self._condamne[cle]
        R, but = self.R, [("n", self.but[e]) for e in groupe]
        dist = self.dist_libre(y, d)
        depart = tuple(y[e] for e in groupe)
        vus = {depart}
        tas = [(dist.get(depart[0], K), 0, depart)]
        compte = itertools.count(1)
        res = True
        while tas:
            _, _, c = heapq.heappop(tas)
            if c[0] == but[0]:
                res = False
                break
            if len(vus) > ETATS:
                res = False
                break
            choix = [[c[i]] + ([] if c[i] == but[i] else list(R.succ[c[i]])) for i in range(len(c))]
            for c2 in itertools.product(*choix):
                if c2 in vus:
                    continue
                ok = True
                for i in range(len(c2)):
                    if c2[i] != c[i]:
                        # PasDans : le point visé n'est en conflit ni avec la nouvelle position
                        # d'un autre membre, ni avec un drone arrivé
                        if any(j != i and c2[j] in R.conf[c2[i]] for j in range(len(c2))) or \
                                any(f in R.conf[c2[i]] for f in fixes):
                            ok = False
                            break
                if ok:
                    vus.add(c2)
                    heapq.heappush(tas, (dist.get(c2[0], K), next(compte), c2))
        self._condamne[cle] = res
        return res

    def admissible(self, pos, fixe):
        """`PasAdmissible` (D14) pour le pas où les drones de `fixe` vont au point indiqué."""
        R, n = self.R, self.n
        y = [fixe.get(d, pos[d]) for d in range(n)]
        for d, s in fixe.items():
            if s == pos[d]:
                continue
            # permise (D3)
            if self.arrive(pos, d) or s not in R.succ[pos[d]]:
                return False
            # valide (D6)
            if any(e != d and y[e] in R.conf[s] for e in range(n)):
                return False
        # sans piège (D11) : buts à éviter = engagés ou arrivés, avant ou après le pas
        # (contient les arrivants : `arrivants`)
        A = {a for a in range(n) if self.engage(pos, a) or self.engage(y, a)}
        for d in self.V:
            g = self.but[d]
            bloque = frozenset(self.but[a] for a in A if a != d and self.but[a] != g)
            for p in {pos[d], y[d]}:
                if p != ("n", g) and not self.aide.accessible(p, g, bloque):
                    return False
        # ne condamne personne de nouveau (D13), pour les drones dont le groupe contient un
        # drone qui bouge
        bougent = {d for d in fixe if fixe[d] != pos[d]}
        for d in self.V:
            if not (bougent & (set(self.gene(y, d)) | set(self.gene(pos, d)))):
                continue
            if self.condamne(y, d) and not self.condamne(pos, d):
                return False
        return True

    # --- choix (par criticité) -----------------------------------------------------------
    def pousser(self, pos, fixe, prof, essais):
        """Poussée (D8) : écarter de proche en proche les drones en conflit avec un point
        fixé. Renvoie un `fixe` admissible, ou None."""
        R = self.R
        gene = [e for e in range(self.n) if e not in fixe
                and any(pos[e] in R.conf[q] for q in fixe.values())]
        if not gene:
            essais[0] -= 1
            return dict(fixe) if self.admissible(pos, fixe) else None
        if prof == 0 or essais[0] <= 0:
            return None
        e = gene[0]
        if self.arrive(pos, e):
            return None
        dist = self.dist_libre(pos, e)
        for m in sorted(R.succ[pos[e]], key=lambda m: (dist.get(m, K), str(m))):
            if any(m in R.conf[q] for q in fixe.values()):
                continue
            fixe[e] = m
            r = self.pousser(pos, fixe, prof - 1, essais)
            del fixe[e]
            if r is not None:
                return r
        return None

    def degager(self, pos):
        """D12 : le drone le plus proche du servi dans sa chaîne de gêne qui a un pas libre
        (`degager`) le fait seul (`seul_avance`), si le pas est admissible."""
        R, p = self.R, self.servi
        prof, file = {p: 0}, [p]
        while file:
            d = file.pop(0)
            if self.arrive(pos, d):
                continue
            for q in R.succ[pos[d]]:
                for e in range(self.n):
                    if e != d and e not in prof and pos[e] in R.conf[q]:
                        prof[e] = prof[d] + 1
                        file.append(e)
        for d in sorted(prof, key=lambda d: (prof[d], d)):
            if self.arrive(pos, d):
                continue
            dist = self.dist_libre(pos, d)
            for q in sorted(R.succ[pos[d]], key=lambda q: (dist.get(q, K), str(q))):
                if any(e != d and pos[e] in R.conf[q] for e in range(self.n)):
                    continue
                if self.admissible(pos, {d: q}):
                    return {d: q}
        return None

    def decide(self, pos):
        n = self.n
        self.aide.t = self.t
        rang, perdus = self.aide.rangs(pos)
        self.V = [d for d in range(n) if not self.arrive(pos, d) and d not in perdus]
        vivants = sorted(self.V, key=lambda d: rang[d])
        self.servi = vivants[0] if vivants else None
        fixe, servi_ok = {}, None
        if self.servi is not None:
            p = self.servi
            servi_ok = False
            essais = [FEUILLES]
            for s in self.pas_courts(pos, p):
                f = self.pousser(pos, {p: s}, PROFONDEUR, essais)
                if f is not None:
                    fixe, servi_ok = f, True
                    break
            if not servi_ok:
                f = self.degager(pos)
                if f is not None:
                    fixe, servi_ok = f, "degage"
        # les autres, du plus critique au moins critique (les perdus en dernier)
        for d in sorted(range(n), key=lambda d: rang[d]):
            if d in fixe or self.arrive(pos, d):
                continue
            for s in self.pas_courts(pos, d):
                if any(s in self.R.conf[q] for q in fixe.values()):
                    continue
                if any(e != d and e not in fixe and pos[e] in self.R.conf[s] for e in range(n)):
                    continue
                fixe[d] = s
                if self.admissible(pos, fixe):
                    break
                del fixe[d]
        prop = [fixe.get(d, pos[d]) for d in range(n)]
        B = {d for d in fixe if fixe[d] != pos[d]}
        y = list(prop)
        self.t += 1
        return y, prop, B, servi_ok


def verifie(R, A, pos, prop, B, y, servi_ok):
    """Vérifie sur l'état réel que le pas joué est admissible (D14), et compte les pas où le
    servi n'a pas avancé."""
    ecarts = []
    fixe = {d: y[d] for d in B}
    if not A.admissible(pos, fixe):
        ecarts.append("D14:non_admissible")
    n = len(pos)
    for d in range(n):
        for e in range(d + 1, n):
            if y[e] in R.conf[y[d]]:
                ecarts.append("conflit")
    if A.servi is not None and servi_ok == "degage":
        ecarts.append("D12:degage")
    elif A.servi is not None and not servi_ok:
        ecarts.append("servi_immobile")
    return ecarts
