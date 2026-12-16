"""Étude géométrique des trois cartes officielles du DRP Challenge.

Les positions possibles d'un drone sont un ensemble fini de points : les nœuds,
plus, pour chaque arête parcourue dans un sens, les points où il s'arrête à la
fin de chaque pas. On les obtient en faisant rouler l'environnement lui-même
(un drone seul sur chaque arête orientée), pour ne pas recopier son arithmétique.
Deux points sont en conflit s'ils sont à moins de 5 l'un de l'autre : c'est la
règle de `collision_detect`, testée seulement en fin de pas.

Usage : venv/bin/python cartes.py   (écrit resultats/cartes.json)
"""
import contextlib
import io
import itertools
import json
import math
import os
import random
import sys

os.environ.setdefault("MPLBACKEND", "Agg")
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "depot"))

import networkx as nx  # noqa: E402
from drp_env.drp_env import DrpEnv  # noqa: E402
from problem.generator import EVAL_SPEC, _sample_problem  # noqa: E402

CARTES = ["map_3x3", "map_aoba01", "map_shibuya"]
SEUIL = 5  # collision_detect : distance < 5
VITESSE = 5


def silence():
    return contextlib.redirect_stdout(io.StringIO())


def env_un_drone(carte, u, v):
    with silence():
        e = DrpEnv(agent_num=1, speed=VITESSE, start_ori_array=[u], goal_array=[v],
                   visu_delay=0, state_repre_flag="onehot_fov", time_limit=100,
                   collision="terminated", map_name=carte)
        e.reset()
    return e


def trace_arete(carte, u, v):
    """Positions de fin de pas d'un drone seul qui va de u à v (v compris)."""
    e = env_un_drone(carte, u, v)
    cible = list(e.pos[v])
    pts = []
    for _ in range(1000):
        with silence():
            e.step([v])
        p = [float(e.obs[0][0]), float(e.obs[0][1])]
        pts.append(p)
        if p == cible:
            return pts
    raise RuntimeError(f"{carte} : {u}->{v} n'arrive pas")


def segments_se_coupent(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


def etudie(carte, n_tirages=2000, graine=1000):
    e = env_un_drone(carte, 0, 1)
    G, pos = e.G, {k: list(map(float, v)) for k, v in e.pos.items()}
    res = {"carte": carte, "noeuds": G.number_of_nodes(), "aretes": G.number_of_edges(),
           "connexe": nx.is_connected(G)}

    # 1. Points de passage de chaque arête orientée
    traces = {}
    for u, v in G.edges():
        traces[(u, v)] = trace_arete(carte, u, v)
        traces[(v, u)] = trace_arete(carte, v, u)
    pas = {k: len(t) for k, t in traces.items()}
    longueurs = sorted(math.dist(pos[u], pos[v]) for u, v in G.edges())
    res["longueur_arete"] = {"min": round(longueurs[0], 2), "mediane": round(longueurs[len(longueurs) // 2], 2),
                             "max": round(longueurs[-1], 2)}
    res["pas_par_arete"] = {"min": min(pas.values()), "max": max(pas.values()),
                            "asymetriques": sum(1 for (u, v) in G.edges() if pas[(u, v)] != pas[(v, u)])}
    # points : ("n", noeud) ou ("e", u, v, k) pour le k-ième point intérieur de u->v
    points = {("n", n): pos[n] for n in G.nodes()}
    for (u, v), t in traces.items():
        for k, p in enumerate(t[:-1]):
            points[("e", u, v, k)] = p
    res["points"] = len(points)
    res["points_interieurs"] = len(points) - G.number_of_nodes()

    # 2. Conflits géométriques
    cles = list(points)
    conflits = {c: set() for c in cles}
    for a, b in itertools.combinations(cles, 2):
        if math.dist(points[a], points[b]) < SEUIL:
            conflits[a].add(b)
            conflits[b].add(a)

    def aretes_de(p):
        return None if p[0] == "n" else frozenset(p[1:3])

    noeud_noeud = [(a[1], b[1], round(math.dist(points[a], points[b]), 2))
                   for a in cles if a[0] == "n" for b in conflits[a] if b[0] == "n" and a[1] < b[1]]
    # un point intérieur proche d'un nœud qui n'est pas l'extrémité de son arête
    noeud_etranger = sorted({(a[1], tuple(sorted(b[1:3]))) for a in cles if a[0] == "n"
                             for b in conflits[a] if b[0] == "e" and a[1] not in b[1:3]})
    # points intérieurs d'arêtes différentes (non opposées) en conflit
    entre_aretes = sorted({tuple(sorted([tuple(sorted(a[1:3])), tuple(sorted(b[1:3]))]))
                           for a in cles if a[0] == "e" for b in conflits[a]
                           if b[0] == "e" and aretes_de(a) != aretes_de(b)})
    # même sens, même arête : deux drones à la suite peuvent-ils se suivre à un pas ?
    meme_sens = sum(1 for a in cles if a[0] == "e" for b in conflits[a]
                    if b[0] == "e" and a[1:3] == b[1:3])
    # dernier point avant l'arrivée trop près du nœud d'arrivée
    approche = sum(1 for (u, v), t in traces.items() if len(t) > 1 and math.dist(t[-2], pos[v]) < SEUIL)
    depart = sum(1 for (u, v), t in traces.items() if len(t) > 1 and math.dist(t[0], pos[u]) < SEUIL)
    croisements = []
    E = list(G.edges())
    for (a, b), (c, d) in itertools.combinations(E, 2):
        if len({a, b, c, d}) == 4 and segments_se_coupent(pos[a], pos[b], pos[c], pos[d]):
            croisements.append(((a, b), (c, d)))
    # croisement de face sur une même arête sans détection (sauts l'un par-dessus l'autre)
    sans_detection = 0
    for (u, v) in G.edges():
        A, B = [pos[u]] + traces[(u, v)], [pos[v]] + traces[(v, u)]
        for i in range(len(A) - 1):
            for j in range(len(B) - 1):
                # A part de A[i], B part de B[j], même pas : ils se croisent sans conflit avant/après ?
                avant, apres = math.dist(A[i], B[j]), math.dist(A[i + 1], B[j + 1])
                pa = math.dist(pos[u], A[i]); pa2 = math.dist(pos[u], A[i + 1])
                pb = math.dist(pos[u], B[j]); pb2 = math.dist(pos[u], B[j + 1])
                if avant >= SEUIL and apres >= SEUIL and pa < pb and pa2 > pb2:
                    sans_detection += 1
    res["conflits"] = {
        "noeud_noeud": noeud_noeud,
        "noeud_point_etranger": [list(x) for x in noeud_etranger],
        "entre_aretes_differentes": [list(map(list, x)) for x in entre_aretes],
        "meme_arete_meme_sens": meme_sens,
        "aretes_orientees": len(traces),
        "approche_trop_pres_du_noeud": approche,
        "depart_trop_pres_du_noeud": depart,
        "aretes_qui_se_croisent": [list(map(list, x)) for x in croisements],
        "croisements_de_face_non_detectes": sans_detection,
        "degre_conflit_max": max(len(c) for c in conflits.values()),
        "tous_les_conflits_entre_aretes_partagent_un_noeud": all(
            len(set(x[0]) & set(x[1])) == 1 for x in entre_aretes),
    }

    # 3. Structure du graphe
    degres = sorted(d for _, d in G.degree())
    coupures = sorted(nx.articulation_points(G))
    blocs = list(nx.biconnected_components(G))
    res["structure"] = {
        "degres": {str(d): degres.count(d) for d in sorted(set(degres))},
        "impasses (degre 1)": [n for n in G.nodes() if G.degree(n) == 1],
        "coupures (points d'articulation)": coupures,
        "sans_coupure": len(coupures) == 0,
        "cycles_independants": G.number_of_edges() - G.number_of_nodes() + nx.number_connected_components(G),
        "taille_des_blocs": sorted((len(b) for b in blocs), reverse=True),
    }
    # graphe pondéré par le nombre de pas
    H = nx.DiGraph()
    for (u, v), n in pas.items():
        H.add_edge(u, v, w=n)
    dist = dict(nx.all_pairs_dijkstra_path_length(H, weight="w"))
    toutes = [dist[a][b] for a in G.nodes() for b in G.nodes() if a != b]
    res["distance_en_pas"] = {"max": max(toutes), "moyenne": round(sum(toutes) / len(toutes), 2)}

    # 4. Problèmes tirés comme le générateur officiel (graines d'étude, jamais de mesure)
    rng = random.Random(graine)
    stats = {}
    for (c, n, _) in EVAL_SPEC:
        if c != carte:
            continue
        bornes, trop_long, ordres, impossibles = [], 0, 0, 0
        drones, bloques, sur_chemin, detours = 0, 0, 0, []
        for _ in range(n_tirages):
            depart_, but = _sample_problem(G, n, rng)
            # borne basse : chacun seul sur son plus court chemin (100 au plus, comme le coût)
            b = [dist[s][g] for s, g in zip(depart_, but)]
            bornes.append(sum(min(x, 100) for x in b))
            trop_long += any(x >= 100 for x in b)
            # Un drone arrivé ne repart plus : son but devient un obstacle fixe.
            # Pire cas : tous les autres sont déjà arrivés.
            un_bloque = False
            for i in range(n):
                drones += 1
                autres = set(but) - {but[i]}
                chemin = nx.dijkstra_path(H, depart_[i], but[i], weight="w")
                sur_chemin += bool(autres & set(chemin[1:-1]))
                Hi = H.copy()
                Hi.remove_nodes_from(autres)
                try:
                    d = nx.dijkstra_path_length(Hi, depart_[i], but[i], weight="w")
                    detours.append(d - b[i])
                except nx.NetworkXNoPath:
                    bloques += 1
                    un_bloque = True
            ordres += un_bloque
            # Ordre imposé par un seul but : j doit arriver après i si son but coupe i.
            D = nx.DiGraph()
            D.add_nodes_from(range(n))
            for i, j in itertools.permutations(range(n), 2):
                Gj = G.copy()
                Gj.remove_node(but[j])
                if not nx.has_path(Gj, depart_[i], but[i]):
                    D.add_edge(i, j)
            impossibles += not nx.is_directed_acyclic_graph(D)
        bornes.sort()
        detours.sort()
        stats[str(n)] = {
            "tirages": n_tirages,
            "borne_basse_somme_pas": {"moyenne": round(sum(bornes) / len(bornes), 1),
                                      "mediane": bornes[len(bornes) // 2], "max": bornes[-1]},
            "part_avec_un_trajet_seul_de_100_pas_ou_plus": round(trop_long / n_tirages, 4),
            "part_des_drones_dont_le_plus_court_chemin_passe_par_un_autre_but": round(sur_chemin / drones, 3),
            "si_tous_les_autres_sont_arrives": {
                "part_des_drones_bloques": round(bloques / drones, 4),
                "part_des_problemes_avec_un_drone_bloque": round(ordres / n_tirages, 3),
                "detour_moyen_en_pas": round(sum(detours) / len(detours), 2),
                "detour_max_en_pas": detours[-1],
            },
            "part_impossibles_par_un_seul_but": round(impossibles / n_tirages, 4),
        }
    res["problemes"] = stats
    return res


if __name__ == "__main__":
    os.makedirs(os.path.join(ICI, "resultats"), exist_ok=True)
    tout = [etudie(c) for c in CARTES]
    with open(os.path.join(ICI, "resultats", "cartes.json"), "w") as f:
        json.dump(tout, f, indent=1, ensure_ascii=False)
    for r in tout:
        print(r["carte"], json.dumps(r["structure"], ensure_ascii=False))
        print(json.dumps({k: v for k, v in r["conflits"].items() if not isinstance(v, list)}, ensure_ascii=False))
        print(json.dumps(r["distance_en_pas"]), json.dumps(r["problemes"], ensure_ascii=False, indent=1))
        print()
