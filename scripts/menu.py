# Insère dans chaque page de docs/ : le menu commun en tête, et le sommaire de la page à gauche.
# Usage, depuis la racine du dépôt : python3 scripts/menu.py (à relancer après tout autre générateur)
# Pour ajouter une page : l'ajouter à PROJET ou à THEMES. Pour raccourcir un titre du sommaire : COURTS.
import os, re, unicodedata, html
from html.parser import HTMLParser
D = os.path.dirname(os.path.abspath(__file__))
BASE = 'https://nverstaevel.github.io/AAMAS_LEAN/'
PROJET = [
  ('synthese.html', 'synthese.html', 'Synthèse', "Ce qui est garanti, et quand choisir un AMAS"),
  ('presentation.html', 'presentation.html', 'Présentation', "La théorie, la démarche, les travaux proches"),
  ('chaine-de-preuve.html', '', 'Chaîne de preuve', "Les théorèmes du cadre, un par un"),
  ('modeles.html', 'modeles.html', 'Modèles', "Chaque application en un schéma"),
]
TOUTES = ('applications.html', 'applications.html', 'Toutes les applications', '')
THEMES = [
  ('Apprendre et jouer', [
    ('brigade.html', 'La brigade', "Jusqu'à 24 cuisiniers, avec ou sans chef"),
    ('apprenti.html', 'Apprendre à cuisiner', "Une équipe découvre les règles, partie après partie"),
    ('colonie.html', 'Criticité apprise', "Une colonie découvre ce qui est critique"),
    ('cuisine.html', 'Cuisine coopérative', "Deux cuisiniers sur le banc Overcooked"),
    ('cache-cache.html', 'Cache-cache', "Un fort prouvé face à des agents appris"),
    ('classifieur.html', 'Classifieur', "Des agents contexte apprennent des classes"),
    ('processus-gaussiens.html', 'Processus gaussiens locaux', "Des zones qui se coupent et fusionnent"),
    ('contextes-gp.html', 'Agents contexte et GP', "Prédire en connaissant son incertitude"),
    ('series.html', 'Prévoir en ligne', "Des agents qui savent quand ne pas croire le modèle")]),
  ('Robots et essaims', [
    ('stabilisation.html', 'Agir tous ensemble', "Se remettre de tout, sans osciller"),
    ('survie.html', 'Survivre ensemble', "Un abri, des gardes qui se relaient, des monstres"),
    ('brasier.html', 'Feu, drones et camions', "Deux rôles coopèrent sans se connaître"),
    ('commande.html', "Commander ce qu'on apprend", "Garantir une limite avec un modèle appris"),
    ('drone.html', 'Le drone qui apprend', "Voler sous le vent, apprendre d'un pilote"),
    ('vitesse.html', 'Conseiller une vitesse', "Rouler sûr, et savoir rendre la main"),
    ('essaim.html', 'Essaim qui se répare', "Des milliers de robots tiennent une forme"),
    ('entrepot.html', 'Entrepôt robotisé', "Des robots qui se cèdent le passage"),
    ('drp.html', 'Drones livreurs', "Une seule règle : baisser la somme des surcoûts"),
    ('simulation.html', 'Patrouille', "Garder un terrain sans oublier de case"),
    ('fourmis.html', 'Fourmis fourrageuses', "Finir le travail sans compter sur le hasard"),
    ('secours.html', 'Secours sur un incendie', "Évacuer les victimes à temps")]),
  ('Partager et planifier', [
    ('atelier.html', 'Atelier flexible', "Des machines qui se réorganisent après une panne"),
    ('recharge.html', 'Recharge de véhicules', "Qui couper quand le réseau sature"),
    ('emploi-du-temps.html', 'Emploi du temps', "Des cours qui se cèdent leur place"),
    ('feux-toulouse.html', 'Feux à Toulouse', "Des carrefours qui coopèrent"),
    ('symbiose.html', 'Symbiose industrielle', "Les déchets des uns, matière des autres"),
    ('pricing.html', 'Tarification', "Une grille de prix qui se répare")]),
]
COURTS = {
  "Une ruse trouvée après 380 millions de parties, exigée d'emblée par la preuve": 'Le surf, une ruse à prévoir', "L'enveloppe : la garantie pour une politique quelconque": "L'enveloppe",
  'Quelles règles sont nécessaires, lesquelles suffisent': 'Règles nécessaires ou suffisantes', 'Ce qui est prouvé, ce qui est mesuré': 'Prouvé et mesuré', "Comment les cacheurs AMAS s'y prennent": 'Les cacheurs AMAS',
  'La criticité et la résolution des SNC, formalisées et prouvées': 'Criticité et SNC prouvées', 'La démarche : prouver, simuler, confronter': 'La démarche', "Un générateur d'AMAS : LLM, Lean et simulation": "Un générateur d'AMAS",
  "La boucle sur un exemple : l'entrepôt robotisé": "Un exemple : l'entrepôt", 'Ce que les applications apprennent à la théorie': 'Leçons pour la théorie', "Vue d'ensemble : la chaîne prouvée": "Vue d'ensemble",
  'Avec un autre entraînement du même programme': 'Deux entraînements séparés', 'Une seule criticité, trois décisions': 'Une criticité, trois décisions',
  'Prendre une forme, depuis des positions au hasard': 'Prendre une forme', 'Parties où un cacheur est vu': 'Résultats',
}
VIDES = {'br','img','meta','link','input','hr','path','rect','line','circle','polyline','polygon','ellipse','source','wbr','col','use','stop'}
PANNEAUX = {'sim-head','chart-panel','chart-head','map-head','carte','panel','quick-card','apport'}
class Plan(HTMLParser):
    """Titres de la page, avec leur position dans le fichier."""
    def __init__(self, s):
        super().__init__(convert_charrefs=True); self.s = s; self.lignes = [0]
        for m in re.finditer('\n', s): self.lignes.append(m.end())
        self.pile, self.titres, self.cur, self.zones = [], [], None, []; self.actif = False; self.feed(s)
    def off(self): l, c = self.getpos(); return self.lignes[l - 1] + c
    def handle_starttag(self, t, a):
        a = dict(a); cl = (a.get('class') or '').split()
        if 'page' in cl and t == 'div': self.actif = True
        if t not in VIDES: self.pile.append((t, cl))
        if not self.actif: return
        par = [c for _, k in self.pile[:-1] for c in k]
        if t == 'header' and not any(z[0] == 'haut' for z in self.zones): self.zones.append(('haut', self.off(), t, a.get('id')))
        if t == 'section' and {'controls', 'scene', 'jeu'} & set(cl) and not any(z[0] == 'simulation' for z in self.zones): self.zones.append(('simulation', self.off(), t, a.get('id')))
        if t == 'section' and 'charts' in cl and not any(z[0] == 'courbes' for z in self.zones): self.zones.append(('courbes', self.off(), t, a.get('id')))
        if t in ('h2', 'h3') and not PANNEAUX & set(par):
            proche = self.pile[-2] if len(self.pile) > 1 else ('', [])
            if t == 'h2' or 'app-head' in proche[1] or 'notes' in proche[1] or (proche[0] == 'section' and 'props' in par): self.cur = [t, self.off(), a.get('id'), '']
    def handle_endtag(self, t):
        while self.pile:
            x = self.pile.pop()
            if x[0] == t: break
        if self.cur and t == self.cur[0]: self.titres.append(self.cur); self.cur = None
    def handle_data(self, d):
        if self.cur: self.cur[3] += d
def slug(t): return 's-' + (re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()).strip('-')[:40] or 'section')
def sommaire(s):
    """Donne un identifiant aux titres qui n'en ont pas ; rend la page et les entrées du sommaire."""
    p = Plan(s); pris = set(re.findall(r'\sid="([^"]+)"', s)); E, ajouts = [], []
    def ident(off, tag, i, voulu):
        if i: return i
        n, k = voulu, 2
        while n in pris: n = '%s-%d' % (voulu, k); k += 1
        pris.add(n); ajouts.append((off + 1 + len(tag), ' id="%s"' % n)); return n
    for nom, off, tag, i in p.zones: E.append((off, 1, ident(off, tag, i, {'haut': 'haut', 'simulation': 'simulation', 'courbes': 'courbes'}[nom]), {'haut': 'Introduction', 'simulation': 'La simulation', 'courbes': 'Les courbes'}[nom]))
    for tag, off, i, t in p.titres:
        t = ' '.join(t.split()); E.append((off, 2 if tag == 'h3' else 1, ident(off, tag, i, slug(t)), COURTS.get(t, t)))
    for off, x in sorted(ajouts, reverse=True): s = s[:off] + x + s[off:]
    E.sort(); return s, [(n, i, t) for _, n, i, t in E]
def lien(href, label, cur, desc=''): return '<a href="%s%s"%s>%s%s</a>' % (BASE, href, ' aria-current="page"' if cur else '', label, '<span>%s</span>' % desc if desc else '')
def nav(f):
    ici = next((l for _, L in THEMES for g, l, _ in L if g == f), None); app = ici or f == TOUTES[0]
    h = ['<nav class="site-nav" aria-label="Navigation du site"><div class="site-nav-in">', '<a class="brand" href="%s">AMAS en Lean</a>' % BASE]
    h += [lien(u, l, g == f) for g, u, l, _ in PROJET]
    h.append('<details class="apps%s"><summary><span class="long">Applications%s</span><span class="court">Menu</span></summary><div class="panneau"><div class="panneau-in">' % (' ici' if app else '', ' : ' + ici if ici else ''))
    h.append('<div class="projet"><h3>Le projet</h3><ul>' + ''.join('<li>%s</li>' % lien(u, l, g == f, d) for g, u, l, d in PROJET) + '<li><a href="https://github.com/nverstaevel/AAMAS_LEAN" target="_blank" rel="noopener">Code Lean ↗</a></li></ul></div>')
    for t, L in THEMES: h.append('<div><h3>%s</h3><ul>' % t + ''.join('<li>%s</li>' % lien(g, l, g == f, d) for g, l, d in L) + '</ul></div>')
    h += ['<div class="tout">%s</div>' % lien(TOUTES[1], TOUTES[2] + ' et leur apport à la théorie →', f == TOUTES[0]), '</div></div></details>', '<a class="ext" href="https://github.com/nverstaevel/AAMAS_LEAN" target="_blank" rel="noopener">Code Lean ↗</a>', '</div></nav>']
    return '\n'.join(h)
SCRIPT = '''<script id="site-nav-script">
(() => { const d = document.querySelector('.site-nav details'), s = document.getElementById('som'), b = s && s.querySelector('.som-b'), ferme = () => { s.classList.remove('ouvert'); b.setAttribute('aria-expanded', 'false'); };
document.addEventListener('click', e => { if (d && d.open && !d.contains(e.target)) d.open = false; if (s && !s.contains(e.target)) ferme(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') { if (d) d.open = false; if (s) ferme(); } });
if (!s) return; b.addEventListener('click', () => b.setAttribute('aria-expanded', s.classList.toggle('ouvert')));
const L = [...s.querySelectorAll('a')], C = L.map(a => document.getElementById(a.getAttribute('href').slice(1))); let prevu = false, avant = -1;
const suit = () => { prevu = false; let k = 0; C.forEach((c, i) => { if (c && c.getBoundingClientRect().top <= 120) k = i; }); if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) k = L.length - 1; if (k === avant) return; avant = k; L.forEach((a, i) => { a.classList.toggle('actif', i === k); if (i === k) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }); const l = s.querySelector('.som-l'), z = l.scrollHeight > l.clientHeight + 4 ? l : s; if (z.scrollHeight > z.clientHeight + 4) { const r = L[k].getBoundingClientRect(), q = z.getBoundingClientRect(); if (r.top < q.top + 40 || r.bottom > q.bottom - 40) z.scrollTop += r.top - q.top - q.height / 2; } };
L.forEach((a, i) => a.addEventListener('click', e => { ferme(); if (!C[i] || e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); C[i].scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); try { history.replaceState(null, '', a.hash); } catch (_) {} })); addEventListener('scroll', () => { if (!prevu) { prevu = true; requestAnimationFrame(suit); } }, { passive: true }); addEventListener('resize', suit); suit(); })();
</script>
'''
CSS = open(D + '/menu-style.html').read().rstrip('\n')
if __name__ == '__main__':
    P = [x[0] for x in PROJET] + [TOUTES[0]] + [g for _, L in THEMES for g, _, _ in L]
    PLEIN = '<script id="site-plein-script">\n' + open(os.path.join(D, 'plein-ecran.js')).read() + '</script>\n'
    PLEIN_CSS = '<style id="site-plein-style">\n' + open(os.path.join(D, 'plein-ecran.css')).read() + '</style>'
    for f in P:
        p = 'docs/' + f
        if not os.path.exists(p): print('absente :', f); continue
        s = open(p).read()
        s = re.sub(r'<style id="site-nav-style">.*?</style>\n', '', s, flags=re.S); s = re.sub(r'<nav class="site-nav".*?</nav>\n', '', s, flags=re.S)
        s = re.sub(r'<aside class="som".*?</aside>\n', '', s, flags=re.S); s = re.sub(r'<script id="site-nav-script">.*?</script>\n', '', s, flags=re.S)
        s = re.sub(r'<style id="site-plein-style">.*?</style>\n', '', s, flags=re.S); s = re.sub(r'<script id="site-plein-script">.*?</script>\n', '', s, flags=re.S)
        assert s.count('<div class="page">') == 1, f
        s, E = sommaire(s); i = s.index('<div class="page">')
        som = '<aside class="som" id="som" aria-label="Sommaire de la page"><button type="button" class="som-b" aria-expanded="false">Sommaire</button><nav class="som-l" aria-label="Sur cette page"><p class="som-titre">Sur cette page</p>' + ''.join('<a href="#%s"%s>%s</a>' % (j, ' class="n2"' if n == 2 else '', html.escape(t, quote=False)) for n, j, t in E) + '</nav></aside>'
        s = s[:i] + CSS + '\n' + PLEIN_CSS + '\n' + nav(f) + '\n' + som + '\n' + s[i:]
        open(p, 'w').write(s.rstrip('\n') + '\n' + SCRIPT + PLEIN)
    print('ok', len(P))
