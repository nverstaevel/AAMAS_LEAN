"""Grande mesure de la version 5 : beaucoup de kilomètres, routes neuves (graines 1 000 000 et suivantes), contrôleur figé.

Protocole, fixé avant de lancer (13 décembre 2026) :
- conduites : le conducteur seul, le partage, le partage avec préavis ; mêmes routes, même conducteur, agents repris au départ de chaque route ;
- on lit les routes dans l'ordre des graines, jusqu'à la première qui manque : s'arrêter en cours de route ne choisit pas les trajets ;
- trois niveaux d'événements, regroupés en épisodes (deux pas à 2 s ou moins l'un de l'autre, même nature : un seul événement) :
  A, accident : contact avec un véhicule (les carrosseries se recouvrent), ou sortie de la chaussée ;
  B, danger : piéton ou priorité coupés, feu rouge, stop, moins d'une demi-seconde derrière un autre (« devant »), insertion forcée ;
  C, tout pas de 0,5 s hors sûreté, comme dans les mesures précédentes ;
- un événement est au système s'il conduisait au début de l'événement ou dans les 2 s d'avant (rendre la main trop tard compte) ;
- une insertion est à qui a lancé le changement de voie (« insertion conducteur » : le conducteur), depuis le 14 décembre 2026 ;
- un contact par l'arrière (l'autre véhicule, derrière et plus rapide, rentre dans la voiture) est compté à part.
Le contact est jugé quand le trafic vient de bouger (toutes les 0,5 s) : entre deux, la position des autres est en retard.
usage : venv/bin/python vitesse5/grand.py DEBUT FIN [conducteur]   (plusieurs en parallèle sur la même plage : grand.sh)
-> donnees/grand/<graine>.json (ou donnees/grand/cond-<graine>.json), une route par fichier, jamais refaite."""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
W = C.W; SORTIE = f'{C.DONNEES}/grand'; LARG = dict(voiture=1.8, camion=2.5, velo=.7); B = ('piéton', 'priorité', 'feu rouge', 'stop', 'devant', 'insertion', 'insertion conducteur')
CONTACTS = []

class Monde(W.Monde):
    """Le même monde, qui note les contacts. Il ne change rien au trajet."""
    def step(self, u, dc):
        t4 = self.t4; r = super().step(u, dc)
        if self.t4 != t4:
            for V in self.vehs:
                if V.s - V.L < self.s and V.s > self.s - 4.5 and abs(V.y - self.y) < (LARG[V.type] + 2 * W.DEMI) / 2:
                    CONTACTS.append((round(self.t, 1), V.id, V.type, bool(V.s - V.L / 2 < self.s - 2.25 and V.v > float(self.etat[0])), round(float(self.etat[0]), 1), round(float(V.v), 1), V.arret is not None))
        return r

def episodes(T, ecart=2.):
    """Regroupe des instants triés : [(début, fin)]."""
    E = []
    for t in T:
        if E and t - E[-1][1] <= ecart + 1e-6: E[-1][1] = t
        else: E.append([t, t])
    return E

def joue(r, nom):
    mode = 'conducteur' if nom == 'conducteur' else 'partage'; CONTACTS.clear(); C.PREAVIS = nom == 'preavis'; t0 = time.time()
    _, J = C.trajet(r, C.charge_v5(0), mode, apprend=mode == 'partage', rng=np.random.default_rng(r)); c = C.chiffres(J); t = np.array(J['t']); sys_ = np.array([q == 'systeme' for q in J['qui']])
    au = lambda d: bool(sys_[(t > d - 2. - 1e-6) & (t <= d + 1e-6)].any()); ev = []
    # une sortie est notée à la fin du pas de 0,5 s ; entre-temps la voiture a été recentrée et le système a pu reprendre la main : on regarde avant
    def au_sortie(d):
        y = np.array(J['y']); i = int(np.argmin(abs(t - d))); j = max(range(max(1, i - 5), i + 1), key=lambda j: abs(y[j] - y[j - 1]))   # le recentrage
        return bool(sys_[(t > t[j] - 2. - 1e-6) & (t < t[j] - 1e-6)].any())
    for id_ in {x[1] for x in CONTACTS}:
        X = [x for x in CONTACTS if x[1] == id_]
        for d, f in episodes([x[0] for x in X]):
            x = next(x for x in X if x[0] == d); ev.append(dict(n='A', quoi='contact arrière' if x[3] else 'contact', t=d, d=round(f - d, 1), sys=au(d), avec=x[2], v=x[4], va=x[5], arret=x[6]))
    V = [(float(t[i]), v) for i, v in enumerate(J['viol']) if v]
    for k in sorted({x for _, v in V for x in v}):
        for d, f in episodes([a for a, v in V if k in v]): ev.append(dict(n='A' if k == 'sortie' else 'B' if k in B else 'C', quoi=k, t=round(d, 1), d=round(f - d, 1), sys=(au_sortie(d) if k == 'sortie' else au(d)) and k != 'insertion conducteur', v=round(J['v'][int(np.argmin(abs(t - d)))], 1)))
    return dict(km=J['distance'] / 1e3, km_sys=float(np.sum(np.diff(J['s'], prepend=0.) * sys_)) / 1e3, duree=J['duree'], fini=bool(J['duree'] < 1199.9), hs=c['hors_surete'], hss=c['hors_surete_systeme'],
                demandes=c['demandes'], rapproches=J.get('rapproches', 0), garantis=c['garantis'], garantis_v=c['garantis_v'], ev=sorted(ev, key=lambda e: e['t']), calcul=round(time.time() - t0, 1))

if __name__ == '__main__':
    W.Monde = Monde; a, b = int(sys.argv[1]), int(sys.argv[2]); seul = len(sys.argv) > 3; os.makedirs(SORTIE, exist_ok=True); faits = 0
    for r in range(a, b):
        f = f"{SORTIE}/{'cond-' if seul else ''}{r}.json"; pris = f + '.pris'
        if os.path.exists(f): continue
        try: os.close(os.open(pris, os.O_CREAT | os.O_EXCL))
        except FileExistsError: continue
        R = {n: joue(r, n) for n in (('conducteur',) if seul else ('conducteur', 'partage', 'preavis'))}
        json.dump(dict(route=r, **R), open(f + '.tmp', 'w'), default=lambda x: x.item()); os.replace(f + '.tmp', f); os.remove(pris); faits += 1
        if not seul and faits >= 25: sys.exit(3)   # un processus neuf de temps en temps : la mémoire ne s'accumule pas
