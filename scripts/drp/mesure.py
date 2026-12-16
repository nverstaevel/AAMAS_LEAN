"""Mesure unique sur graines réservées, comparée aux références du dépôt officiel.

    venv/bin/python mesure.py [problèmes par configuration] [graine]

Graines déjà consommées : 1000 (étude des cartes), 2000 (développement). La graine de mesure
(7000 par défaut) n'a servi à aucun réglage. Problèmes tirés comme le générateur officiel
(`_sample_problem`, configurations d'`EVAL_SPEC`).

Politiques comparées, sur les mêmes problèmes :
  - `pousse`       : notre AMAS (D8 et D9, `pousse.py`) ;
  - `minimale`     : contraintes = théorèmes, choix = criticité, vue globale (`minimale.py`) ;
  - `locale`       : verrous de D15 aux nœuds, criticité héritée, stigmergie, portée 10
                     (`localite.py`, STOCKAGE=noeud, INSCRIPTION=critique, COMM=10) ;
  - `temporelle`   : plans dans l'espace-temps, criticité = coût de céder (D17, `temporelle.py`) ;
  - `temporelle_locale` : la même, table répartie aux nœuds (D18), vue d'un pas de retard ;
  - `reservation`  : plus court chemin et règle de réservation de D1, sans criticité ;
  - `ai_baseline`  : `example/ai_baseline_policy.py` du dépôt officiel ;
  - `hasard`       : `policy/policy.py` du dépôt officiel (actions au hasard, graine fixée).

Coût d'un épisode comme dans `calculate_cost.py` : pas d'arrivée de chaque drone, ou 100.
"""
import importlib.util
import json
import os
import random
import sys
import time

from cartes import CARTES, DrpEnv, ICI, VITESSE, silence
from problem.generator import EVAL_SPEC, _sample_problem
from reseau import Reseau
# politiques locales mesurées : configuration fixée ici, avant l'import
os.environ.update({"STOCKAGE": "noeud", "INSCRIPTION": "critique", "COMM": "10"})
import essai
import localite
import minimale
import pousse
import temporelle

NOMS = os.environ.get("POLITIQUES", "pousse,minimale,locale,reservation,ai_baseline,hasard").split(",")
INTERNES = {
    "pousse": (pousse.Pousse, pousse.verifie),
    "minimale": (minimale.Minimale, minimale.verifie),
    "locale": (localite.Locale, localite.verifie),
    "temporelle": (temporelle.Temporelle, temporelle.verifie),
    "temporelle_locale": (temporelle.TemporelleLocale, temporelle.verifie),
    "reservation": (essai.Reservation, essai.verifie_reservation),
}


def charge(nom, chemin):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, "depot", chemin))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.policy


def episode_externe(carte, depart, but, policy):
    n = len(depart)
    with silence():
        env = DrpEnv(agent_num=n, speed=VITESSE, start_ori_array=list(depart), goal_array=list(but),
                     visu_delay=0, state_repre_flag="onehot_fov", time_limit=100,
                     collision="terminated", map_name=carte)
        obs = env.reset()
    goal_step = [None] * n
    collision = False
    while True:
        actions = policy(obs, env)
        with silence():
            obs, reward, done, info = env.step(actions)
        for i in range(n):
            if reward[i] == 100:
                goal_step[i] = info["step"]
            elif reward[i] == -50 and goal_step[i] is None:
                goal_step[i] = 100
        if info["collision"]:
            collision = True
        if all(done):
            break
    cout = [100 if g is None else g for g in goal_step]
    return {"cout": sum(cout), "arrives": sum(g is not None and g < 100 for g in goal_step),
            "drones": n, "collision": collision}


def episode_interne(R, depart, but, Amas, verifie):
    essai.Amas, essai.verifie = Amas, verifie
    r = essai.episode(R, depart, but)
    return {k: r[k] for k in ("cout", "arrives", "drones", "collision")} | {"ecarts": dict(r["ecarts"])}


if __name__ == "__main__":
    par = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    graine = int(sys.argv[2]) if len(sys.argv) > 2 else 7000
    rng = random.Random(graine)
    ai = charge("ai_baseline", "example/ai_baseline_policy.py")
    hasard = charge("hasard", "policy/policy.py")
    bilan = {}
    for carte in CARTES:
        R = Reseau(carte)
        for (c, n, _) in EVAL_SPEC:
            if c != carte:
                continue
            probs = [_sample_problem(R.G, n, rng) for _ in range(par)]
            ligne = {}
            for nom in NOMS:
                t0 = time.time()
                random.seed(graine)            # le hasard du dépôt, rendu reproductible
                res = []
                for dep, but in probs:
                    if nom in INTERNES:
                        res.append(episode_interne(R, dep, but, *INTERNES[nom]))
                    else:
                        res.append(episode_externe(carte, dep, but, ai if nom == "ai_baseline" else hasard))
                ligne[nom] = {
                    "cout_moyen": round(sum(r["cout"] for r in res) / par, 1),
                    "part_des_drones_arrives": round(sum(r["arrives"] for r in res) / sum(r["drones"] for r in res), 3),
                    "collisions": sum(r["collision"] for r in res),
                    "secondes_par_episode": round((time.time() - t0) / par, 3),
                }
                if nom in INTERNES and nom != "reservation":
                    ec = {}
                    for r in res:
                        for k, v in r["ecarts"].items():
                            ec[k] = ec.get(k, 0) + v
                    ligne[nom]["ecarts_aux_theoremes"] = ec
            cle = f"{carte} {n}"
            bilan[cle] = ligne
            print(cle, {k: (v["cout_moyen"], v["part_des_drones_arrives"], v["collisions"]) for k, v in ligne.items()}, flush=True)
    total = {nom: round(sum(l[nom]["cout_moyen"] for l in bilan.values()), 1)
             for nom in NOMS}
    bilan["total_des_couts_moyens"] = total
    print("total", total)
    with open(os.path.join(ICI, "resultats", f"mesure-{graine}.json"), "w") as f:
        json.dump(bilan, f, indent=1, ensure_ascii=False)
