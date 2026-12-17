"""Écart à l'optimum de la politique temporelle, sur les problèmes d'étude.

Pour chaque problème : les plans de la politique au premier pas (`Temporelle.decide`), puis la
recherche par conflits de la réparation (`Temporelle.reparer`), appliquée au groupe de tous les
drones, avec ces plans pour première solution et un grand budget. La recherche va du moins
coûteux au plus coûteux : le moindre coût des branches encore ouvertes est une **borne
inférieure** de l'optimum. Si elle atteint le coût de la politique, la politique est prouvée
optimale sur ce problème.

Le tout dans le modèle des plans (D17) : le coût d'un drone est son pas d'arrivée, ou 100. Les
problèmes sont ceux d'`essai.py` (même graine, même ordre de tirage).

    venv/bin/python optimum.py 30 2000 [cartes...]

Sortie : resultats/optimum-<graine>.json.
"""
import json
import os
import random
import sys
import time

import temporelle
from cartes import CARTES, ICI
from problem.generator import EVAL_SPEC, _sample_problem
from reseau import Reseau

if __name__ == "__main__":
    par = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    graine = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    voulues = set(sys.argv[3:]) or {"map_3x3"}
    budget_politique = temporelle.NOEUDS
    budget_optimum = int(os.environ.get("NOEUDS_OPT", "20000"))
    # branche par zone de conflit, conflits inévitables dans la borne, couloirs (voir `reparer`)
    BORNE_FORTE = os.environ.get("BORNE_FORTE", "1") == "1"
    rng = random.Random(graine)
    bilan = {}
    for carte in CARTES:
        R = Reseau(carte)
        for (c, n, _) in EVAL_SPEC:
            if c != carte:
                continue
            problemes = [_sample_problem(R.G, n, rng) for _ in range(par)]
            if carte not in voulues:
                continue
            if os.environ.get("DRONES") and str(n) not in os.environ["DRONES"].split(","):
                continue
            t0 = time.time()
            lignes = []
            for depart, but in problemes:
                pos = [("n", s) for s in depart]
                temporelle.NOEUDS = budget_politique
                temporelle.ZONE = temporelle.CARDINAL = False
                temporelle.COULOIR = os.environ.get("COULOIR", "0") == "1"
                A = temporelle.Temporelle(R, but)
                A.decide(pos)
                politique = sum(A.cout(d) for d in range(n))
                temporelle.NOEUDS = budget_optimum
                temporelle.ZONE = temporelle.CARDINAL = temporelle.COULOIR = BORNE_FORTE
                O = temporelle.Temporelle(R, but)
                O.plan = [[p] for p in pos]
                r = O.reparer(set(range(n)), 0, pos, (politique, {d: A.plan[d] for d in range(n)}))
                lignes.append({"politique": politique, "meilleur": r[0], "borne": O.borne})
            cle = f"{carte} {n}"
            moy = lambda k: round(sum(x[k] for x in lignes) / par, 1)
            bilan[cle] = {"problemes": par, "politique": moy("politique"),
                          "meilleur_trouve": moy("meilleur"), "borne_inferieure": moy("borne"),
                          "prouves_optimaux": sum(x["politique"] == x["borne"] for x in lignes),
                          "secondes_par_probleme": round((time.time() - t0) / par, 1),
                          "detail": lignes}
            print(cle, {k: v for k, v in bilan[cle].items() if k != "detail"}, flush=True)
    # les configurations calculées remplacent les leurs, les autres sont gardées
    suffixe = ("" if BORNE_FORTE else "-simple") + os.environ.get("SUFFIXE", "")
    sortie = os.path.join(ICI, "resultats", f"optimum-{graine}{suffixe}.json")
    tout = json.load(open(sortie)) if os.path.exists(sortie) else {}
    tout.update(bilan)
    with open(sortie, "w") as f:
        json.dump(tout, f, indent=1, ensure_ascii=False)
