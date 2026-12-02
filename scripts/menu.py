# Insère le menu commun (style + <nav>) en tête de chaque page de docs/.
# Usage, depuis la racine du dépôt : python3 scripts/menu.py
# Pour ajouter une page : l'ajouter à PAGES, puis relancer le script.
import os, re
D = os.path.dirname(os.path.abspath(__file__))
BASE = 'https://nverstaevel.github.io/AAMAS_LEAN/'
PAGES = [
  ('presentation.html', 'presentation.html', 'Présentation', 'main'),
  ('chaine-de-preuve.html', '', 'Chaîne de preuve', 'main'),
  ('applications.html', 'applications.html', 'Applications', 'main'),
  ('modeles.html', 'modeles.html', 'Modèles', 'main'),
  ('essaim.html', 'essaim.html', 'Démo : essaim', 'main'),
  ('cache-cache.html', 'cache-cache.html', 'Démo : cache-cache', 'main'),
  ('entrepot.html', 'entrepot.html', 'Démo : entrepôt', 'main'),
  ('simulation.html', 'simulation.html', 'Patrouille', 'app'),
  ('recharge.html', 'recharge.html', 'Recharge', 'app'),
  ('emploi-du-temps.html', 'emploi-du-temps.html', 'Emploi du temps', 'app'),
  ('feux-toulouse.html', 'feux-toulouse.html', 'Feux', 'app'),
  ('symbiose.html', 'symbiose.html', 'Symbiose', 'app'),
  ('secours.html', 'secours.html', 'Secours', 'app'),
  ('pricing.html', 'pricing.html', 'Tarification', 'app'),
  ('processus-gaussiens.html', 'processus-gaussiens.html', 'GP locaux', 'app'),
  ('classifieur.html', 'classifieur.html', 'Classifieur', 'app'),
  ('contextes-gp.html', 'contextes-gp.html', 'Contextes GP', 'app'),
  ('fourmis.html', 'fourmis.html', 'Fourmis', 'app'),
]
CSS = open(D + '/menu-style.html').read().rstrip('\n')
def nav(current):
    parts = ['<nav class="site-nav" aria-label="Navigation du site"><div class="site-nav-in">',
             '<a class="brand" href="%s">AMAS en Lean</a>' % BASE, '<span class="sep" aria-hidden="true"></span>']
    first = True
    for f, href, label, kind in PAGES:
        if kind == 'app' and first:
            parts.append('<span class="sep" aria-hidden="true"></span><span class="grp">Simulations</span>'); first = False
        cur = ' aria-current="page"' if f == current else ''
        parts.append('<a href="%s%s"%s>%s</a>' % (BASE, href, cur, label))
    parts.append('<a class="ext" href="https://github.com/nverstaevel/AAMAS_LEAN" target="_blank" rel="noopener">Code Lean ↗</a>')
    parts.append('</div></nav>')
    return '\n'.join(parts)
for f, *_ in PAGES:
    p = 'docs/' + f
    s = open(p).read()
    s = re.sub(r'<style id="site-nav-style">.*?</style>\n', '', s, flags=re.S)
    s = re.sub(r'<nav class="site-nav".*?</nav>\n', '', s, flags=re.S)
    assert s.count('<div class="page">') == 1, f
    i = s.index('<div class="page">')
    s = s[:i] + CSS + '\n' + nav(f) + '\n' + s[i:]
    open(p, 'w').write(s)
print('ok')
