"""Où tombent les pas hors sûreté imputés au système (vitesse v5), selon le statut du plan lent et du volant, et avec quelle avance
un plan non garanti les précède. usage : venv/bin/python diagnostic/vitesse_statuts.py 53,54,63 base"""
import sys, json, collections
routes = [int(x) for x in sys.argv[1].split(',')]; k = sys.argv[2]
S = collections.Counter(); V = collections.Counter(); N = collections.Counter(); av = []; sys_lents = ng = 0
for r in routes:
    J = json.load(open(f'donnees/diag-vitesse-{r}-{k}.json')); imp = J['imp_sys']
    lents = [i for i, l in enumerate(J['lent']) if l]
    for j, i in enumerate(lents):
        if J['qui'][i] != 'systeme': continue
        sys_lents += 1; key = (J['statut'][i].split()[0], J['statut_v'][i].split()[0]); N[key] += 1; ng += key != ('garanti', 'garanti')
        if imp.get(str(i)):
            S[key] += 1; V[tuple(sorted(J['viol'][i]))] += 1
            # avance : nombre de pas lents consécutifs non garantis (lent ou volant) juste avant et y compris celui-ci
            a = 0
            while j - a >= 0 and (J['statut'][lents[j - a]], J['statut_v'][lents[j - a]]) != ('garanti', 'garanti') and J['qui'][lents[j - a]] == 'systeme': a += 1
            av.append(a)
    print(f'route {r}: {sum(1 for i in lents if imp.get(str(i)))} pas lents hors sûreté imputés au système')
print('pas lents conduits par le système', sys_lents, ' dont non garantis (lent ou volant)', ng, f'({ng / max(sys_lents, 1):.0%})')
print('hors sûreté imputés au système, par (statut lent, statut volant) :'); [print('  ', kk, n, '/', N[kk]) for kk, n in S.most_common()]
print('règles :', dict(V)); print('pas lents non garantis consécutifs avant la sortie (0 : le pas était garanti) :', sorted(av))
