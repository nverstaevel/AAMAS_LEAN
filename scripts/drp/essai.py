"""Essai de l'AMAS par criticité dans l'environnement officiel (graines d'étude, pas de mesure).

    venv/bin/python essai.py [problèmes par configuration] [graine]

Le coût d'un épisode se calcule comme dans `calculate_cost.py` : pas d'arrivée de chaque
drone, ou 100. On vérifie à chaque pas :
  - la fidélité du modèle (positions réelles = positions prévues) ;
  - les conditions de `Drones.lean` (`politique.verifie`) ;
  - l'absence de collision signalée par l'environnement.
"""
import json
import os
import random
import sys
import time
from collections import Counter

from cartes import CARTES, DrpEnv, ICI, VITESSE, silence
import politique
import pousse

POLITIQUE = os.environ.get("POLITIQUE", "pousse")   # pousse (D8) ou criticite (D7)
class Reservation:
    """Référence : chacun suit un plus court chemin, règle de réservation de D1, sans criticité."""
    def __init__(self, R, but):
        import random as _r
        self.R, self.but, self.n = R, list(but), len(but)
        self.rang = list(range(self.n))
        _r.Random(0).shuffle(self.rang)

    def decide(self, pos):
        import reseau
        prop = []
        for i in range(self.n):
            if pos[i] == ("n", self.but[i]):
                prop.append(pos[i])
                continue
            dv = self.R.dist_vers(self.but[i])
            prop.append(min(self.R.succ[pos[i]], key=lambda q: dv.get(q, 10 ** 9)))
        y = reseau.deplacer(self.R, pos, prop, self.rang)
        return y, prop, {i for i in range(self.n) if y[i] != pos[i]}, None


def verifie_reservation(R, A, pos, prop, B, y, _):
    return [] if all(y[e] not in R.conf[y[d]] for d in range(len(y)) for e in range(d + 1, len(y))) else ["conflit"]


if POLITIQUE == "pousse":
    Amas, verifie = pousse.Pousse, pousse.verifie
elif POLITIQUE == "minimale":
    import minimale
    Amas, verifie = minimale.Minimale, minimale.verifie
elif POLITIQUE == "locale":
    import localite as _l
    Amas, verifie = _l.Locale, _l.verifie
elif POLITIQUE == "temporelle":
    import temporelle as _t
    Amas, verifie = _t.Temporelle, _t.verifie
elif POLITIQUE == "reservation":
    Amas, verifie = Reservation, verifie_reservation
else:
    Amas, verifie = politique.Amas, politique.verifie
from problem.generator import EVAL_SPEC, _sample_problem
from reseau import Reseau


def episode(R, depart, but):
    n = len(depart)
    with silence():
        env = DrpEnv(agent_num=n, speed=VITESSE, start_ori_array=list(depart), goal_array=list(but),
                     visu_delay=0, state_repre_flag="onehot_fov", time_limit=100,
                     collision="terminated", map_name=R.carte)
        env.reset()
    A = Amas(R, but)
    goal_step = [None] * n
    ecarts, infideles, collision, immobiles = Counter(), 0, False, 0
    while True:
        pos = [R.point_de(env, i) for i in range(n)]
        y, prop, B, info_pas = A.decide(pos)
        for e in verifie(R, A, pos, prop, B, y, info_pas):
            ecarts[e] += 1
        immobiles = immobiles + 1 if not B else 0
        actions = [R.action(pos[i], y[i]) for i in range(n)]
        with silence():
            _, reward, done, info = env.step(actions)
        for i in range(n):
            if reward[i] == 100:
                goal_step[i] = info["step"]
            elif reward[i] == -50 and goal_step[i] is None:
                goal_step[i] = 100
        if info["collision"]:
            collision = True
            break
        if [R.point_de(env, i) for i in range(n)] != y:
            infideles += 1
        if all(done):
            break
    cout = [100 if g is None else g for g in goal_step]
    return {"cout": sum(cout), "arrives": sum(g is not None and g < 100 for g in goal_step),
            "drones": n, "collision": collision, "infideles": infideles, "ecarts": ecarts,
            "bloque_a_la_fin": immobiles > 0 and not all(g is not None for g in goal_step)}


if __name__ == "__main__":
    par = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    graine = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    rng = random.Random(graine)
    bilan = {}
    for carte in CARTES:
        R = Reseau(carte)
        for (c, n, _) in EVAL_SPEC:
            if c != carte:
                continue
            t0 = time.time()
            res = [episode(R, *_sample_problem(R.G, n, rng)) for _ in range(par)]
            ec = sum((r["ecarts"] for r in res), Counter())
            cle = f"{carte} {n}"
            bilan[cle] = {
                "problemes": par,
                "cout_moyen": round(sum(r["cout"] for r in res) / par, 1),
                "part_des_drones_arrives": round(sum(r["arrives"] for r in res) / sum(r["drones"] for r in res), 3),
                "collisions": sum(r["collision"] for r in res),
                "pas_infideles": sum(r["infideles"] for r in res),
                "ecarts_aux_theoremes": dict(ec),
                "bloques_a_la_fin": sum(r["bloque_a_la_fin"] for r in res),
                "secondes_par_episode": round((time.time() - t0) / par, 2),
            }
            print(cle, bilan[cle], flush=True)
    with open(os.path.join(ICI, "resultats", f"essai-{POLITIQUE}-{graine}.json"), "w") as f:
        json.dump(bilan, f, indent=1, ensure_ascii=False)
