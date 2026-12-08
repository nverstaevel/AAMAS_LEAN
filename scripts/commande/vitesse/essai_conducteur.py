"""Le conducteur seul sur quelques routes : temps, énergie, sécurité, confort."""
import sys, numpy as np, monde as W
for g in map(int, sys.argv[1:] or [0, 1, 2]):
    M = W.Monde(g); c = W.Conducteur(M.R, np.random.default_rng(g)); E = 0; A = []; ttc = []; gaps = []; vmax = 0; rouge = 0
    while not M.fini and M.t < 900:
        u = c(M.s, M.etat[0], M.t, M.devant()); e, a = M.step(u); E += e; A.append(a)
        d = M.devant()
        if d: gaps.append(d[0] / max(M.etat[0], .1)); ttc.append(d[0] / (M.etat[0] - d[1]) if M.etat[0] > d[1] else 1e9)
        vmax = max(vmax, M.etat[0] / W.vcourbe(M.R, M.s))
    A = np.array(A); j = np.diff(A) / W.DT
    print(f'route {g}: {M.R["n"]} m, {len(M.R["inters"])} inters ({",".join(I["type"][0] + str(I["tourne"]) for I in M.R["inters"])}), {len(M.vehs)} véhicules | '
          f'durée {M.t:.0f} s, {E / 3.6e6 / M.s * 1e5:.1f} kWh/100 km | |a| moy {np.abs(A).mean():.2f} max {np.abs(A).max():.1f}, jerk rms {np.sqrt((j**2).mean()):.2f} | '
          f'temps inter-véh. min {min(gaps) if gaps else np.nan:.2f} s, TTC min {min(ttc) if ttc else np.nan:.1f} s, v/vpermise max {vmax:.2f}')
