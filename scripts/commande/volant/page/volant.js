// Le volant, étape 1 : tenir sa voie, la vitesse imposée. Rejoue un trajet enregistré (VOLANT, écrit par
// volant/page/trace.py) : la route vue de dessus derrière la voiture, le volant et ce qu'il produit, les criticités, et
// l'écart à la voie sur tout le trajet.
(() => {
  if (typeof VOLANT === 'undefined') return;
  const D = VOLANT, R = D.route, N = R.x.length, DT = D.dt, $ = id => document.getElementById(id);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const fmt = (x, n = 0) => x.toLocaleString('fr-FR', { maximumFractionDigits: n, minimumFractionDigits: n });
  function prepare(cv) {
    const r = cv.getBoundingClientRect(), k = window.devicePixelRatio || 1, w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cv.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, r.width, r.height); c.font = '11px ' + css('--font-body'); return [c, r.width, r.height];
  }
  // un point de la route : à l'abscisse s, décalé de y à gauche du centre de la voie de la voiture
  function pt(s, y) {
    const f = Math.max(0, Math.min(N - 1.001, s / 2)), i = Math.floor(f), a = f - i;
    const x = R.x[i] + a * (R.x[i + 1] - R.x[i]), yy = R.y[i] + a * (R.y[i + 1] - R.y[i]), c = R.cap[i] + a * (R.cap[i + 1] - R.cap[i]);
    return [x - y * Math.sin(c), yy + y * Math.cos(c), c];
  }
  const at = (a, s) => a[Math.max(0, Math.min(a.length - 1, Math.round(s / 2)))];
  let mode = 'partage', J = D[mode], t = 0, lecture = false, vitesse = 4;
  const n = () => J.t.length;

  // ---------------------------------------------------------------- la route vue de dessus, la voiture vers le haut
  function dessus(cv) {
    const [c, W, H] = prepare(cv), s0 = J.s[t], [cx, cy, cc] = pt(s0, J.ey[t]), h = cc + J.epsi[t], px = H / 62, Y0 = H * .78;
    const ecran = ([x, y]) => { const dx = x - cx, dy = y - cy, f = dx * Math.cos(h) + dy * Math.sin(h), l = -dx * Math.sin(h) + dy * Math.cos(h); return [W / 2 - l * px, Y0 - f * px]; };
    const V = D.voie;
    c.fillStyle = '#7d8f6a'; c.fillRect(0, 0, W, H);
    // la chaussée par tronçons de 2 m (bleutée où elle est mouillée), les deux voies, la voiture dans celle de droite
    for (let s = Math.floor((s0 - 14) / 2) * 2; s < s0 + 50; s += 2) {
      const q = [pt(s, -V / 2 - .3), pt(s + 2.2, -V / 2 - .3), pt(s + 2.2, 1.5 * V + .3), pt(s, 1.5 * V + .3)].map(ecran);
      c.fillStyle = at(R.mu, s) < 1 ? '#3d5168' : '#4a4d52'; c.beginPath(); q.forEach(([x, y], k) => k ? c.lineTo(x, y) : c.moveTo(x, y)); c.fill();
    }
    const ligne = (y, tirets) => { c.strokeStyle = '#e4e4dc'; c.lineWidth = 1.6; c.setLineDash(tirets ? [3 * px, 4.5 * px] : []); c.beginPath();
      for (let s = s0 - 14; s < s0 + 50; s += 2) { const [x, yy] = ecran(pt(s, y)); s > s0 - 14 ? c.lineTo(x, yy) : c.moveTo(x, yy); } c.stroke(); c.setLineDash([]); c.lineWidth = 1; };
    ligne(-V / 2, false); ligne(V / 2, true); ligne(1.5 * V, false);
    // la limite de sûreté : là où une roue touche le marquage (le centre de la voiture à ± 0,85 m)
    c.strokeStyle = 'rgba(232,140,60,.55)'; c.setLineDash([2, 3]);
    for (const y of [-D.ymax, D.ymax]) { c.beginPath(); for (let s = s0 - 14; s < s0 + 50; s += 2) { const [x, yy] = ecran(pt(s, y)); s > s0 - 14 ? c.lineTo(x, yy) : c.moveTo(x, yy); } c.stroke(); }
    c.setLineDash([]);
    // le passé (3 s), puis le plan : écarts prévus, et leur marge
    c.strokeStyle = 'rgba(255,255,255,.5)'; c.beginPath();
    for (let i = Math.max(0, t - 30); i <= t; i++) { const [x, y] = ecran(pt(J.s[i], J.ey[i])); i > Math.max(0, t - 30) ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke();
    const P = J.plan && J.plan[t];
    if (P) {
      const ok = J.statut[t] === 'garanti', col = ok ? '46,157,87' : '224,160,48';
      let s = s0; const pts = P.ey.map((e, k) => { s += J.v[t] * DT; return [s, e, P.Mey[k]]; });
      c.fillStyle = `rgba(${col},.22)`; c.beginPath();
      pts.forEach(([s, e, m], k) => { const [x, y] = ecran(pt(s, e + m)); k ? c.lineTo(x, y) : c.moveTo(x, y); });
      for (let k = pts.length - 1; k >= 0; k--) { const [s, e, m] = pts[k], [x, y] = ecran(pt(s, e - m)); c.lineTo(x, y); } c.fill();
      c.fillStyle = `rgb(${col})`; for (const [s, e] of pts) { const [x, y] = ecran(pt(s, e)); c.beginPath(); c.arc(x, y, 2, 0, 7); c.fill(); }
    }
    // la voiture (4,5 × 1,8 m), les roues avant braquées
    c.save(); c.translate(W / 2, Y0);
    c.fillStyle = J.qui[t] === 'systeme' ? css('--good') : css('--series-1'); c.fillRect(-.9 * px, -2.9 * px, 1.8 * px, 4.5 * px);
    c.fillStyle = 'rgba(0,0,0,.35)'; c.fillRect(-.75 * px, -1.9 * px, 1.5 * px, 1.1 * px);
    c.fillStyle = '#111'; for (const [x, y, a] of [[-.95, -2.1, J.da[t]], [.95, -2.1, J.da[t]], [-.95, .9, 0], [.95, .9, 0]]) {
      c.save(); c.translate(x * px, y * px); c.rotate(-a); c.fillRect(-.12 * px, -.33 * px, .24 * px, .66 * px); c.restore(); }
    c.restore();
    if (J.viol[t].length) { c.fillStyle = css('--contra'); c.font = 'bold 12px ' + css('--font-body'); c.textAlign = 'center'; c.fillText(J.viol[t].includes('voie') ? 'roue sur le marquage' : 'trop d\'accélération latérale', W / 2, Y0 + 4.5 * px); c.font = '11px ' + css('--font-body'); }
    c.fillStyle = '#e8e8e0'; c.textAlign = 'left'; c.fillText('10 m', 10, H - 12); c.fillRect(10, H - 8, 10 * px, 2);
    if (at(R.mu, s0) < 1) { c.textAlign = 'right'; c.fillText('chaussée mouillée (le système ne le sait pas)', W - 10, H - 10); }
  }

  // ---------------------------------------------------------------- le volant et le tableau de bord
  function volant(cv) {
    const [c, W, H] = prepare(cv), r = Math.min(H * .36, W * .2), cx = W * .27, cy = H * .5, a = J.da[t] * 15;   // démultiplication 15
    const sys = J.qui[t] === 'systeme';
    c.save(); c.translate(cx, cy); c.rotate(-a);
    c.strokeStyle = sys ? css('--good') : css('--fg'); c.lineWidth = r * .16; c.beginPath(); c.arc(0, 0, r, 0, 7); c.stroke();
    c.lineWidth = r * .12; c.beginPath(); c.moveTo(-r, 0); c.lineTo(r, 0); c.moveTo(0, 0); c.lineTo(0, r); c.stroke();
    c.fillStyle = css('--contra'); c.fillRect(-r * .06, -r * 1.08, r * .12, r * .16);
    c.restore(); c.lineWidth = 1;
    c.fillStyle = css('--fg'); c.textAlign = 'center'; c.font = '12px ' + css('--font-body');
    c.fillText(`volant ${fmt(Math.abs(a) * 180 / Math.PI, 0)}°${Math.abs(a) < .01 ? '' : a > 0 ? ' à gauche' : ' à droite'}`, cx, cy + r + 26);
    c.fillStyle = sys ? css('--good') : css('--muted'); c.fillText(sys ? 'le système tient le volant' : 'le conducteur tient le volant', cx, 16);
    // les jauges : écart à la voie, accélération latérale, à-coup
    const x0 = W * .52, w = W * .44, jauge = (y, nom, v, lim, max, unite, d = 2) => {
      const X = u => x0 + w / 2 + w / 2 * Math.max(-1, Math.min(1, u / max));
      c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(nom, x0, y - 6);
      c.fillStyle = css('--line'); c.fillRect(x0, y, w, 8);
      c.fillStyle = 'rgba(232,140,60,.35)'; c.fillRect(x0, y, X(-lim) - x0, 8); c.fillRect(X(lim), y, x0 + w - X(lim), 8);
      c.fillStyle = Math.abs(v) > lim ? css('--contra') : css('--series-1'); c.fillRect(Math.min(X(0), X(v)), y, Math.abs(X(v) - X(0)), 8);
      c.fillStyle = css('--fg'); c.textAlign = 'right'; c.font = 'bold 12px ' + css('--font-body'); c.fillText(`${fmt(v, d)} ${unite}`, x0 + w, y + 24); c.font = '11px ' + css('--font-body');
    };
    jauge(H * .2, 'Écart au centre (limite : le marquage)', J.ey[t], D.ymax, 1.5, 'm');
    jauge(H * .43, 'Accél. latérale (limite : 3 m/s²)', J.ay[t], D.alat, 5, 'm/s²', 1);
    jauge(H * .66, 'À-coup sur 0,5 s (limite : 5 m/s³)', J.j[t], D.secousse, 8, 'm/s³', 1);
    c.fillStyle = css('--muted'); c.textAlign = 'left';
    c.fillText(`${fmt(J.v[t] * 3.6)} km/h (imposée)` + (mode === 'partage' ? ` · plan ${J.statut[t]} · γ ${fmt(J.gamma[t], 2)}` : ''), x0, H * .88);
    const rend = mode === 'partage' && J.qui[t] === 'conducteur' && t > 0 && J.qui.slice(Math.max(0, t - 15), t).includes('systeme');
    if (rend) { c.fillStyle = css('--warn'); c.font = 'bold 13px ' + css('--font-body'); c.textAlign = 'center'; c.fillText('Reprenez la main', cx, H - 8); }
  }

  // ---------------------------------------------------------------- les criticités
  const CRIT = [['surete', 'Sûreté (voie)', 'le jeu le plus serré du plan'], ['confort', 'Confort', 'accélération et à-coup latéraux'], ['centrage', 'Centrage', 'l\'écart au centre'], ['connaissance', 'Connaissance', '1 − γ, là où l\'on est']];
  function crit(cv) {
    const [c, W, H] = prepare(cv), cr = J.crit[t], h = (H - 20) / CRIT.length, max = Math.max(...CRIT.map(([k]) => cr[k]));
    CRIT.forEach(([k, nom, sous], i) => {
      const y = 10 + i * h, v = cr[k];
      c.fillStyle = css('--fg'); c.textAlign = 'left'; c.fillText(nom, 8, y + 12); c.fillStyle = css('--muted'); c.fillText(sous, 8, y + 26);
      c.fillStyle = css('--line'); c.fillRect(W * .45, y + 6, W * .5, 12);
      c.fillStyle = v === max && v > .05 ? css('--warn') : css('--series-1'); c.fillRect(W * .45, y + 6, W * .5 * v, 12);
      c.fillStyle = css('--fg'); c.textAlign = 'right'; c.fillText(fmt(v, 2), W * .45 - 6, y + 16);
    });
  }

  // ---------------------------------------------------------------- le trajet entier
  let geo = null;
  function trajet(cv) {
    const [c, W, H] = prepare(cv), A = D.conducteur, B = D.partage, smax = R.n, g = 40, hv = H - 56, X = s => g + (W - g - 6) * s / smax, Ye = e => 6 + hv * (1 - (Math.max(-1.6, Math.min(1.6, e)) + 1.6) / 3.2);
    geo = { X, smax, g, W };
    for (let i = 0; i < N; i++) if (R.mu[i] < 1) { c.fillStyle = 'rgba(80,120,180,.18)'; c.fillRect(X(2 * i), 6, (W - g) * 2 / smax + .5, hv); }
    c.fillStyle = 'rgba(232,140,60,.12)'; c.fillRect(g, 6, W - g - 6, Ye(D.ymax) - 6); c.fillRect(g, Ye(-D.ymax), W - g - 6, hv + 6 - Ye(-D.ymax));
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (const e of [-1.5, -D.ymax, 0, D.ymax, 1.5]) { const y = Ye(e); c.beginPath(); c.moveTo(g, y); c.lineTo(W - 6, y); c.stroke(); c.fillText(fmt(e, 2), g - 4, y + 4); }
    const ligne = (Q, col, w) => { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); Q.s.forEach((s, i) => i ? c.lineTo(X(s), Ye(Q.ey[i])) : c.moveTo(X(s), Ye(Q.ey[i]))); c.stroke(); c.lineWidth = 1; };
    ligne(A, '#9aa0a6', 1.2); ligne(B, css('--series-1'), 1.6);
    const yq = hv + 16;
    B.s.forEach((s, i) => { if (i) { const x0 = X(B.s[i - 1]), x1 = X(s); c.fillStyle = B.qui[i] === 'systeme' ? css('--good') : css('--line'); c.fillRect(x0, yq, Math.max(x1 - x0, .7), 6); } });
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText('qui', g - 4, yq + 7);
    for (const dm of B.demandes || []) { const x = X(B.s[dm.i]); c.fillStyle = css('--warn'); c.beginPath(); c.moveTo(x, yq - 2); c.lineTo(x - 4, yq - 9); c.lineTo(x + 4, yq - 9); c.fill(); }
    for (const [Q, y0] of [[A, hv + 28], [B, hv + 35]]) Q.viol.forEach((v, i) => { if (v.length) { c.fillStyle = css('--contra'); c.fillRect(X(Q.s[i]) - .5, y0, 1.5, 5); } });
    c.fillStyle = css('--muted'); c.fillText('hors sûreté', g - 4, hv + 38);
    const x = X(J.s[t]); c.strokeStyle = css('--fg'); c.beginPath(); c.moveTo(x, 4); c.lineTo(x, H - 4); c.stroke();
  }

  function texte() {
    const B = J.bilan;
    $('e5-etat').textContent = `${mode === 'partage' ? 'Partagé' : 'Conducteur seul'} — ${J.qui[t] === 'systeme' ? 'le système tient le volant' : 'le conducteur tient le volant'}`
      + (mode === 'partage' ? `, plan ${J.statut[t]}` : '') + (J.viol[t].length ? `. Ce pas : ${J.viol[t].join(', ')}.` : '.')
      + ` Sur le trajet (route de réglage ${D.numero}) : ${B.hors_surete} pas hors sûreté (${B.hors_voie} une roue sur le marquage, ${B.lateral} au-delà de 3 m/s², ${B.sorties} sorties de route)`
      + (mode === 'partage' ? `, ${B.hors_surete_systeme} quand le système tenait le volant ; il l'a tenu ${fmt(B.systeme * 100)} % du temps, plans garantis ${fmt(B.garantis * 100)} %, ${B.demandes} demandes de main` : '')
      + `. Écart moyen ${fmt(B.ey_moy, 2)} m, au plus ${fmt(B.ey_max, 2)} m.`;
  }
  function tout() { t = Math.max(0, Math.min(t, n() - 1)); $('curseur5').max = n() - 1; dessus($('c5-dessus')); volant($('c5-volant')); crit($('c5-crit')); trajet($('c5-trajet')); texte(); $('curseur5').value = t; }

  // ---------------------------------------------------------------- commandes
  const groupe = (id, f) => $(id).querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
    $(id).querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); f(b.dataset.v);
  }));
  groupe('g5-mode', v => { const s = J.s[t]; mode = v; J = D[mode]; t = Math.max(0, J.s.findIndex(x => x >= s)); tout(); });
  groupe('g5-vit', v => { vitesse = +v; });
  $('curseur5').addEventListener('input', e => { t = +e.target.value; tout(); });
  let dernier = 0, reste = 0;
  function boucle(ts) {
    if (!lecture) return; if (dernier) reste += (ts - dernier) / 1000 * vitesse / DT; dernier = ts;
    while (reste >= 1) { reste -= 1; t++; }
    if (t >= n() - 1) { t = n() - 1; lecture = false; $('b5-lecture').textContent = 'Lecture'; }
    tout(); if (lecture) requestAnimationFrame(boucle);
  }
  $('b5-lecture').addEventListener('click', () => { lecture = !lecture; $('b5-lecture').textContent = lecture ? 'Pause' : 'Lecture'; dernier = 0; reste = 0; if (t >= n() - 1) t = 0; if (lecture) requestAnimationFrame(boucle); });
  $('c5-trajet').addEventListener('click', e => { if (!geo) return; const r = e.target.getBoundingClientRect(), s = (e.clientX - r.left - geo.g) / (geo.W - geo.g - 6) * geo.smax;
    t = Math.max(0, J.s.findIndex(x => x >= s)); tout(); });
  window.addEventListener('resize', tout);
  tout();
})();
