# Trame commune et scènes des modèles AMAS (SVG). Utilisé par modeles.py.
import html, textwrap
# jetons : nom -> (variable CSS, valeur claire utilisée pour l'export en image)
TOK = {'bg': ('--bg', '#f5f6f8'), 'surf': ('--surface', '#ffffff'), 'fg': ('--fg', '#1a2130'), 'mut': ('--muted', '#5a6476'),
       'line': ('--line', '#d7dbe3'), 'act': ('--series-1', '#2a78d6'), 'crit': ('--contra', '#c0352b'), 'warn': ('--warn', '#9a5b00'),
       'good': ('--good', '#1d7a46'), 'neu': ('--neutral-soft', '#eceff3')}
FONT = "'IBM Plex Sans', 'Helvetica Neue', Arial, sans-serif"
SERIF = "'IBM Plex Serif', Georgia, serif"
def v(c): return 'var(%s, %s)' % TOK[c]
def st(**k): return 'style="%s"' % ';'.join('%s:%s' % (a.replace('_', '-'), b) for a, b in k.items())
def R(x, y, w, h, c='surf', s=None, rx=0, o=1, sw=1.5, dash=None):
    return '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" %s/>' % (x, y, w, h, rx, st(fill=v(c) if c else 'none', fill_opacity=o, stroke=v(s) if s else 'none', stroke_width=sw, **({'stroke_dasharray': dash} if dash else {})))
def C(x, y, r, c='act', s=None, o=1, sw=1.5):
    return '<circle cx="%g" cy="%g" r="%g" %s/>' % (x, y, r, st(fill=v(c) if c else 'none', fill_opacity=o, stroke=v(s) if s else 'none', stroke_width=sw))
def L(pts, c='mut', sw=1.5, dash=None, arrow=None):
    """Ligne brisée ; avec `arrow`, une pointe dessinée (pas de marqueur : certains lecteurs les ignorent)."""
    import math
    k = dict(fill='none', stroke=v(c), stroke_width=sw, stroke_linejoin='round', stroke_linecap='round'); tete = ''
    if arrow:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]; n = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / n, (y1 - y0) / n; a = 5 + 2.2 * sw; b = a * .48
        tete = '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" %s/>' % (x1, y1, x1 - a * ux - b * uy, y1 - a * uy + b * ux, x1 - a * ux + b * uy, y1 - a * uy - b * ux, st(fill=v(c)))
        pts = pts[:-1] + [(x1 - a * .8 * ux, y1 - a * .8 * uy)]
    if dash: k['stroke_dasharray'] = dash
    return '<polyline points="%s" %s/>%s' % (' '.join('%.4g,%.4g' % p for p in pts), st(**k), tete)
def T(x, y, t, c='fg', sz=13, w=400, a='start', f=FONT):
    return '<text x="%g" y="%g" text-anchor="%s" %s>%s</text>' % (x, y, a, st(fill=v(c), font_family=f, font_size='%gpx' % sz, font_weight=700 if w >= 600 else w), html.escape(t))
def TW(x, y, t, n, c='fg', sz=13, w=400, lh=None, a='start'):
    ls = textwrap.wrap(t, n); lh = lh or sz * 1.28
    return ''.join(T(x, y + i * lh, l, c, sz, w, a) for i, l in enumerate(ls)), len(ls) * lh
# ---------- scènes, dans un cadre de 340 × 190 ----------
def robot(x, y, r=10, c='act', t=None):
    return C(x, y, r, c, 'surf', sw=2) + (T(x, y + 4, t, 'surf', 11, 600, 'middle') if t else '')
def s_patrouille(p):
    g = ''; ois = [[.1, .05, .2, .35, .5, .45, .3], [0, .1, .25, .4, .6, .95, .5], [.1, .15, .3, .35, .45, .5, .4], [.2, .3, .35, .15, 0, .1, .25]]
    for j, r in enumerate(ois):
        for i, o in enumerate(r): g += R(16 + i * 44, 8 + j * 38, 42, 36, 'mut', 'line', 2, o * .75 + .02, 1)
    g += R(16 + 5 * 44, 8 + 38, 42, 36, None, 'crit', 2, 1, 3)
    g += L([(37, 64), (37 + 44, 64), (37 + 88, 64), (37 + 132, 64), (37 + 176, 64), (37 + 206, 64)], 'act', 2.5, '5 4', p + '-act') + robot(37, 64) + robot(16 + 4 * 44 + 21, 8 + 3 * 38 + 18)
    return g + T(170, 182, 'plus la case est foncée, plus elle est délaissée', 'mut', 12, a='middle')
def s_recharge(p):
    g = T(14, 16, 'marge', 'mut', 12) + T(326, 16, '2 places', 'mut', 12, a='end')
    for i, (m, ok) in enumerate([(0, 1), (1, 1), (3, 0), (5, 0)]):
        y = 26 + i * 37; c = 'crit' if m == 0 else 'act'
        g += R(14, y + 6, 112, 14, 'neu', None, 3) + R(14, y + 6, max(4, m * 21), 14, c, None, 3)
        g += R(142, y + 2, 46, 17, c, None, 5) + R(150, y - 4, 26, 9, c, None, 3) + C(152, y + 21, 4, 'fg') + C(178, y + 21, 4, 'fg')
        if ok: g += L([(192, y + 11), (262, y + 11)], 'good', 3)
        else: g += T(204, y + 15, 'attend', 'mut', 13)
    g += R(266, 22, 44, 70, 'surf', 'good', 6, 1, 2.5) + '<polygon points="293,38 278,60 287,60 283,77 298,54 289,54" %s/>' % st(fill=v('good'))
    return g + T(170, 182, 'sans marge, un véhicule ne peut plus attendre', 'mut', 12, a='middle')
def s_edt(p):
    g = ''
    for i, d in enumerate(['lun', 'mar', 'mer', 'jeu']): g += T(47 + i * 54, 14, d, 'mut', 12, a='middle')
    plein = {(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (0, 2), (2, 2), (3, 2), (1, 2)}
    for j in range(3):
        for i in range(4):
            g += R(22 + i * 54, 22 + j * 44, 50, 40, 'act' if (i, j) in plein else 'surf', 'line', 4, .28 if (i, j) in plein else 1)
    g += R(22 + 2 * 54, 22 + 44, 50, 40, 'act', None, 4) + T(47 + 108, 22 + 44 + 25, 'D', 'surf', 15, 600, 'middle')
    g += L([(22 + 2 * 54 + 46, 86), (22 + 3 * 54 + 22, 86)], 'act', 2.5, None, p + '-act')
    g += R(276, 66, 50, 40, 'crit', None, 4) + T(301, 91, 'C', 'surf', 15, 600, 'middle') + T(301, 122, 'non placé', 'crit', 12, 600, 'middle')
    g += L([(301, 62), (301, 44), (156, 44), (156, 60)], 'crit', 2.5, None, p + '-crit')
    return g + T(170, 182, 'D se déplace, C prend sa place : une cession', 'mut', 12, a='middle')
def s_feux(p):
    g = R(0, 62, 340, 44, 'neu') + R(148, 0, 44, 166, 'neu')
    for i in range(5): g += R(118 - i * 26, 88, 20, 11, 'crit', None, 3)
    for i in range(2): g += R(202 + i * 26, 69, 20, 11, 'act', None, 3)
    g += R(155, 34, 11, 20, 'act', None, 3)
    g += C(140, 116, 7, 'good') + C(200, 54, 7, 'good') + C(140, 54, 7, 'crit') + C(200, 116, 7, 'crit')
    g += L([(142, 93), (196, 93), (240, 93)], 'good', 2.5, None, p + '-good')
    return g + T(66, 140, '5 véhicules, 4 décisions', 'crit', 12, 600, 'middle') + T(170, 184, 'le vert va à la phase de la voie la plus critique', 'mut', 12, a='middle')
def usine(x, y, c): return L([(x, y + 34), (x, y + 10), (x + 13, y + 18), (x + 13, y + 10), (x + 26, y + 18), (x + 26, y), (x + 38, y), (x + 38, y + 34), (x, y + 34)], c, 2.5)
def s_symbiose(p):
    g = ''
    for i, (q, t) in enumerate([(3, 'solvant pur'), (2, 'nettoyage'), (1, 'combustible')]):
        x = 18 + i * 112; y = 36 + i * 26
        g += usine(x, y, 'act' if i else 'mut') + T(x + 19, y + 52, t, 'fg', 12, a='middle')
        for k in range(3): g += R(x + 46, y + 24 - k * 11, 14, 8, 'good' if k < q else 'neu', 'line', 2)
        if i < 2: g += L([(x + 66, y + 18), (x + 106, y + 34)], 'good', 2.5, None, p + '-good')
    g += L([(22, 150), (60, 150)], 'crit', 2, '4 4', p + '-crit') + T(68, 154, 'sinon : enfouissement', 'crit', 12)
    return g + T(170, 182, 'à chaque usage, la matière perd de la qualité', 'mut', 12, a='middle')
def s_secours(p):
    g = ''
    for j in range(4):
        for i in range(8):
            f = (i, j) in {(6, 0), (7, 0), (7, 1), (6, 1), (5, 0)}; z = (i, j) in {(4, 0), (5, 1), (6, 2), (7, 2)}
            g += R(10 + i * 40, 4 + j * 40, 38, 38, 'crit' if f else 'warn' if z else 'surf', 'line', 2, .75 if f else .18 if z else 1, 1)
    g += C(10 + 4 * 40 + 19, 4 + 40 + 19, 12, 'crit', 'surf', sw=2) + C(10 + 2 * 40 + 19, 4 + 19, 8, 'warn', 'surf', sw=2) + C(10 + 5 * 40 + 19, 4 + 3 * 40 + 19, 6, 'mut', 'surf', sw=2)
    g += R(14, 128, 34, 34, 'good', None, 4) + R(28, 133, 6, 24, 'surf') + R(19, 142, 24, 6, 'surf')
    g += L([(109, 103), (149, 103), (149, 63), (170, 63)], 'act', 2.5, '5 4', p + '-act') + robot(109, 103)
    return g + T(170, 182, 'plus le point est gros, plus la victime est urgente', 'mut', 12, a='middle')
def s_pricing(p):
    g = L([(30, 6), (30, 150), (330, 150)], 'mut', 1.5); pr = [96, 84, 46, 60, 40]; fl = [58, 54, 50, 36, 32]
    for i in range(5):
        x = 44 + i * 57; c = 'crit' if i == 2 else 'act'
        g += R(x, 150 - pr[i], 40, pr[i], c, None, 3, 1 if i == 2 else .55) + L([(x - 5, 150 - fl[i]), (x + 45, 150 - fl[i])], 'fg', 2, '4 3') + T(x + 20, 165, ['1', '10', '50', '100', '500'][i], 'mut', 12, a='middle')
    g += L([(178, 100), (178, 86)], 'crit', 3, None, p + '-crit') + L([(162, 84), (230, 84)], 'crit', 1.5, '3 3')
    g += T(326, 18, 'tirets : plancher de marge', 'mut', 12, a='end')
    return g + T(170, 184, 'un palier en défaut remonte au prix du palier suivant', 'mut', 12, a='middle')
def s_gp(p):
    import math
    f = lambda x: 78 - 26 * math.sin(x / 26.0) - (18 * math.sin((x - 204) / 7.0) if x > 204 else 0)
    g = R(8, 18, 92, 124, 'act', None, 4, .10) + R(102, 18, 100, 124, 'act', None, 4, .20) + R(204, 18, 128, 124, 'crit', None, 4, .16)
    g += L([(x, f(x)) for x in range(10, 331, 2)], 'mut', 2)
    for x in [20, 50, 82, 112, 146, 180] + list(range(210, 331, 9)): g += C(x, f(x) + (3 if x % 2 else -3), 3.5, 'crit' if x > 204 else 'act')
    g += L([(268, 8), (268, 152)], 'crit', 3, '6 4') + T(268, 166, 'coupe', 'crit', 13, 600, 'middle') + T(54, 136, '3 points', 'act', 12, 600, 'middle') + T(152, 136, '3 points', 'act', 12, 600, 'middle') + T(236, 136, '14 points', 'crit', 12, 600, 'middle')
    return g + T(170, 186, 'une zone surchargée devient deux zones', 'mut', 12, a='middle')
def s_classif(p):
    g = R(22, 14, 150, 92, 'act', 'act', 4, .16, 2) + R(120, 58, 190, 96, 'warn', 'warn', 4, .16, 2)
    for x, y in [(44, 34), (70, 70), (100, 40), (58, 92)]: g += C(x, y, 5, 'act')
    for x, y in [(196, 130), (240, 84), (280, 120), (218, 104)]: g += R(x - 5, y - 5, 10, 10, 'warn')
    g += C(146, 80, 7, 'act', 'crit', 1, 3) + T(184, 34, 'exemple', 'crit', 13, 600) + L([(190, 40), (153, 74)], 'crit', 1.5)
    g += L([(160, 60), (160, 152)], 'crit', 2.5, '5 4') + L([(124, 140), (154, 140)], 'crit', 2.5, None, p + '-crit')
    return g + T(170, 182, "l'agent de l'autre classe se rétracte", 'mut', 12, a='middle')
def s_ctx(p):
    import math
    f = lambda x: 92 - 34 * math.sin(x / 48.0)
    up = [(x, f(x) - 18) for x in range(20, 321, 6)]; lo = [(x, f(x) + 18) for x in range(320, 19, -6)]
    g = R(14, 8, 180, 148, 'act', 'act', 4, .08, 2) + R(160, 8, 168, 148, 'good', 'good', 4, .08, 2)
    g += '<polygon points="%s" %s/>' % (' '.join('%g,%g' % q for q in up + lo), st(fill=v('mut'), fill_opacity=.2)) + L([(x, f(x)) for x in range(20, 321, 6)], 'fg', 2)
    for x, e in [(36, 6), (74, -7), (112, 5), (212, -6), (250, 8), (300, -5)]: g += C(x, f(x) + e, 4, 'act' if x < 170 else 'good')
    g += C(146, 22, 7, 'crit', 'surf', sw=2) + L([(146, 30), (146, f(146) - 4)], 'crit', 2, '4 3') + T(134, 27, 'trop loin', 'crit', 13, 600, 'end')
    return g + T(170, 178, "l'erreur se juge à l'aune de l'incertitude de l'agent", 'mut', 12, a='middle')
def s_entrepot(p):
    g = ''
    for y in (6, 112):
        for i in range(7):
            if i != 5 or y == 6: g += R(12 + i * 46, y, 42, 44, 'mut', None, 2, .45)
    g += R(8, 56, 324, 50, 'surf', 'line') + R(12 + 5 * 46, 112, 42, 44, 'surf', 'line')
    g += robot(50, 81, 15, 'crit', '1') + robot(120, 81, 13, 'act', '2') + robot(190, 81, 13, 'act', '3') + robot(263, 81, 13, 'act', '4')
    for a, b in [(68, 102), (136, 172), (206, 244)]: g += L([(a, 81), (b, 81)], 'crit' if a == 68 else 'act', 2.5, None, p + ('-crit' if a == 68 else '-act'))
    g += L([(263, 97), (263, 128)], 'act', 2.5, None, p + '-act') + T(263, 150, 'libre', 'good', 12, 600, 'middle')
    return g + T(170, 180, 'le robot 1, le plus critique, pousse la file', 'mut', 12, a='middle')
def s_fourmis(p):
    g = ''; m = [[.5, .4, .3, .2, .1, .05, 0, 0], [.7, .6, .5, .3, .2, .1, .05, 0], [.6, .7, .6, .5, .3, .2, .1, 0], [.5, .5, .5, .4, .2, .1, 0, 0]]
    for j in range(4):
        for i in range(8): g += R(10 + i * 40, 4 + j * 40, 38, 38, 'mut', 'line', 2, m[j][i] * .55, 1)
    for i in range(2, 5): g += R(10 + i * 40 + 12, 4 + 80 + 12, 14, 14, 'act', None, 2)
    g += C(69, 103, 17, 'surf', 'fg', 1, 3) + T(69, 107, 'nid', 'fg', 12, 600, 'middle') + C(229, 103, 15, 'crit', 'surf', sw=2) + T(229, 108, '12', 'surf', 13, 600, 'middle')
    g += C(150, 103, 6, 'crit', 'surf', sw=2) + L([(142, 120), (106, 120)], 'crit', 2, None, p + '-crit') + T(124, 136, 'rentre', 'crit', 12, 600, 'middle')
    g += C(189, 23, 6, 'act', 'surf', sw=2) + L([(198, 23), (264, 23)], 'act', 2.5, None, p + '-act') + T(232, 40, 'cherche', 'act', 12, 600, 'middle')
    return g + T(170, 182, 'foncé : déjà exploré ; carrés : jetons de piste', 'mut', 12, a='middle')

def s_essaim(p):
    forme = {(i, j) for j, (a, b) in enumerate([(3, 6), (2, 7), (2, 7), (3, 6)]) for i in range(a, b + 1)}; g = ''; trou = (6, 1)
    for j in range(4):
        for i in range(8):
            f = (i, j) in forme; g += R(10 + i * 40, 4 + j * 40, 38, 38, 'act' if f else 'surf', 'act' if f else 'line', 4, .14 if f else 1, 1)
            if f and (i, j) != trou: g += C(29 + i * 40, 23 + j * 40, 10, 'warn' if j == 1 and 2 <= i <= 5 else 'act')
    g += C(29 + 6 * 40, 63, 11, 'surf', 'crit', 1, 3)
    for i, j in [(1, 1), (0, 1), (0, 2), (1, 3)]: g += C(29 + i * 40, 23 + j * 40, 8, 'mut')
    for i in range(1, 6): g += L([(29 + i * 40 + 10, 63), (29 + (i + 1) * 40 - 11, 63)], 'fg', 2, None, p + '-fg')
    return g + T(170, 182, 'chacun se décale : le trou ressort vers la réserve', 'mut', 12, a='middle')

def s_cache(p):
    g = ''; mur = {(2, 0), (3, 0), (5, 0), (6, 0), (2, 1), (6, 1), (2, 2), (6, 2), (2, 3), (3, 3), (4, 3), (6, 3)}
    cs = lambda i, j, v: R(16 + i * 40, 10 + j * 40, 28, 28, 'warn', 'fg', 4, .55, 1.5) + (R(24 + i * 40, 23 + j * 40, 12, 9, 'fg', None, 2) + L([(26 + i * 40, 23 + j * 40), (26 + i * 40, 19 + j * 40), (34 + i * 40, 19 + j * 40), (34 + i * 40, 23 + j * 40)], 'fg', 2) if v else '')
    for j in range(4):
        for i in range(8): g += R(10 + i * 40, 4 + j * 40, 38, 38, 'mut' if (i, j) in mur else 'act' if 3 <= i <= 5 and 1 <= j <= 2 else 'surf', 'line', 3, .75 if (i, j) in mur else .16 if 3 <= i <= 5 and 1 <= j <= 2 else 1, 1)
    g += cs(4, 0, True)
    g += L([(212, 126), (246, 126), (246, 160), (212, 160), (212, 126)], 'crit', 2.5, '5 4')
    g += C(149, 63, 11, 'act', 'surf', sw=2) + C(309, 143, 11, 'act', 'surf', sw=2) + R(316, 122, 14, 14, 'warn', 'fg', 2, .8, 1) + L([(297, 143), (250, 143)], 'act', 2.5, None, p + '-act')
    g += '<polygon points="216,74 244,74 244,48" %s/>' % st(fill=v('warn'), stroke=v('fg'), stroke_width=1.2) + C(29, 23, 11, 'crit', 'surf', sw=2) + C(29, 63, 11, 'crit', 'surf', sw=2)
    return g + T(170, 182, 'boucher, rentrer la rampe, fermer le dernier', 'mut', 12, a='middle')

def s_cuisine(p):
    g = ''; sol = {(i, j) for i in range(1, 7) for j in (1, 2)}
    for j in range(4):
        for i in range(8): g += R(10 + i * 40, 4 + j * 40, 38, 38, 'surf' if (i, j) in sol else 'warn', 'line', 4, 1 if (i, j) in sol else .25, 1)
    for i, t in [(2, 'cuit'), (5, '2/3')]: g += C(29 + i * 40, 23, 15, 'fg') + T(29 + i * 40, 27, t, 'surf', 10.5, 600, 'middle')
    g += C(29 + 5 * 40, 23, 17, None, 'crit', 1, 3) if False else R(211, 5, 36, 36, None, 'crit', 18, 1, 3)
    for dx, dy in [(-7, 3), (7, 3), (0, -6)]: g += C(29 + dx, 103 + dy, 7, 'warn', 'fg', 1, 1)
    g += C(309, 63, 11, 'surf', 'fg', 1, 1.5) + C(309, 63, 7, 'line') + R(130, 126, 38, 34, 'good', None, 4, .8) + L([(139, 143), (160, 143)], 'surf', 3, None, p + '-surf')
    g += C(149, 103, 11, 'act', 'surf', sw=2) + C(161, 97, 6, 'warn', 'fg', 1, 1) + L([(160, 91), (216, 48)], 'act', 2.5, None, p + '-act') + C(229, 103, 11, 'act', 'surf', sw=2) + L([(241, 103), (266, 103)], 'mut', 2, '4 3', p + '-mut')
    return g + T(170, 182, "l'un sert la commande la plus ancienne, l'autre cède", 'mut', 12, a='middle')

def s_colonie(p):
    import math
    g = C(170, 84, 13, 'neu', 'line', 1, 1.5); S = [(52, 40, .8), (170, 22, .35), (290, 42, .6), (262, 132, .9), (76, 130, .15)]
    for x, y, _ in S: g += L([(170, 84), (x, y)], 'line', 6)
    g += C(170, 84, 13, 'neu', 'line', 1, 1.5)
    for i, (x, y, n) in enumerate(S):
        g += C(x, y, 20, 'surf', 'crit' if n < .2 else 'fg', 1, 3 if n < .2 else 1.5); h = 30 * n; g += R(x - 13, y + 15 - h, 26, h, 'crit' if n < .2 else 'act', None, 3, .35) + T(x, y + 5, '?', 'fg', 15, 600, 'middle')
    for x, y in [(98, 66), (128, 100), (212, 60), (222, 108), (196, 92)]: g += C(x, y, 6, 'act', 'surf', sw=1.5)
    g += L([(202, 88), (217, 101)], 'mut', 1.2, '2 3') + L([(122, 104), (97, 119)], 'act', 2.2, None, p + '-act')
    return g + T(170, 182, 'les agents devinent ce qui presse, et se le disent', 'mut', 12, a='middle')

def s_apprenti(p):
    g = ''
    for i, (t, r, k) in enumerate([('oignon', 'dedans', 'good'), ('assiette', '?', 'crit'), ('soupe', '?', 'crit')]):
        y = 8 + i * 34; g += R(30, y, 190, 27, 'surf', k, 6, 1, 3 if k == 'crit' else 1.5) + T(42, y + 18, t + ' + marmite' if i < 2 else 'soupe + guichet', 'fg', 12) + T(206, y + 18, r, k, 12, 600, 'end')
    g += R(262, 22, 60, 60, 'neu', 'fg', 10, 1, 1.5) + C(292, 48, 18, 'fg') + C(292, 48, 13, 'act') + C(262, 104, 9, 'act', 'surf', sw=2) + C(318, 104, 9, 'act', 'surf', sw=2)
    g += L([(258, 94), (228, 62)], 'act', 2.2, None, p + '-act')
    for i, h in enumerate([4, 20, 24, 24, 27, 30]): g += R(60 + i * 40, 164 - h, 22, h, 'act', None, 3, .55)
    return g + T(170, 182, 'partie après partie, les règles puis les habitudes', 'mut', 12, a='middle')

def s_brigade(p):
    g = R(14, 24, 312, 112, 'neu', 'line', 8) + R(60, 66, 92, 28, 'surf', 'line', 4) + R(190, 66, 92, 28, 'surf', 'line', 4)
    for x, y, k in [(70, 8, 'crit'), (170, 8, 'fg'), (270, 8, 'fg'), (110, 152, 'fg'), (230, 152, 'fg')]: g += C(x, y + 4, 11, 'surf', k, 1, 3 if k == 'crit' else 1.5)
    for i, (x, y) in enumerate([(38, 45), (104, 45), (136, 45), (170, 80), (216, 45), (250, 115), (170, 115), (90, 115), (300, 80)]): g += C(x, y, 9, 'act', 'crit' if i == 1 else 'surf', sw=3 if i == 1 else 1.5)
    g += L([(96, 37), (80, 20)], 'crit', 2, '3 2') + L([(148, 45), (160, 62)], 'act', 2.2, None, p + '-act') + L([(216, 34), (180, 17)], 'mut', 1.4, '3 3') + L([(130, 34), (160, 17)], 'mut', 1.4, '3 3')
    return g + T(170, 182, 'un prix monte là où deux cuisiniers se disputent', 'mut', 12, a='middle')

def s_atelier(p):
    g = ''
    for i, y in enumerate([22, 66, 110]): g += R(52, y, 276, 34, 'neu', 'line', 5) + T(12, y + 22, 'M%d' % (i + 1), 'mut', 12)
    for x, y, w, n, k in [(58, 27, 62, '1', None), (124, 27, 88, '2', 'crit'), (58, 71, 84, '3', None), (146, 71, 48, '1', None), (216, 71, 84, '2', 'crit'), (58, 115, 46, '2', None), (220, 115, 56, '3', None)]:
        g += R(x, y, w, 24, 'act', k, 4, 1, 3) + T(x + w / 2, y + 17, n, 'surf', 12, 600, a='middle')
    for x in range(112, 206, 12): g += L([(x, 139), (x + 12, 115)], 'crit', 1.5)
    g += R(112, 115, 98, 24, None, 'crit', 3) + L([(190, 51), (238, 113)], 'act', 2.2, '4 3', p + '-act') + L([(252, 113), (238, 97)], 'mut', 1.8, None, p + '-mut')
    return g + T(170, 172, 'une panne, puis deux opérations s\'entendent', 'mut', 12, a='middle')

def s_survie(p):
    g = R(60, 22, 220, 122, 'neu', 'line', 6)
    for x, y in [(60, 22), (92, 22), (124, 22), (156, 22), (188, 22), (60, 54), (60, 86), (60, 118), (92, 118), (124, 118), (156, 118), (188, 118)]: g += R(x + 3, y + 3, 26, 24, 'mut', None, 6, .35)
    g += R(92, 54, 96, 62, 'warn', None, 4, .16) + R(188, 54, 32, 32, 'warn', 'warn', 3, .2, 2.5) + R(188, 88, 32, 28, 'mut', None, 6, .35)
    for x, y in [(110, 72), (110, 100), (142, 100)]: g += C(x, y, 10, 'act', 'surf')
    g += C(148, 70, 10, 'act', 'surf') + C(204, 70, 10, 'act', 'crit', sw=3)
    g += L([(161, 65), (188, 65)], 'act', 2.2, None, p + '-act') + L([(190, 77), (163, 77)], 'crit', 2, '3 2')
    for x, y in [(236, 60), (256, 86), (248, 116)]: g += R(x, y, 18, 18, 'crit', None, 4, .75)
    return g + T(170, 172, 'un garde affaibli cède la porte au plus solide', 'mut', 12, a='middle')

def s_brasier(p):
    g = R(20, 18, 118, 118, 'act', 'act', 4, .1, 1.5, '5 4')
    for i, (x, y) in enumerate([(84, 30), (106, 30), (84, 52), (106, 52), (62, 52), (106, 74), (84, 74)]): g += R(x, y, 20, 20, 'crit', None, 2, .55 if i in (0, 4, 6) else .9)
    g += C(40, 112, 11, 'act', 'surf') + T(40, 116, 'D', 'surf', 12, 600, a='middle')
    for x, y in [(200, 96), (224, 96), (212, 118), (236, 118)]: g += R(x, y, 18, 18, 'warn', 'fg', 2, .8, 1.2)
    g += R(160, 42, 24, 22, 'fg', 'surf', 3) + T(172, 58, 'C', 'surf', 12, 600, a='middle') + L([(158, 53), (132, 60)], 'act', 3, None, p + '-act')
    g += R(262, 18, 24, 22, 'fg', 'surf', 3) + T(274, 34, 'C', 'surf', 12, 600, a='middle') + L([(258, 29), (190, 46)], 'mut', 1.5, '3 3') + L([(54, 108), (158, 66)], 'mut', 1.5, '3 3')
    return g + T(170, 172, 'on annonce un effet, pas un rôle', 'mut', 12, a='middle')

def s_commande(p):
    import math
    g = R(10, 8, 320, 22, 'crit', None, 0, .18) + R(10, 128, 320, 22, 'crit', None, 0, .18)   # limites
    mid = [(40 + 14 * h, 70 + 1.2 * h) for h in range(21)]; e = [.075 * h * h for h in range(21)]
    up = [(x, y - d) for (x, y), d in zip(mid, e)]; lo = [(x, y + d) for (x, y), d in zip(mid, e)]
    g += '<polygon points="%s" %s/>' % (' '.join('%g,%g' % q for q in up + lo[::-1]), st(fill=v('act'), fill_opacity=.15))
    g += L(mid, 'act', 2, '5 4') + C(40, 70, 6, 'fg', 'surf', sw=2)
    for x, y, o in [(70, 64, .9), (120, 86, .6), (180, 74, .9), (236, 102, .35), (280, 82, .9)]: g += C(x, y, 5, 'crit', 'surf', o, 1)
    g += C(306, 127, 9, 'crit', 'surf', sw=2.5) + T(292, 124, 'la marge touche la limite', 'crit', 12, 600, 'end')
    return g + T(170, 172, "chaque agent annonce son erreur ; elle se compose sur l'horizon", 'mut', 12, a='middle')

ROLE = {'A': ('act', 'act', 'QUI AGIT', None), 'R': ('crit', 'crit', 'EST AIDÉ', None), 'AR': ('act', 'crit', 'AGIT ET EST AIDÉ', None),
        'P': ('line', 'mut', 'ENTITÉ PASSIVE', '5 4')}
TRAIT = {'aide': ('act', 2.6, None), 'msg': ('act', 1.6, '7 4'), 'voit': ('mut', 1.6, None), 'trace': ('mut', 1.6, '2 4')}
def pastille(x, y, n, c):
    return C(x, y, 9, 'surf', c, 1, 1.8) + T(x, y + 4, str(n), c, 11.5, 600, 'middle')
def schema(p, d):
    """Trame commune : environnement, réseau de tous les agents (rôle, action, criticité), ce qu'ils s'échangent, règle."""
    agents, liens = d['net']; n = len(agents)
    g = ''
    g += T(28, 34, 'ENVIRONNEMENT', 'mut', 12.5, 600) + TW(28, 55, d['env'], 60, 'fg', 14)[0]
    g += R(520, 20, 450, 56, 'surf', 'line', 8) + T(534, 41, 'Adéquat quand', 'good', 13, 600) + TW(534, 60, d['adequat'], 68, 'fg', 13)[0]
    g += L([(640, 112), (640, 82)], 'mut', 2, None, p + '-mut') + T(630, 102, 'fonction réalisée', 'mut', 12.5, a='end')
    g += L([(850, 80), (850, 108)], 'good', 2, None, p + '-good') + T(860, 102, 'retour', 'good', 12.5)
    # géométrie des boîtes
    gap = 96 if n <= 3 else 74; w = (916 - (n - 1) * gap) / n; xs = [42 + i * (w + gap) for i in range(n)]
    nch = int(w / 7.0)
    loin = [l for l in liens if abs(l[0] - l[1]) > 1]; boucles = [l for l in liens if l[0] == l[1]]
    top = 168 + 18 * len(loin) + (30 if boucles else 0)
    corps = []; H = 0
    for nom, role, fait, crit in agents:
        b, col, titre, dash = ROLE[role]
        d1 = TW(0, 0, nom, int(w / 10.5), 'fg', 17, 600)[1]
        h = [None, None, (fait, TW(0, 0, fait, nch, 'fg', 13, lh=16)[1]), (crit, TW(0, 0, crit, nch, 'fg', 13, lh=16)[1])]
        hh = 20 + 18 + d1 + 6 + h[2][1] + (0 if role == 'P' else 8 + 16 + h[3][1]) + 12
        corps.append(hh); H = max(H, hh)
    H = max(H, 120)
    for i, (nom, role, fait, crit) in enumerate(agents):
        b, col, titre, dash = ROLE[role]; x = xs[i]
        g += R(x, top, w, H, 'neu' if role == 'P' else 'surf', b, 10, 1, 2.5 if role != 'P' else 1.5, dash)
        y = top + 20; g += T(x + 12, y, titre, col, 11.5, 600); y += 21
        s1, d1 = TW(x + 12, y, nom, int(w / 10.5), 'fg', 17, 600); g += s1.replace('font-family:' + FONT, 'font-family:' + SERIF); y += d1 + 2
        s2, d2 = TW(x + 12, y, fait, nch, 'fg', 13, lh=16); g += s2; y += d2 + 6
        if role != 'P':
            g += T(x + 12, y, 'Criticité', 'crit', 12, 600); y += 16
            g += TW(x + 12, y, crit, nch, 'fg', 13, lh=16)[0]
    # liens
    adj = {}
    for k, (a, b, nat, txt) in enumerate(liens, 1):
        c, sw, dash = TRAIT[nat]
        if abs(a - b) == 1:
            m = min(a, b); r = adj.get(m, 0); adj[m] = r + 1
            y = top + 34 + r * 30; x1 = xs[m] + w + 4; x2 = xs[m + 1] - 4
            pts = [(x1, y), (x2, y)] if a < b else [(x2, y), (x1, y)]
            g += L(pts, c, sw, dash, p + '-' + c) + pastille((x1 + x2) / 2, y, k, c)
        elif a == b:
            r = sum(1 for l in liens[:k - 1] if l[0] == l[1] == a); cx = xs[a] + w * (.62 + .2 * r) - (w * .2 * r if r > 1 else 0)
            x1, x2 = cx - 22, cx + 22
            g += '<path d="M%.1f %.1f C %.1f %.1f, %.1f %.1f, %.1f %.1f" %s/>' % (x1, top - 2, x1 - 4, top - 34, x2 + 4, top - 34, x2, top - 6, st(fill='none', stroke=v(c), stroke_width=sw, **({'stroke_dasharray': dash} if dash else {})))
            g += '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" %s/>' % (x2, top - 1, x2 - 5, top - 10, x2 + 5, top - 9, st(fill=v(c)))
            g += pastille(cx, top - 26, k, c)
        else:
            r = loin.index((a, b, nat, txt)); yl = top - 14 - (30 if boucles else 0) - 18 * r
            xa = xs[a] + w * (.2 + .1 * r); xb = xs[b] + w * (.2 + .1 * r)
            g += L([(xa, top - 2), (xa, yl), (xb, yl), (xb, top - 2)], c, sw, dash, p + '-' + c) + pastille((xa + xb) / 2, yl, k, c)
    # scène et légende des échanges
    y1 = top + H + 22
    sc = SCENES.get(p)
    xl = 400 if sc else 42; wl = 958 - xl
    if sc: g += '<g transform="translate(42 %g)">' % (y1 - 8) + sc(p) + '</g>'
    lg = T(xl, y1 + 6, "Ce qu'ils s'échangent", 'fg', 13, 600)
    kx = xl + 160
    for nat, lab in [('aide', 'aide'), ('msg', 'message'), ('voit', 'perçu'), ('trace', "par l'environnement")]:
        c, sw, dash = TRAIT[nat]; lg += L([(kx, y1 + 2), (kx + 22, y1 + 2)], c, sw, dash) + T(kx + 27, y1 + 6, lab, 'mut', 11.5); kx += 34 + len(lab) * 6.2
    yy = y1 + 28
    for k, (a, b, nat, txt) in enumerate(liens, 1):
        c, sw, dash = TRAIT[nat]
        qui = agents[a][0] + (' entre eux' if a == b else ' → ' + agents[b][0])
        lg += pastille(xl + 9, yy - 4, k, c) + T(xl + 24, yy, qui, c if nat in ('aide', 'msg') else 'fg', 12.5, 600)
        s3, d3 = TW(xl + 24, yy + 16, txt, int((wl - 24) / 6.7), 'fg', 12.5, lh=15); lg += s3; yy += 16 + d3 + 7
    g += lg
    y2 = max(y1 + 190, yy) + 8
    s4, d4 = TW(58, y2 + 39, d['regle'], 132, 'fg', 14, lh=18)
    g += R(42, y2, 916, 30 + d4 + 10, 'act', None, 10, .10) + T(58, y2 + 20, 'Règle coopérative', 'act', 13, 600) + s4
    yf = y2 + 30 + d4 + 10 + 14
    g = R(8, 8, 984, yf + 98, 'neu', 'line', 16, 1, 1.5) + R(24, 114, 952, yf - 114, 'bg', 'fg', 14, 1, 2) + T(42, 137, 'SYSTÈME MULTI-AGENT', 'fg', 12.5, 600) + g
    for x, ww, k, t in [(28, 300, 'Forme dans le cadre', d['forme']), (344, 300, "Information utilisée", d['loc']), (660, 320, 'Preuve et simulation', d['ecart'])]:
        g += T(x, yf + 24, k, 'mut', 12, 600) + TW(x, yf + 42, t, 46, 'fg', 13, lh=16)[0]
    Ht = yf + 110
    return '<svg viewBox="0 0 1000 %d" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="%s">%s</svg>' % (Ht, html.escape(d['aria'], True), g)
SCENES = dict(patrouille=s_patrouille, recharge=s_recharge, edt=s_edt, feux=s_feux, symbiose=s_symbiose, secours=s_secours, tarif=s_pricing, gp=s_gp, classif=s_classif, ctx=s_ctx, entrepot=s_entrepot, fourmis=s_fourmis, essaim=s_essaim, cache=s_cache, cuisine=s_cuisine, colonie=s_colonie, apprenti=s_apprenti, brigade=s_brigade, atelier=s_atelier, survie=s_survie, brasier=s_brasier, commande=s_commande, drone=s_commande)
def fige(svg):
    """Remplace les variables CSS par leurs valeurs claires, pour un fichier autonome."""
    for var, val in TOK.values(): svg = svg.replace('var(%s, %s)' % (var, val), val)
    return svg
