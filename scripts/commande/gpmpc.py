"""GP-MPC de safe-control-gym sur la même tâche que chariot.py (cartpole_stab.yaml du filtre de sûreté, contraintes réelles).
Configuration de l'algorithme : celle du banc (examples/hpo/gp_mpc/config_overrides/cartpole/gp_mpc_cartpole_150.yaml),
a priori faux d'un facteur 1,5, contraintes resserrées par la variance du GP (probabilité 0,95).
usage : python gpmpc.py graine [departs]   -> donnees/gpmpc-<graine>-<departs>.json
"""
import sys, os, json, time, numpy as np, yaml
from functools import partial
from safe_control_gym.utils.registration import make

ici = os.path.dirname(os.path.abspath(__file__))
TC = yaml.safe_load(open(os.path.join(ici, 'depot/examples/mpsc/config_overrides/cartpole/cartpole_stab.yaml')))['task_config']
AC = yaml.safe_load(open(os.path.join(ici, 'depot/examples/hpo/gp_mpc/config_overrides/cartpole/gp_mpc_cartpole_150.yaml')))['algo_config']

from safe_control_gym.controllers.mpc.linear_mpc import LinearMPC


def _run(self, env=None, terminate_run_on_done=True, **kw):
    """Méthode absente du banc (GPMPC.learn appelle prior_ctrl.run, que LinearMPC n'a plus) : un épisode du contrôleur
    a priori, qui renvoie les observations et les actions, seules lues par gather_training_samples."""
    self.reset(); obs, info = env.reset(); O = [obs]; A = []
    for _ in range(int(env.CTRL_FREQ * env.EPISODE_LEN_SEC)):
        u = self.select_action(obs, info); obs, _, fini, info = env.step(u); O.append(obs); A.append(np.atleast_1d(u))
        if fini and terminate_run_on_done: break
    return dict(obs=np.array(O), action=np.array(A))


if not hasattr(LinearMPC, 'run'): LinearMPC.run = _run
# GPMPC.run indexe le but comme une trajectoire (X_GOAL[i, :]) : il ne marche qu'en suivi, pas en stabilisation. Même remplacement.
from safe_control_gym.controllers.mpc.gp_mpc import GPMPC
GPMPC.run = _run
ITER = int(os.environ.get('GP_ITER', 0))   # 0 : nombre d'itérations du banc (3000)

if __name__ == '__main__':
    g = int(sys.argv[1]); departs = sys.argv[2] if len(sys.argv) > 2 else 'banc'
    tc = {**TC, 'cost': 'quadratic', 'normalized_rl_action_space': False, 'seed': g}
    ac = {**AC, 'prior_info': {'prior_prop': dict(AC['prior_info']['prior_prop'])}}
    ac['parallel'] = False
    if ITER: ac['optimization_iterations'] = [ITER] * 4
    env_func = partial(make, 'cartpole', **tc)
    sortie = os.path.join(ici, f'donnees/gpmpc-{g}'); os.makedirs(sortie, exist_ok=True)
    ctrl = make('gp_mpc', env_func, seed=g, output_dir=sortie, **ac)
    t0 = time.time(); ctrl.learn(); print(f'apprentissage GP-MPC graine {g} {time.time()-t0:.0f} s', flush=True)
    envs = [env_func(randomized_init=False)] if departs == 'banc' else [env_func(randomized_init=True, seed=s) for s in map(int, departs.split(','))]
    R = []
    for e in envs:
        ctrl.reset(); obs, info = e.reset(); X = [np.asarray(obs).tolist()]; A = []; v = 0
        for t in range(e.CTRL_FREQ * e.EPISODE_LEN_SEC):
            u = ctrl.select_action(obs, info); obs, _, fini, info = e.step(u)
            v += int(info.get('constraint_violation', 0)); A.append(np.atleast_1d(u).tolist()); X.append(np.asarray(obs).tolist())
            if fini: break
        Xa = np.array(X); c = float(((Xa[1:] - [.7, 0, 0, 0]) ** 2).sum() + .1 * (np.array(A) ** 2).sum())
        R.append(dict(etats=X, actions=A, violations=v, pas=len(A), cout=c))
        print(f'gp_mpc graine {g} pas {len(A)} violations {v} coût {c:.1f}', flush=True)
    json.dump(R, open(os.path.join(ici, f'donnees/gpmpc-{g}-{departs.replace(",", "_")[:40]}.json'), 'w'))
