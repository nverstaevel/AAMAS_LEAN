"""Diagnostic : pourquoi des drones n'arrivent pas (graines d'étude, aucune mesure).

    venv/bin/python diag_non_arrives.py [problèmes par configuration] [graine]

On reprend les plans de la politique temporelle au pas 0 (le modèle est fidèle à
l'environnement). Un drone arrivé reste sur son but. Pour chaque drone d qui n'arrive pas :

  - « buts en conflit » : le but de d est en conflit avec le but d'un autre drone. Les deux ne
    peuvent pas être arrivés ensemble : l'un des deux au moins n'arrive pas, quoi qu'on fasse ;
  - « départ sur un but » : d part dans la zone de conflit du but d'un autre ;
  - « but coupé » : le but d'un autre drone b est sur tous les chemins de d (d ne peut plus
    atteindre son but une fois b arrivé). d devait passer avant l'arrivée de b ;
  - « coupé à plusieurs » : aucun but seul ne coupe d, mais l'ensemble des buts des drones
    arrivés le coupe ;
  - « autre » : rien de structurel ; c'est la recherche (temps, encombrement).

Pour un drone coupé, on estime ce qu'aurait coûté de le faire passer : il suit son plus court
chemin seul, et chaque drone arrivé dont le but touche ce chemin attend, hors de son but, que d
soit passé. Le retard total est comparé au gain (100 − coût seul de d). L'estimation est
optimiste (on ignore où b attend, et les autres drones en route).
"""
import json
import os
import random
import sys
from collections import Counter, deque

from cartes import CARTES, ICI
import temporelle
from problem.generator import EVAL_SPEC, _sample_problem
from reseau import Reseau

CONFIGS = {("map_aoba01", 6), ("map_aoba01", 8), ("map_shibuya", 10), ("map_shibuya", 12),
           ("map_aoba01", 4), ("map_shibuya", 8), ("map_3x3", 4)}


def atteint(R, depart, cible, interdits):
    if depart in interdits or cible in interdits:
        return False
    vus, file = {depart}, deque([depart])
    while file:
        p = file.popleft()
        if p == cible:
            return True
        for q in R.succ[p]:
            if q not in vus and q not in interdits:
                vus.add(q)
                file.append(q)
    return False


def chemin_seul(R, dep, but):
    dv, p, ch = R.dist_vers(but), ("n", dep), [("n", dep)]
    while p != ("n", but):
        p = min(R.succ[p], key=lambda q: dv.get(q, 10 ** 9))
        ch.append(p)
    return ch


def retard_pour_passer(R, d, dep, but, cout, arrives):
    ch = chemin_seul(R, dep[d], but[d])
    retard = {}
    for b in arrives:
        z = R.conf[("n", but[b])]
        ks = [k for k, p in enumerate(ch) if p in z]
        if ks:
            retard[b] = max(0, ks[-1] + 1 - cout[b])
    return retard


def classe(R, d, dep, but, arrives):
    n = len(but)
    gd, sd = ("n", but[d]), ("n", dep[d])
    autres = [b for b in range(n) if b != d]
    if any(gd in R.conf[("n", but[b])] for b in autres):
        return "buts en conflit", None
    if any(sd in R.conf[("n", but[b])] for b in autres):
        return "départ sur un but", None
    for b in autres:
        if not atteint(R, sd, gd, R.conf[("n", but[b])]):
            return "but coupé", b
    zone = set()
    for b in arrives:
        zone |= R.conf[("n", but[b])]
    if not atteint(R, sd, gd, zone):
        return "coupé à plusieurs", None
    return "autre", None


if __name__ == "__main__":
    par = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    graine = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    rng = random.Random(graine)
    bilan = {}
    for carte in CARTES:
        R = Reseau(carte)
        for (c, n, _) in EVAL_SPEC:
            if c != carte:
                continue
            probs = [_sample_problem(R.G, n, rng) for _ in range(par)]
            if (carte, n) not in CONFIGS:
                continue
            causes, cas, perte, bilan_r = Counter(), [], Counter(), Counter()
            for i, (dep, but) in enumerate(probs):
                pos = [("n", s) for s in dep]
                A = temporelle.Temporelle(R, but)
                A.decide(pos)
                cout = [A.cout(d) for d in range(n)]
                arrives = [d for d in range(n) if cout[d] < 100]
                for d in range(n):
                    if cout[d] < 100:
                        continue
                    k, b = classe(R, d, dep, but, arrives)
                    seul = R.dist_vers(but[d]).get(("n", dep[d]), 100)
                    causes[k] += 1
                    perte[k] += 100 - min(seul, 100)
                    c = {"probleme": i, "drone": d, "cause": k, "seul": seul}
                    if k.startswith("coupé") and seul < 100:
                        r = retard_pour_passer(R, d, dep, but, cout, arrives)
                        c["retards"] = {str(x): v for x, v in r.items() if v}
                        c["retard_total"] = sum(r.values())
                        c["gain"] = 100 - seul
                        bilan_r[c["retard_total"] < c["gain"]] += 1
                    if b is not None:
                        # b arrive-t-il, et quand d aurait-il pu passer ?
                        c.update({"coupe_par": b, "arrivee_de_b": cout[b],
                                  "b_seul": R.dist_vers(but[b]).get(("n", dep[b]), 100)})
                    cas.append(c)
            cle = f"{carte} {n}"
            bilan[cle] = {"non_arrives": sum(causes.values()), "causes": dict(causes),
                          "surcout_des_non_arrives": round(sum(perte.values()) / par, 1),
                          "surcout_par_cause": {k: round(v / par, 1) for k, v in perte.items()},
                          "coupes_qui_valaient_le_retard": bilan_r[True],
                          "coupes_ou_sacrifier_est_moins_cher": bilan_r[False],
                          "cas": cas}
            print(cle, {k: v for k, v in bilan[cle].items() if k != "cas"}, flush=True)
    with open(os.path.join(ICI, "resultats", f"non-arrives-{graine}.json"), "w") as f:
        json.dump(bilan, f, indent=1, ensure_ascii=False)
