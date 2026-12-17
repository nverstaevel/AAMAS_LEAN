"""Exporte pour la page : les trois cartes (points, pas, conflits) et, pour vérifier le moteur
JavaScript, les problèmes d'étude (graine 2000) avec le coût de la politique Python.

    venv/bin/python page/export.py            # cartes seulement
    venv/bin/python page/export.py etude      # et les épisodes de référence (long)
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cartes import CARTES
from problem.generator import EVAL_SPEC, _sample_problem
from reseau import Reseau
import temporelle

ICI = os.path.dirname(os.path.abspath(__file__))


def carte_js(R):
    idx = {p: i for i, p in enumerate(R.points)}
    noeuds = sorted(R.G.nodes())
    return {
        "noeuds": [[round(c, 3) for c in R.pos[n]] for n in noeuds],
        "aretes": [[u, v] for u, v in R.G.edges()],
        "points": [[round(c, 3) for c in R.coord[p]] for p in R.points],
        "noeud_de": [p[1] if p[0] == "n" else -1 for p in R.points],
        "arete_de": [[p[1], p[2]] if p[0] == "e" else None for p in R.points],
        "point_du_noeud": {str(n): idx[("n", n)] for n in noeuds},
        "succ": [[idx[q] for q in R.succ[p]] for p in R.points],
        "conf": [sorted(idx[q] for q in R.conf[p]) for p in R.points],
        "drones": [n for (c, n, _) in EVAL_SPEC if c == R.carte],
    }


def episode_modele(R, dep, but):
    """L'épisode dans le modèle (fidèle à l'environnement, cf. essai.py) : décider, avancer."""
    A = temporelle.Temporelle(R, but)
    pos = [("n", s) for s in dep]
    for t in range(100):
        if all(pos[d] == ("n", but[d]) for d in range(len(but))):
            break
        y, _, _, _ = A.decide(pos)
        pos = y
    return [A.cout(d) for d in range(len(but))]


if __name__ == "__main__":
    Rs = {c: Reseau(c) for c in CARTES}
    with open(os.path.join(ICI, "cartes.js"), "w") as f:
        f.write("const DRP_CARTES = " + json.dumps({c: carte_js(R) for c, R in Rs.items()},
                                                   separators=(",", ":")) + ";\n")
    print("cartes.js", os.path.getsize(os.path.join(ICI, "cartes.js")) // 1024, "Ko")
    if sys.argv[1:] == ["etude"]:
        rng = random.Random(2000)
        sortie = {}
        for c in CARTES:
            R = Rs[c]
            for (cc, n, _) in EVAL_SPEC:
                if cc != c:
                    continue
                lignes = []
                for _ in range(30):
                    dep, but = _sample_problem(R.G, n, rng)
                    lignes.append({"depart": dep, "but": but, "couts": episode_modele(R, dep, but)})
                sortie[f"{c} {n}"] = lignes
                print(c, n, round(sum(sum(l["couts"]) for l in lignes) / 30, 1), flush=True)
                with open(os.path.join(ICI, "etude-2000.json"), "w") as f:
                    json.dump(sortie, f)
