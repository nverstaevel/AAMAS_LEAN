# Écrit docs/drp.html. Usage, depuis scripts/drp : venv/bin/python page/export.py && python3 page/assemble.py,
# puis python3 scripts/menu.py depuis la racine
import os, re
S = os.path.dirname(os.path.abspath(__file__)) + '/'; D = S + '../../../docs/'
ref = open(D + 'cuisine.html').read(); css = ref[:ref.index('<style id="site-nav-style">')]
css = re.sub(r'<title>.*?</title>', '<title>Des drones livreurs qui coopèrent par leur surcoût</title>', css)
css = re.sub(r'/\* Layout :.*?\*/', "/* Layout : deux politiques côte à côte sur le même problème, les drones et leurs criticités, la courbe de la somme des criticités ; puis la règle, un exemple, les preuves, les mesures et les limites. */", css, flags=re.S)
css = css[:css.index('/* Cuisine : le plateau')].rstrip() + '\n' + open(S + 'page.css').read() + '</style>\n'
r = lambda n: open(S + n).read()
import json
def tableau():
    """Le tableau des politiques, depuis page/comparaison.json (écrit par page/essai.js autres)."""
    try: c = json.load(open(S + 'comparaison.json'))
    except FileNotFoundError: return ''
    v = lambda x: f'{x:.1f}'.replace('.', ',')
    cles = [k for k in ['map_3x3 2', 'map_3x3 3', 'map_3x3 4', 'map_aoba01 4', 'map_aoba01 6', 'map_aoba01 8', 'map_shibuya 8', 'map_shibuya 10', 'map_shibuya 12'] if k in c]
    tete = ''.join(f'<th scope="col">{k.split()[0][4:]} {k.split()[1]}</th>' for k in cles)
    lignes = [('AMAS : arrivées, puis somme des criticités (D23)', 'amas', True), ('AMAS : somme des criticités seule (D20)', 'amas20', False), ('AMAS sans groupe (règle de D20)', 'seul', False), ('Priorités fixes, sans criticité', 'priorites', False), ('Plus court chemin et réservation', 'reservation', False)]
    h = '    <div class="table-wrap"><table>\n      <thead><tr><th scope="col">Politique</th>' + tete + '<th scope="col">Total</th></tr></thead>\n      <tbody>\n'
    for nom, m, gras in lignes:
        tot = sum(c[k][m]['cout'] for k in cles); col = sum(c[k][m].get('collisions', 0) for k in cles)
        cel = ''.join(f'<td>{"<strong>" if gras else ""}{v(c[k][m]["cout"])}{"</strong>" if gras else ""}</td>' for k in cles)
        h += f'        <tr><td>{nom}{f" <span class=\"sous\">({col} collision{"s" if col > 1 else ""})</span>" if col else ""}</td>{cel}<td>{"<strong>" if gras else ""}{v(tot)}{"</strong>" if gras else ""}</td></tr>\n'
    # des repères, pas des politiques : la borne de D20 et ce qui reste de criticité à l'AMAS
    h += f'      </tbody>\n      <tbody class="reperes">\n        <tr><th scope="rowgroup" colspan="{len(cles) + 2}">Repères, pas des politiques</th></tr>\n'
    so = ''.join(f'<td>{v(c[k]["seuls"])}</td>' for k in cles)
    h += f'        <tr><td>Borne : chaque drone seul sur la carte <span class="sous">(inatteignable dès que des drones se croisent)</span></td>{so}<td>{v(sum(c[k]["seuls"] for k in cles))}</td></tr>\n'
    re_ = ''.join(f'<td>{v(c[k]["amas"]["cout"] - c[k]["seuls"])}</td>' for k in cles)
    h += f'        <tr><td>Criticité restante de l\'AMAS (D23) <span class="sous">(son coût moins la borne)</span></td>{re_}<td>{v(sum(c[k]["amas"]["cout"] - c[k]["seuls"] for k in cles))}</td></tr>\n'
    # les drones qui n'arrivent pas, sur les 30 problèmes de chaque configuration
    na = lambda k, m: round((1 - c[k][m]['arrives']) * 30 * int(k.split()[1]))
    h += f'      </tbody>\n      <tbody class="reperes">\n        <tr><th scope="rowgroup" colspan="{len(cles) + 2}">Drones qui n\'arrivent pas, sur les 30 problèmes</th></tr>\n'
    for nom, m in [('D23', 'amas'), ('D20', 'amas20')]:
        h += f'        <tr><td>{nom}</td>' + ''.join(f'<td>{na(k, m)}</td>' for k in cles) + f'<td>{sum(na(k, m) for k in cles)}</td></tr>\n'
    global REMPLIR
    t23, t20 = sum(c[k]['amas']['cout'] for k in cles), sum(c[k]['amas20']['cout'] for k in cles)
    n23, n20 = sum(na(k, 'amas') for k in cles), sum(na(k, 'amas20') for k in cles)
    REMPLIR = {'<!--SEUL-->': v(sum(c[k]['seul']['cout'] for k in cles)), '<!--AMAS20-->': v(t20),
               '<!--D23D20-->': f'D23 laisse {n23} drones en route sur les 270 problèmes, contre {n20} pour D20 ({round(100 * (n20 - n23) / n20)} % de moins). Le coût total passe de {v(t20)} à {v(t23)} ({"+" if t23 >= t20 else ""}{v(100 * (t23 - t20) / t20)} %) : faire arriver un drone de plus coûte parfois aux autres plus de pas qu\'il n\'en gagne. Pour le score du concours, D20 reste meilleur.'}
    return h + '      </tbody></table></div>\n'
def optimum():
    """Les lignes du tableau « Face à l'optimum », depuis page/optimum.json."""
    o = json.load(open(S + 'optimum.json'))
    v = lambda x: f'{x:.1f}'.replace('.', ',')
    pc = lambda a, b: f'{100 * (a - b) / b:.1f}'.replace('.', ',') + ' %'
    h = ''
    for k, l in o.items():
        carte, n = k.split(); carte = carte[4:]
        b = v(l['borne']) + (' (coûts seuls)' if l.get('seuls') else '') + (f' ({v(l["borne_couloir"])})' if 'borne_couloir' in l else '')
        e = lambda p: f'<strong>{pc(l[p], l["borne"])}</strong>' + (f' ({pc(l[p], l["borne_couloir"])})' if 'borne_couloir' in l else '')
        h += f'        <tr><td>{carte}, {n} drones</td><td>{v(l["d23"])}</td><td>{v(l["d20"])}</td><td>{b}</td><td>{e("d23")}</td><td>{e("d20")}</td></tr>\n'
    return h
REMPLIR = {}
suite = r('suite.html').replace('<!--TABLE-->\n', tableau())
REMPLIR['<!--OPTIMUM-->'] = optimum()
for a, b in REMPLIR.items(): suite = suite.replace(a, b)
corps = r('corps.html').replace('<!--SUITE-->\n', suite)
open(D + 'drp.html', 'w').write(css + corps + '<script id="drp-core">\n' + r('coeur.js') + '</script>\n<script>\n' + r('cartes.js') + '</script>\n<script>\n' + r('page.js') + '</script>\n')
print('ok', os.path.getsize(D + 'drp.html') // 1024, 'Ko')
# la section « Le modèle AMAS » (schéma et fiches), écrite par scripts/modeles.py
import sys; sys.path.insert(0, S + '../..'); os.chdir(S + '../../..')
import modeles; modeles.inserer('drp')
