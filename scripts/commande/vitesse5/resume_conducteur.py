"""Rendre la main aide-t-il ? Écarts de sûreté par minute selon qui conduit, et combien de temps le volant reste sans garantie."""
import json, glob, os, numpy as np, collections as co
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/'); T = co.Counter(); V = co.Counter(); reg = {'systeme': co.Counter(), 'conducteur': co.Counter()}; ap = []; ap10 = []; av10 = []
for f in sorted(glob.glob(D + 'diag-aide-[0-9]*.json')):
    J = json.load(open(f)); q = J['qui']; L = [i for i, l in enumerate(J['lent']) if l]; bad = {}
    for i in L:
        T[q[i]] += 1; bad[i] = bool(J['viol'][i])
        if J['viol'][i]: V[q[i]] += 1; reg[q[i]].update(J['viol'][i])
    for i in range(1, len(q)):
        if q[i] == 'conducteur' and q[i - 1] == 'systeme':
            k = next((k for k in range(i, len(q)) if J['statut_v'][k] == 'garanti' and J['statut'][k] == 'garanti'), None); ap.append((k - i) / 10 if k else 999)
            ap10.append(any(b for j, b in bad.items() if i <= j < i + 50)); av10.append(any(b for j, b in bad.items() if i - 50 <= j < i))
for q in T: print(f'{q:11} {T[q] / 120:6.1f} min, pas de 0,5 s hors sûreté {V[q]}, soit {V[q] / (T[q] / 120):.2f} par min', dict(reg[q]))
print('remises de main', len(ap), '; hors sûreté dans les 5 s avant', sum(av10), ', après', sum(ap10)); print('temps avant que les deux plans soient à nouveau garantis (s), quartiles', np.quantile(ap, [0, .25, .5, .75, .9]))
