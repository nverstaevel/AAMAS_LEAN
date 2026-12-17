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
    lignes = [('AMAS : somme des criticités (D20)', 'amas', True), ('AMAS sans groupe', 'seul', False), ('Priorités fixes, sans criticité', 'priorites', False), ('Plus court chemin et réservation', 'reservation', False)]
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
    h += f'        <tr><td>Criticité restante de l\'AMAS <span class="sous">(son coût moins la borne)</span></td>{re_}<td>{v(sum(c[k]["amas"]["cout"] - c[k]["seuls"] for k in cles))}</td></tr>\n'
    return h + '      </tbody></table></div>\n'
corps = r('corps.html').replace('<!--SUITE-->\n', r('suite.html').replace('<!--TABLE-->\n', tableau()))
open(D + 'drp.html', 'w').write(css + corps + '<script id="drp-core">\n' + r('coeur.js') + '</script>\n<script>\n' + r('cartes.js') + '</script>\n<script>\n' + r('page.js') + '</script>\n')
print('ok', os.path.getsize(D + 'drp.html') // 1024, 'Ko')
# la section « Le modèle AMAS » (schéma et fiches), écrite par scripts/modeles.py
import sys; sys.path.insert(0, S + '../..'); os.chdir(S + '../../..')
import modeles; modeles.inserer('drp')
