"""Les deux sources sur le flux des 66 trajectoires, dans l'ordre, calculées une fois et gardées (resultats/sources.npz) :
  - persistance : le dernier couple observé (celui du point précédent) ;
  - noyau : régression ridge à noyau gaussien (Nyström, réglages de references.py), réajustée à la fin de chaque trajectoire
    sur tout le passé ; la trajectoire t est prédite par le modèle appris sur 0..t−1.
La normalisation des entrées est fixée par la 1re trajectoire (rien du futur). Usage : ../series/venv/bin/python sources.py"""
import numpy as np, os
from donnees import charge, L, NT
from references import noyau

if __name__ == '__main__':
    X, Y = charge(); Z = (X - X[:L].mean(0)) / (X[:L].std(0) + 1e-12)
    pers = np.vstack([Y[:1], Y[:-1]]); ker = np.zeros_like(Y)
    for t in range(1, NT): ker[t * L:(t + 1) * L] = noyau(Z[:t * L], Y[:t * L], Z[t * L:(t + 1) * L]); print(t, end=' ', flush=True)
    np.savez(os.path.join('resultats', 'sources.npz'), persistance=pers, noyau=ker)
