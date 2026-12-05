# Écrit docs/brasier.html. usage, depuis scripts/brasier : python3 page/coeur.py && python3 page/assemble.py, puis les générateurs de scripts/ (menu.py en dernier)
import re,sys
sys.path.insert(0,'page')
from courbe import courbe
S='page/'; D='../../docs/'
ref=open(D+'cuisine.html').read(); css=ref[:ref.index('<style id="site-nav-style">')]
css=re.sub(r'<title>.*?</title>','<title>Feu, drones et camions</title>',css); css=re.sub(r'/\* Layout :.*?\*/',"/* Layout : les réglages, les deux cartes côte à côte, les sept agents ; puis la règle, les preuves, les mesures et les limites. */",css,flags=re.S)
css=css[:css.index('/* Cuisine : le plateau')].rstrip()+'\n'+open(S+'page.css').read()+'</style>\n'
r=lambda n:open(S+n).read()
try: suite=r('suite.html')
except FileNotFoundError: suite=''
suite=suite.replace('<!--COURBE-->',courbe())
open(D+'brasier.html','w').write(css+r('corps.html').replace('<!--SUITE-->\n',suite)+'<script id="brasier-core">\n'+r('coeur.js')+'</script>\n<script>\n'+r('cartes.js')+'</script>\n<script>\n'+r('page.js')+'</script>\n'); print('ok')
