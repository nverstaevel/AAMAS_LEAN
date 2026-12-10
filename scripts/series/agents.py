"""Agents contexte qui corrigent un modèle de prévision de base, en ligne, sans fuite (vérité disponible H pas plus tard).

Chaque variable de chaque pas est un échantillon (agents partagés entre les variables, comme les modèles « channel-independent »).
Un agent = un hyper-rectangle sur un contexte réduit (TimeCIEL : activé, voisin, étendre, rétracter, créer, détruire)
          + une régression linéaire locale à oubli (moindres carrés récursifs) qui prédit l'erreur du modèle de base sur l'horizon
          + l'erreur qu'il annonce, par pas d'horizon, et celle du modèle de base sur les mêmes échantillons (son utilité).
Criticité d'un agent : son erreur rapportée à celle du modèle de base là où il agit (> 1 : il nuit ; détruit s'il le reste).
Intervalles : l'erreur annoncée, multipliée par une échelle conforme adaptative par pas d'horizon (AMAS/Conforme.lean), mise à
jour avec le même retard H que la vérité.

usage : venv/bin/python agents.py ETTh2 TCN 24 [graines]   (réglages par variables d'environnement, voir P)"""
import os, sys, json, math
import numpy as np, torch

ICI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(ICI, 'donnees')
E = lambda k, v: type(v)(os.environ.get(k, v))
P = dict(R=E('R', 0.5),            # côté initial d'un agent, en écarts-types du contexte
         VOIS=E('VOIS', 0.25),     # rayon du voisinage, en écarts-types
         LAM=E('LAM', 0.995),      # oubli des moindres carrés récursifs (par échantillon vu)
         EMA=E('EMA', 0.02),       # pas des moyennes glissantes d'erreur
         TAU=E('TAU', 2.0),        # « mauvais » : erreur > TAU × erreur annoncée
         NMIN=E('NMIN', 20),       # échantillons avant qu'un agent ait le droit de corriger
         CAP=E('CAP', 512),        # agents au plus
         DETR=E('DETR', 1.1),      # criticité au-delà de laquelle un agent mûr est détruit
         ALPHA=E('ALPHA', 0.1),    # taux de ratés visé des intervalles (90 %)
         GAMMA=E('GAMMA', 0.02),   # pas de l'échelle conforme (logarithme)
         RIDGE=E('RIDGE', 10.0),   # a priori des moindres carrés (P0 = I / RIDGE)
         SEUL=E('SEUL', 0),        # 1 : un seul agent qui couvre tout (ablation : un correcteur global)
         PROCHE=E('PROCHE', 0),    # 1 : sans agent actif ni voisin, l'agent mûr et utile le plus proche corrige (TimeCIEL)
         REPLI=E('REPLI', 0))      # 1 : sans aucun agent, prévoir la dernière valeur (situation jamais vue)    # 1 : sans agent actif ni voisin, l'agent mûr et utile le plus proche corrige (TimeCIEL)        # 1 : un seul agent qui couvre tout (ablation : un correcteur global)
DEV = torch.device(os.environ.get('DEVICE', 'cpu')); T = torch.float64 if DEV.type == 'cpu' else torch.float32


def contexte(x, m, r_connu):
    """Contexte par (échantillon, variable) : heure, dernière valeur, erreur moyenne et dernière erreur connues du modèle de base.
    x (N, L, C), m (N, L, 7), r_connu (N, H, C) -> (N, C, 4)"""
    N, L, C = x.shape
    h = np.repeat(m[:, -1, 1:2] / 23., C, axis=1)
    return np.stack([h, x[:, -1, :], r_connu.mean(1), r_connu[:, -1, :]], -1)


class Agents:
    def __init__(self, d, H, cap, ech):
        self.d, self.H, self.cap, self.ech = d, H, cap, torch.as_tensor(ech, dtype=T, device=DEV)
        z = lambda *s: torch.zeros(*s, dtype=T, device=DEV)
        self.lo, self.hi = z(cap, d), z(cap, d); self.vivant = torch.zeros(cap, dtype=torch.bool, device=DEV)
        self.W = z(cap, d + 1, H); self.Pm = z(cap, d + 1, d + 1)
        self.err = z(cap, H); self.err_base = z(cap, H); self.n = z(cap)

    def _phi(self, c): return torch.cat([c, torch.ones(1, dtype=T, device=DEV)])

    def actifs(self, c):
        return self.vivant & ((self.lo <= c) & (c <= self.hi)).all(1)

    def voisins(self, c):
        v = P['VOIS'] * self.ech
        return self.vivant & ((self.lo - v <= c) & (c <= self.hi + v)).all(1)

    def creer(self, c, r, rb):
        libres = (~self.vivant).nonzero().flatten()
        if len(libres) == 0:   # plein : on détruit le plus critique
            crit = torch.where(self.vivant, self.err.mean(1) / self.err_base.mean(1).clamp_min(1e-9), -1.)
            i = int(crit.argmax())
        else: i = int(libres[0])
        demi = P['R'] * self.ech / 2
        self.lo[i], self.hi[i] = c - demi, c + demi; self.vivant[i] = True
        self.W[i] = 0; self.Pm[i] = torch.eye(self.d + 1, dtype=T, device=DEV) / P['RIDGE']
        self.err[i] = rb ** 2; self.err_base[i] = rb ** 2; self.n[i] = 0
        self.maj(torch.tensor([i], device=DEV), c, r, rb)
        return i

    def maj(self, I, c, r, rb):
        """Moindres carrés récursifs à oubli, et erreurs glissantes (annoncée, et du modèle de base), pour les agents I."""
        phi = self._phi(c)                                     # (d+1,)
        Wi, Pi = self.W[I], self.Pm[I]                         # (k, d+1, H), (k, d+1, d+1)
        e = r - torch.einsum('d,kdh->kh', phi, Wi)             # erreur de l'agent avant mise à jour (k, H)
        a = P['EMA']
        self.err[I] = (1 - a) * self.err[I] + a * e ** 2; self.err_base[I] = (1 - a) * self.err_base[I] + a * rb ** 2
        Pp = torch.einsum('kij,j->ki', Pi, phi); g = Pp / (P['LAM'] + Pp @ phi)[:, None]
        self.W[I] = Wi + g[:, :, None] * e[:, None, :]
        self.Pm[I] = (Pi - g[:, :, None] * Pp[:, None, :]) / P['LAM']
        self.n[I] += 1
        return e

    def etendre(self, i, c):
        marge = 0.05 * (self.hi[i] - self.lo[i])
        self.lo[i] = torch.minimum(self.lo[i], c - marge); self.hi[i] = torch.maximum(self.hi[i], c + marge)

    def retracter(self, i, c):
        """Sortir c de l'agent i par la plus petite perte de volume : la dimension où c est le plus près d'un bord."""
        lo, hi = self.lo[i], self.hi[i]; cote = (hi - lo).clamp_min(1e-9)
        dlo, dhi = (c - lo) / cote, (hi - c) / cote
        j = int(torch.minimum(dlo, dhi).argmin())
        if dlo[j] <= dhi[j]: self.lo[i, j] = c[j] + 1e-6 * cote[j]
        else: self.hi[i, j] = c[j] - 1e-6 * cote[j]
        if self.hi[i, j] <= self.lo[i, j]: self.vivant[i] = False

    def predire(self, c):
        """Correction proposée, erreur annoncée (H,), statut."""
        mur = self.vivant & (self.n >= P['NMIN']) & (self.err.mean(1) < self.err_base.mean(1))   # mûrs et utiles
        for statut, S in (('actif', self.actifs(c)), ('voisin', self.voisins(c))):
            S = S & mur
            if S.any():
                w = 1. / self.err[S].mean(1).clamp_min(1e-9)
                corr = torch.einsum('d,kdh->kh', self._phi(c), self.W[S])
                return (w[:, None] * corr).sum(0) / w.sum(), (w[:, None] * self.err[S]).sum(0) / w.sum(), statut
        if P['PROCHE'] and mur.any():
            dist = ((self.lo - c).clamp_min(0) + (c - self.hi).clamp_min(0)) / self.ech
            dist = torch.where(mur, dist.norm(dim=1), torch.inf); i = int(dist.argmin())
            return self._phi(c) @ self.W[i], self.err[i], 'proche'
        # pourquoi personne : aucun agent, ou des agents pas mûrs, ou mûrs mais pas utiles
        ici = self.actifs(c) | self.voisins(c)
        if not ici.any(): return None, None, 'base:aucun'
        if not (ici & (self.n >= P['NMIN'])).any(): return None, None, 'base:jeune'
        return None, None, 'base:inutile'

    def apprendre(self, c, r, rb):
        """Un échantillon dont la vérité vient d'arriver : contexte c (d,), erreur du modèle de base r (H,), rb = r."""
        A = self.actifs(c)
        if A.any():
            I = A.nonzero().flatten(); e = self.maj(I, c, r, rb)
            mauvais = (e ** 2).mean(1) > P['TAU'] ** 2 * self.err[I].mean(1)
            for i in I[mauvais & (self.n[I] >= P['NMIN'])].tolist(): self.retracter(i, c)
        else:
            V = self.voisins(c)
            if V.any():
                I = V.nonzero().flatten(); phi = self._phi(c)
                e = r - torch.einsum('d,kdh->kh', phi, self.W[I]); q = (e ** 2).mean(1)
                j = int(q.argmin()); i = int(I[j])
                if q[j] <= P['TAU'] ** 2 * self.err[i].mean(): self.etendre(i, c); self.maj(torch.tensor([i], device=DEV), c, r, rb)
                else: self.creer(c, r, rb)
            else: self.creer(c, r, rb)
        # détruire les agents mûrs devenus nuisibles (criticité > DETR)
        crit = self.err.mean(1) / self.err_base.mean(1).clamp_min(1e-9)
        self.vivant &= ~((self.n >= 3 * P['NMIN']) & (crit > P['DETR']))


def run(jeu, modele, H, graine):
    d = np.load(os.path.join(D, f'base-{jeu}-{modele}-{H}-{graine}.npz'))
    # la validation sort mélangée du chargeur : on la remet dans l'ordre du temps (jour de l'année, heure)
    o = np.lexsort((d['m_val'][:, 0, 1], d['m_val'][:, 0, 4]))
    X = np.concatenate([d['x_val'][o], d['x_test']]); M = np.concatenate([d['m_val'][o], d['m_test']])
    Y = np.concatenate([d['y_val'][o], d['y_test']]); Pb = np.concatenate([d['p_val'][o], d['p_test']])
    nv = len(o); N, _, C = Y.shape; R = Y - Pb
    # erreur connue au moment de prévoir l'échantillon k : celle de l'échantillon k-H (sa vérité est dans x_k) ; au début du
    # test, la validation finit 24 pas avant : on reste prudent et on ne prend que ce qui est connu dans chaque segment
    Rc = np.zeros_like(R)
    for k in range(N):
        j = k - H; seg = 0 if k < nv else nv
        if j >= seg: Rc[k] = R[j]
        elif k >= nv and nv > 0: Rc[k] = R[nv - 1]   # toute la validation est connue au début du test
    Cx = contexte(X, M, Rc)                                         # (N, C, 4)
    ech = Cx[:nv].reshape(-1, Cx.shape[-1]).std(0) + 1e-9          # échelles du contexte, sur la validation
    ag = Agents(Cx.shape[-1], H, P['CAP'], ech)
    if P['SEUL']: ag.R_tout = True
    t = lambda a: torch.as_tensor(a, dtype=T, device=DEV)
    log_s = torch.zeros(H, dtype=T, device=DEV)                     # échelle conforme par pas d'horizon
    sig_base = torch.full((H,), float((R[:nv] ** 2).mean()), dtype=T, device=DEV)
    pred = np.array(Pb); demi = np.zeros_like(Pb); statut = np.empty((N, C), dtype=object); attente = []
    for k in range(N):
        # 1) apprendre de l'échantillon dont la vérité vient d'arriver (k-H), et mettre à jour l'échelle conforme
        j = k - H
        if j >= 0:
            for cc in range(C):
                cj, rj = t(Cx[j, cc]), t(R[j, :, cc])
                if P['SEUL']:
                    if not ag.vivant.any():
                        i = ag.creer(cj, rj, rj); ag.lo[i] = -1e9; ag.hi[i] = 1e9
                    else: ag.maj(torch.tensor([0], device=DEV), cj, rj, rj)
                else: ag.apprendre(cj, rj, rj)
                rate = torch.as_tensor(np.abs(Y[j, :, cc] - pred[j, :, cc]) > demi[j, :, cc], device=DEV)
                log_s += P['GAMMA'] * (rate.to(T) - P['ALPHA']) / max(C, 1)
                sig_base = (1 - P['EMA'] / C) * sig_base + P['EMA'] / C * rj ** 2
        # 2) prévoir l'échantillon k
        for cc in range(C):
            corr, err, st = ag.predire(t(Cx[k, cc]))
            if corr is not None: pred[k, :, cc] = Pb[k, :, cc] + corr.cpu().numpy(); s2 = err
            elif P['REPLI'] and st == 'base:aucun': pred[k, :, cc] = X[k, -1, cc]; s2 = sig_base   # personne : la dernière valeur
            else: s2 = sig_base
            demi[k, :, cc] = (torch.exp(log_s) * s2.sqrt() * 1.645).cpu().numpy(); statut[k, cc] = st
    te = slice(nv, N); e, eb = pred[te] - Y[te], Pb[te] - Y[te]; st = statut[te]
    res = dict(graine=graine, mse=float((e ** 2).mean()), mae=float(np.abs(e).mean()), mse_base=float((eb ** 2).mean()),
               mae_base=float(np.abs(eb).mean()), couverture=float((np.abs(e) <= demi[te]).mean()),
               largeur=float(2 * demi[te].mean()), agents=int(ag.vivant.sum()))
    naif = np.repeat(X[te][:, -1:, :], H, axis=1) - Y[te]                 # la dernière valeur, répétée
    res['mse_naif'] = float((naif ** 2).mean())
    for s in ('actif', 'voisin', 'proche', 'base:aucun', 'base:jeune', 'base:inutile'):
        msk = (st == s)
        if msk.any():
            res[f'part_{s}'] = float(msk.mean())
            res[f'mse_si_{s}'] = float((e.transpose(0, 2, 1)[msk] ** 2).mean()); res[f'mse_base_si_{s}'] = float((eb.transpose(0, 2, 1)[msk] ** 2).mean())
            res[f'mse_naif_si_{s}'] = float((naif.transpose(0, 2, 1)[msk] ** 2).mean())
    return res


if __name__ == '__main__':
    jeu, modele, H = sys.argv[1], sys.argv[2], int(sys.argv[3])
    graines = [int(g) for g in (sys.argv[4].split(',') if len(sys.argv) > 4 else ['0', '1', '2'])]
    R_ = [run(jeu, modele, H, g) for g in graines]
    for r in R_: print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
    moy = lambda k: np.mean([r[k] for r in R_])
    print(f"moyenne : MSE {moy('mse'):.4f} (base {moy('mse_base'):.4f}), MAE {moy('mae'):.4f} (base {moy('mae_base'):.4f}), "
          f"couverture {moy('couverture'):.3f} (visée {1 - P['ALPHA']:.2f}), largeur {moy('largeur'):.3f}")
