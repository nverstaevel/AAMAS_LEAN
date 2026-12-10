"""La mesure du volant pour la page : un tableau, lu dans donnees/volant-mesure-0.json (s'il existe), puis le verdict."""
import os, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../donnees/')
f = lambda x, n=0: f'{x:,.{n}f}'.replace(',', ' ').replace('.', ',')
VERDICT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verdict.html')


def html():
    if not os.path.exists(D + 'volant-mesure-0.json'): return '    <p><b>La mesure</b> n\'est pas encore faite.</p>\n'
    M = json.load(open(D + 'volant-mesure-0.json')); lignes = []
    for m in M:
        a, b = m['conducteur'], m['partage']
        lignes.append(f"<tr><td>{m['route']}</td><td>{a['hors_surete']} → {b['hors_surete']} ({b['hors_surete_systeme']})</td><td>{a['hors_voie']} → {b['hors_voie']}</td>"
                      f"<td>{a['sorties']} → {b['sorties']}</td><td>{f(a['ey_max'], 2)} → {f(b['ey_max'], 2)}</td><td>{f(a['ay_max'], 1)} → {f(b['ay_max'], 1)}</td>"
                      f"<td>{f(b['systeme'] * 100)} %</td><td>{f(b['garantis'] * 100)} %</td><td>{b['demandes']} ({b['utiles']} / {b['fausses']})</td></tr>")
    tot = lambda k, q: sum(m[q][k] for m in M)
    return ('    <h3>La mesure</h3>\n'
            f'    <p>Une seule fois, après l\'apprentissage (5 trajets du conducteur seul, que les agents regardent, puis 10 trajets partagés), sur {len(M)} routes réservées neuves ({", ".join(str(m["route"]) for m in M)}), 3 km chacune : chaque route conduite par le conducteur seul, puis en partage, avec le même conducteur, les mêmes moments d\'inattention et les mêmes rafales. Chaque case lit « conducteur seul → partagé » ; entre parenthèses, les pas où le système tenait le volant.</p>\n'
            '    <div class="table-wrap"><table>\n'
            '      <thead><tr><th>Route</th><th>Pas hors sûreté (dont système)</th><th>Roue sur le marquage</th><th>Sorties de route</th><th>Écart max (m)</th><th>|Accél. latérale| max (m/s²)</th><th>Système tient le volant</th><th>Plans garantis</th><th>Demandes de main (utiles / fausses)</th></tr></thead>\n'
            '      <tbody>' + ''.join(lignes) + '</tbody>\n    </table></div>\n'
            f'    <p>Total : {tot("hors_surete", "conducteur")} pas hors sûreté pour le conducteur seul, {tot("hors_surete", "partage")} en partage, dont {tot("hors_surete_systeme", "partage")} quand le système tenait le volant ; {tot("sorties", "conducteur")} sorties de route contre {tot("sorties", "partage")}.</p>\n'
            + (open(VERDICT).read() if os.path.exists(VERDICT) else ''))
