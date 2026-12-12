"""Moniteur de couplage (AMAS/Moniteur.lean) : essai synthétique.

N agents sur un anneau. L'agent i veut tenir x_i près d'une cible qui dérive ; sa
criticité locale est w |x_i - cible_i|. La vraie perte ajoute un terme d'interaction
caché, gamma * somme |x_i - x_{i+1}|, nul avant t0 et fort ensuite : le couplage se rompt.
La perte est observée avec un bruit entier dans [-e0, e0] ; avant t0, la criticité
locale approche donc la perte observée à e0 près (Proches e0), et un écart de pas
au-delà de 2 e0 est une alarme sûre (alarme_sure).

Politiques (règle AMAS : le plus critique agit d'abord, un pas de +-1 par tour) :
  fixe      marge fixe : baisse prévue > 2 e0, réglée par la théorie pour l'ancien régime ;
  conforme  marge conforme (a = 19, b = 1, alpha = 5 %) sur le dépassement ;
  escalade  conforme, et à la première alarme de marge (marge > 2 e0 + a,
            marge_haute_alarme) chaque agent élargit sa vue à ses deux liens ;
  vue1      vue de rayon 1 dès le départ (référence : le couplage est exact).

Chaque tour est observé avant et après l'action, même nulle : la marge reçoit un retour
à chaque tour. Le théorème hausses_au_plus_rates suppose que la marge est franchie à chaque
pas de la trace ; ici les tours sans action n'y satisfont pas, et l'on vérifie seulement
la conclusion (hausses observées <= ratés).

Aucun paramètre n'est réglé sur les graines de mesure : a, b viennent de alpha = 5 %
(convention de Conforme), la marge fixe de Couplage.pas_local_baisse. Les pertes sont
en dixièmes, pour que le pas de la marge (1,9 unité) reste sous la baisse d'un pas (3). Graines 100 à 129.
"""
import random, statistics, sys

N, T, T0 = 20, 4000, 2000
W, GAMMA, E0 = 30, 20, 10  # en dixièmes : la marge bouge de 1,9 et 0,1 unité
A, B = 19, 1
P_DERIVE = 0.3

def perte_vraie(x, c, g):
    loc = sum(W * abs(x[i] - c[i]) for i in range(N))
    inter = sum(abs(x[i] - x[(i + 1) % N]) for i in range(N))
    return loc + g * inter

def essai(graine, politique):
    rng = random.Random(graine)
    c = [rng.randint(0, 50) for _ in range(N)]
    x = c[:]  # on part à l'équilibre
    q = 2 * E0  # marge conforme initiale
    vue1 = politique == "vue1"
    obs = lambda: perte_vraie(x, c, g) + rng.randint(-E0, E0)
    g = 0
    stats = dict(pas=0, hausses_obs=0, hausses_vraies=0, rates=0, alarme1=None,
                 alarme5=None, fausses=0, marge_max=q, somme_perte=0, perte_avant=0,
                 perte_apres=0, vraies_apres=0, pas_apres=0)
    Lobs = obs()
    for t in range(T):
        g = GAMMA if t >= T0 else 0
        # dérive des cibles (travail exogène)
        if rng.random() < P_DERIVE:
            i = rng.randrange(N)
            c[i] = max(0, min(50, c[i] + rng.choice([-1, 1]) * rng.randint(1, 5)))
        Lobs = obs()
        Lv = perte_vraie(x, c, g)
        stats["somme_perte"] += Lv
        stats["perte_apres" if t >= T0 else "perte_avant"] += Lv
        marge = {"fixe": 2 * E0, "vue1": 0}.get(politique, q)  # baisse > 2 e0
        if vue1:
            marge = 0
        # baisse prévue par la criticité de chaque agent pour son meilleur pas
        def prevue(i, d):
            nx = x[i] + d
            gain = W * (abs(x[i] - c[i]) - abs(nx - c[i]))
            if vue1:  # la vue de rayon 1 voit ses deux liens
                for j in ((i - 1) % N, (i + 1) % N):
                    gain += g * (abs(x[i] - x[j]) - abs(nx - x[j]))
            return gain
        ordre = sorted(range(N), key=lambda i: -W * abs(x[i] - c[i]))
        choix = None
        for i in ordre:
            d = max((-1, 1), key=lambda d: prevue(i, d))
            if prevue(i, d) > marge:
                choix = (i, d, prevue(i, d)); break
        # chaque tour est observé avant et après l'action (éventuellement nulle) : la
        # marge reçoit un retour à chaque tour, sinon elle se fige dès qu'elle bloque
        if choix is None:
            i, d, pr = None, 0, 0
        else:
            i, d, pr = choix
        Lv0 = Lv
        if i is not None:
            x[i] += d
        Lobs1 = obs()
        Lv1 = perte_vraie(x, c, g)
        ecart = (Lobs1 - Lobs) + pr  # variation observée moins variation prévue (-pr)
        if i is not None:
            stats["pas"] += 1
            stats["hausses_obs"] += Lobs1 >= Lobs
            stats["hausses_vraies"] += Lv1 >= Lv0
            if t >= T0:
                stats["vraies_apres"] += Lv1 >= Lv0
                stats["pas_apres"] += 1
        if abs(ecart) > 2 * E0:
            if t < T0 and not vue1:
                stats["fausses"] += 1
            if stats["alarme1"] is None and not vue1:
                stats["alarme1"] = t
        if politique in ("conforme", "escalade"):
            dep = max(0, ecart)
            if q < dep:
                stats["rates"] += 1; q += A
            else:
                q -= B
            stats["marge_max"] = max(stats["marge_max"], q)
            if q > 2 * E0 + A and stats["alarme5"] is None:
                stats["alarme5"] = t
                if politique == "escalade":
                    vue1 = True
                    q = 2 * E0
    return stats

def main():
    graines = range(100, 130)
    print(f"N={N} T={T} t0={T0} w={W} gamma={GAMMA} e0={E0} a={A} b={B}; graines 100-129")
    for pol in ("fixe", "conforme", "escalade", "vue1"):
        R = [essai(s, pol) for s in graines]
        m = lambda k: statistics.mean(r[k] for r in R)
        d1 = [r["alarme1"] - T0 for r in R if r["alarme1"] is not None and r["alarme1"] >= T0]
        d5 = [r["alarme5"] - T0 for r in R if r["alarme5"] is not None]
        print(f"{pol:9s} pas {m('pas'):7.1f}  hausses obs {m('hausses_obs'):6.1f}  "
              f"vraies {m('hausses_vraies'):6.1f}  ratés {m('rates'):6.1f}  "
              f"perte moy {m('somme_perte')/T:7.1f}  fausses alarmes {sum(r['fausses'] for r in R)}  "
              f"délai M1 {statistics.median(d1) if d1 else '-'}  "
              f"délai M5 {statistics.median(d5) if d5 else '-'} ({len(d5)}/30)")
        print(f"          avant t0 : perte moy {m('perte_avant')/T0:7.1f} ; après t0 : perte moy "
              f"{m('perte_apres')/(T-T0):7.1f}, pas {m('pas_apres'):6.1f}, hausses vraies {m('vraies_apres'):6.1f}")
        if pol in ("conforme", "escalade"):
            bad = sum(r["hausses_obs"] > r["rates"] for r in R)
            print(f"          vérif. hausses_au_plus_rates : {bad} violation(s) sur 30")

if __name__ == "__main__":
    main()
