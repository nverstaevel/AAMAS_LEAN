(() => {
const $ = id => document.getElementById(id), calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
const NOMS = { amas: 'AMAS : arrivées, puis somme des criticités (D23)', amas20: 'AMAS : somme des criticités seule (D20)', seul: 'AMAS sans groupe : chacun répare seul', priorites: 'Priorités fixes, sans criticité', reservation: 'Plus court chemin et réservation, sans plan' };
const DIT = {
  amas: 'Le plus critique répare d\'abord seul, puis avec ses gêneurs, puis avec tous les drones en route. Une réparation n\'est acceptée que si elle fait arriver plus de drones, ou autant pour une somme des criticités plus basse. Si elle couperait un drone de son but, ce drone est consulté : le groupe s\'élargit à lui.',
  amas20: 'Le même AMAS, mais une réparation est acceptée dès que la somme des criticités baisse, comme le score du concours. Un drone qui n\'arrive pas compte 100, sans plus : couper son chemin est accepté si ça rapporte plus de pas, et ne coûte rien s\'il n\'a pas encore de plan qui arrive.',
  seul: 'La règle de D20, mais sans groupe : chacun ne peut changer que son propre plan. Personne ne peut demander à un autre de s\'écarter.',
  priorites: 'Chacun planifie une fois, dans l\'ordre des numéros, en évitant les plans de ceux d\'avant. Aucune criticité, aucune réparation. Un drone dont le départ est traversé par un plus prioritaire reste sur place, et il peut y avoir collision.',
  reservation: 'Chacun propose le pas suivant de son plus court chemin, et ne le fait que s\'il n\'entre en conflit avec personne (règle de D1). Sûr, mais sans plan ni criticité : les drones se bloquent.'
};
const NOM_CARTE = { map_3x3: '3x3', map_aoba01: 'aoba01', map_shibuya: 'shibuya', alea: 'Aléatoire' };
const MAX_DRONES = 12;
const COULOIR = { carte: 'map_aoba01', depart: [2, 7, 16, 11], but: [12, 15, 17, 3] };
const EXTRA = ['#7a5c3e', '#0b8a8a', '#9c2fa8', '#5b6f00'];
let carte = 'map_aoba01', enAlea = false, aleaN = 20, n = 4, prob = null, mode = ['amas', 'amas20'], pause = calme, vitesse = 4;
const vues = { plans: true, zones: true, buts: true };
const T = [$('c-0'), $('c-1')], X = T.map(c => c.getContext('2d'));
const S = [0, 1].map(() => ({ imgs: [], i: 0, frac: 0, gen: 0, attente: false, mx: 0, somme: [] }));

/* calcul : un fil par côté si possible, sinon dans la page */
const source = $('drp-core').textContent;
const fils = [null, null], locaux = [null, null];
function ouvrirFil(k) {
  try {
    const w = new Worker(URL.createObjectURL(new Blob([source], { type: 'text/javascript' })));
    w.postMessage({ cartes: DRP_CARTES });
    w.onmessage = e => recu(k, e.data.id, e.data.im);
    w.onerror = e => { e.preventDefault && e.preventDefault(); fils[k] = null; S[k].attente = false; relance(k); };
    fils[k] = w;
  } catch (e) { fils[k] = null; }
}
[0, 1].forEach(ouvrirFil);
function demande(k, m) {
  const s = S[k]; s.attente = true; const id = s.gen;
  if (fils[k]) { fils[k].postMessage(Object.assign({ id }, m)); return; }
  setTimeout(() => {
    if (id !== s.gen) return;
    if (m.ouvre) { locaux[k] = DRP.episode(m.ouvre.carte, m.ouvre.depart, m.ouvre.but, m.ouvre.mode); recu(k, id, locaux[k].premier()); }
    else if (locaux[k]) recu(k, id, locaux[k].pas());
  }, 0);
}
function recu(k, id, im) {
  const s = S[k]; if (id !== s.gen) return;
  s.attente = false; s.imgs.push(im); s.mx = Math.max(s.mx, im.ms || 0);
  // la courbe : chaque réparation (avant, après) au pas de sa décision, puis la somme après le pas
  const J = im.journal || [];
  // au pas 0, les réparations s'étalent sur [0, 1) ; ensuite, sur [t, t + 0.6)
  const lg = im.t === 0 ? 0.95 : 0.6;
  J.forEach((r, i) => { const x = r.t + lg * i / J.length; if (!i) s.somme.push([x, r.avant]); s.somme.push([r.t + lg * (i + 1) / J.length, r.apres]); });
  if (im.t > 0) s.somme.push([im.t, im.crit.reduce((a, b) => a + b, 0)]);
  aMaj = true; nourrir(k);
}
function nourrir(k) {
  const s = S[k], der = s.imgs[s.imgs.length - 1];
  if (s.attente || !der || der.fini || s.imgs.length - s.i > 40) return;
  demande(k, { pas: true });
}
function relance(k) {
  const s = S[k]; s.gen++; s.imgs = []; s.i = 0; s.frac = 0; s.attente = false; s.mx = 0; s.somme = [];
  demande(k, { ouvre: { carte, depart: prob.depart, but: prob.but, mode: mode[k], def: enAlea ? DRP_CARTES[carte] : undefined } });
  $('d-' + k).textContent = DIT[mode[k]];
  $('journal').innerHTML = ''; jn = 0;
}
function nouveau(p) {
  if (p) prob = p;
  else { let a = Math.random; prob = DRP.tirer(carte, n, a); }
  [0, 1].forEach(relance); geometrie();
}

/* réglages */
function remplir(sel, items, val) { sel.innerHTML = ''; for (const [v, t] of items) { const o = document.createElement('option'); o.value = v; o.textContent = t; if (String(v) === String(val)) o.selected = true; sel.appendChild(o); } }
// carte aléatoire : un nom par carte tirée (le moteur garde le réseau de chaque nom)
function carteAlea() { const g = Math.floor(Math.random() * 1e9); carte = 'alea-' + aleaN + '-' + g; DRP_CARTES[carte] = DRP.aleatoire(aleaN, g); }
const choixN = () => enAlea ? Array.from({ length: Math.min(MAX_DRONES, Math.floor(aleaN / 2)) }, (_, i) => i + 1) : DRP_CARTES[carte].drones;
const remplirC = () => { remplir($('s-carte'), Object.entries(NOM_CARTE), enAlea ? 'alea' : carte); $('g-alea').hidden = !enAlea; };
remplirC();
const remplirN = () => { const c = choixN(); if (!c.includes(n)) n = Math.min(n, c[c.length - 1]); remplir($('s-n'), c.map(k => [k, k]), n); };
remplirN();
[0, 1].forEach(k => { remplir($('s-' + k), Object.entries(NOMS), mode[k]); $('s-' + k).onchange = e => { mode[k] = e.target.value; relance(k); }; });
$('s-carte').onchange = e => {
  enAlea = e.target.value === 'alea';
  if (enAlea) carteAlea(); else { carte = e.target.value; n = DRP_CARTES[carte].drones[0]; }
  remplirC(); remplirN(); nouveau();
};
$('s-noeuds').onchange = e => { aleaN = Math.max(6, Math.min(60, Math.round(+e.target.value) || 20)); e.target.value = aleaN; carteAlea(); remplirN(); nouveau(); };
$('b-carte').onclick = () => { carteAlea(); nouveau(); };
$('s-n').onchange = e => { n = +e.target.value; nouveau(); };
$('b-neuf').onclick = () => nouveau();
$('b-revoir').onclick = () => nouveau(prob);
const couloir = () => { enAlea = false; carte = COULOIR.carte; n = 4; remplirC(); remplirN(); nouveau({ depart: COULOIR.depart, but: COULOIR.but }); $('simulation').scrollIntoView({ behavior: calme ? 'auto' : 'smooth' }); };
$('b-couloir').onclick = couloir; $('b-couloir-2').onclick = couloir;
const bp = $('b-pause'); const majPause = () => { bp.textContent = pause ? 'Reprendre' : 'Pause'; bp.setAttribute('aria-pressed', pause); }; majPause();
bp.onclick = () => { pause = !pause; majPause(); };
$('r-vitesse').oninput = e => { vitesse = +e.target.value; };
const NOMS_VUES = { plans: 'Plans', zones: 'Zones de conflit', buts: 'Buts' };
for (const v of Object.keys(vues)) { const b = document.createElement('button'); b.type = 'button'; b.textContent = NOMS_VUES[v]; b.setAttribute('aria-pressed', vues[v]); b.onclick = () => { vues[v] = !vues[v]; b.setAttribute('aria-pressed', vues[v]); dessine(); }; $('g-vue').appendChild(b); }

/* géométrie et couleurs */
let geo = null, coul = {};
function couleurs() {
  const cs = getComputedStyle(document.documentElement), v = k => cs.getPropertyValue(k).trim();
  coul = { fg: v('--fg'), muted: v('--muted'), line: v('--line'), surface: v('--surface'), s1: v('--series-1'), s2: v('--series-2'), contra: v('--contra'),
    d: [1, 2, 3, 4, 5, 6, 7, 8].map(i => v('--g' + i)).concat(EXTRA) };
}
couleurs(); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { couleurs(); dessine(); });
function geometrie() {
  const C = DRP_CARTES[carte], xs = C.points.map(p => p[0]), ys = C.points.map(p => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  geo = { C, x0, x1, y0, y1, ratio: Math.max(0.45, Math.min(1.1, (y1 - y0 + 10) / (x1 - x0 + 10))) };
  taille();
}
function taille() {
  const dpr = window.devicePixelRatio || 1;
  T.forEach(c => { const w = c.clientWidth || 400; c.width = Math.round(w * dpr); c.height = Math.round(w * geo.ratio * dpr); });
  dessine();
}
addEventListener('resize', () => geo && taille());
const proj = (c, p) => {
  const pad = 14 * (window.devicePixelRatio || 1), W = c.width - 2 * pad, H = c.height - 2 * pad;
  const s = Math.min(W / (geo.x1 - geo.x0 || 1), H / (geo.y1 - geo.y0 || 1));
  const ox = pad + (W - s * (geo.x1 - geo.x0)) / 2, oy = pad + (H - s * (geo.y1 - geo.y0)) / 2;
  return [ox + (p[0] - geo.x0) * s, oy + (geo.y1 - p[1]) * s, s];
};

/* dessin d'un côté */
function dessineCote(k) {
  const c = T[k], x = X[k], s = S[k], dpr = window.devicePixelRatio || 1, C = geo.C;
  x.clearRect(0, 0, c.width, c.height); x.fillStyle = coul.surface; x.fillRect(0, 0, c.width, c.height);
  x.strokeStyle = coul.muted; x.globalAlpha = 0.45; x.lineWidth = 2 * dpr; x.lineCap = 'round';
  for (const [u, v] of C.aretes) { const a = proj(c, C.noeuds[u]), b = proj(c, C.noeuds[v]); x.beginPath(); x.moveTo(a[0], a[1]); x.lineTo(b[0], b[1]); x.stroke(); }
  x.globalAlpha = 1;
  x.fillStyle = coul.muted;
  for (const p of C.noeuds) { const a = proj(c, p); x.beginPath(); x.arc(a[0], a[1], 2.2 * dpr, 0, 7); x.fill(); }
  const im = s.imgs[s.i]; if (!im || !prob) return;
  const nx = s.imgs[s.i + 1], f = nx && !pause ? s.frac : 0, sc = proj(c, [geo.x0, geo.y0])[2];
  const ici = d => { const p = C.points[im.pos[d]]; if (!nx) return p; const q = C.points[nx.pos[d]]; return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]; };
  const rz = 2.5 * sc, rm = Math.max(rz * 0.75, 7 * dpr);
  if (vues.buts) prob.but.forEach((g, d) => { const a = proj(c, C.noeuds[g]), r = Math.max(rm * 0.95, 5 * dpr); x.strokeStyle = coul.d[d]; x.lineWidth = 2.2 * dpr; x.strokeRect(a[0] - r, a[1] - r, 2 * r, 2 * r); });
  if (vues.plans) im.plans.forEach((pl, d) => {
    if (im.arrivee[d] !== null) return;
    x.strokeStyle = coul.d[d]; x.globalAlpha = 0.75; x.lineWidth = 2 * dpr; x.setLineDash([3 * dpr, 4 * dpr]); x.beginPath();
    const a = proj(c, ici(d)); x.moveTo(a[0], a[1]);
    let pr = -1; for (let i = 1; i < pl.length; i++) { if (pl[i] === pr) continue; pr = pl[i]; const b = proj(c, C.points[pl[i]]); x.lineTo(b[0], b[1]); }
    x.stroke(); x.setLineDash([]); x.globalAlpha = 1;
  });
  const N = im.pos.length;
  if (vues.zones && rz > 2 * dpr) for (let d = 0; d < N; d++) { const a = proj(c, ici(d)); x.fillStyle = coul.d[d]; x.globalAlpha = 0.18; x.beginPath(); x.arc(a[0], a[1], rz, 0, 7); x.fill(); x.globalAlpha = 1; }
  for (let d = 0; d < N; d++) {
    const a = proj(c, ici(d)); x.fillStyle = coul.d[d]; x.beginPath(); x.arc(a[0], a[1], rm, 0, 7); x.fill();
    x.strokeStyle = coul.surface; x.lineWidth = 1.5 * dpr; x.stroke();
    if (rm >= 6 * dpr) { x.fillStyle = '#ffffff'; x.font = `600 ${Math.round(rm * 1.1)}px ${getComputedStyle(document.body).fontFamily}`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(d + 1, a[0], a[1] + 0.5); }
  }
  if (im.collision) { x.fillStyle = coul.contra; x.font = `600 ${16 * dpr}px ${getComputedStyle(document.body).fontFamily}`; x.textAlign = 'left'; x.textBaseline = 'top'; x.fillText('Collision : épisode arrêté', 10 * dpr, 8 * dpr); }
}

/* tableau des drones et totaux */
function tableau(k) {
  const s = S[k], im = s.imgs[s.i]; if (!im) { $('p-' + k).innerHTML = '<span>Calcul…</span>'; return; }
  const N = im.pos.length, av = s.imgs[s.i - 1], fini = im.fini && s.i === s.imgs.length - 1;
  const arr = im.arrivee.filter(a => a !== null).length;
  let tot;
  if (fini) tot = `<span><b>${im.arrivee.reduce((a, x) => a + (x === null ? 100 : x), 0)}</b> coût total</span>`;
  else if (im.prevu.every(v => v !== null)) tot = `<span><b>${im.prevu.reduce((a, b) => a + b, 0)}</b> coût prévu</span>`;
  else tot = '<span><b>?</b> coût inconnu avant la fin</span>';
  $('p-' + k).innerHTML = tot + `<span><b>${arr}</b>/${N} arrivés</span><span><b>${im.t}</b> pas</span>` + (im.collision ? '<span class="mal">collision</span>' : '') + (!fini && s.i >= s.imgs.length - 1 && !im.fini ? '<span>calcul…</span>' : '');
  const mx = Math.max(20, ...im.crit);
  let h = '<div class="ligne tete"><span></span><span>Drone</span><span>Criticité</span><span class="cout">coût / seul</span><span>État</span></div>';
  for (let d = 0; d < N; d++) {
    const cr = im.crit[d], w = Math.max(cr > 0 ? 4 : 0, 100 * cr / mx), cl = cr <= 0 ? 'zero' : cr >= 40 ? 'haut' : '';
    let q, qc = '';
    if (im.arrivee[d] !== null) { q = `arrivé au pas ${im.arrivee[d]}`; qc = 'ok'; }
    else if (fini) { q = 'n\'arrive pas'; qc = 'mal'; }
    else if (im.prevu[d] === 100) { q = 'n\'arrivera pas'; qc = 'mal'; }
    else if (av && av.pos[d] === im.pos[d]) q = 'attend';
    else q = 'en route';
    h += `<div class="ligne"><span class="pastille" style="background:${coul.d[d]}"></span><span class="nom">Drone ${d + 1}</span><span class="jauge" title="criticité ${cr}"><i class="${cl}" style="width:${w}%"></i></span><span class="cout">${im.prevu[d] === null ? '?' : im.prevu[d]} / ${im.solo[d]}</span><span class="quoi ${qc}">${q}</span></div>`;
  }
  $('f-' + k).innerHTML = h;
}

/* courbe de la somme des criticités : les réparations du départ (pas 0) à gauche, une marche
   chacune ; puis les pas. Axe vertical en racine carrée, pour voir les petites valeurs. */
function courbe() {
  const c = $('c-somme'), dpr = window.devicePixelRatio || 1, w = c.clientWidth * dpr, h = c.clientHeight * dpr;
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  const x = c.getContext('2d'); x.clearRect(0, 0, w, h);
  const L = S.map(s => { const tt = s.imgs[s.i] ? s.imgs[s.i].t : 0; return s.somme.filter(p => p[0] <= Math.max(tt, 0.99)); });
  const mx = Math.max(10, ...L.flat().map(p => p[1])), tm = Math.max(20, ...L.map(l => l.length ? l[l.length - 1][0] : 0));
  const pad = 6 * dpr, gx = 34 * dpr, bas = h - 16 * dpr, Z = 0.2 * (w - pad - gx);
  const X = u => gx + (u < 1 ? Z * u : Z + (w - pad - gx - Z) * (u - 1) / Math.max(1, tm - 1));
  const Y = v => bas - (bas - pad) * Math.sqrt(Math.max(0, v) / mx);
  x.strokeStyle = coul.line; x.lineWidth = 1 * dpr; x.beginPath(); x.moveTo(gx, pad); x.lineTo(gx, bas); x.lineTo(w - pad, bas); x.stroke();
  x.setLineDash([2 * dpr, 3 * dpr]); x.beginPath(); x.moveTo(gx + Z, pad); x.lineTo(gx + Z, bas); x.stroke(); x.setLineDash([]);
  x.fillStyle = coul.muted; x.font = `${11 * dpr}px ${getComputedStyle(document.body).fontFamily}`; x.textBaseline = 'middle'; x.textAlign = 'right';
  for (const v of [mx, Math.round(mx / 4), Math.round(mx / 25), 0]) x.fillText(v, gx - 4 * dpr, Y(v));
  x.textAlign = 'center'; x.textBaseline = 'top';
  x.fillText('départ', gx + Z / 2, bas + 3 * dpr); x.fillText('pas ' + Math.round(tm), w - pad - 16 * dpr, bas + 3 * dpr); x.fillText('pas 1', gx + Z + 14 * dpr, bas + 3 * dpr);
  [coul.s1, coul.s2].forEach((col, k) => {
    const l = L[k]; if (!l.length) return;
    x.strokeStyle = col; x.lineWidth = 2 * dpr; x.setLineDash(k ? [5 * dpr, 3 * dpr] : []); x.beginPath();
    l.forEach(([u, v], i) => { i ? x.lineTo(X(u), Y(v)) : x.moveTo(X(u), Y(v)); });
    x.stroke(); x.setLineDash([]);
  });
}

/* journal des réparations */
let jn = 0, aMaj = true;
function journal(k, im) {
  if (!im.journal || !im.journal.length) return;
  const ol = $('journal');
  for (const r of im.journal) {
    const li = document.createElement('li'), g = r.groupe.map(d => d + 1);
    li.innerHTML = `<span class="cote" style="color:${k ? coul.s2 : coul.s1}">${k ? 'Droite' : 'Gauche'}</span>, pas ${r.t} : ` +
      (g.length === 1 ? `le drone ${g[0]} replanifie seul` : `le drone ${r.par + 1} forme un groupe avec ${g.filter(d => d !== r.par + 1).join(', ')}`) +
      (r.na && r.na[1] < r.na[0] ? `. Drones qui n'arrivent pas : ${r.na[0]} → ${r.na[1]} ; somme des criticités : ${r.avant} → ${r.apres}.` : `. Somme des criticités : ${r.avant} → ${r.apres}.`);
    ol.appendChild(li); jn++;
    if (jn > 60) { ol.removeChild(ol.firstChild); jn--; }
  }
  ol.scrollTop = ol.scrollHeight;
}

function dessine() { if (!geo) return; dessineCote(0); dessineCote(1); }
let der = performance.now();
function boucle(now) {
  const dt = Math.min(0.1, (now - der) / 1000); der = now;
  let change = false;
  for (let k = 0; k < 2; k++) {
    const s = S[k];
    if (!pause && s.imgs.length) {
      s.frac += dt * (0.6 + 0.9 * vitesse);
      while (s.frac >= 1) {
        if (s.i + 1 < s.imgs.length) { s.i++; s.frac -= 1; journal(k, s.imgs[s.i]); change = true; nourrir(k); }
        else { s.frac = 0.999; break; }
      }
    }
  }
  dessine();
  if (change || aMaj) { aMaj = false; tableau(0); tableau(1); courbe(); $('n-calcul').textContent = `Chaque côté calcule dans son propre fil. Décision la plus longue : ${S[0].mx} ms à gauche, ${S[1].mx} ms à droite.`; }
  boucle.n = (boucle.n || 0) + 1;
  requestAnimationFrame(boucle);
}
nouveau({ depart: COULOIR.depart, but: COULOIR.but });
requestAnimationFrame(boucle);
})();
