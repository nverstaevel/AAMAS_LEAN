// Le lecteur : un trajet rejoué (ETTh2, réglage). Données : SERIES (page/trace.py).
(() => {
  const S = SERIES, R = S.resume, V = R.variables, P = S.prev, J = S.jours, H = R.H;
  const NOMS = ['actif', 'voisin', 'repli', 'alarme'], SOURCES = ['le modèle', 'la dernière valeur'];
  let c = V.indexOf('LULL'), i = 0, minuteur = null;
  const $ = id => document.getElementById(id);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const coul = () => ({ fg: css('--fg'), muted: css('--muted'), line: css('--line'), agents: css('--series-1'), modele: css('--series-2'),
    actif: css('--good'), voisin: css('--series-1'), repli: css('--warn'), alarme: css('--contra'), bande: css('--series-1') });
  function prep(cv) {
    const r = cv.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    cv.width = Math.round(r.width * d); cv.height = Math.round(r.height * d);
    const g = cv.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, r.width, r.height);
    g.font = '12px ' + css('--font-body'); return [g, r.width, r.height];
  }
  const date = k => {
    const t = new Date(Date.UTC(2016, 0, 1) + ((R.debut.jour - 1) * 24 + R.debut.heure + k) * 3600e3);
    return t.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }) + ', ' + t.getUTCHours() + ' h';
  };
  const fr = (x, n = 2) => x.toFixed(n).replace('.', ',');

  // ---- choix de la variable, lecture
  const g = $('g-var');
  V.forEach((v, j) => { const b = document.createElement('button'); b.textContent = v; b.setAttribute('aria-pressed', j === c);
    b.onclick = () => { c = j; [...g.children].forEach((x, n) => x.setAttribute('aria-pressed', n === c)); dessine(); }; g.appendChild(b); });
  const curseur = $('r-instant'); curseur.max = P.k.length - 1;
  curseur.oninput = () => { i = +curseur.value; dessine(); };
  $('b-lire').onclick = () => {
    if (minuteur) { clearInterval(minuteur); minuteur = null; $('b-lire').textContent = 'Lire'; return; }
    $('b-lire').textContent = 'Pause';
    minuteur = setInterval(() => { i = (i + 1) % P.k.length; curseur.value = i; dessine(); }, 120);
  };

  // ---- le ruban : chaque jour, la part de chaque statut pour la variable ; un clic s'y place
  function ruban() {
    const [x, w, h] = prep($('c-ruban')), k = coul(), n = J.length;
    J.forEach((j, a) => {
      let y0 = h;
      [['actif', 0], ['voisin', 1], ['repli', 2], ['alarme', 3]].forEach(([nom, s]) => {
        const hh = j.parts[s][c] * h; x.fillStyle = k[nom]; x.globalAlpha = 0.75; x.fillRect(a / n * w, y0 - hh, w / n + 0.5, hh); y0 -= hh;
      });
    });
    x.globalAlpha = 1; const kk = P.k[i] / (J.length * 24) * w;
    x.strokeStyle = k.fg; x.lineWidth = 2; x.beginPath(); x.moveTo(kk, 0); x.lineTo(kk, h); x.stroke();
  }
  $('c-ruban').onclick = e => {
    const r = e.currentTarget.getBoundingClientRect(), k = (e.clientX - r.left) / r.width * J.length * 24;
    i = Math.max(0, Math.min(P.k.length - 1, Math.round(k / (P.k[1] - P.k[0])))); curseur.value = i; dessine();
  };

  // ---- la prévision à l'instant choisi : 72 h de passé, 24 h prévues
  function prevision() {
    const [x, w, h] = prep($('c-prev')), k = coul(), K = P.k[i], serie = S.serie[c];
    const passe = [], vrai = [];
    for (let t = -71; t <= 0; t++) if (K + t - 1 >= 0) passe.push([t, serie[K + t - 1]]);
    for (let t = 1; t <= H; t++) if (K + t - 1 < serie.length) vrai.push([t, serie[K + t - 1]]);
    const mo = P.modele[i][c], ag = P.agents[i][c], de = P.demi[i][c], dv = passe.length ? passe[passe.length - 1][1] : 0;
    const tout = [...passe.map(p => p[1]), ...vrai.map(p => p[1]), ...mo, ...ag.map((a, t) => a + de[t]), ...ag.map((a, t) => a - de[t])];
    let lo = Math.min(...tout), hi = Math.max(...tout); const m = (hi - lo) * 0.08 || 1; lo -= m; hi += m;
    const g0 = 44, d0 = 10, X = t => g0 + (t + 71) / (71 + H) * (w - g0 - d0), Y = v => 10 + (hi - v) / (hi - lo) * (h - 34);
    x.strokeStyle = k.line; x.lineWidth = 1; x.fillStyle = k.muted;
    for (let a = 0; a <= 4; a++) { const v = lo + (hi - lo) * a / 4; x.beginPath(); x.moveTo(g0, Y(v)); x.lineTo(w - d0, Y(v)); x.stroke(); x.fillText(fr(v, 1), 4, Y(v) + 4); }
    x.beginPath(); x.moveTo(X(0), 6); x.lineTo(X(0), h - 24); x.stroke();
    x.fillText('il y a 72 h', g0, h - 8); x.fillText('maintenant', X(0) - 30, h - 8); x.fillText('+24 h', w - d0 - 34, h - 8);
    // l'intervalle des agents
    x.fillStyle = k.bande; x.globalAlpha = 0.16; x.beginPath();
    ag.forEach((a, t) => x.lineTo(X(t + 1), Y(a + de[t]))); for (let t = H - 1; t >= 0; t--) x.lineTo(X(t + 1), Y(ag[t] - de[t]));
    x.closePath(); x.fill(); x.globalAlpha = 1;
    const ligne = (pts, coul_, l = 2, pointil = []) => { x.strokeStyle = coul_; x.lineWidth = l; x.setLineDash(pointil); x.beginPath(); pts.forEach(([t, v], n) => n ? x.lineTo(X(t), Y(v)) : x.moveTo(X(t), Y(v))); x.stroke(); x.setLineDash([]); };
    ligne(passe, k.fg, 1.5); ligne(vrai, k.fg, 2.5);
    ligne([[0, dv], [H, dv]], k.muted, 1.5, [5, 4]);
    ligne(mo.map((v, t) => [t + 1, v]), k.modele, 2);
    ligne(ag.map((v, t) => [t + 1, v]), k.agents, 2.5);
  }

  // ---- l'erreur jour par jour, et la criticité des sources
  function courbes(id, series, log) {
    const [x, w, h] = prep($(id)), k = coul(), n = J.length, g0 = 44, d0 = 10;
    const tout = series.flatMap(s => s.v).filter(v => v > 0);
    let lo = log ? Math.log10(Math.min(...tout)) : 0, hi = log ? Math.log10(Math.max(...tout)) : Math.max(...tout);
    if (hi - lo < 1e-9) hi = lo + 1;
    const X = a => g0 + a / (n - 1) * (w - g0 - d0), Y = v => 8 + (hi - (log ? Math.log10(Math.max(v, 1e-9)) : v)) / (hi - lo) * (h - 26);
    x.strokeStyle = k.line; x.fillStyle = k.muted; x.lineWidth = 1;
    for (let a = 0; a <= 3; a++) { const v = lo + (hi - lo) * a / 3, vv = log ? 10 ** v : v; x.beginPath(); x.moveTo(g0, Y(vv)); x.lineTo(w - d0, Y(vv)); x.stroke(); x.fillText(vv < 10 ? fr(vv, vv < 1 ? 2 : 1) : vv.toFixed(0), 4, Y(vv) + 4); }
    series.forEach(s => { x.strokeStyle = s.c; x.lineWidth = s.l || 1.5; x.setLineDash(s.p || []); x.beginPath(); s.v.forEach((v, a) => a ? x.lineTo(X(a), Y(v)) : x.moveTo(X(a), Y(v))); x.stroke(); x.setLineDash([]); });
    const a = P.k[i] / 24; x.strokeStyle = k.fg; x.lineWidth = 2; x.beginPath(); x.moveTo(X(a), 4); x.lineTo(X(a), h - 18); x.stroke();
    x.fillStyle = k.muted; x.fillText(date(0).split(',')[0], g0, h - 4); const fin = date(n * 24).split(',')[0]; x.fillText(fin, w - d0 - x.measureText(fin).width, h - 4);
  }

  function etat() {
    const s = P.statut[i][c], K = P.k[i], k = coul();
    const sp = P.surprise ? P.surprise[i][c] : null;
    const quoi = s === 3 ? `<span class="statut viol">alarme</span> une valeur récente a surpris l'agent prévision (au-delà de 3 demi-largeurs de son intervalle) : la main passe à la dernière valeur pendant 24 h`
      : s === 2 ? `<span class="statut repli">repli</span> personne ne connaît cette situation : la main passe à ${SOURCES[P.qui[i][c]]}`
      : `<span class="statut ok">${NOMS[s]}</span> ${P.nact[i][c]} agent${P.nact[i][c] > 1 ? 's' : ''} contexte ${s === 0 ? 'couvrent' : 'sont voisins de'} cette situation et corrigent`;
    const err = (p) => { let e = 0, n = 0; for (let t = 0; t < H; t++) { const v = S.serie[c][K + t]; if (v !== undefined) { e += (p[t] - v) ** 2; n++; } } return n ? e / n : NaN; };
    const dv = S.serie[c][K - 1] ?? 0;
    $('e-etat').innerHTML = `<b>${date(K)}</b>, variable ${V[c]}. ${quoi}. ${P.vivants[i]} agents vivants en tout. ` + (sp !== null ? `Surprise à un pas : ${sp > 99 ? 'plus de 99' : fr(sp, 1)} demi-largeur${sp >= 2 ? 's' : ''}. ` : '') +
      `Erreur de cette prévision (MSE sur 24 h) : agents ${fr(err(P.agents[i][c]))}, modèle ${fr(err(P.modele[i][c]))}, dernière valeur ${fr(err(Array(H).fill(dv)))}.`;
  }

  function dessine() {
    ruban(); prevision(); etat();
    const k = coul();
    courbes('c-err', [{ v: J.map(j => j.modele[c]), c: k.modele }, { v: J.map(j => j.naif[c]), c: k.muted, p: [5, 4] }, { v: J.map(j => j.agents[c]), c: k.agents, l: 2 }], true);
    courbes('c-crit', [{ v: J.map(j => j.crit[0][c]), c: k.modele }, { v: J.map(j => j.crit[1][c]), c: k.muted, p: [5, 4] }], true);
    $('t-instant').textContent = date(P.k[i]);
  }
  // départ : le jour où les agents gagnent le plus sur le modèle, pour la variable choisie
  { let m = 3; const g = j => j.modele[c] - j.agents[c]; J.forEach((j, a) => { if (a >= 3 && g(j) > g(J[m])) m = a; });
    i = Math.min(P.k.length - 1, Math.round(m * 24 / (P.k[1] - P.k[0]))); curseur.value = i; }
  window.addEventListener('resize', dessine);
  matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', dessine);
  dessine();
})();
