"""kCELL (thèse de C. Blanco-Volles, chapitre 3.3), réécrit en JAX d'après sa description : un AMAS d'agents contexte qui apprend
une dynamique en ligne. Représentation tensorielle (chapitre 4.1) : réservoir de N places, un masque des places occupées.

Agent i : centre mu_i et covariance S_i (forme, mise à jour de Welford), modèle affine Theta_i (moindres carrés récursifs),
nombre de points vus, confiance (moyenne glissante de la rétroaction sociale).
Activation : phi_i(x) = exp(-dM²/(2 l²)), dM la distance de Mahalanobis. Voisins : dM² <= quantile du khi-deux.
Prédiction : moyenne des k agents les plus proches, pondérée par l'activation.
Règles (tableau 3.7) : incompétence (aucun voisin : le plus proche s'étend s'il bat la référence, sinon création),
spécialisation (un voisin : il apprend et se déplace s'il bat la référence), imprécision (plusieurs voisins : un agent
utile au groupe se déplace, un agent nuisible apprend), inutilité (confiance trop basse : destruction).
La référence est une régression linéaire sur les derniers points vus.
"""
from functools import partial
import numpy as np, jax, jax.numpy as jnp
from scipy.stats import chi2

jax.config.update('jax_enable_x64', True)

class Opt(dict):  # options figées, utilisables comme argument statique de jax.jit
    def __hash__(s): return hash(tuple(sorted(s.items())))
    def __getattr__(s, k): return s[k]


DEF = dict(N=512, xi=95., l=1., k=4, ksteep=5., lam=.1, tau=-.5, Nshort=20, Nini=10, reg=1e-4, rls=1e3, aV=.05,
           reveil=0., aS=.2, sS=.5, Nre=30,   # oubli par criticité : désactivé si reveil = 0
           bloc=0, ularg=0.)   # couverture séparée : si bloc > 0, les bloc premières entrées (l'état) et les autres (les commandes)
                               # sont décorrélées dans l'ellipse d'un agent, et les commandes ont un écart-type d'au moins ularg


def _inv(S, o):
    """L'inverse de l'ellipse d'un agent (ou d'un lot d'agents). Avec bloc > 0, on oublie la corrélation état–commande :
    l'agent couvre « cet état, avec une plage de commandes », et non plus seulement la commande qu'on y a vue."""
    d = S.shape[-1]; R = o['reg'] * jnp.eye(d)
    if o['bloc'] > 0:
        b = o['bloc']; m = jnp.zeros((d, d)).at[:b, :b].set(1.).at[b:, b:].set(1.)
        R = R + o['ularg'] ** 2 * jnp.diag(jnp.arange(d) >= b); S = S * m
    return jnp.linalg.inv(S + R)


def recalcule(E, o):
    """Recalcule les inverses des ellipses depuis les covariances (pour changer d'option sur un modèle appris)."""
    return {**E, 'Si': _inv(E['S'], o)}


def nouveau(d, m, **o):
    o = {**DEF, **o}; N = o['N']
    E = dict(mu=jnp.zeros((N, d)), S=jnp.tile(jnp.eye(d), (N, 1, 1)), Si=jnp.tile(jnp.eye(d), (N, 1, 1)), T=jnp.zeros((N, m, d + 1)),
             P=jnp.tile(jnp.eye(d + 1) * o['rls'], (N, 1, 1)), n=jnp.zeros(N), C=jnp.zeros(N), M=jnp.zeros(N, bool),
             Bx=jnp.zeros((o['Nshort'], d)), By=jnp.zeros((o['Nshort'], m)), nb=jnp.zeros((), jnp.int32), ni=jnp.zeros((), jnp.int32),
             age=jnp.zeros(N), V=jnp.zeros((N, m)), surprise=jnp.zeros(N), reveils=jnp.zeros((), jnp.int32), apprenti=jnp.zeros(N))
    return E, Opt({**o, 'seuil': float(chi2.ppf(o['xi'] / 100, d)), 'd': d, 'm': m})


def un(x): return jnp.concatenate([x, jnp.ones(x.shape[:-1] + (1,))], -1)


def dist2(E, x):  # distance de Mahalanobis au carré, à tous les agents (les places libres sont à l'infini)
    z = x[None] - E['mu']; d2 = jnp.einsum('nd,nde,ne->n', z, E['Si'], z)
    return jnp.where(E['M'], d2, jnp.inf)


def locales(E, x): return jnp.einsum('nmd,d->nm', E['T'], un(x))


def predit(E, o, x):
    """Prédiction en x, avec ce qui sert à l'introspection : poids des k plus proches, leurs distances, leurs prédictions."""
    d2 = dist2(E, x); _, I = jax.lax.top_k(-d2, o['k']); dk = d2[I]
    a = jnp.where(jnp.isfinite(dk), -dk / (2 * o['l'] ** 2), -1e30); a = a - jax.lax.stop_gradient(jnp.max(a)); w = jnp.exp(a); w = w / w.sum()  # fini partout, gradients compris
    yi = jnp.einsum('kmd,d->km', E['T'][I], un(x)); y = (w[:, None] * yi).sum(0)
    return y, dict(w=w, d2=dk, yi=yi, I=I)


def base(E, o, x):  # régression linéaire sur les derniers points (référence)
    n = jnp.minimum(E['nb'], o['Nshort']); msk = (jnp.arange(o['Nshort']) < n)[:, None]
    X = un(E['Bx']) * msk; Y = E['By'] * msk
    W = jnp.linalg.solve(X.T @ X + 1e-3 * jnp.eye(X.shape[1]), X.T @ Y)
    return un(x) @ W


def _forme(E, i, x, o):  # Welford
    n = E['n'][i] + 1; mu0 = E['mu'][i]; mu = mu0 + (x - mu0) / n
    S = (E['S'][i] * (n - 1) + jnp.outer(x - mu0, x - mu)) / n
    return {**E, 'mu': E['mu'].at[i].set(mu), 'S': E['S'].at[i].set(S), 'Si': E['Si'].at[i].set(_inv(S, o)), 'n': E['n'].at[i].set(n)}


def _modele(E, i, x, y):  # moindres carrés récursifs, sans oubli
    z = un(x); P = E['P'][i]; Pz = P @ z; g = Pz / (1 + z @ Pz); e = y - E['T'][i] @ z
    return {**E, 'T': E['T'].at[i].add(jnp.outer(e, g)), 'P': E['P'].at[i].set(P - jnp.outer(g, Pz))}


def _cree(E, o):  # nouvel agent, initialisé sur les derniers points
    i = jnp.argmin(E['M']); n = o['Nini']; X = E['Bx'][-n:]; Y = E['By'][-n:]; Z = un(X)
    mu = X.mean(0); S = jnp.cov(X.T, bias=True).reshape(o['d'], o['d'])
    P = jnp.linalg.inv(Z.T @ Z + jnp.eye(Z.shape[1]) / o['rls']); T = (P @ Z.T @ Y).T
    V = ((Y - Z @ T.T) ** 2).mean(0) * n / max(n - Z.shape[1], 1)   # erreur résiduelle de l'ajustement initial
    return {**E, 'mu': E['mu'].at[i].set(mu), 'S': E['S'].at[i].set(S), 'Si': E['Si'].at[i].set(_inv(S, o)), 'T': E['T'].at[i].set(T),
            'P': E['P'].at[i].set(P), 'n': E['n'].at[i].set(n), 'C': E['C'].at[i].set(0.), 'M': E['M'].at[i].set(True), 'ni': jnp.zeros((), jnp.int32),
            'age': E['age'].at[i].set(0.), 'V': E['V'].at[i].set(V)}


@partial(jax.jit, static_argnums=1)
def apprend(E, o, x, y):
    """Un point (x, y) du flux. Renvoie le nouvel état."""
    # mémoire courte (référence et création)
    E = {**E, 'Bx': jnp.roll(E['Bx'], -1, 0).at[-1].set(x), 'By': jnp.roll(E['By'], -1, 0).at[-1].set(y), 'nb': E['nb'] + 1, 'ni': E['ni'] + 1,
         'age': E['age'] + E['M']}
    d2 = dist2(E, x); V = d2 <= o['seuil']; nv = V.sum(); proche = jnp.argmin(d2); vide = ~E['M'].any()
    yb = base(E, o, x); Eb = jnp.linalg.norm(yb - y) + 1e-9
    Yl = locales(E, x); Ei = jnp.linalg.norm(Yl - y[None], axis=1)
    conf = lambda E, i, c: {**E, 'C': E['C'].at[i].set((1 - o['lam']) * E['C'][i] + o['lam'] * jnp.tanh(o['ksteep'] * c))}

    def incompetence(E):
        dp = (Eb - Ei[proche]) / Eb
        def etend(E): return conf(_modele(_forme(E, proche, x, o), proche, x, y), proche, dp)
        def cree(E): return jax.lax.cond(E['ni'] >= o['Nini'], lambda E: _cree(E, o), lambda E: E, E)
        return jax.lax.cond(vide, cree, lambda E: jax.lax.cond(dp > 0, etend, lambda E: cree(conf(E, proche, dp)), E), E)

    def specialisation(E):
        i = jnp.argmax(V); dp = (Eb - Ei[i]) / Eb
        return conf(jax.lax.cond(dp > 0, lambda E: _modele(_forme(E, i, x, o), i, x, y), lambda E: E, E), i, dp)

    def imprecision(E):
        ph = jnp.where(V, jnp.exp(-d2 / (2 * o['l'] ** 2)), 0.); s = ph.sum()
        yh = (ph[:, None] * Yl).sum(0) / s; e = jnp.linalg.norm(yh - y) + 1e-9
        ym = ((ph[:, None] * Yl).sum(0)[None] - ph[:, None] * Yl) / jnp.maximum(s - ph, 1e-300)[:, None]  # sans l'agent i
        Da = (jnp.linalg.norm(ym - y[None], axis=1) - e) / e
        f = V & (Da > 0); g = V & (Da < 0)
        # forme (Welford) pour les agents utiles au groupe, modèle (moindres carrés récursifs) pour les nuisibles, tous à la fois
        n = E['n'] + 1; mu = E['mu'] + (x[None] - E['mu']) / n[:, None]
        S = (E['S'] * (n - 1)[:, None, None] + jnp.einsum('nd,ne->nde', x[None] - E['mu'], x[None] - mu)) / n[:, None, None]
        Si = _inv(S, o)
        z = un(x); Pz = jnp.einsum('nde,e->nd', E['P'], z); gn = Pz / (1 + Pz @ z)[:, None]; er = y[None] - Yl
        T = E['T'] + jnp.einsum('nm,nd->nmd', er, gn); P = E['P'] - jnp.einsum('nd,ne->nde', gn, Pz)
        c = (1 - o['lam']) * E['C'] + o['lam'] * jnp.tanh(o['ksteep'] * Da)
        sel = lambda m, a, b: jnp.where(m.reshape(m.shape + (1,) * (a.ndim - 1)), a, b)
        return {**E, 'n': sel(f, n, E['n']), 'mu': sel(f, mu, E['mu']), 'S': sel(f, S, E['S']), 'Si': sel(f, Si, E['Si']),
                'T': sel(g, T, E['T']), 'P': sel(g, P, E['P']), 'C': sel(V, c, E['C'])}

    # avant toute mise à jour : chaque agent voisin (ou le plus proche) mesure sa propre erreur sur ce point
    qui = jnp.where(nv > 0, V, jnp.arange(V.shape[0]) == proche) & E['M']
    # oubli par criticité : un agent est surpris quand le point tombe hors de l'erreur qu'il s'attribue (reveil · σ, sur une
    # composante au moins). Une surprise qui dure (moyenne glissante au-delà de sS) veut dire que le monde a changé là où il
    # vaut : il oublie son modèle (covariance des moindres carrés remise à neuf), garde sa région et son erreur, qui reste
    # haute tant qu'il n'a pas réappris. Décision locale, prise par l'agent sur sa propre criticité.
    if o['reveil'] > 0:
        surpris = (((y[None] - Yl) ** 2) > o['reveil'] ** 2 * jnp.maximum(E['V'], 1e-12)).any(1)
        sp = jnp.where(qui, (1 - o['aS']) * E['surprise'] + o['aS'] * surpris, E['surprise'])
        rv = qui & (sp > o['sS'])
        d1 = E['P'].shape[-1]
        E = {**E, 'surprise': jnp.where(rv, 0., sp), 'P': jnp.where(rv[:, None, None], jnp.eye(d1) * o['rls'], E['P']), 'reveils': E['reveils'] + rv.sum(),
             'apprenti': jnp.where(rv, float(o['Nre']), E['apprenti'])}
        # réveillé, l'agent réapprend sur chaque point qu'il voit, pendant Nre points, sans attendre de battre la référence
        ap = qui & (E['apprenti'] > 0); z = un(x); Pz = jnp.einsum('nde,e->nd', E['P'], z); gn = Pz / (1 + Pz @ z)[:, None]
        T2 = E['T'] + jnp.einsum('nm,nd->nmd', y[None] - Yl, gn); P2 = E['P'] - jnp.einsum('nd,ne->nde', gn, Pz)
        E = {**E, 'T': jnp.where(ap[:, None, None], T2, E['T']), 'P': jnp.where(ap[:, None, None], P2, E['P']), 'apprenti': E['apprenti'] - ap}
    E = {**E, 'V': jnp.where(qui[:, None], (1 - o['aV']) * E['V'] + o['aV'] * (y[None] - Yl) ** 2, E['V'])}
    E = jax.lax.switch(jnp.minimum(nv, 2), [incompetence, specialisation, imprecision], E)
    # inutilité : les voisins dont la confiance est trop basse disparaissent (jamais le dernier agent)
    tue = V & (E['C'] < o['tau']) & (E['M'].sum() > 1)
    return {**E, 'M': E['M'] & ~tue}


def nb(E): return int(E['M'].sum())
