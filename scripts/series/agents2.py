"""Version 2 : un AMAS de prévision en ligne, sans fuite (la vérité d'un échantillon arrive H pas plus tard).

Trois sortes d'agents, chacun avec sa criticité :
- les agents SOURCES (le modèle de base, la dernière valeur) proposent une prévision. Criticité : leur erreur récente, par variable
  et par pas d'horizon.
- les agents CONTEXTE (un hyper-rectangle sur la situation, à la TimeCIEL) apprennent localement combien croire chaque source et ce
  qui reste à corriger : ŷ_h = n_h + a_h (p_h − n_h) + w_hᵀφ + b_h, moindres carrés récursifs à oubli, par pas d'horizon h.
  Criticité : leur erreur rapportée à celle de la meilleure source sur les mêmes échantillons (> 1 : l'agent nuit).
  Situations non coopératives et leur résolution : incompétence (personne ne couvre) → créer ; un voisin bon → s'étendre ;
  inexactitude (actif et mauvais) → se rétracter ; inutilité durable (criticité > DETR) → disparaître.
- l'agent PRÉVISION décide : s'il y a des agents contexte mûrs et utiles, leur avis pondéré par l'inverse de leur erreur ;
  sinon il passe la main à la source la moins critique (par pas d'horizon). Criticité : l'erreur annoncée, qui donne l'intervalle,
  calibré par une échelle conforme adaptative par pas d'horizon (AMAS/Conforme.lean). Le pas h d'un échantillon est vérifié h heures
  plus tard (la valeur arrive dans la fenêtre d'entrée) : l'échelle du pas h et la criticité des sources s'en servent dès ce moment
  (RETARD='pas' ; RETARD='H' : tout attendre H pas, comme le banc). Sa surprise à un pas, l'écart entre la valeur arrivée et sa
  prévision d'une heure plus tôt, rapportée à la demi-largeur annoncée : au-dessus de ALARME, ses agents contexte se trompent ici et
  maintenant (inexactitude) ; elle passe la main à la dernière valeur pendant DUREE heures (statut « alarme »). ALARME=0 (défaut) :
  la surprise est mesurée, sans agir (sur ETTh2, agir ne gagne rien : le repli couvre déjà ces situations).

usage : venv/bin/python agents2.py ETTh2 TCN 24 [graines]  ;  SAUVE=1 écrit donnees/v2-<jeu>-<modèle>-<H>-<graine>.npz"""
import os, sys, json
import numpy as np, torch

ICI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(ICI, 'donnees')
E = lambda k, v: type(v)(os.environ.get(k, v))
P = dict(R=E('R', 0.5), VOIS=E('VOIS', 0.25), LAM=E('LAM', 0.995), EMA=E('EMA', 0.02), TAU=E('TAU', 1.5), NMIN=E('NMIN', 20),
         CAP=E('CAP', 4096), DETR=E('DETR', 1.1), ALPHA=E('ALPHA', 0.1), GAMMA=E('GAMMA', 0.02), RIDGE=E('RIDGE', 10.0),
         EMA_SRC=E('EMA_SRC', 0.01), SAUVE=E('SAUVE', 0),
         REPLI=E('REPLI', 'naif'), EMA_INC=E('EMA_INC', 0.05),
         RETARD=E('RETARD', 'pas'), ALARME=E('ALARME', 0.0), DUREE=E('DUREE', 24), PLANCHER=E('PLANCHER', 0.1))   # criticité des sources au repli : 'inconnu' (apprise sur les replis), 'recent', 'global', 'naif'
DEV = torch.device(os.environ.get('DEVICE', 'cpu')); T = torch.float64 if DEV.type == 'cpu' else torch.float32
SOURCES = ('modèle', 'dernière valeur')
STATUTS = ('actif', 'voisin', 'repli', 'alarme')


class Contexte:
    """Les agents contexte. d : dimension de la situation ; H : horizon ; q = d + 2 entrées par pas (φ, p − n, 1)."""

    def __init__(self, d, H, cap, ech):
        self.d, self.H, self.q, self.cap = d, H, d + 2, cap
        self.ech = torch.as_tensor(ech, dtype=T, device=DEV)
        z = lambda *s: torch.zeros(*s, dtype=T, device=DEV)
        self.lo, self.hi = z(cap, d), z(cap, d); self.vivant = torch.zeros(cap, dtype=torch.bool, device=DEV)
        self.W = z(cap, H, self.q); self.Pm = z(cap, H, self.q, self.q)
        self.err = z(cap, H); self.err_src = z(cap, 2, H); self.n = z(cap); self.nes = 0; self.morts = 0

    def psi(self, c, dif):
        """Entrées par pas d'horizon : (H, q)."""
        return torch.cat([c.expand(self.H, -1), dif[:, None], torch.ones(self.H, 1, dtype=T, device=DEV)], 1)

    def actifs(self, c): return self.vivant & ((self.lo <= c) & (c <= self.hi)).all(1)

    def voisins(self, c):
        v = P['VOIS'] * self.ech
        return self.vivant & ((self.lo - v <= c) & (c <= self.hi + v)).all(1)

    def criticite(self):
        return self.err.mean(1) / self.err_src.mean(2).min(1).values.clamp_min(1e-9)

    def creer(self, c, psi, cible, e_src):
        libres = (~self.vivant).nonzero().flatten()
        i = int(libres[0]) if len(libres) else int(torch.where(self.vivant, self.criticite(), -1.).argmax())
        demi = P['R'] * self.ech / 2
        self.lo[i], self.hi[i] = c - demi, c + demi; self.vivant[i] = True; self.nes += 1
        self.W[i] = 0; self.Pm[i] = torch.eye(self.q, dtype=T, device=DEV).expand(self.H, -1, -1) / P['RIDGE']
        self.err[i] = e_src.min(0).values ** 2; self.err_src[i] = e_src ** 2; self.n[i] = 0
        self.maj(torch.tensor([i], device=DEV), psi, cible, e_src)

    def maj(self, I, psi, cible, e_src):
        """Moindres carrés récursifs à oubli (par agent et par pas), erreurs glissantes de l'agent et des sources."""
        Wi, Pi = self.W[I], self.Pm[I]                                   # (k, H, q), (k, H, q, q)
        e = cible - torch.einsum('hq,khq->kh', psi, Wi)                  # (k, H)
        a = P['EMA']
        self.err[I] = (1 - a) * self.err[I] + a * e ** 2; self.err_src[I] = (1 - a) * self.err_src[I] + a * e_src ** 2
        Pp = torch.einsum('khij,hj->khi', Pi, psi); den = P['LAM'] + (Pp * psi).sum(-1)
        g = Pp / den[..., None]
        self.W[I] = Wi + g * e[..., None]
        self.Pm[I] = (Pi - g[..., :, None] * Pp[..., None, :]) / P['LAM']
        self.n[I] += 1
        return e

    def etendre(self, i, c):
        m = 0.05 * (self.hi[i] - self.lo[i])
        self.lo[i] = torch.minimum(self.lo[i], c - m); self.hi[i] = torch.maximum(self.hi[i], c + m)

    def retracter(self, i, c):
        lo, hi = self.lo[i], self.hi[i]; cote = (hi - lo).clamp_min(1e-9); dlo, dhi = (c - lo) / cote, (hi - c) / cote
        j = int(torch.minimum(dlo, dhi).argmin())
        if dlo[j] <= dhi[j]: self.lo[i, j] = c[j] + 1e-6 * cote[j]
        else: self.hi[i, j] = c[j] - 1e-6 * cote[j]
        if self.hi[i, j] <= self.lo[i, j]: self.vivant[i] = False; self.morts += 1

    def utiles(self): return self.vivant & (self.n >= P['NMIN']) & (self.criticite() < 1.)

    def avis(self, c, psi):
        """(prévision − dernière valeur, erreur annoncée, statut, agents consultés) ou None."""
        u = self.utiles()
        for statut, S in (('actif', self.actifs(c)), ('voisin', self.voisins(c))):
            S = S & u
            if S.any():
                w = 1. / self.err[S].mean(1).clamp_min(1e-9); w = w / w.sum()
                y = torch.einsum('hq,khq->kh', psi, self.W[S])
                return (w[:, None] * y).sum(0), (w[:, None] * self.err[S]).sum(0), statut, int(S.sum())
        return None

    def apprendre(self, c, psi, cible, e_src):
        A = self.actifs(c)
        if A.any():
            I = A.nonzero().flatten(); e = self.maj(I, psi, cible, e_src)
            mauvais = ((e ** 2).mean(1) > P['TAU'] ** 2 * self.err[I].mean(1)) & (self.n[I] >= P['NMIN'])
            for i in I[mauvais].tolist(): self.retracter(i, c)
        else:
            V = self.voisins(c)
            if V.any():
                I = V.nonzero().flatten(); q = ((cible - torch.einsum('hq,khq->kh', psi, self.W[I])) ** 2).mean(1)
                j = int(q.argmin()); i = int(I[j])
                if q[j] <= P['TAU'] ** 2 * self.err[i].mean(): self.etendre(i, c); self.maj(torch.tensor([i], device=DEV), psi, cible, e_src)
                else: self.creer(c, psi, cible, e_src)
            else: self.creer(c, psi, cible, e_src)
        nuit = self.vivant & (self.n >= 3 * P['NMIN']) & (self.criticite() > P['DETR'])
        self.morts += int(nuit.sum()); self.vivant &= ~nuit


def charge(jeu, modele, H, graine):
    d = np.load(os.path.join(D, f'base-{jeu}-{modele}-{H}-{graine}.npz'))
    o = np.lexsort((d['m_val'][:, 0, 1], d['m_val'][:, 0, 4]))     # la validation sort mélangée : remise dans l'ordre du temps
    cat = lambda k: np.concatenate([d[f'{k}_val'][o], d[f'{k}_test']])
    return cat('x'), cat('m'), cat('y'), cat('p'), len(o)


def run(jeu, modele, H, graine):
    X, M, Y, Pb, nv = charge(jeu, modele, H, graine); N, _, C = Y.shape
    Nf = np.repeat(X[:, -1:, :], H, axis=1)                         # la source « dernière valeur »
    S = np.stack([Pb, Nf], 1)                                         # (N, 2, H, C)
    Es = Y[:, None] - S                                               # erreurs des sources
    # ce qui est connu au moment de prévoir k : les erreurs des sources sur l'échantillon k − H (sa vérité est dans x_k)
    Ec = np.zeros_like(Es)
    for k in range(N):
        j = k - H
        if j >= (0 if k < nv else nv): Ec[k] = Es[j]
        elif k >= nv and nv: Ec[k] = Es[nv - 1]
    h = np.repeat(M[:, -1, 1:2] / 23., C, axis=1)
    Cx = np.stack([h, X[:, -1, :], Ec[:, 0].mean(1), np.abs(Ec[:, 0]).mean(1), np.abs(Ec[:, 1]).mean(1)], -1)   # (N, C, 5)
    ech = Cx[:nv].reshape(-1, Cx.shape[-1]).std(0) + 1e-9
    ag = Contexte(Cx.shape[-1], H, P['CAP'], ech)
    t = lambda a: torch.as_tensor(np.ascontiguousarray(a), dtype=T, device=DEV)
    crit_src = torch.as_tensor((Es[:nv] ** 2).mean(0), dtype=T, device=DEV) if nv else torch.ones(2, H, C, dtype=T, device=DEV)
    crit_inc = crit_src.clone()                                       # au départ, aucune différence connue
    log_s = torch.zeros(H, dtype=T, device=DEV)
    pred = np.array(Nf); demi = np.zeros_like(Pb); statut = np.zeros((N, C), np.int8); qui = np.zeros((N, C), np.int8)
    nact = np.zeros((N, C), np.int16); vivants = np.zeros(N, np.int32); crit_hist = np.zeros((N, 2, C), np.float32)
    # deux échantillons consécutifs sont-ils à une heure d'écart ? (la validation du banc a des trous ; le test n'en a pas)
    hr, jr = M[:, -1, 1], M[:, -1, 4]
    contigu = np.zeros(N, bool); contigu[1:] = ((hr[1:] - hr[:-1]) % 24 == 1) & ((jr[1:] == jr[:-1]) == (hr[1:] > 0))
    alarme = np.zeros(C, int); surprise = np.zeros((N, C), np.float32); fin = 1 - P['EMA_SRC']
    for k in range(N):
        if P['RETARD'] == 'pas':                                      # le pas h de l'échantillon k − h vient d'arriver
            hs = np.arange(1, H + 1); js = k - hs; ok = js >= 0; hs, js = hs[ok], js[ok]
            if len(js):
                rate = (np.abs(Y[js, hs - 1] - pred[js, hs - 1]) > demi[js, hs - 1]).mean(1)
                log_s[hs - 1] += P['GAMMA'] * (t(rate) - P['ALPHA'])
                crit_src[:, hs - 1, :] = fin * crit_src[:, hs - 1, :] + P['EMA_SRC'] * t(Es[js, :, hs - 1, :].transpose(1, 0, 2)) ** 2
        alarme = np.maximum(alarme - 1, 0)                            # surprise à un pas de l'agent prévision (toujours mesurée)
        if contigu[k]:
            e1 = np.abs(X[k, -1] - pred[k - 1, 0]); surprise[k] = e1 / np.maximum(demi[k - 1, 0], 1e-9)
            if P['ALARME'] > 0: alarme[e1 > np.maximum(P['ALARME'] * demi[k - 1, 0], P['PLANCHER'])] = P['DUREE']
        j = k - H
        if j >= 0:                                                    # la vérité de j vient d'arriver
            for cc in range(C):
                cj = t(Cx[j, cc]); psi = ag.psi(cj, t(S[j, 0, :, cc] - S[j, 1, :, cc]))
                ag.apprendre(cj, psi, t(Y[j, :, cc] - Nf[j, :, cc]), t(Es[j, :, :, cc]))
                if P['RETARD'] != 'pas':
                    rate = torch.as_tensor(np.abs(Y[j, :, cc] - pred[j, :, cc]) > demi[j, :, cc], device=DEV).to(T)
                    log_s += P['GAMMA'] * (rate - P['ALPHA']) / C
                    crit_src[:, :, cc] = (1 - P['EMA_SRC']) * crit_src[:, :, cc] + P['EMA_SRC'] * t(Es[j, :, :, cc]) ** 2
                if statut[j, cc] == 2:   # j avait été prévu en repli : ce que chaque source aurait fait dans l'inconnu
                    crit_inc[:, :, cc] = (1 - P['EMA_INC']) * crit_inc[:, :, cc] + P['EMA_INC'] * t(Es[j, :, :, cc]) ** 2
        for cc in range(C):
            if alarme[cc] > 0:                                        # alarme : la main à la dernière valeur
                pred[k, :, cc] = Nf[k, :, cc]; s2 = crit_src[1, :, cc]; statut[k, cc] = 3; qui[k, cc] = 1
                demi[k, :, cc] = (torch.exp(log_s) * s2.sqrt() * 1.645).cpu().numpy(); continue
            ck = t(Cx[k, cc]); psi = ag.psi(ck, t(S[k, 0, :, cc] - S[k, 1, :, cc])); a = ag.avis(ck, psi)
            if a is not None:
                y, s2, st, na = a; pred[k, :, cc] = Nf[k, :, cc] + y.cpu().numpy(); statut[k, cc] = STATUTS.index(st); nact[k, cc] = na
            else:                                                     # repli : la source la moins critique, pas par pas
                if P['REPLI'] == 'recent':   # criticité courante : l'erreur toute récente de chaque source sur cette variable
                    cr = t((Ec[k, :, :, cc] ** 2).mean(1, keepdims=True)).expand(-1, H)
                    b = cr.argmin(0); s2 = crit_src[b, torch.arange(H), cc]
                elif P['REPLI'] == 'inconnu':   # criticité des sources dans l'inconnu, apprise sur les replis passés
                    b = crit_inc[:, :, cc].argmin(0); s2 = crit_inc[:, :, cc].min(0).values
                elif P['REPLI'] == 'naif': b = torch.ones(H, dtype=torch.long); s2 = crit_src[1, :, cc]
                else: b = crit_src[:, :, cc].argmin(0); s2 = crit_src[:, :, cc].min(0).values
                pred[k, :, cc] = S[k, b.cpu().numpy(), np.arange(H), cc]; statut[k, cc] = 2; qui[k, cc] = int(b[0])
            demi[k, :, cc] = (torch.exp(log_s) * s2.sqrt() * 1.645).cpu().numpy()
        vivants[k] = int(ag.vivant.sum()); crit_hist[k] = crit_src.mean(1).cpu().numpy()
    te = slice(nv, N); e = pred[te] - Y[te]; eb = Pb[te] - Y[te]; en = Nf[te] - Y[te]; st = statut[te]
    res = dict(graine=graine, mse=float((e ** 2).mean()), mae=float(np.abs(e).mean()), mse_modele=float((eb ** 2).mean()),
               mae_modele=float(np.abs(eb).mean()), mse_naif=float((en ** 2).mean()), mae_naif=float(np.abs(en).mean()),
               couverture=float((np.abs(e) <= demi[te]).mean()), largeur=float(2 * demi[te].mean()),
               agents=int(vivants[-1]), nes=ag.nes, morts=ag.morts)
    m = statut[te] == 3; res['alarmes'] = int((m & ~np.vstack([np.zeros((1, C), bool), m[:-1]])).sum())
    for i, s in enumerate(STATUTS):
        m = st == i
        if m.any(): res[f'part_{s}'] = float(m.mean()); res[f'mse_{s}'] = float((e.transpose(0, 2, 1)[m] ** 2).mean())
    if P['SAUVE']:
        np.savez_compressed(os.path.join(D, f'v2-{jeu}-{modele}-{H}-{graine}.npz'), nv=nv, y=Y[te], modele=Pb[te], naif=Nf[te],
                            pred=pred[te], demi=demi[te], statut=st, qui=qui[te], nact=nact[te], vivants=vivants[te],
                            crit_src=crit_hist[te], surprise=surprise[te], heure=M[te][:, -1, 1], jour=M[te][:, -1, 4], x=X[te][:, -1, :])
    return res


if __name__ == '__main__':
    jeu, modele, H = sys.argv[1], sys.argv[2], int(sys.argv[3])
    graines = [int(g) for g in (sys.argv[4].split(',') if len(sys.argv) > 4 else ['0', '1', '2'])]
    R_ = [run(jeu, modele, H, g) for g in graines]
    for r in R_: print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
    moy = lambda k: np.mean([r[k] for r in R_])
    print(f"moyenne : MSE {moy('mse'):.4f} (modèle {moy('mse_modele'):.4f}, naïf {moy('mse_naif'):.4f}), MAE {moy('mae'):.4f} "
          f"(modèle {moy('mae_modele'):.4f}, naïf {moy('mae_naif'):.4f}), couverture {moy('couverture'):.3f}, largeur {moy('largeur'):.3f}")
