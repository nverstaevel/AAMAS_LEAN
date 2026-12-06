"""Refait l'expérience 4.2.3 de la thèse : explorer le pendule de Gymnasium avec un MPC sur kCELL appris en ligne.
10 épisodes de 500 pas, départ en bas (θ = π, vitesse nulle), sans hasard sur l'état initial. Quatre stratégies :
distance (p_dist seul), désaccord (p_desaccord seul), exploitation (coût de la tâche seul), hasard uniforme.
Couverture : part des cases visitées d'une grille de 50 × 50 sur (θ, vitesse angulaire).
usage : python pendule.py graine [strategies...]   (écrit donnees/pendule-<strategie>-<graine>.json)
"""
import sys, os, json, time, numpy as np, jax, jax.numpy as jnp, gymnasium as gym
import kcell as K, mpc

ici = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(ici, 'donnees'), exist_ok=True)
T, POP, ELITE, ITERS = 15, 128, 12, 4
REF = jnp.array([1., 0., 0.]); Q = jnp.array([1., 1., .1]); R = .001


def tache(S, U, D, De, p): return (((S - REF) ** 2) * Q).sum() + R * (U ** 2).sum()
def distance(S, U, D, De, p): return -D.sum()
def desaccord(S, U, D, De, p): return -De.sum()


COUTS = dict(tache=tache, distance=distance, desaccord=desaccord)


def joue(strat, graine, episodes=10, long=500):
    env = gym.make('Pendulum-v1'); E, o = K.nouveau(4, 3)
    rng = np.random.default_rng(graine); cle = jax.random.PRNGKey(graine); vu = np.zeros((50, 50), bool); courbe = []; t0 = time.time()
    for ep in range(episodes):
        env.reset(seed=graine * 100 + ep); env.unwrapped.state = np.array([np.pi, 0.]); s = env.unwrapped._get_obs()
        mu = jnp.zeros((T, 1)); sig = jnp.ones((T, 1)) * 2.
        for t in range(long):
            if strat == 'hasard' or K.nb(E) == 0:
                u = rng.uniform(-2, 2, 1)
            else:
                cle, k = jax.random.split(cle)
                U = mpc.cem(E, o, COUTS[strat], T, POP, ELITE, ITERS, jnp.array(s, jnp.float64), mu, sig, k, -2., 2., 0.)
                u = np.asarray(U[0]); mu = jnp.concatenate([U[1:], U[-1:]]); sig = jnp.ones((T, 1)) * 2.
            s2, _, _, _, _ = env.step(u.astype(np.float32))
            if strat != 'hasard': E = K.apprend(E, o, jnp.array(np.r_[s, u], jnp.float64), jnp.array(s2, jnp.float64))
            th = np.arctan2(s2[1], s2[0]); i = min(49, int((th + np.pi) / (2 * np.pi) * 50)); j = min(49, max(0, int((s2[2] + 8) / 16 * 50)))
            vu[i, j] = True; s = s2
        courbe.append(float(vu.mean()))
        print(f'{strat} graine {graine} épisode {ep+1} couverture {vu.mean()*100:.1f} % agents {K.nb(E)} {time.time()-t0:.0f} s', flush=True)
    r = dict(strategie=strat, graine=graine, couverture=float(vu.mean()), courbe=courbe, agents=K.nb(E), duree=time.time() - t0)
    json.dump(r, open(os.path.join(ici, f'donnees/pendule-{strat}-{graine}.json'), 'w'))
    if strat != 'hasard':
        np.savez(os.path.join(ici, f'donnees/pendule-modele-{strat}-{graine}.npz'), **{k: np.asarray(v) for k, v in E.items()})
    return r


if __name__ == '__main__':
    g = int(sys.argv[1]); S = sys.argv[2:] or ['distance', 'desaccord', 'tache', 'hasard']
    for s in S: joue(s, g)
