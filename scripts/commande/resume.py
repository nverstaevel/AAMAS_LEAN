"""Résume des évaluations de chariot2.py : part des pas garantis, violations par épisode, et à quel statut elles arrivent.
usage : python resume.py NOM [NOM...]   (lit donnees/chariot2-{variante}-0{modèle}-{NOM}.json)"""
import sys, os, json, numpy as np, collections
ici = os.path.dirname(os.path.abspath(__file__)); BORNE = np.array([2., 2., .18, 2.])
for nom in sys.argv[1:]:
    print('==', nom)
    for sx, titre in [('', 'aucune'), ('-desaccord', 'desaccord'), ('-criticite', 'criticite')]:
        for v in ('appris', 'bouclier'):
            f = os.path.join(ici, f'donnees/chariot2-{v}-0{sx}-{nom}.json')
            if not os.path.exists(f): continue
            R = json.load(open(f)); st = collections.Counter(); vs = collections.Counter(); n = 0; cout = []; pas = []
            for J in R:
                X = np.array(J['etats']); n += len(J['statuts']); st.update(J['statuts']); cout.append(J['cout']); pas.append(J['pas'])
                for t, s in enumerate(J['statuts']):
                    if (np.abs(X[t + 1]) > BORNE).any(): vs[s] += 1
            print(f'{titre:10s} {v:8s} garantis {st["garanti"] / n * 100:5.1f} %  violations/épisode {sum(vs.values()) / len(R):4.1f}  '
                  f'coût méd {np.median(cout):6.1f}  pas moy {np.mean(pas):5.1f}  statuts {dict(st)}  violations par statut {dict(vs)}')
