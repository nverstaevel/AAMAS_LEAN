# Assemble le moteur du jeu et les agents dans un seul script, puis 24 cartes réservées. usage : python3 page/coeur.py (depuis scripts/brasier)
import json
o="const BR = (() => { const mods = {}, req = n => mods[n.replace('./', '')];\n"
for n in ['alea','monde','scripted','futur','croyance','equipe','criticite','classique','appris','rendu']:
    o+="mods['%s'] = (() => { const module = { exports: {} }, require = req;\n%s\nreturn module.exports; })();\n"%(n,open('code/'+n+'.js').read().strip())
o+="mods['gain.json'] = "+open('code/gain.json').read()+";\n"  # poids de la criticité apprise des camions (apprend-gain.py)
o+="return mods; })();\nconst PPO = "+open('ppo/reseau.json').read()+";\n"+open('page/calcul.js').read()
open('page/coeur.js','w').write(o)
C=json.load(open('donnees/cartes-default-303.json'))[:24]
open('page/cartes.js','w').write('const CARTES = '+json.dumps(C,separators=(',',':'))+';\n')
