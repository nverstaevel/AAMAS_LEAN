"""MPC sur un modèle kCELL, en JAX : méthode d'entropie croisée (CEM), trajectoires tirées en parallèle (chapitre 4 de la thèse).
Coûts d'introspection (équations 4.13, 4.15, 4.19) : p_dist = -Σ w_i dM², p_desaccord = -Σ w_i |ŷ - ŷ_i|², q_dist = +Σ w_i dM².
"""
from functools import partial
import jax, jax.numpy as jnp
import kcell as K


def pas(E, o, s, u):
    """Un pas prévu depuis l'état s et l'action u, et les mesures d'introspection en ce point."""
    x = jnp.concatenate([s, u]); y, I = K.predit(E, o, x)
    dist = (I['w'] * jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e6)).sum()
    des = (I['w'] * ((I['yi'] - y[None]) ** 2).sum(1)).sum()
    return y, dist, des


@partial(jax.jit, static_argnums=(1, 2, 3, 4, 5, 6))
def cem(E, o, cout, T, pop, elite, iters, s0, mu, sig, cle, umin, umax, poids):
    """Renvoie la meilleure suite d'actions (T × du), après `iters` tours d'entropie croisée."""
    du = mu.shape[1]

    def trajet(U):
        def f(s, u):
            y, dist, des = pas(E, o, s, u)
            return y, (y, u, dist, des)
        _, (S, Us, D, De) = jax.lax.scan(f, s0, U)
        return cout(S, Us, D, De, poids)

    def tour(c, k):
        mu, sig = c
        U = jnp.clip(mu[None] + sig[None] * jax.random.normal(k, (pop, T, du)), umin, umax)
        J = jax.vmap(trajet)(U); _, I = jax.lax.top_k(-J, elite); El = U[I]
        return (El.mean(0), El.std(0) + 1e-3), J[I[0]]
    (mu, sig), _ = jax.lax.scan(tour, (mu, sig), jax.random.split(cle, iters))
    return mu


def prevision(E, o, s0, U):
    """Trajectoire prévue (pour mesurer l'erreur composée)."""
    def f(s, u):
        y, _, _ = pas(E, o, s, u); return y, y
    return jax.lax.scan(f, s0, U)[1]
