// Le lecteur : un trajet rejoué (ETTh2, graine 0, réglage). Données : SERIES (page/trace.py).
// Quatre vues pour un même instant : la prévision du collectif, son erreur pas par pas, la surprise à un pas, l'erreur cumulée.
(() => {
  const S = SERIES, R = S.resume, V = R.variables, P = S.prev, J = S.jours, H = R.H, PAS = P.k[1] - P.k[0];
  const SEUIL = 3, FEN = 168;
  let c = V.indexOf('OT'), i = 0, minuteur = null;
  const $ = id => document.getElementById(id);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const K = () => ({ fg: css('--fg'), muted: css('--muted'), line: css('--line'), agents: css('--series-1'), modele: css('--series-2'),
    actif: css('--good'), voisin: css('--series-1'), repli: css('--warn'), alarme: css('--contra'), rate: css('--contra'), bon: css('--good'), bg: css('--surface') });
  const fr = (x, n = 2) => (x < 0 ? '−' : '') + Math.abs(x).toFixed(n).replace('.', ',');
  const date = k => {
    const t = new Date(Date.UTC(2016, 0, 1) + ((R.debut.jour - 1) * 24 + R.debut.heure + k) * 3600e3);
    return t.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }) + ', ' + t.getUTCHours() + ' h';
  };
  const jourCourt = k => date(k).split(',')[0];
  function prep(cv) {
    const r = cv.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    cv.width = Math.round(r.width * d); cv.height = Math.round(r.height * d);
    const g = cv.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, r.width, r.height);
    g.font = '12px ' + css('--font-body'); return [g, r.width, r.height];
  }
  const vrai = (k, t) => S.serie[c][k + t - 1];                       // valeur réelle t heures après l'instant k (t = 0 : maintenant)
  function axeY(g, w, Y, lo, hi, g0, d0, n = 4) {
    const k = K(); g.strokeStyle = k.line; g.fillStyle = k.muted; g.lineWidth = 1;
    for (let a = 0; a <= n; a++) { const v = lo + (hi - lo) * a / n; g.beginPath(); g.moveTo(g0, Y(v)); g.lineTo(w - d0, Y(v)); g.stroke(); g.fillText(fr(v, Math.abs(hi - lo) < 5 ? 1 : 0), 2, Y(v) + 4); }
  }
  function etiquette(g, x, y, txt, coul, occupe) {               // étiquette directe en bout de courbe, sans chevauchement
    let yy = y; while (occupe.some(o => Math.abs(o - yy) < 14)) yy += 14; occupe.push(yy);
    g.fillStyle = coul; g.font = '600 12px ' + css('--font-body'); g.fillText(txt, x, yy + 4); g.font = '12px ' + css('--font-body');
  }

  // ---- bulle de survol commune
  function survol(cv, quoi) {
    const b = document.createElement('div'); b.className = 'bulle'; b.hidden = true; cv.parentNode.appendChild(b);
    cv.addEventListener('mousemove', e => {
      const r = cv.getBoundingClientRect(), html = quoi(e.clientX - r.left, e.clientY - r.top, r.width, r.height);
      if (!html) { b.hidden = true; return; }
      b.innerHTML = html; b.hidden = false;
      const px = cv.offsetLeft + e.clientX - r.left, py = cv.offsetTop + e.clientY - r.top;
      b.style.left = Math.max(4, Math.min(px + 12, cv.parentNode.clientWidth - b.offsetWidth - 4)) + 'px'; b.style.top = (py + 14) + 'px';
    });
    cv.addEventListener('mouseleave', () => b.hidden = true);
  }

  // ---- choix de la variable, lecture
  const gv = $('g-var');
  V.forEach((v, j) => { const b = document.createElement('button'); b.textContent = v; b.setAttribute('aria-pressed', j === c);
    b.onclick = () => { c = j; [...gv.children].forEach((x, n) => x.setAttribute('aria-pressed', n === c)); dessine(); }; gv.appendChild(b); });
  const curseur = $('r-instant'); curseur.max = P.k.length - 1;
  curseur.oninput = () => { i = +curseur.value; dessine(); };
  // vitesse de lecture : un instant (6 h) toutes les ms millisecondes, en avançant de « pas » instants
  const VITESSES = { lente: [900, 1], normale: [400, 1], rapide: [150, 4], 'très rapide': [100, 28] };
  const sv = $('s-vitesse'); Object.keys(VITESSES).forEach(n => { const o = document.createElement('option'); o.value = o.textContent = n; sv.appendChild(o); }); sv.value = 'normale';
  const lance = () => { clearInterval(minuteur); const [ms, pas] = VITESSES[sv.value];
    minuteur = setInterval(() => { i = (i + pas) % P.k.length; curseur.value = i; dessine(); }, ms); };
  sv.onchange = () => { if (minuteur) lance(); };
  $('b-lire').onclick = () => {
    if (minuteur) { clearInterval(minuteur); minuteur = null; $('b-lire').textContent = 'Lire'; return; }
    $('b-lire').textContent = 'Pause'; lance();
  };
  const aller = k => { i = Math.max(0, Math.min(P.k.length - 1, Math.round(k / PAS))); curseur.value = i; dessine(); };
  $('b-surprise').onclick = () => {                                 // la prochaine surprise au-delà du seuil, sur la variable choisie
    const s = S.heure.surprise[c], k0 = P.k[i];
    const go = k => aller(Math.ceil(k / PAS) * PAS);                   // l'instant rejoué qui suit (toutes les 6 h)
    for (let k = k0 + 1; k < s.length; k++) if (s[k] >= SEUIL && Math.ceil(k / PAS) * PAS > k0) return go(k);
    for (let k = 0; k < k0; k++) if (s[k] >= SEUIL) return go(k);
  };

  // ---- vue d'ensemble : toute la série, qui prévoit, et l'erreur évitée par le collectif, cumulée (vert : il fait mieux ce jour-là)
  let ref = 'modele', geomTout = null;
  document.querySelectorAll('#g-ref button').forEach(b => b.onclick = () => { ref = b.dataset.v; document.querySelectorAll('#g-ref button').forEach(x => x.setAttribute('aria-pressed', x === b)); dessine(); });
  function serieEntiere() {
    const [g, w, h] = prep($('c-tout')), k = K(), n = J.length, sv = S.serie[c], N = sv.length, s = S.heure.surprise[c];
    const g0 = 44, d0 = 10, X = t => g0 + t / N * (w - g0 - d0), Xj = a => g0 + a / n * (w - g0 - d0);
    const h1 = (h - 90) * 0.5, y1 = 16, yb = y1 + h1 + 6, hb = 12, yj = yb + hb + 18, y2 = yj + hb + 22, h2 = h - y2 - 18;
    geomTout = { g0, d0, w };
    // 1. la série (minimum et maximum par pixel)
    let lo = Infinity, hi = -Infinity; for (const v of sv) { if (v < lo) lo = v; if (v > hi) hi = v; }
    const Y = v => y1 + (hi - v) / (hi - lo || 1) * h1;
    g.fillStyle = k.muted; g.fillText(`${V[c]} sur tout le test`, g0, y1 - 4); g.fillText(fr(hi, 0), 4, y1 + 8); g.fillText(fr(lo, 0), 4, y1 + h1);
    g.strokeStyle = k.fg; g.lineWidth = 1; g.beginPath();
    const px = Math.floor(w - g0 - d0);
    for (let p = 0; p < px; p++) {
      const a = Math.floor(p / px * N), b = Math.max(a + 1, Math.floor((p + 1) / px * N)); let mn = Infinity, mx = -Infinity;
      for (let t = a; t < b; t++) { if (sv[t] < mn) mn = sv[t]; if (sv[t] > mx) mx = sv[t]; }
      g.moveTo(g0 + p + 0.5, Y(mx)); g.lineTo(g0 + p + 0.5, Y(mn) + 0.5);
    }
    g.stroke();
    // 2. qui prévoit, jour par jour ; un trait rouge au-dessus les jours de surprise
    J.forEach((j, a) => {
      let x0 = Xj(a); const wd = Xj(a + 1) - x0;
      ['actif', 'voisin', 'repli', 'alarme'].forEach((nom, st) => {
        const p = j.parts[st] ? j.parts[st][c] : 0; g.fillStyle = k[nom]; g.globalAlpha = 0.85; g.fillRect(x0, yb, wd * p + 0.3, hb); x0 += wd * p;
      });
      let m = 0; for (let t = a * 24; t < a * 24 + 24 && t < s.length; t++) m = Math.max(m, s[t]);
      if (m >= SEUIL) { g.globalAlpha = 1; g.fillStyle = k.rate; g.fillRect(Xj(a), yb - 5, Math.max(2, wd), 3); }
    });
    g.globalAlpha = 1;
    // 3. l'erreur évitée, cumulée : somme, jour après jour, de (erreur de la référence − erreur du collectif)
    const cum = []; let acc = 0; J.forEach(j => { acc += j[ref][c] - j.agents[c]; cum.push(acc); });
    const mxc = Math.max(1e-9, ...cum.map(Math.abs)) * 1.1, ym = y2 + h2 / 2, Yc = v => ym - v / mxc * (h2 / 2);
    g.fillStyle = k.muted; g.fillText(`jour par jour : le collectif fait mieux (vert) ou moins bien (rouge) que ${ref === 'modele' ? 'le modèle' : 'la dernière valeur'}`, g0, yj - 5);
    J.forEach((j, a) => {                                             // la bande jour par jour : plus foncé, écart plus grand
      const r = j[ref][c], ag = j.agents[c], gain = r - ag; g.fillStyle = gain >= 0 ? k.bon : k.rate;
      g.globalAlpha = 0.2 + 0.8 * Math.min(1, Math.abs(gain) / Math.max(r, ag, 1e-9)); g.fillRect(Xj(a), yj, Math.max(1, Xj(a + 1) - Xj(a)) + 0.3, hb);
    });
    J.forEach((j, a) => {                                             // le cumul : vert tant que le collectif est en avance
      g.fillStyle = cum[a] >= 0 ? k.bon : k.rate; g.globalAlpha = 0.35;
      const y = Yc(cum[a]); g.fillRect(Xj(a), Math.min(ym, y), Math.max(1, Xj(a + 1) - Xj(a)) + 0.3, Math.abs(y - ym));
    });
    g.globalAlpha = 1; g.strokeStyle = k.line; g.beginPath(); g.moveTo(g0, ym); g.lineTo(w - d0, ym); g.stroke();
    g.strokeStyle = k.fg; g.lineWidth = 1.5; g.beginPath(); cum.forEach((v, a) => g.lineTo(Xj(a + 1), Yc(v))); g.stroke();
    g.fillStyle = k.muted; g.fillText(`erreur évitée, cumulée depuis le début (somme des MSE quotidiens) : ${fr(cum[cum.length - 1], 1)}`, g0, y2 - 6);
    g.fillText('0', 4, ym + 4); g.fillText('+' + fr(mxc / 1.1, 0), 4, y2 + 10); g.fillText('−' + fr(mxc / 1.1, 0), 4, y2 + h2);
    g.fillText(jourCourt(0), g0, h - 4); const f = jourCourt(N - 1); g.fillText(f, w - d0 - g.measureText(f).width, h - 4);
    // l'instant rejoué
    const xc = X(P.k[i]); g.strokeStyle = k.fg; g.lineWidth = 2; g.beginPath(); g.moveTo(xc, y1 - 2); g.lineTo(xc, y2 + h2); g.stroke();
    // le bilan en une phrase
    const nj = J.filter(j => j[ref][c] > j.agents[c]).length, ma = J.reduce((a, j) => a + j.agents[c], 0) / n, mr = J.reduce((a, j) => a + j[ref][c], 0) / n;
    $('e-tout').innerHTML = `<b>${V[c]}, sur tout le test :</b> le collectif fait mieux que ${ref === 'modele' ? 'le modèle' : 'la dernière valeur'} <b>${Math.round(nj / n * 100)} % des jours</b>, et son erreur moyenne (MSE) est de ${fr(ma)} contre ${fr(mr)}, soit ${ma <= mr ? '<b>' + Math.round((1 - ma / mr) * 100) + ' % de moins</b>' : Math.round((ma / mr - 1) * 100) + ' % de plus'}.`;
  }
  $('c-tout').onclick = e => { const r = e.currentTarget.getBoundingClientRect(); if (!geomTout) return; aller((e.clientX - r.left - geomTout.g0) / (r.width - geomTout.g0 - geomTout.d0) * S.serie[c].length); };
  survol($('c-tout'), x => {
    if (!geomTout) return null; const n = J.length, a = Math.floor((x - geomTout.g0) / (geomTout.w - geomTout.g0 - geomTout.d0) * n); if (a < 0 || a >= n) return null;
    const j = J[a]; return `<b>${jourCourt(a * 24)}</b><br>MSE du jour : collectif ${fr(j.agents[c])}, modèle ${fr(j.modele[c])}, dernière valeur ${fr(j.naif[c])}<br>actifs ${Math.round(j.parts[0][c] * 100)} %, voisins ${Math.round(j.parts[1][c] * 100)} %, repli ${Math.round(j.parts[2][c] * 100)} %<br><i>cliquer pour y aller</i>`;
  });

  // ---- vue 1 : ce que prévoit le collectif
  let geomPrev = null;
  function prevision() {
    const [g, w, h] = prep($('c-prev')), k = K(), kk = P.k[i], st = P.statut[i][c];
    const ag = P.agents[i][c], de = P.demi[i][c], mo = P.modele[i][c], dv = vrai(kk, 0);
    const passe = [], fut = [];
    for (let t = -71; t <= 0; t++) { const v = vrai(kk, t); if (v !== undefined) passe.push([t, v]); }
    for (let t = 1; t <= H; t++) { const v = vrai(kk, t); if (v !== undefined) fut.push([t, v]); }
    const p1 = P.p1[i] ? P.p1[i][c] : null, d1 = P.d1[i] ? P.d1[i][c] : null;
    const tout = [...passe.map(p => p[1]), ...fut.map(p => p[1]), ...mo, ...ag.map((a, t) => a + de[t]), ...ag.map((a, t) => a - de[t])];
    if (p1 !== null) tout.push(p1 + d1, p1 - d1);
    let lo = Math.min(...tout), hi = Math.max(...tout); const m = (hi - lo) * 0.08 || 1; lo -= m; hi += m;
    const g0 = 40, d0 = 128, X = t => g0 + (t + 71) / (71 + H) * (w - g0 - d0), Y = v => 26 + (hi - v) / (hi - lo) * (h - 54);
    geomPrev = { X, g0 };
    axeY(g, w - d0 + 8, Y, lo, hi, g0, 0);
    g.fillStyle = k.fg; g.globalAlpha = 0.05; g.fillRect(X(0), 6, X(H) - X(0), h - 32); g.globalAlpha = 1;   // la zone « à venir »
    g.strokeStyle = k.muted; g.setLineDash([2, 3]); g.lineWidth = 1; g.beginPath(); g.moveTo(X(0), 6); g.lineTo(X(0), h - 26); g.stroke(); g.setLineDash([]);
    g.fillStyle = k.muted; g.fillText('il y a 3 jours', g0, h - 8); g.fillText('maintenant', X(0) - 30, h - 8); g.fillText('+24 h', X(H) - 30, h - 8);
    g.fillText('le passé', g0 + 4, 18); g.fillText('les 24 h à venir', X(0) + 6, 18);
    g.fillStyle = k.agents; g.globalAlpha = 0.18; g.beginPath();                                  // l'intervalle annoncé
    ag.forEach((a, t) => g.lineTo(X(t + 1), Y(a + de[t]))); for (let t = H - 1; t >= 0; t--) g.lineTo(X(t + 1), Y(ag[t] - de[t]));
    g.closePath(); g.fill(); g.globalAlpha = 1;
    const ligne = (pts, col, l, pt = []) => { g.strokeStyle = col; g.lineWidth = l; g.setLineDash(pt); g.beginPath(); pts.forEach(([t, v], n) => n ? g.lineTo(X(t), Y(v)) : g.moveTo(X(t), Y(v))); g.stroke(); g.setLineDash([]); };
    ligne([[0, dv], [H, dv]], k.muted, 1.5, [5, 4]);
    ligne(mo.map((v, t) => [t + 1, v]), k.modele, 1.5);
    ligne(passe, k.fg, 1.5);
    ligne([[0, dv], ...fut], k.fg, 2.5, [2, 4]);
    ligne([[0, dv], ...ag.map((v, t) => [t + 1, v])], k.agents, 3);
    if (p1 !== null) {                     // il y a une heure : ce qui était prévu pour maintenant, et ce qui est arrivé
      const x0 = X(0) - 9, sur = Math.abs(dv - p1) / Math.max(d1, 1e-9) >= SEUIL;
      g.strokeStyle = k.agents; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, Y(p1 - d1)); g.lineTo(x0, Y(p1 + d1));
      g.moveTo(x0 - 4, Y(p1 - d1)); g.lineTo(x0 + 4, Y(p1 - d1)); g.moveTo(x0 - 4, Y(p1 + d1)); g.lineTo(x0 + 4, Y(p1 + d1)); g.stroke();
      g.fillStyle = k.bg; g.beginPath(); g.arc(x0, Y(p1), 3.5, 0, 7); g.fill(); g.stroke();
      g.fillStyle = sur ? k.rate : k.fg; g.beginPath(); g.arc(X(0), Y(dv), 5, 0, 7); g.fill();
      if (sur) { g.strokeStyle = k.rate; g.lineWidth = 2; g.beginPath(); g.arc(X(0), Y(dv), 10, 0, 7); g.stroke(); }
    }
    const occ = [], xe = X(H) + 8;                                    // étiquettes directes
    etiquette(g, xe, Y(ag[H - 1]), st >= 2 ? 'collectif (repli)' : 'collectif', k.agents, occ);
    etiquette(g, xe, Y(mo[H - 1]), 'modèle', k.modele, occ);
    etiquette(g, xe, Y(dv), 'dernière valeur', k.muted, occ);
    if (fut.length) etiquette(g, xe, Y(fut[fut.length - 1][1]), 'ce qui arrivera', k.fg, occ);
  }
  survol($('c-prev'), x => {
    if (!geomPrev) return null; const { X } = geomPrev, t = Math.round((x - geomPrev.g0) / (X(1) - X(0)) - 71);
    if (t < -71 || t > H) return null; const kk = P.k[i], v = vrai(kk, t);
    if (t <= 0) return `<b>${date(kk + t)}</b><br>valeur : ${v !== undefined ? fr(v) : '—'}` + (t === 0 && P.p1[i] ? `<br>prévu il y a 1 h : ${fr(P.p1[i][c])} ± ${fr(P.d1[i][c])}` : '');
    const a = P.agents[i][c][t - 1], d = P.demi[i][c][t - 1];
    return `<b>+${t} h</b> (${date(kk + t)})<br>collectif : ${fr(a)} ± ${fr(d)}<br>modèle : ${fr(P.modele[i][c][t - 1])}<br>dernière valeur : ${fr(vrai(kk, 0))}` +
      (v !== undefined ? `<br>ce qui arrivera : ${fr(v)} ${Math.abs(v - a) <= d ? '(dans l\'intervalle)' : '<b>(hors de l\'intervalle)</b>'}` : '');
  });

  // ---- vue 2 : l'erreur pas par pas, annoncée et constatée
  let geomPas = null;
  function erreurPas() {
    const [g, w, h] = prep($('c-pas')), k = K(), kk = P.k[i], ag = P.agents[i][c], de = P.demi[i][c];
    const err = ag.map((a, t) => { const v = vrai(kk, t + 1); return v === undefined ? null : Math.abs(v - a); });
    const hi = Math.max(...de, ...err.filter(e => e !== null)) * 1.1 || 1;
    const g0 = 40, d0 = 8, bw = (w - g0 - d0) / H, Y = v => 10 + (hi - v) / hi * (h - 34);
    geomPas = { g0, bw };
    axeY(g, w, Y, 0, hi, g0, d0, 3);
    let rates = 0, n = 0;
    err.forEach((e, t) => {
      if (e === null) return; n++; const ok = e <= de[t]; if (!ok) rates++;
      g.fillStyle = ok ? k.bon : k.rate; g.globalAlpha = 0.85;
      const x = g0 + t * bw + 1.5, y = Y(e); g.beginPath(); g.roundRect(x, y, Math.max(1, bw - 3), Y(0) - y, [3, 3, 0, 0]); g.fill();
    });
    g.globalAlpha = 1; g.strokeStyle = k.agents; g.lineWidth = 2; g.beginPath();
    de.forEach((d, t) => { g.lineTo(g0 + t * bw, Y(d)); g.lineTo(g0 + (t + 1) * bw, Y(d)); }); g.stroke();
    g.fillStyle = k.muted; g.fillText('+1 h', g0, h - 8); g.fillText('+24 h', w - d0 - 34, h - 8);
    $('t-pas').textContent = n ? `Ici : ${rates} pas sur ${n} hors de l'intervalle.` : '';
  }
  survol($('c-pas'), x => {
    if (!geomPas) return null; const t = Math.floor((x - geomPas.g0) / geomPas.bw); if (t < 0 || t >= H) return null;
    const kk = P.k[i], v = vrai(kk, t + 1), a = P.agents[i][c][t], d = P.demi[i][c][t];
    return `<b>+${t + 1} h</b><br>erreur annoncée (demi-largeur) : ${fr(d)}` + (v !== undefined ? `<br>erreur constatée : ${fr(Math.abs(v - a))}` : '');
  });

  // ---- vue 3 : la surprise à un pas, sur les 7 derniers jours
  let geomSur = null;
  function surprise() {
    const [g, w, h] = prep($('c-sur')), k = K(), kk = P.k[i], s = S.heure.surprise[c], sv = S.serie[c], a = Math.max(1, kk - FEN);
    let mx = 0; for (let t = a; t <= kk; t++) mx = Math.max(mx, s[t]);
    const hi = Math.max(6, Math.min(12, mx * 1.1)), g0 = 30, d0 = 8, X = t => g0 + (t - kk + FEN) / FEN * (w - g0 - d0), Y = v => 10 + (hi - Math.min(v, hi)) / hi * (h - 44);
    geomSur = { g0, d0, w };
    axeY(g, w, Y, 0, hi, g0, d0, 3);
    g.strokeStyle = k.rate; g.setLineDash([5, 4]); g.lineWidth = 1.5; g.beginPath(); g.moveTo(g0, Y(SEUIL)); g.lineTo(w - d0, Y(SEUIL)); g.stroke(); g.setLineDash([]);
    g.fillStyle = k.rate; g.fillText('seuil : 3 demi-largeurs', g0 + 4, Y(SEUIL) - 5);
    for (let t = a; t <= kk; t++) {
      const v = s[t], x = X(t), haut = v >= SEUIL;
      g.strokeStyle = haut ? k.rate : k.muted; g.lineWidth = haut ? 2 : 1; g.globalAlpha = haut ? 1 : 0.6;
      g.beginPath(); g.moveTo(x, Y(0)); g.lineTo(x, Y(v)); g.stroke();
      if (v > hi) { g.globalAlpha = 1; g.fillStyle = k.rate; g.beginPath(); g.moveTo(x - 4, Y(hi) + 6); g.lineTo(x + 4, Y(hi) + 6); g.lineTo(x, Y(hi) - 1); g.fill(); }
      if (t >= 2 && Math.abs(sv[t - 1] - sv[t - 2]) > 5) { g.globalAlpha = 1; g.fillStyle = k.fg; g.beginPath(); g.moveTo(x, h - 32); g.lineTo(x - 5, h - 24); g.lineTo(x + 5, h - 24); g.fill(); }
    }
    g.globalAlpha = 1; g.fillStyle = k.muted; g.fillText(jourCourt(kk - FEN), g0, h - 6); g.fillText('maintenant', w - d0 - 64, h - 6);
  }
  survol($('c-sur'), x => {
    if (!geomSur) return null; const kk = P.k[i], t = Math.round(kk - FEN + (x - geomSur.g0) / (geomSur.w - geomSur.g0 - geomSur.d0) * FEN);
    if (t < 1 || t > kk) return null; const v = S.heure.surprise[c][t], sv = S.serie[c], saut = t >= 2 && Math.abs(sv[t - 1] - sv[t - 2]) > 5;
    return `<b>${date(t)}</b><br>surprise : ${v >= 99 ? 'plus de 99' : fr(v, 1)} demi-largeur${v >= 2 ? 's' : ''}${v >= SEUIL ? ' : <b>au-delà du seuil</b>' : ''}${saut ? '<br>saut de plus de 5 écarts-types' : ''}`;
  });

  // ---- vue 4 : l'erreur cumulée depuis le début du test
  let geomCum = null; const cum = {};
  function cumulee() {
    const [g, w, h] = prep($('c-cum')), k = K(), n = J.length, a0 = Math.floor(P.k[i] / 24);
    if (!cum[c]) { cum[c] = {}; ['agents', 'modele', 'naif'].forEach(q => { let s = 0; cum[c][q] = J.map((j, a) => (s += j[q][c]) / (a + 1)); }); }
    const C = cum[c], hi = Math.max(...C.agents, ...C.modele, ...C.naif) * 1.08;
    const g0 = 40, d0 = 150, X = a => g0 + a / (n - 1) * (w - g0 - d0), Y = v => 10 + (hi - v) / hi * (h - 34);
    geomCum = { X, g0, n };
    axeY(g, w - d0 + 8, Y, 0, hi, g0, 0, 3);
    const tr = (v, col, l, pt = []) => { g.strokeStyle = col; g.lineWidth = l; g.setLineDash(pt); g.beginPath(); v.forEach((y, a) => a ? g.lineTo(X(a), Y(y)) : g.moveTo(X(a), Y(y))); g.stroke(); g.setLineDash([]); };
    tr(C.naif, k.muted, 1.5, [5, 4]); tr(C.modele, k.modele, 1.5); tr(C.agents, k.agents, 3);
    g.strokeStyle = k.fg; g.lineWidth = 1.5; g.beginPath(); g.moveTo(X(a0), 6); g.lineTo(X(a0), h - 22); g.stroke();
    const occ = [], xe = X(n - 1) + 8;
    etiquette(g, xe, Y(C.agents[n - 1]), 'collectif ' + fr(C.agents[n - 1]), k.agents, occ);
    etiquette(g, xe, Y(C.modele[n - 1]), 'modèle ' + fr(C.modele[n - 1]), k.modele, occ);
    etiquette(g, xe, Y(C.naif[n - 1]), 'dernière valeur ' + fr(C.naif[n - 1]), k.muted, occ);
    g.fillStyle = k.muted; g.fillText(jourCourt(0), g0, h - 6); const f = jourCourt(n * 24 - 1); g.fillText(f, X(n - 1) - g.measureText(f).width, h - 6);
  }
  survol($('c-cum'), x => {
    if (!geomCum) return null; const a = Math.round((x - geomCum.g0) / (geomCum.X(1) - geomCum.X(0))); if (a < 0 || a >= geomCum.n) return null;
    const C = cum[c]; return `<b>du début du test au ${jourCourt(a * 24)}</b><br>MSE moyen, ${V[c]} :<br>collectif ${fr(C.agents[a])}<br>modèle ${fr(C.modele[a])}<br>dernière valeur ${fr(C.naif[a])}`;
  });

  // ---- le texte de l'instant
  function etat() {
    const st = P.statut[i][c], kk = P.k[i], na = P.nact[i][c], dm = P.demi[i][c].reduce((a, b) => a + b, 0) / H;
    const qui = st === 0 ? `<span class="statut ok">${na} agent${na > 1 ? 's' : ''} contexte actif${na > 1 ? 's' : ''}</span> ${na > 1 ? "Ils connaissent cette situation. Chacun combine à sa façon le modèle et la dernière valeur, et corrige ce qui reste ; l'agent prévision fait la moyenne de leurs avis, pondérée par l'inverse de l'erreur que chacun annonce." : "Il connaît cette situation : il combine à sa façon le modèle et la dernière valeur, et corrige ce qui reste ; l'agent prévision suit son avis."}`
      : st === 1 ? `<span class="statut ok" style="color:var(--series-1)">${na} agent${na > 1 ? 's' : ''} contexte voisin${na > 1 ? 's' : ''}</span> Aucun agent ne couvre exactement cette situation ; l'agent prévision suit les plus proches.`
      : st === 2 ? `<span class="statut repli">repli</span> Aucun agent contexte ne connaît cette situation : l'agent prévision reprend la dernière valeur, avec l'erreur passée de cette source.`
      : `<span class="statut viol">alarme</span> Une surprise récente : l'agent prévision reprend la dernière valeur.`;
    let sur = '';
    if (P.p1[i]) {
      const p1 = P.p1[i][c], d1 = P.d1[i][c], v = vrai(kk, 0), s = P.surprise[i][c];
      sur = `<br><b>La surprise à un pas.</b> Il y a une heure, le collectif annonçait ${fr(p1)} ± ${fr(d1)} pour maintenant ; la valeur arrivée est ${fr(v)}. L'écart, ${fr(Math.abs(v - p1))}, vaut ${s >= 99 ? 'plus de 99' : fr(s, 1)} demi-largeur${s >= 2 ? 's' : ''}` +
        (s >= SEUIL ? ` : <span class="statut viol">surprise</span>` : ', sous le seuil de 3.');
    }
    $('e-etat').innerHTML = `<b>${date(kk)}, variable ${V[c]}.</b> ${qui} Demi-largeur moyenne de l'intervalle : ${fr(dm)}. ${P.vivants[i]} agents contexte vivants en tout.` + sur;
    $('t-instant').textContent = date(kk);
  }

  function dessine() { serieEntiere(); prevision(); erreurPas(); surprise(); cumulee(); etat(); }
  // départ : un instant où des agents actifs prévoient, et où le collectif bat le plus nettement le modèle ET la dernière valeur
  { const mse = (p, kk) => { let e = 0, n = 0; for (let t = 1; t <= H; t++) { const v = vrai(kk, t); if (v !== undefined) { e += (p[t - 1] - v) ** 2; n++; } } return n ? e / n : 0; };
    let m = 0, best = -1; P.k.forEach((kk, n) => { if (kk < 72 || P.statut[n][c] !== 0) return; const dv = Array(H).fill(vrai(kk, 0)), gn = Math.min(mse(P.modele[n][c], kk), mse(dv, kk)) - mse(P.agents[n][c], kk); if (gn > best) { best = gn; m = n; } });
    i = m; curseur.value = i; }
  window.addEventListener('resize', dessine);
  matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', dessine);
  dessine();
})();
