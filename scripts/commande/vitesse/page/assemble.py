# Écrit docs/vitesse.html. usage, depuis scripts/commande : venv/bin/python vitesse/page/trace.py (VEHICULE=ve, puis essence) && python3 vitesse/page/assemble.py
import os, re
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), ''); D = os.path.join(S, '../../../../docs/')
ref = open(D + 'cuisine.html').read().removeprefix('<meta charset="utf-8">\n'); css = ref[:ref.index('<style id="site-nav-style">')]
css = re.sub(r'<title>.*?</title>', '<title>Conseiller une vitesse, tenir le volant, et savoir rendre la main</title>', css)
css = re.sub(r'/\* Layout :.*?\*/', "/* Layout : le cas, les criticités, le bouclier ; le trajet rejoué (vue du conducteur, plan, criticités) ; l'apprentissage ; les limites. */", css, flags=re.S)
css = css[:css.index('/* Cuisine : le plateau')].rstrip() + '\n' + open(S + '../../page/page.css').read() + open(S + 'page.css').read() + '</style>\n'
r = lambda n: open(S + n).read()
# la version 4 : son chapitre après le premier, sa mesure en tête de « La mesure », ses données et son script
V4 = os.path.join(S, '../../vitesse4/page/'); r4 = lambda n: open(V4 + n).read()
import json, importlib.util
sp = importlib.util.spec_from_file_location('mesure4', V4 + 'mesure4.py'); m4 = importlib.util.module_from_spec(sp); sp.loader.exec_module(m4)
corps = r('corps.html')
# le volant : son chapitre après celui de la version 4, sa mesure si elle existe
VO = os.path.join(S, '../../volant/page/'); rv = lambda n: open(VO + n).read()
mv = ''
if os.path.exists(VO + 'mesure.py'):
    sp = importlib.util.spec_from_file_location('mesurev', VO + 'mesure.py'); mvm = importlib.util.module_from_spec(sp); sp.loader.exec_module(mvm); mv = mvm.html()
corps_volant = rv('corps-volant.html').replace('<!-- MESURE-VOLANT -->', mv) if os.path.exists(VO + 'donnees-volant.js') else ''
# la version 5 : tout ensemble, si son trajet est enregistré ; sa mesure si elle existe
V5 = os.path.join(S, '../../vitesse5/page/'); r5 = lambda n: open(V5 + n).read(); m5 = ''
if os.path.exists(V5 + 'mesure5.py'):
    sp = importlib.util.spec_from_file_location('mesure5', V5 + 'mesure5.py'); m5m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m5m); m5 = m5m.html()
corps_v5 = r5('corps5.html').replace('<!-- MESURE-V5 -->', m5) if os.path.exists(V5 + 'donnees5.js') else ''
# ---- le récit : en bref, le problème, comment il décide ; le système complet et sa mesure ; les étapes ; les limites
def chapitre(html, ident, num):
    """Le bloc <section class="chapitre" id=…> d'un des anciens corps, renuméroté."""
    i = html.index(f'<section class="chapitre" id="{ident}"'); j = html.index('</section>', i) + len('</section>')
    return '  ' + re.sub(r'<span class="num">\d+</span>', f'<span class="num">{num}</span>', html[i:j], count=1) + '\n'
def entre(html, debut, fin):
    i = html.index(debut); return html[i:html.index(fin, i)]
c1 = r('corps.html'); c4 = r4('corps4.html'); cv = rv('corps-volant.html'); c5 = r5('corps5.html') if corps_v5 else ''
mes123 = entre(c1, '    <h3>Version 3 : trafic dense, deux voitures</h3>', '\n  </section>\n\n  <section class="props notes"')
bref5, sec5 = (m5m.bref(), m5m.section()) if os.path.exists(V5 + 'mesure5.py') and hasattr(m5m, 'section') else ('', '')
_sp = importlib.util.spec_from_file_location('conforme5', V5 + 'conforme5.py'); mc = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(mc)
bref5, sec5 = bref5 + mc.bref(), sec5 + mc.section()
_sp = importlib.util.spec_from_file_location('bilan5', V5 + 'bilan5.py'); mb = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(mb)
bref5, sec5 = bref5 + mb.bref(), sec5 + mb.section()
_sp = importlib.util.spec_from_file_location('corrections5', V5 + 'corrections5.py'); mk = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(mk)
bref5, sec5 = mk.bref(), mk.theorie() + mk.section() + sec5   # la dernière comparaison, puis les corrections : les mesures qui suivent datent de l'ancien compteur
# les mesures d'avant les corrections : le titre, un résumé, et le détail replié
RESUMES = {'s-mesure5': "Deux mesures, sur cinq routes neuves chacune (36 à 40, puis 46 à 50). La première a montré une erreur de conception : le système reprenait la main sur une voiture arrêtée sur le marquage. Corrigée, la seconde passe de 145 pas hors sûreté (conducteur seul) à 90 en partage, dont 14 pendant que le système conduisait.",
           's-conforme': "Chaque groupe d'agents peut calibrer son erreur annoncée en route, avec une garantie prouvée en Lean. Sur 15 routes neuves, la promesse est tenue : environ 5 % de ratés pour 5 % visés. Mais les écarts ne baissent pas, et la borne reste une option.",
           's-prevenir': "Presque tous les écarts du système tombaient sur un plan qu'il ne garantissait plus. On a donc essayé de prévenir le conducteur dès que la garantie tombe. Ses propres écarts baissent, pas ceux du trajet, et le préavis reste court : 1 s en médiane. C'est aussi une option, absente de la dernière comparaison.",
           's-pertes': "Le plus souvent, c'est le véhicule de devant qui fait tomber la garantie (111 fois sur 148), et plus de la moitié du temps il faisait ce qu'on attendait de lui. Aucun signal essayé ne l'annonce nettement mieux que le hasard, et aider l'usager qui vient de surprendre a fait pire."}
AVIS = '<p class="avertissement"><b>Mesuré avant les corrections de décembre 2026</b>, avec l\'ancien compteur : les pas hors sûreté restent à recompter.</p>'
for ident, resume in RESUMES.items():
    i = sec5.index('</h2>', sec5.index(f'<h2 id="{ident}"')) + len('</h2>'); j = sec5.index('</section>', i)
    sec5 = sec5[:i] + f'\n    <p>{resume}</p>\n    {AVIS}\n    <details class="replie"><summary>Le détail</summary>' + sec5[i:j] + '</details>\n  ' + sec5[j:]
tete = r('recit-tete.html').replace('<!-- BREF-V5 -->', bref5).replace('<!-- REGLE-AIDE -->', mk.regle())
etapes = (r('recit-etapes.html').replace('<!-- CH1 -->', chapitre(c1, 'ch1', 2).replace('</span>Au volant</h2>', '</span>Le conseil de vitesse</h2>')).replace('<!-- MESURES-V123 -->', mes123)
          .replace('<!-- CH2 -->', chapitre(c4, 'ch2', 3)).replace('<!-- MESURE-V4 -->', m4.html())
          .replace('<!-- CH3 -->', chapitre(cv, 'ch3', 4)).replace('<!-- MESURE-VOLANT -->', mv))
corps = tete + ('\n' + chapitre(c5.replace('<!-- MESURE-V5 -->', ''), 'ch4', 1) if c5 else '') + sec5 + etapes + r('recit-fin.html')
css = css.replace('</style>', '.direct4-seul[hidden] { display: none !important; }\n#c4-volant { aspect-ratio: auto; height: 380px; }\n#c4-dessus { aspect-ratio: auto; height: 300px; }\n#c4-agents { aspect-ratio: auto; height: 430px; }\n#c4-trajet { aspect-ratio: auto; height: 380px; cursor: pointer; }\n#c5-dessus { aspect-ratio: auto; height: 420px; }\n#c5-volant { aspect-ratio: auto; height: 420px; }\n#c5-crit { aspect-ratio: auto; height: 300px; }\n#c5-trajet { aspect-ratio: auto; height: 300px; cursor: pointer; }\n#v5-volant { aspect-ratio: auto; height: 420px; }\n#v5-dessus { aspect-ratio: auto; height: 420px; }\n#v5-agents { aspect-ratio: auto; height: 640px; }\n#v5-trajet { aspect-ratio: auto; height: 640px; cursor: pointer; }\n</style>')
open(D + 'vitesse.html', 'w').write('<meta charset="utf-8">\n' + css + corps + '<script>\n' + r('donnees-ve.js') + r('donnees-essence.js') + ''.join(r4(x) for x in ('donnees4.js', 'donnees4-essence.js') if os.path.exists(V4 + x)) + '</script>\n<script>\n' + r('direct.js') + '</script>\n<script>\n' + r('page.js') + '</script>\n<script>\n' + r4('direct4.js') + '</script>\n<script>\n' + r4('page4.js') + '</script>\n' + ('<script>\n' + rv('donnees-volant.js') + '</script>\n<script>\n' + rv('volant.js') + '</script>\n' if corps_volant else '') + ('<script>\n' + r5('donnees5.js') + '</script>\n<script>\n' + r5('page5.js') + '</script>\n' if corps_v5 else ''))
print('ok', os.path.getsize(D + 'vitesse.html') // 1024, 'Ko')
