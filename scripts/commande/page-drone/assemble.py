# Écrit docs/drone.html. usage, depuis scripts/commande : venv/bin/python page-drone/donnees_mesure.py && python3 page-drone/assemble.py,
# puis les générateurs de scripts/ (menu.py en dernier)
import os, re
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), ''); D = os.path.join(S, '../../../docs/')
ref = open(D + 'cuisine.html').read().removeprefix('<meta charset="utf-8">\n'); css = ref[:ref.index('<style id="site-nav-style">')]
css = re.sub(r'<title>.*?</title>', '<title>Voler dans un monde qui change</title>', css)
css = re.sub(r'/\* Layout :.*?\*/', "/* Layout : le cas, le modèle faux, le bouclier ; six chapitres, chacun avec son lecteur ; les mesures et les limites. */", css, flags=re.S)
css = css[:css.index('/* Cuisine : le plateau')].rstrip() + '\n' + open(S + '../page/page.css').read() + open(S + 'page.css').read() + '</style>\n'
r = lambda n: open(S + n).read()
open(D + 'drone.html', 'w').write('<meta charset="utf-8">\n' + css + r('corps.html') + '<script>\n' + r('donnees.js') + r('donnees_mesure.js') + (r('donnees3d.js') if os.path.exists(S + 'donnees3d.js') else '') + '</script>\n<script>\n' + r('page.js') + '</script>\n<script>\n' + r('pagemesure.js') + '</script>\n<script>\n' + r('page3d.js') + '</script>\n<script>\n' + ''.join(r(n) for n in ('apprentissage.js', 'apprentissage3d.js') if os.path.exists(S + n)) + '</script>\n<script>\n' + r('pagedemo.js') + '</script>\n')
print('ok', os.path.getsize(D + 'drone.html') // 1024, 'Ko')
