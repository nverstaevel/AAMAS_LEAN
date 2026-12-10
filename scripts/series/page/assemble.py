# Écrit docs/series.html. usage, depuis scripts/series : venv/bin/python page/trace.py && python3 page/assemble.py,
# puis python3 scripts/menu.py depuis la racine
import os, re
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), ''); D = os.path.join(S, '../../../docs/')
ref = open(D + 'cuisine.html').read().removeprefix('<meta charset="utf-8">\n'); css = ref[:ref.index('<style id="site-nav-style">')]
css = re.sub(r'<title>.*?</title>', "<title>Prévoir en ligne, et savoir qu'on ne sait pas</title>", css)
css = re.sub(r'/\* Layout :.*?\*/', "/* Layout : le problème, les agents et leurs criticités ; un trajet rejoué (ruban, prévision, erreur, criticité des sources) ; les résultats et les limites. */", css, flags=re.S)
css = css[:css.index('/* Cuisine : le plateau')].rstrip() + '\n' + open(S + '../../commande/page/page.css').read() + open(S + 'page.css').read() + '</style>\n'
r = lambda n: open(S + n).read()
open(D + 'series.html', 'w').write('<meta charset="utf-8">\n' + css + r('corps.html') + '<script>\n' + r('donnees.js') + '</script>\n<script>\n' + r('page.js') + '</script>\n')
print('ok', os.path.getsize(D + 'series.html') // 1024, 'Ko')
