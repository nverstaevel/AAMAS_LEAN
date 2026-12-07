"""L'erreur annoncée est-elle honnête, selon le nombre d'agents qui votent ?
Sur les vraies transitions (s, u, s') d'épisodes déjà joués : erreur réelle d'un pas du modèle corrigé, comparée à
- l'erreur annoncée par le contrôleur, ε = γ Σ wᵢ 2σᵢ + (1 - γ) ε₀ (borne valable quelle que soit la corrélation) ;
- la borne qui supposerait les erreurs des agents indépendantes, γ 2√(Σ wᵢ² σᵢ²) + (1 - γ) ε₀.
usage : python calibre.py NOM [k ...]   (lit donnees/chariot2-bouclier-0-NOM.json, modèle de la graine 0)"""
import sys, os, json, numpy as np, jax, jax.numpy as jnp
import chariot2 as C, kcell as K
ici = os.path.dirname(os.path.abspath(__file__))
nom = sys.argv[1]; KS = [int(k) for k in sys.argv[2:]] or [4, 8, 12, 16]
R = json.load(open(os.path.join(ici, f'donnees/chariot2-bouclier-0-{nom}.json')))
A = json.load(open(os.path.join(ici, 'donnees/chariot2-apprentissage-0.json'))); ea = jnp.array(A['eps_a_priori'])
env = C.banc(randomized_init=False); pf = C.avec_gain(C.parametres(env, 1.5))
S = np.concatenate([np.array(J['etats'][:-1]) for J in R]); U = np.concatenate([np.array(J['actions']) for J in R]); S2 = np.concatenate([np.array(J['etats'][1:]) for J in R])
print(f'{len(S)} transitions')
for k in KS:
    E, o = K.nouveau(5, 4, N=256, k=k); z = np.load(os.path.join(ici, 'donnees/chariot2-modele-0.npz')); E = {q: jnp.array(z[q]) if q in z else E[q] for q in E}

    def un(s, u):
        s2, eps, g = C.pas(E, o, pf, s, u, ea, 1.)
        _, I = K.predit(E, o, C.entree(s, u)); sig = jnp.sqrt(E['V'][I['I']])
        ind = g * 2 * jnp.sqrt((I['w'][:, None] ** 2 * sig ** 2).sum(0)) + (1 - g) * ea
        return s2, eps, ind, g, 1 / (I['w'] ** 2).sum()
    s2, eps, ind, g, keff = jax.jit(jax.vmap(un))(jnp.array(S), jnp.array(U))
    err = np.abs(S2 - np.asarray(s2)); eps = np.asarray(eps); ind = np.asarray(ind); cv = np.asarray(g) >= .5
    dep = lambda b: ' '.join(f'{(err[cv, i] > b[cv, i]).mean() * 100:4.1f}' for i in range(4))
    print(f'k={k:2d}  votants effectifs {np.asarray(keff)[cv].mean():4.1f}  | erreur annoncée dépassée (%, x ẋ θ θ̇) {dep(eps)}  '
          f'taille θ̇ {eps[cv, 3].mean():.4f} | borne indépendante dépassée {dep(ind)}  taille θ̇ {ind[cv, 3].mean():.4f} | '
          f'erreur réelle θ̇ {err[cv, 3].mean():.4f}')
