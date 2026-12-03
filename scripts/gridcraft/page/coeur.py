# Assemble le moteur du jeu et les agents dans un seul script de page.
import sys
J=sys.argv[1]+'/'; L=['monde','abri','equipe','unique','local']; o="const GC = (() => { const mods = {}, req = n => mods[n.replace('./', '')];\n"
for n in L:
    t=open(J+n+'.js').read()
    if n=='abri': t=t[:t.index('if(require.main===module)')]
    o+="mods['%s'] = (() => { const module = { exports: {} }, require = req;\n%s\nreturn module.exports; })();\n"%(n,t.strip())
open('coeur.js','w').write(o+"return mods; })();\n")
