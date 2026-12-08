# Écrit docs/vitesse.html. usage, depuis scripts/commande : venv/bin/python vitesse/page/trace.py (VEHICULE=ve, puis essence) && python3 vitesse/page/assemble.py
import os, re
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), ''); D = os.path.join(S, '../../../../docs/')
ref = open(D + 'cuisine.html').read(); css = ref[:ref.index('<style id="site-nav-style">')]
css = re.sub(r'<title>.*?</title>', '<title>Conseiller une vitesse, et savoir rendre la main</title>', css)
css = re.sub(r'/\* Layout :.*?\*/', "/* Layout : le cas, les criticités, le bouclier ; le trajet rejoué (vue du conducteur, plan, criticités) ; l'apprentissage ; les limites. */", css, flags=re.S)
css = css[:css.index('/* Cuisine : le plateau')].rstrip() + '\n' + open(S + '../../page/page.css').read() + open(S + 'page.css').read() + '</style>\n'
r = lambda n: open(S + n).read()
open(D + 'vitesse.html', 'w').write('<meta charset="utf-8">\n' + css + r('corps.html') + '<script>\n' + r('donnees-ve.js') + r('donnees-essence.js') + '</script>\n<script>\n' + r('direct.js') + '</script>\n<script>\n' + r('page.js') + '</script>\n')
print('ok', os.path.getsize(D + 'vitesse.html') // 1024, 'Ko')
