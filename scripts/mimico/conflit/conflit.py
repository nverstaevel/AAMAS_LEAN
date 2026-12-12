# Situation non coopérative « conflit interne », seule ajoutée aux agents contexte de référence (ctxlearn).
#
# Constat : un agent peut être compétent en moyenne (il couvre ses points, fait mieux que la source, aucun voisin ne
# le contredit) et pourtant mal adapté, parce qu'une partie de sa zone suit un autre mécanisme.
#
# Perception : pour chaque entrée j, l'agent entretient deux « moitiés fantômes », sa mémoire coupée à la médiane de j,
# chacune avec son propre modèle. À chaque exemple qu'il reçoit, il note, AVANT d'apprendre, l'erreur de sa propre
# prédiction et celle de la moitié fantôme du côté de l'exemple (moyennes glissantes, même taux que son erreur).
# Les deux erreurs sont mesurées de la même façon, sur des exemples que ni l'agent ni ses fantômes n'ont encore vus.
# Seuls comptent les exemples que l'agent accepte ; ceux qu'il rejette (rétraction) relèvent des autres agents.
#
# Criticité du conflit interne : c_j = err_agent / err_fantôme_j. Au-dessus de 1, ses deux moitiés auraient mieux
# prédit que lui ce qu'il vient de voir. L'agent cède quand la même entrée est restée la plus critique (au-dessus de 1)
# pendant ses N_FANTOME derniers exemples : une gêne qui dure, pas un incident. Un agent dont l'erreur ne dépasse pas
# le bruit que le collectif accepte (paramètre noise) n'a pas de conflit interne.
#
# Résolution coopérative : l'agent cède la moitié du côté haut de j à un nouvel agent (la plus critique des entrées).
# Il n'y a pas de seuil statistique : la décision est la comparaison des deux erreurs.
#
# Explication : ce qui a été cédé (entrée j, valeur de coupe) et ce qui change d'une moitié à l'autre (pentes).
# Modèle local : linéaire régularisé (ses pentes sont ses sensibilités).
import numpy as np
from ctxlearn.reference import ReferenceAgents, _Agent

RIDGE = 1e-2
N_FANTOME = 20          # exemples observés par les fantômes avant que l'agent compare (même rôle que n_min)


class Agents(ReferenceAgents):
    def __init__(self, d, params):
        super().__init__(d, params); self.etat = {}; self.journal = []

    # ---- modèle local linéaire --------------------------------------------------------------------------
    def _lin(self, X, y):
        mx = X.mean(0); my = y.mean(); Z = X - mx
        b = np.linalg.solve(Z.T @ Z + RIDGE * len(y) * np.eye(self.d), Z.T @ (y - my))
        return mx, my, b

    def _f(self, a, x):
        mx, my, b = self._lin(np.asarray(a.X), np.asarray(a.y))
        return float(my + (x - mx) @ b)

    def _adapt(self, a):
        pass

    # ---- perception du conflit interne ------------------------------------------------------------------
    def _fantomes(self, a, x, y):
        """Avant l'apprentissage de (x, y) : erreur de l'agent et de ses moitiés fantômes sur cet exemple."""
        if a.n < 2 * (self.d + 1): return
        e = self.etat.get(id(a))
        if e is None or e['agent'] is not a:
            e = self.etat[id(a)] = dict(agent=a, cnt=0, err=0.0, fant=np.zeros(self.d), jbest=-1, duree=0)
        X = np.asarray(a.X); Y = np.asarray(a.y); eta = self.p.ema
        e2 = (y - self._f(a, x)) ** 2; f2 = np.empty(self.d)
        if a.n >= self.p.n_min and e2 > self.p.tau ** 2 * a.err:
            return          # l'agent va rejeter cet exemple (rétraction) : il n'est pas à lui, il ne dit rien de sa zone
        for j in range(self.d):
            med = np.median(X[:, j]); cote = X[:, j] > med if x[j] > med else X[:, j] <= med
            if cote.sum() < 5: f2[j] = np.inf; continue
            mx, my, b = self._lin(X[cote], Y[cote]); f2[j] = (y - my - (x - mx) @ b) ** 2
        if e['cnt'] == 0:
            e['err'], e['fant'] = e2, f2
        else:
            e['err'] = (1 - eta) * e['err'] + eta * e2; e['fant'] = (1 - eta) * e['fant'] + eta * f2
        e['cnt'] += 1
        # persistance : depuis combien d'exemples la même entrée est-elle la plus critique (au-dessus de 1) ?
        if e['cnt'] >= N_FANTOME:
            c = e['err'] / np.maximum(e['fant'], 1e-12); jm = int(np.argmax(c))
            if c[jm] > 1.0 and e['err'] > self.p.noise:      # au niveau du bruit accepté, pas de conflit
                e['duree'] = e['duree'] + 1 if jm == e['jbest'] else 1; e['jbest'] = jm
            else:
                e['duree'] = 0; e['jbest'] = -1

    def criticite(self, a):
        e = self.etat.get(id(a))
        if e is None or e['agent'] is not a or e['cnt'] < N_FANTOME: return np.zeros(self.d)
        return e['err'] / np.maximum(e['fant'], 1e-12)

    # ---- résolution ------------------------------------------------------------------------------------
    def _cede(self, i):
        a = self.slots[i]; e = self.etat.get(id(a))
        if e is None or e['agent'] is not a or e['duree'] < N_FANTOME: return    # une gêne qui dure, pas un incident
        c = self.criticite(a); j = e['jbest']
        free = [k for k, b in enumerate(self.slots) if b is None]
        if not free: return
        X = np.asarray(a.X); Y = np.asarray(a.y); med = float(np.median(X[:, j])); g = X[:, j] <= med
        ba = self._lin(X[g], Y[g])[2]; bb = self._lin(X[~g], Y[~g])[2]
        e = self.etat.pop(id(a))
        b = _Agent(a.lo.copy(), a.hi.copy(), e['fant'][j], a.errsrc, ls=a.ls.copy())
        a.hi = a.hi.copy(); a.hi[j] = med; b.lo[j] = med; a.err = e['fant'][j]
        a.X, a.y = list(X[g]), list(Y[g]); b.X, b.y = list(X[~g]), list(Y[~g])
        self.slots[free[0]] = b; self.splits += 1
        self.journal.append(dict(j=j, coupe=med, criticite=float(c[j]), pentes=(ba, bb), sy=float(Y.std()), n=len(Y)))

    # ---- boucle : la perception se fait avant l'apprentissage, la résolution après ------------------------
    def learn_one(self, x, y, s):
        x = np.asarray(x, float)
        cov = self._covering(x)
        for i in cov:
            self._fantomes(self.slots[i], x, y)
        super().learn_one(x, y, s)
        for i in cov:
            if self.slots[i] is not None: self._cede(i)

    # ---- interface -------------------------------------------------------------------------------------
    def learn(self, X, y, S):
        for x, t, s in zip(X, y, S): self.learn_one(x, float(t), float(s))

    def predict(self, X, S):
        out = np.array([self.predict_one(x, s) for x, s in zip(X, S)])
        return out[:, 0], out[:, 1].astype(int), None

    def lecture(self):
        """Interaction i x j : moyenne, sur les cessions le long de j, du changement de pente sur i (en unités de
        sortie de l'agent sur toute l'étendue de l'entrée). Une entrée jamais cédée ne porte aucune interaction."""
        d = self.d; S = np.zeros((d, d)); N = np.zeros(d)
        for e in self.journal:
            ba, bb = e['pentes']; S[:, e['j']] += np.abs(ba - bb) / max(e['sy'], 1e-9); N[e['j']] += 1
        M = S / np.maximum(N, 1)[None, :]; np.fill_diagonal(M, 0)
        return np.maximum(M, M.T), N
