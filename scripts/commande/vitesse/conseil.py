"""La recommandation de vitesse : des agents kCELL apprennent la voiture (ce que fait une consigne d'accélération, et ce
qu'elle coûte en énergie), un MPC planifie 10 s de vitesse, un bouclier garde une marge avant chaque contrainte de sûreté.

Le modèle appris, par pas de 0,5 s : (v, consigne précédente, consigne, pente) -> (Δv, énergie tirée de la batterie).
L'a priori est « rien ne bouge » (Δv = 0, énergie 0) : aucune physique n'est donnée. Les agents démarrent en regardant le
conducteur (démonstration), puis le conducteur suit la recommandation tant que le système sait (le premier pas de son plan
est couvert par ses agents) et reprend la main sinon : chaque reprise est une demande du système, comptée. Que le plan soit
garanti (toutes les contraintes tenues avec toute la marge) se compte à part.

Contraintes de sûreté (le bouclier), sur tout l'horizon, avec la marge composée des erreurs annoncées par les agents :
  - vitesse ≤ vitesse réglementaire, et ≤ √(3 / κ) en virage (3 m/s² latéraux) ;
  - s'arrêter avant la ligne d'un stop (jusqu'à l'arrêt marqué) et d'un feu rouge ou orange (d'après l'état du feu et le
    temps avant son changement, donnés), ou l'avoir franchie avant le rouge ;
  - céder le passage aux voitures qui croisent (cédez le passage, stop) et aux piétons : passer en entier avant la fenêtre
    où la zone est occupée (plus 1 s de chaque côté), ou rester avant ;
  - pouvoir s'arrêter derrière le véhicule de devant même s'il freine à fond maintenant (8 m/s²) : temps de réaction 0,5 s,
    freinage 6 m/s² (la règle de distance de sécurité de type RSS) ; au pire pour le premier pas, puis le véhicule de devant
    prévu à vitesse constante (le pire est revérifié à chaque pas).
Coût : énergie, confort (accélération et à-coups), progression (l'écart sous la vitesse désirée). Chaque terme est pesé
par sa criticité (aider le plus critique) ; les criticités sont explicites et rendues dans le journal.

usage, depuis scripts/commande :
  venv/bin/python vitesse/conseil.py apprend    (DEMOS=10, PARTAGES=20, GRAINE=0)   -> donnees/vitesse-modele-*.npz, journal
  venv/bin/python vitesse/conseil.py mesure     (ROUTES=11,12,13,14,15)
"""
import os, sys, json, time, copy, numpy as np, jax, jax.numpy as jnp, cvxpy as cp
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici))
import kcell as K, monde as W

T = int(os.environ.get('HORIZON_L', 20)); DT = W.DT;   # HORIZON_L : l'horizon du plan de vitesse, en pas de 0,5 s
ULO, UHI = -4., 2.
VEHICULE = os.environ.get('VEHICULE', 've')                       # 've' (électrique) ou 'essence'
DENSE = os.environ.get('DENSE', '1') == '1'                         # le monde à trafic dense (croisements, piétons)
ECH = jnp.array([30., 3., 3., .07]); EY = jnp.array([1., 20. if VEHICULE == 've' else 40.])   # échelles : entrées (v, u', u, pente), sorties (Δv, kJ)
CONSO_REF = 160. if VEHICULE == 've' else 500.                     # Wh/km : la criticité énergie vaut 0 à la moitié, 1 à 1,5 fois
MARGE_T = 1.                                                        # s : la marge en temps autour d'une zone occupée
REACTION, BEGO, BLEAD, D0 = .5, 6., 8., 2.
ALAT_SUR, ALAT_CONF, BCONF = 3., 2., 1.5
POIDS = {**dict(progres=.3, energie=.25, confort=10., acoups=6.), **json.loads(os.environ.get('POIDS', '{}'))}
FRACTIONS = (.5, 0.); N_SQP = 3; RAYON = 1.
TOL = dict(vitesse=.05, stop=.3, feu=.3, devant=.5, cede=.3)
RAPPROCHE = os.environ.get('RAPPROCHE', '1') == '1'   # ramener la première consigne dans la région des agents avant de rendre la main
RANG = {'garanti': 0, 'invérifié': 1, 'repli 0.5': 2, 'repli 0.0': 3, 'intenable': 4, 'echec': 5}
DONNEES = os.path.join(os.path.dirname(ici), 'donnees')


# ------------------------------------------------------------------ le modèle des agents
def nouveau(**kw): return K.nouveau(4, 2, **{'N': 1024, **json.loads(os.environ.get('KCELL', '{}')), **kw})
def entree(v, up, u, pente): return jnp.stack([v, up, u, pente]) / ECH


def pas(E, o, v, up, u, pente, eps0):
    """Un pas prévu : nouvelle vitesse, énergie (kJ), erreur annoncée (Δv, énergie), couverture γ."""
    y, I = K.predit(E, o, entree(v, up, u, pente))
    dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
    g = jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])
    sig = 2 * (I['w'][:, None] * jnp.sqrt(E['V'][I['I']])).sum(0)
    dv, e = g * y * EY
    # v ≥ 0, mais en douceur : un arrêt net annulerait la sensibilité du plan aux consignes, et l'arrêt deviendrait un piège.
    # Exactement 0 à l'arrêt (un plancher lisse type softplus vaut 0,17 m/s en 0 : le modèle croirait la voiture arrêtée
    # en train de ramper), un peu négatif au-dessous (au plus -0,2 m/s) pour garder la pente.
    x = v + dv
    return jnp.where(x > 0, x, (jnp.exp(5. * jnp.minimum(x, 0.)) - 1.) / 5.), e, (g * sig + (1 - g) * eps0) * EY, g


def plan(E, o, Rg, v0, up0, s0, U, eps0):
    """Le plan : vitesses, positions, énergies, erreurs annoncées, couvertures, pas à pas sur l'horizon. La pente est lue sur
    la carte (donnée) à la position prévue."""
    def f(c, u):
        v, up, s = c; pente = jnp.interp(s, Rg['grille'], Rg['pente'])
        v2, e, eps, g = pas(E, o, v, up, u, pente, eps0); s2 = s + (v + v2) / 2 * DT
        return (v2, u, s2), (v2, s2, e, eps, g)
    return jax.lax.scan(f, (v0, up0, s0), U)[1]


def lin(E, o, Rg, v0, up0, s0, U, eps0):
    V, S, Ee, eps, g = plan(E, o, Rg, v0, up0, s0, U, eps0)
    J = jax.jacfwd(lambda U: plan(E, o, Rg, v0, up0, s0, U, eps0)[:3])(U)
    return V, S, Ee, eps, g, J[0], J[1], J[2]
lin = jax.jit(lin, static_argnums=1)


# ------------------------------------------------------------------ la carte, vue par le contrôleur
def carte(R):
    """Ce que le système sait de la route : pente, vitesse permise (réglementaire et virage à 3 m/s²), vitesse désirée
    (virage à 2 m/s², anticipée en freinant à 1,5 m/s²)."""
    k = np.abs(R['kappa']); vmax = np.minimum(R['vlim'], np.sqrt(ALAT_SUR / np.maximum(k, 1e-9)))
    vdes = np.minimum(R['vlim'], np.sqrt(ALAT_CONF / np.maximum(k, 1e-9)))
    for i in range(len(vdes) - 2, -1, -1): vdes[i] = min(vdes[i], np.sqrt(vdes[i + 1] ** 2 + 2 * BCONF))
    return dict(grille=jnp.arange(R['n'], dtype=float), pente=jnp.array(R['pente']), z=np.asarray(R['z']), vmax=vmax, vdes=vdes, n=R['n'])


def at(a, s): return a[int(np.clip(s, 0, len(a) - 1))]
def fen(a, s0, s1): i, j = int(np.clip(s0, 0, len(a) - 1)), int(np.clip(s1, 0, len(a) - 1)); return a[i:j + 1].min()


# ------------------------------------------------------------------ les criticités (explicites)
def criticites(etat):
    """Chaque critère dit à quel point il est mal servi, entre 0 et 1. Globales : progression, énergie, confort, sûreté
    (les mêmes pour tout le système). Locale : la connaissance (celle des agents au point où l'on est)."""
    return dict(progres=float(np.clip(1 - etat['v'] / max(etat['vdes'], 1.), 0, 1)),
                energie=float(np.clip(etat['conso'] / CONSO_REF - .5, 0, 1)),   # Wh/km glissants (VE : 80 → 0, 240 → 1)
                confort=float(np.clip(max(abs(etat['a']) / 2., abs(etat['j']) / 3.), 0, 1)),
                surete=float(np.clip(1 - etat['jeu'] / 10., 0, 1)),            # le jeu le plus serré, en m (ou m/s)
                connaissance=float(np.clip(1 - etat['gamma'], 0, 1)))


# ------------------------------------------------------------------ le contrôleur
class Conseil:
    def __init__(self, E, o, M, eps0, vt=(0., 0.)):
        self.E, self.o, self.M, self.Rg, self.eps0, self.vt = E, o, M, carte(M.R), jnp.array(eps0), vt
        self.U = jnp.zeros(T); self.arrets = {}; self.bloque = None; self.immobile = 0.; self.crit = dict(progres=0., energie=0., confort=0., surete=0., connaissance=1.)

    def contraintes(self, V, S, Mv, Ms, a, GV, GS):
        """Les contraintes linéarisées, avec la fraction a de la marge : liste de (ligne sur δU, borne)."""
        M, ctx, rows = self.M, self.M.contexte(), []
        for k in range(T):    # vitesse permise, sur toute la zone parcourue pendant le pas (la vitesse y varie de V[k-1] à V[k])
            vm = fen(self.Rg['vmax'], (S[k - 1] if k else M.s) - a * Ms[k], S[k] + a * Ms[k] + 5)
            rows.append((GV[k], vm - V[k] - a * Mv[k], 'vitesse', k))
        t0 = M.t
        for I, (c, reste) in ctx['inters']:
            p = I['s'] - 3.
            if p < M.s - 1: continue
            if I['type'] == 'stop':
                if self.arrets.get(id(I), 0.) >= 2.: continue
                for k in range(T): rows.append((GS[k], p - S[k] - a * Ms[k], 'stop', k))
            elif I['type'] == 'feu':
                # les instants rouges (orange compris) de l'horizon, d'après le cycle donné
                rouge = [k for k in range(T) if W.feu(I, t0 + (k + 1) * DT)[0] != 'vert']
                if not rouge: continue
                kr = rouge[0]
                passe = S[kr] - a * Ms[kr] >= p + 1. and kr > 0
                if passe: rows.append((-GS[kr - 1], S[kr - 1] - a * Ms[kr - 1] - p, 'feu', kr - 1))
                else:
                    for k in rouge: rows.append((GS[k], p - S[k] - a * Ms[k], 'feu', k))
        for c in ctx.get('conflits', []):
            # céder : une zone occupée de t0 à t1 (une voiture qui croise, un piéton), avec MARGE_T de chaque côté. Comme au
            # feu : passer en entier avant (l'arrière au-delà de p_out), ou rester avant p_in tant qu'elle est occupée.
            # engagé (la zone commence 1 m après la ligne) : rien à décider (le piéton cède, la voiture est vue tôt) ; à moins
            # d'1 m au-delà (la voiture a rampé), rester où l'on est
            if M.s > c['p_in'] + 1.: continue
            pin = max(c['p_in'], M.s)
            occ = [k for k in range(T) if c['t0'] - MARGE_T <= t0 + (k + 1) * DT <= c['t1'] + MARGE_T]
            if not occ: continue
            kr = occ[0]
            passe = kr > 0 and S[kr - 1] - a * Ms[kr - 1] >= c['p_out'] - .5
            if passe: rows.append((-GS[kr - 1], S[kr - 1] - a * Ms[kr - 1] - c['p_out'], 'cede', kr - 1))
            else:
                for k in occ: rows.append((GS[k], pin - S[k] - a * Ms[k], 'cede', k))
        if ctx['devant'] is not None:
            # au premier pas, le pire : il freine à fond dès maintenant (son point d'arrêt ne bouge pas s'il le fait) ; au-delà,
            # on le prévoit à vitesse constante. Chaque pas est revérifié au pas suivant, au pire : c'est la règle RSS.
            gap, vl = ctx['devant']
            for k in range(T):
                L = M.s + gap + vl * DT * k + vl * vl / (2 * BLEAD) - D0
                vv = V[k] + a * Mv[k]
                g = GS[k] + (REACTION + vv / BEGO) * GV[k]
                rows.append((g, L - (S[k] + a * Ms[k] + REACTION * vv + vv * vv / (2 * BEGO)), 'devant', k))
        return rows

    def __call__(self, v, up, avec_marge=True):
        """La recommandation : le plan U, son statut ('garanti', 'repli a', 'echec'), et ce qu'il faut pour la page."""
        M = self.M; s0 = M.s; E, o = self.E, self.o
        U = jnp.clip(jnp.concatenate([self.U[1:], self.U[-1:]]), ULO, UHI)
        if v < 1. and at(self.Rg['vdes'], M.s) > 3.: U = jnp.maximum(U, .8)   # à l'arrêt, partir d'un plan qui démarre
        w = {k: POIDS[k] * (1 + 2 * self.crit.get(k if k != 'acoups' else 'confort', 0.)) for k in POIDS}
        statut, info = 'echec', {}
        for it in range(N_SQP):
            V, S, Ee, eps, g, GV, GS, GE = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U, self.eps0)]
            Mv = np.cumsum(eps[:, 0]) * avec_marge; Ms = np.cumsum(Mv) * DT
            vdes = np.array([at(self.Rg['vdes'], s) for s in S])
            du = cp.Variable(T); Un = np.asarray(U) + du
            # l'énergie : celle du plan, moins ce qu'il laisse en fin d'horizon (vitesse, altitude), compté à ce que ça coûte
            # de l'acquérir (appris sur les démonstrations). Sans ce terme, freiner sur 10 s paraît un gain (on récupère),
            # et la relance d'après l'horizon ne coûte rien : le plan serait myope.
            al, be = self.vt; zT = float(np.interp(S[-1], np.arange(len(self.Rg['z'])), self.Rg['z']))
            pT = float(np.interp(S[-1], np.arange(len(self.Rg['z'])), np.asarray(self.Rg['pente'])))
            reste = al * (V[-1] ** 2 + 2 * V[-1] * GV[-1] @ du) + be * (zT + pT * GS[-1] @ du)
            cout = (w['progres'] * cp.sum_squares(cp.pos(vdes - (V + GV @ du)))
                    + w['energie'] * (cp.sum(Ee + GE @ du) - reste) / 10.
                    + w['confort'] * cp.sum_squares(Un) / 4. + w['acoups'] * cp.sum_squares(cp.diff(cp.hstack([np.array([up]), Un]))) / 4.
)
            base = [Un >= ULO, Un <= UHI, cp.abs(du) <= RAYON]
            r = None
            for a in ((1.,) + FRACTIONS if avec_marge else (0.,)):
                rows = self.contraintes(V, S, Mv, Ms, a, GV, GS)
                # sans marge, chaque contrainte a son propre écart, payé cher : si l'état est déjà hors sûreté (le conducteur
                # arrive trop vite), le plan rétablit au plus vite au lieu de répartir l'écart partout
                ek = cp.Variable(len(rows), nonneg=True) if a == 0. else None
                # une petite réserve (TOL) dans le QP : la linéarisation (v², positions) laisse sinon un plan final qui manque la
                # contrainte de quelques centimètres, et la revérification le déclasse
                cons = base + [g @ du <= b - TOL[nom] + (ek[i] if a == 0. else 0.) for i, (g, b, nom, _) in enumerate(rows)]
                pb = cp.Problem(cp.Minimize(cout + (1e3 * cp.sum(ek) if a == 0. else 0.)), cons)
                try: pb.solve(solver=cp.CLARABEL)
                except cp.SolverError: continue
                if pb.status in ('optimal', 'optimal_inaccurate') and (a > 0 or float(ek.value.max()) < 1e-3):
                    r = (a, du.value, rows); break
                if a == 0. and pb.status in ('optimal', 'optimal_inaccurate'): r = (a, du.value, rows); break
            if r is None:
                if os.environ.get('DEBUG'): print('echec', it, pb.status, flush=True)
                statut = 'echec'; break
            a, d, rows = r; U = jnp.clip(U + jnp.array(d), ULO, UHI)
            statut = 'garanti' if a == 1. and avec_marge else f'repli {a}'
            # même sans marge, des écarts : aucun plan ne tient la sûreté d'après le modèle (état déjà hors sûreté, ou modèle
            # qui ne sait pas freiner assez) ; le système rendra la main
            if a == 0. and avec_marge and float(np.sum(ek.value)) > 1e-2: statut = 'intenable'
        # revérification sur le modèle, au plan final
        V, S, Ee, eps, g, GV, GS, GE = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U, self.eps0)]
        Mv = np.cumsum(eps[:, 0]) * avec_marge; Ms = np.cumsum(Mv) * DT
        rows = self.contraintes(V, S, Mv, Ms, 1., GV, GS); jeu = min([b for _, b, _, _ in rows] + [10.])
        if statut == 'garanti' and jeu < -1e-3: statut = 'invérifié'
        rapproche = 0.
        if RAPPROCHE and avec_marge and RANG[statut] <= 1 and g[0] < .5:
            # le premier pas sort de la région des agents : l'optimiseur a choisi une consigne qu'ils n'ont pas vue (le
            # résultat L3). Avant de rendre la main, on ramène la première consigne vers la dernière jouée (couverte : les
            # agents viennent d'en apprendre), le reste du plan inchangé ; on garde le premier plan dont le premier pas est
            # couvert et dont le jeu à pleine marge n'est pas pire. Seulement si le plan tenait sa marge (garanti, ou presque) : en repli,
            # la voiture est déjà hors sûreté, et freiner moins fort pour rester connu serait pire. Sinon, il rend la main.
            for f in (.75, .5, .25, 0.):
                U2 = U.at[0].set(f * float(U[0]) + (1 - f) * up)
                V2, S2, E2, eps2, g2, GV2, GS2, _ = [np.asarray(x) for x in lin(E, o, self.Rg, jnp.float64(v), jnp.float64(up), jnp.float64(s0), U2, self.eps0)]
                if g2[0] < .5: continue
                Mv2 = np.cumsum(eps2[:, 0]); Ms2 = np.cumsum(Mv2) * DT
                jeux = {a: min([b for _, b, _, _ in self.contraintes(V2, S2, Mv2, Ms2, a, GV2, GS2)] + [10.]) for a in (1., .5, 0.)}
                st2 = 'garanti' if jeux[1.] >= -1e-3 else 'repli 0.5' if jeux[.5] >= -1e-3 else 'repli 0.0'
                if jeux[1.] >= min(jeu, 0.) - 1e-3:   # pas pire : le jeu à pleine marge ne baisse pas
                    U, V, S, Ee, eps, g, Mv, Ms, statut, rapproche = U2, V2, S2, E2, eps2, g2, Mv2, Ms2, st2, 1 - f
                    rows = self.contraintes(V, S, Mv, Ms, 1., GV2, GS2); jeu = jeux[1.]; break
        self.U = U
        return np.asarray(U), dict(statut=statut, V=V, S=S, E=Ee, eps=eps, g=g, Mv=Mv, Ms=Ms, jeu=jeu, rapproche=rapproche,
                                   serrees=sorted({n for _, b, n, _ in rows if b < .5}))


# ------------------------------------------------------------------ un trajet
def trajet(graine, E, o, eps0, mode='partage', apprend=True, rng=None, bruit=.15, vk=1., trace=False, tmax=900., vt=(0., 0.)):
    """mode : 'conducteur' (le conducteur seul ; les agents regardent) ou 'partage' (le conducteur suit la recommandation
    quand elle est garantie, et reprend la main sinon). Renvoie les agents et le journal."""
    rng = rng or np.random.default_rng(graine); M = W.Monde(graine, vehicule=VEHICULE, dense=DENSE)
    cond = W.Conducteur(M.R, rng, v0=vk, bruit=bruit, monde=M if DENSE else None); C = Conseil(E, o, M, eps0, vt) if mode == 'partage' else None
    up, a_prec, conso, rendu = 0., 0., .94 * CONSO_REF, 99
    J = dict(graine=graine, mode=mode, t=[], s=[], v=[], u=[], qui=[], statut=[], e=[], a=[], gamma=[], err=[], eps=[], crit=[],
             devant=[], viol=[], serrees=[], pietons=[], cede=[], rapport=[])
    pj = jax.jit(lambda E, v, up, u, pente: pas(E, o, v, up, u, pente, jnp.array(eps0)))
    while not M.fini and M.t < tmax:
        v = float(M.etat[0]); ud = cond(M.s, v, M.t, M.devant())
        if C is not None:
            U, info = C(v, up)
            # le système ne rend la main que s'il ne sait pas : le premier pas de son plan hors de la couverture de ses agents
            # (γ < ½), ou aucun plan. Garanti ou non, s'il sait, il conduit (un plan non garanti rétablit au mieux la sûreté).
            # pour reprendre, il faut que les 3 premiers pas soient couverts et que le conducteur ait eu la main 2 s au moins
            sait = info['statut'] not in ('echec', 'intenable') and float(info['g'][0]) >= .5
            # bloqué : à l'arrêt devant un stop pas encore marqué, sa marge de position l'empêche d'approcher la ligne ; il rend
            # la main (une demande de type blocage), le conducteur avance jusqu'à la ligne et marque l'arrêt, il reprend ensuite
            stop_ouvert = [I for I, _ in M.contexte()['inters'] if I['type'] == 'stop' and C.arrets.get(id(I), 0.) < 2. and 6 < I['s'] - 3 - M.s < 30]
            # plus généralement : arrêté depuis plus de 3 s sans rien qui le retienne (feu rouge ou orange proche, véhicule de
            # devant proche, ligne d'un stop pas encore marqué à moins de 6 m), sa marge lui interdit d'avancer avec garantie
            # (dans un virage serré, par exemple) : il rend la main jusqu'à ce que le conducteur ait relancé la voiture (3 m/s)
            C.immobile = C.immobile + DT if v < .5 else 0.
            dvt = M.devant()
            tient = any(-1 < I['s'] - 3 - M.s and ((I['type'] == 'feu' and I['s'] - 3 - M.s < 40 and c[0] != 'vert') or
                                                   (I['type'] == 'stop' and I['s'] - 3 - M.s < 6 and C.arrets.get(id(I), 0.) < 2.))
                        for I, c in M.contexte()['inters']) or (dvt is not None and dvt[0] < 15) or \
                   any(c['p_in'] - M.s < 15 and c['t0'] - M.t < 8 for c in M.contexte()['conflits'])   # on cède : quelqu'un arrive ou passe
            if C.immobile > 3. and not tient and C.bloque is None: C.bloque = id(stop_ouvert[0]) if stop_ouvert else 'marge'
            if C.bloque is not None and (v > 3. if C.bloque == 'marge' else C.arrets.get(C.bloque, 0.) >= 2.): C.bloque = None
            sait = sait and C.bloque is None
            reprend = sait and float(np.min(info['g'][:3])) >= .5 and rendu >= 4
            if sait and (not J['qui'] or J['qui'][-1] == 'systeme' or reprend): u, qui, rendu = float(U[0]), 'systeme', 0
            else: u, qui, rendu = ud, 'conducteur', rendu + 1
            for I, _ in M.contexte()['inters']:      # le stop marqué, vu par le système
                if I['type'] == 'stop' and abs(I['s'] - 3 - M.s) < 6 and v < .5: C.arrets[id(I)] = C.arrets.get(id(I), 0.) + DT
        else: u, qui, info = ud, 'conducteur', None
        demande = C is not None and qui == 'conducteur' and bool(J['qui']) and J['qui'][-1] == 'systeme'
        if demande: M0, Uc, bloc = copy.deepcopy(M), np.asarray(U), C.bloque is not None
        cz = [[round(c['p_in'], 1), round(c['p_out'], 1), round(c['t0'], 2), round(c['t1'], 2), c['nature']] for c in M.conflits(M.s, v)]
        pente = M.pente(); v_av, s_av, dev = v, M.s, M.devant()
        vp, ep, epsp, gp = [np.asarray(x) for x in pj(E, jnp.float64(v), jnp.float64(up), jnp.float64(u), jnp.float64(pente))]
        e, aeff = M.step(u); v2 = float(M.etat[0])
        if apprend: E = K.apprend(E, o, entree(jnp.float64(v), jnp.float64(up), jnp.float64(u), jnp.float64(pente)), jnp.array([v2 - v, e / 1e3]) / EY)
        viol = violations(M, s_av, J['v'][-6:] + [v], dev, v2)
        if demande:   # le système vient de rendre la main : sans le conducteur, son plan aurait-il tenu ?
            J.setdefault('demandes', []).append(dict(i=len(J['t']), blocage=bloc, utile=bool(contrefactuel(M0, Uc, J['v'][-6:] + [v])),
                                                     statut=info['statut'], g0=float(info['g'][0])))
        conso = .98 * conso + .02 * (e / 3.6 / max(M.s - s_av, .05))   # Wh/m → glissant (Wh/km / 1000)
        jerk = (aeff - a_prec) / DT; a_prec = aeff
        crit = criticites(dict(v=v2, vdes=at(carte_cache(M)['vdes'], M.s), conso=conso,
                               a=aeff, j=jerk, jeu=info['jeu'] if info else 10., gamma=float(gp)))
        if C is not None: C.crit = crit
        for k, x in (('t', M.t), ('s', M.s), ('v', v2), ('u', u), ('qui', qui), ('statut', info['statut'] if info else 'conducteur'),
                     ('e', e / 1e3), ('a', aeff), ('gamma', float(gp)), ('err', [abs(v2 - float(vp)), abs(e / 1e3 - float(ep))]),
                     ('eps', epsp.tolist()), ('crit', crit), ('devant', list(dev) if dev else None), ('viol', viol),
                     ('serrees', info['serrees'] if info else []), ('pietons', M.scene()), ('cede', cz),
                     ('rapport', W.RAPPORT[0] if M.ve.get('type') == 'essence' else 0)):
            J[k].append(x)
        if trace and info: J.setdefault('plan', []).append(dict(V=info['V'].round(3).tolist(), S=info['S'].round(2).tolist(), Mv=info['Mv'].round(3).tolist(), g=info['g'].round(2).tolist()))
        up = u
    J['duree'] = M.t; J['distance'] = M.s; J['energie'] = float(sum(J['e']))   # kJ
    return E, J


def violations(M, s_av, vs, dev, v2):
    """La sûreté réalisée sur le pas qui vient d'être joué : vitesse permise, distance de sécurité, feux et stops franchis,
    priorité refusée (dans le carrefour pendant qu'une voiture y passe), piéton (sur le passage pendant qu'il traverse)."""
    viol = []
    if v2 > fen(carte_cache(M)['vmax'], s_av, M.s) + .3: viol.append('vitesse')
    if dev is not None and dev[0] < max(v2 * .5, 2.): viol.append('devant')
    for I in M.R['inters']:
        p = I['s'] - 3.
        if s_av <= p < M.s:
            if I['type'] == 'feu' and W.feu(I, M.t)[0] == 'rouge': viol.append('feu rouge')
            if I['type'] == 'stop' and min(vs) > 1.: viol.append('stop')
    viol += M.occupe(s_av, M.s, M.t - DT, M.t)
    return viol


def contrefactuel(M0, U, vs, n=8):
    """Une copie du monde où personne ne reprend la main : on y joue le plan du système 4 s, et l'on dit s'il sort de la
    sûreté. Une demande de main est utile si oui, fausse alerte sinon."""
    M = copy.deepcopy(M0); vs = list(vs)
    for k in range(min(n, len(U))):
        s_av, dev = M.s, M.devant(); M.step(float(U[k])); v2 = float(M.etat[0]); vs = vs[-6:] + [v2]
        if violations(M, s_av, vs, dev, v2): return True
        if M.fini: break
    return False


def bilan_demandes(J):
    """Demandes de main : utiles (le plan seul serait sorti de la sûreté), fausses alertes ; et manquées : un pas hors sûreté
    joué par le système (il conduisait, il n'a pas demandé la main)."""
    D = J.get('demandes', []); manquees = sum(1 for i, v in enumerate(J['viol']) if v and J['qui'][i] == 'systeme')
    return dict(demandes=len(D), utiles=sum(d['utile'] for d in D), fausses=sum(not d['utile'] and not d.get('blocage') for d in D),
                blocages=sum(bool(d.get('blocage')) for d in D), manquees=manquees)


_CACHE = {}
def carte_cache(M):
    if _CACHE.get('R') is not M.R: _CACHE.update(R=M.R, c=carte(M.R))   # la route elle-même, pas son id : Python réutilise les adresses
    return _CACHE['c']


def resume(J):
    n = len(J['t']); sys_ = sum(q == 'systeme' for q in J['qui']); dem = sum(1 for i in range(1, n) if J['qui'][i] == 'conducteur' and J['qui'][i - 1] == 'systeme')
    st = J['statut']; viol = sum(bool(v) for v in J['viol'])
    a = np.array(J['a']); jk = np.diff(a) / DT
    return (f"{J['mode']:10s} route {J['graine']:3d} | {J['distance']:5.0f} m en {J['duree']:4.0f} s | {(f"{J['energie'] / 3.6 / J['distance'] * 1e2:5.1f} kWh/100 km" if VEHICULE == 've' else f"{J['energie'] * 1e3 / W.PCI / J['distance'] * 1e5:5.2f} L/100 km")} | "
            f"système {sys_ / n:4.0%} (demandes {dem} : {bilan_demandes(J)['utiles']} utiles, {bilan_demandes(J)['fausses']} fausses, {bilan_demandes(J)['blocages']} blocages, {bilan_demandes(J)['manquees']} pas manqués) | garantis {st.count('garanti') / n:4.0%} | γ {np.mean(J['gamma']):.2f} | "
            f"pas hors sûreté {viol} ({', '.join(sorted({x for v in J['viol'] for x in v}))}) | |a| {np.abs(a).mean():.2f} à-coups {np.sqrt((jk ** 2).mean()):.2f}")


def chiffres(J):
    n = len(J['t']); a = np.array(J['a'])
    return dict(duree=J['duree'], distance=J['distance'], kwh100=J['energie'] / 3.6 / J['distance'] * 1e2, l100=J['energie'] * 1e3 / W.PCI / J['distance'] * 1e5, systeme=sum(q == 'systeme' for q in J['qui']) / n,
                garantis=J['statut'].count('garanti') / n, hors_surete=sum(bool(v) for v in J['viol']),
                hors_surete_systeme=sum(bool(v) for i, v in enumerate(J['viol']) if J['qui'][i] == 'systeme'),
                acc=float(np.abs(a).mean()), acoups=float(np.sqrt(((np.diff(a) / DT) ** 2).mean())), **bilan_demandes(J))


def valeur_terminale(journaux):
    """Ce que coûte, en kJ, d'acquérir de la vitesse et de l'altitude : une régression sur les pas des démonstrations,
    énergie ≈ α Δ(v²) + β Δz + γ DT + δ v³ DT (le dernier terme absorbe la traînée). On n'en garde que α et β."""
    X, y = [], []
    for J in journaux:
        if J['mode'] != 'conducteur': continue
        z = W.route(J['graine'])['z']; s = np.array(J['s']); v = np.array(J['v']); e = np.array(J['e'])
        zs = np.interp(s, np.arange(len(z)), z); v1 = np.concatenate([[0.], v[:-1]]); z1 = np.concatenate([[zs[0]], zs[:-1]])
        X.append(np.stack([v ** 2 - v1 ** 2, zs - z1, np.full_like(v, DT), ((v + v1) / 2) ** 3 * DT], 1)); y.append(e)
    c = np.linalg.lstsq(np.concatenate(X), np.concatenate(y), rcond=None)[0]
    return [float(c[0]), float(c[1])]


def eps_a_priori(journaux):
    """L'erreur de l'a priori « rien ne bouge » : le quantile 95 % de |Δv| et de l'énergie d'un pas, vus en démonstration."""
    dv = np.concatenate([np.abs(np.diff([0.] + J['v'])) for J in journaux]); e = np.concatenate([np.abs(J['e']) for J in journaux])
    return (np.array([np.quantile(dv, .95), np.quantile(e, .95)]) / np.asarray(EY)).tolist()


if __name__ == '__main__':
    quoi = sys.argv[1]; G = int(os.environ.get('GRAINE', 0)); NOM = os.environ.get('NOM', '')
    fm = os.path.join(DONNEES, f'vitesse-modele-{G}{NOM}.npz'); fj = os.path.join(DONNEES, f'vitesse-apprentissage-{G}{NOM}.json')
    if quoi == 'apprend':
        E, o = nouveau(); rng = np.random.default_rng(G); journaux = []; t0 = time.time()
        routes = [1000 * (G + 1) + i for i in range(int(os.environ.get('DEMOS', 10)) + int(os.environ.get('PARTAGES', 20)))]   # routes d'apprentissage (les routes 11 à 15 sont réservées à la mesure)
        for i, r in enumerate(routes):
            mode = 'conducteur' if i < int(os.environ.get('DEMOS', 10)) else 'partage'
            eps0 = eps_a_priori(journaux) if journaux else [1., 1.]
            if mode == 'conducteur': E, J = trajet(r, E, o, eps0, 'conducteur', rng=rng, bruit=.3, vk=float(rng.uniform(.85, 1.05)))
            else: E, J = trajet(r, E, o, eps0, 'partage', rng=rng, vt=valeur_terminale(journaux))
            journaux.append(J)
            np.savez(fm, **{k: np.asarray(x) for k, x in E.items()})
            json.dump(dict(eps_a_priori=eps_a_priori([j for j in journaux if j['mode'] == 'conducteur']), valeur_terminale=valeur_terminale(journaux),
                           journaux=[resume(j) for j in journaux]), open(fj, 'w'))
            print(f'{i:2d}', resume(J), f'agents {K.nb(E)} {time.time() - t0:.0f}s', flush=True)
    if quoi == 'mesure':   # une seule fois, sur les routes réservées : le conducteur seul, puis le partage (les agents apprennent en route)
        E0, o = nouveau(); z = np.load(fm); E0 = {k: jnp.array(z[k]) if k in z else E0[k] for k in E0}
        eps0 = json.load(open(fj))['eps_a_priori']; vt = json.load(open(fj))['valeur_terminale']; R = []
        for r in [int(x) for x in os.environ.get('ROUTES', '11,12,13,14,15').split(',')]:
            _, Jc = trajet(r, E0, o, eps0, 'conducteur', apprend=False, rng=np.random.default_rng(r))
            E, Jp = trajet(r, E0, o, eps0, 'partage', apprend=True, rng=np.random.default_rng(r), vt=vt)
            print(resume(Jc), flush=True); print(resume(Jp), flush=True)
            R.append(dict(route=r, conducteur=chiffres(Jc), partage=chiffres(Jp)))
        json.dump(R, open(os.path.join(DONNEES, f'vitesse-mesure-{G}{NOM}{os.environ.get("ETIQUETTE", "")}.json'), 'w'), indent=1)
