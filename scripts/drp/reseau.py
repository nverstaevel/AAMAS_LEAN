"""Le réseau de `AMAS/Drones.lean` pour une carte, et sa confrontation à l'environnement.

* `Reseau(carte)` : points, `pas` et `conflit` (distance < 5), comme dans le module Lean.
* `point_de(env, i)` : le point où se trouve le drone `i` dans l'environnement officiel.
* `deplacer(...)` : la règle de réservation (définition `Drones.deplacer`).

`venv/bin/python reseau.py` fait rouler la règle dans l'environnement, chaque drone
proposant le pas suivant d'un plus court chemin (sans criticité, sans ordre des arrivées).
À chaque pas, il vérifie que :
  1. les positions de l'environnement sont celles que prévoit le modèle (fidélité) ;
  2. l'environnement ne signale aucune collision (D1) ;
  3. un drone arrivé ne bouge plus (D3).
Il compte aussi les blocages (aucun drone ne bouge plus et tous ne sont pas arrivés), que
D4 et D5 annoncent quand la sûreté est seule. Ce n'est pas une mesure du coût : les graines
(à partir de 2000) servent à l'étude, jamais à la mesure.
"""
import contextlib
import io
import json
import math
import os
import random
import sys

import networkx as nx

import cartes
from cartes import DrpEnv, silence, trace_arete, SEUIL, VITESSE
from problem.generator import EVAL_SPEC, _sample_problem


class Reseau:
    def __init__(self, carte):
        self.carte = carte
        e = cartes.env_un_drone(carte, 0, 1)
        self.G = e.G
        self.pos = {k: [float(c) for c in v] for k, v in e.pos.items()}
        self.coord = {("n", n): self.pos[n] for n in self.G.nodes()}
        self.trace = {}
        for u, v in self.G.edges():
            for a, b in ((u, v), (v, u)):
                t = trace_arete(carte, a, b)
                self.trace[(a, b)] = t
                for k, p in enumerate(t[:-1]):
                    self.coord[("e", a, b, k)] = p
        self.points = list(self.coord)
        self.conf = {p: {q for q in self.points if math.dist(self.coord[p], self.coord[q]) < SEUIL}
                     for p in self.points}
        # pas : un point -> les points atteignables en un pas (sans compter l'attente)
        self.succ = {}
        for p in self.points:
            if p[0] == "n":
                self.succ[p] = [self.premier(p[1], v) for v in self.G.neighbors(p[1])]
            else:
                _, a, b, k = p
                self.succ[p] = [("n", b) if k + 1 == len(self.trace[(a, b)]) - 1 else ("e", a, b, k + 1)]
        # distance en pas jusqu'à chaque nœud (graphe orienté des points)
        H = nx.DiGraph()
        for p, qs in self.succ.items():
            for q in qs:
                H.add_edge(p, q)
        self.H = H
        self._dist = {}

    def premier(self, a, b):
        return ("n", b) if len(self.trace[(a, b)]) == 1 else ("e", a, b, 0)

    def dist_vers(self, n):
        if n not in self._dist:
            self._dist[n] = nx.single_source_shortest_path_length(self.H.reverse(copy=False), ("n", n))
        return self._dist[n]

    def point_de(self, env, i):
        x, y = float(env.obs[i][0]), float(env.obs[i][1])
        for n, p in self.pos.items():
            if p == [x, y]:
                return ("n", n)
        a, b = env.current_start[i], env.current_goal[i]
        for k, p in enumerate(self.trace[(a, b)][:-1]):
            if p == [x, y]:
                return ("e", a, b, k)
        raise ValueError(f"position inconnue {x, y} sur {a}->{b}")

    def action(self, p, q):
        """Action de l'environnement pour aller de p à q (q == p : attendre)."""
        if q == p:
            if p[0] == "n":
                return p[1]  # choisir son propre nœud : attendre
            return p[1]       # sur une arête, le nœud de départ n'est pas permis : attendre
        if p[0] == "n":
            return q[1] if q[0] == "n" else q[2]
        return p[2]


def avance(R, pos, prop, rang, d):
    """Définition `Drones.Avance`."""
    for d2 in range(len(pos)):
        if d2 != d and pos[d2] in R.conf[prop[d]]:
            return False
    for d2 in range(len(pos)):
        if d2 != d and prop[d2] in R.conf[prop[d]] and not rang[d2] < rang[d]:
            return False
    return True


def deplacer(R, pos, prop, rang):
    """Définition `Drones.deplacer`."""
    return [prop[d] if avance(R, pos, prop, rang, d) else pos[d] for d in range(len(pos))]


def episode(R, depart, but, rng):
    n = len(depart)
    with silence():
        env = DrpEnv(agent_num=n, speed=VITESSE, start_ori_array=list(depart), goal_array=list(but),
                     visu_delay=0, state_repre_flag="onehot_fov", time_limit=100,
                     collision="terminated", map_name=R.carte)
        env.reset()
    rang = list(range(n))
    rng.shuffle(rang)
    ecarts = collisions = arrives_bouges = 0
    pas_sans_mouvement = 0
    for t in range(100):
        pos = [R.point_de(env, i) for i in range(n)]
        prop = []
        for i in range(n):
            if pos[i] == ("n", but[i]):
                prop.append(pos[i])
                continue
            dv = R.dist_vers(but[i])
            prop.append(min(R.succ[pos[i]], key=lambda q: dv.get(q, 10 ** 9)))
        attendu = deplacer(R, pos, prop, rang)
        actions = [R.action(pos[i], attendu[i]) for i in range(n)]
        with silence():
            _, _, done, info = env.step(actions)
        if info["collision"]:
            collisions += 1
            break
        apres = [R.point_de(env, i) for i in range(n)]
        ecarts += sum(a != b for a, b in zip(apres, attendu))
        arrives_bouges += sum(1 for i in range(n) if pos[i] == ("n", but[i]) and apres[i] != pos[i])
        if all(done):
            break
        pas_sans_mouvement = pas_sans_mouvement + 1 if apres == pos else 0
        if pas_sans_mouvement >= 3:  # plus rien ne bouge : rien ne changera (règle déterministe)
            break
    arrives = sum(1 for i in range(n) if R.point_de(env, i) == ("n", but[i]))
    return {"ecarts": ecarts, "collisions": collisions, "arrives_bouges": arrives_bouges,
            "arrives": arrives, "drones": n, "bloque": pas_sans_mouvement >= 3, "pas": t + 1}


if __name__ == "__main__":
    tirages = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    rng = random.Random(2000)
    bilan = {}
    for carte in cartes.CARTES:
        R = Reseau(carte)
        sym = all(q in R.conf[p] for p in R.points for q in R.conf[p]) and all(p in R.conf[p] for p in R.points)
        for (c, n, _) in EVAL_SPEC:
            if c != carte:
                continue
            res = [episode(R, *_sample_problem(R.G, n, rng), rng) for _ in range(tirages)]
            cle = f"{carte} {n}"
            bilan[cle] = {
                "episodes": tirages,
                "conflit_reflexif_symetrique": sym,
                "pas_ecartes_du_modele": sum(r["ecarts"] for r in res),
                "collisions": sum(r["collisions"] for r in res),
                "drones_arrives_qui_bougent": sum(r["arrives_bouges"] for r in res),
                "part_des_drones_arrives": round(sum(r["arrives"] for r in res) / sum(r["drones"] for r in res), 3),
                "episodes_bloques": sum(r["bloque"] for r in res),
            }
            print(cle, bilan[cle], flush=True)
    with open(os.path.join(cartes.ICI, "resultats", "reseau.json"), "w") as f:
        json.dump(bilan, f, indent=1, ensure_ascii=False)
