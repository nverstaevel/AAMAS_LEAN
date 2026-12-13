# Écrit docs/commande.html. usage, depuis scripts/commande : venv/bin/python page/trace.py && python3 page/assemble.py,
# puis les générateurs de scripts/ (menu.py en dernier)
import os, re
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), ''); D = os.path.join(S, '../../../docs/')
ref = open(D + 'cuisine.html').read().removeprefix('<meta charset="utf-8">\n'); css = ref[:ref.index('<style id="site-nav-style">')]
css = re.sub(r'<title>.*?</title>', '<title>Commander ce qu\'on apprend</title>', css)
css = re.sub(r'/\* Layout :.*?\*/', "/* Layout : le ruban de l'épisode, trois vues synchronisées, l'explication ; puis les idées, les preuves, le banc, les mesures et les limites. */", css, flags=re.S)
css = css[:css.index('/* Cuisine : le plateau')].rstrip() + '\n' + open(S + 'page.css').read() + '</style>\n'
r = lambda n: open(S + n).read()
open(D + 'commande.html', 'w').write('<meta charset="utf-8">\n' + css + r('corps.html').replace('<!--SUITE-->\n', r('suite.html')).replace('<!--SYSTEME-->\n', r('systeme.html')) +
                                     '<script>\n' + r('donnees.js') + r('donnees_mesure.js') + '</script>\n<script>\n' + r('page.js') + '</script>\n')
print('ok', os.path.getsize(D + 'commande.html') // 1024, 'Ko')
