// La version 4 : plusieurs voies, tout le trafic, et les contraintes comme agents. Rejoue un trajet enregistré
// (VITESSE4, écrit par vitesse4/page/trace4.py) : la route vue de dessus autour de la voiture, le jeu de chaque agent
// contrainte, et le trajet entier.
(() => {
  if (typeof VITESSE4 === 'undefined') return;
  // le trajet enregistré (Python) de chaque voiture, ou le direct (Direct4, direct4.js) avec ses propres agents
  const RECS = { ve: VITESSE4, essence: typeof VITESSE4_ESSENCE !== 'undefined' ? VITESSE4_ESSENCE : null }, $ = id => document.getElementById(id);
  let D, R, N, DT, LV, ECH, Z, PANNEAUX, source = 'enregistre', veh = 've', graine = 1;
  function charge(d) {
    D = d; R = D.route; N = R.x.length; DT = D.dt; LV = D.LV; ECH = D.echelle; Z = R.z || null;
    PANNEAUX = []; for (let i = 1; i < N; i++) if (R.vlim[i] !== R.vlim[i - 1]) PANNEAUX.push([2 * i, Math.round(R.vlim[i] * 3.6)]);
  }
  charge(RECS.ve);
  const bilan = Q => Q.bilan || Direct4.bilan(Q);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const fmt = (x, n = 0) => x.toLocaleString('fr-FR', { maximumFractionDigits: n, minimumFractionDigits: n });
  const LONG = [4.5, 12, 1.8], LARG = [1.8, 2.5, .7], LARGEUR4 = LARG, NOMS = ['voiture', 'camion', 'vélo'];
  function prepare(cv) {
    const r = cv.getBoundingClientRect(), k = window.devicePixelRatio || 1, w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cv.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, r.width, r.height); c.font = '11px ' + css('--font-body'); return [c, r.width, r.height];
  }
  const ix = s => Math.max(0, Math.min(N - 1, Math.round(s / 2)));
  const voies = s => [R.imin[ix(s)], R.imax[ix(s)]];
  function feu(I, t) { const c = I.cycle, v = I.vert * c, u = ((t + I.decal) % c + c) % c; return u < v ? 'vert' : u < v + 3 ? 'orange' : 'rouge'; }
  const DUR = ['vitesse', 'feu', 'stop', 'cede', 'voie', 'devant', 'distance', 'insertion'];
  const NOM_DUR = { vitesse: ['Vitesse permise', 'limite, virage'], feu: ['Feu', 'ligne d\'arrêt'], stop: ['Stop', 'marquer l\'arrêt'], cede: ['Céder', 'croisement, piéton'],
    voie: ['Voie', 'fin de voie, tournant'], devant: ['Devant', 'pouvoir s\'arrêter (RSS)'], distance: ['Distance', 'R157 / Code de la route'], insertion: ['Insertion', 'celui qu\'on coupe'] };
  const MOL = [['progres', 'Progrès'], ['energie', 'Énergie'], ['confort', 'Confort'], ['gene', 'Gêne causée'], ['connaissance', 'Connaissance']];

  let mode = 'partage', J = D[mode], t = 0, lecture = false, vitesse = 4;
  const n = () => J.t.length;

  // ---------------------------------------------------------------- la route vue de dessus, autour de la voiture
  function dessus(cv) {
    const [c, W, H] = prepare(cv), s0 = J.s[t], AR = 35, AV = 145, px = W / (AR + AV), Sc = J.scene[t], T0 = J.t[t];
    const X = s => (s - (s0 - AR)) * px, ym = Math.min((H - 60) / (3 * LV + 2), 16), base = (H + 18) / 2 + LV * ym, Y = y => base - y * ym;   // l'échelle latérale est dilatée : 3 voies remplissent la hauteur
    // le bas-côté, puis la chaussée par tronçons de 2 m, là où les voies existent
    c.fillStyle = '#7d8f6a'; c.fillRect(0, 0, W, H);
    for (let s = Math.floor((s0 - AR) / 2) * 2; s < s0 + AV; s += 2) {
      if (s < 0 || s > R.n) continue; const [lo, hi] = voies(s);
      c.fillStyle = '#4a4d52'; c.fillRect(X(s), Y(hi * LV + LV / 2), 2 * px + .6, (hi - lo + 1) * LV * ym);
      c.fillStyle = '#d8d8d0'; c.fillRect(X(s), Y(hi * LV + LV / 2) - 1, 2 * px + .6, 1.4); c.fillRect(X(s), Y(lo * LV - LV / 2), 2 * px + .6, 1.4);
      if (Math.floor(s / 6) % 2 === 0) for (let k = lo; k < hi; k++) c.fillRect(X(s), Y(k * LV + LV / 2) - .5, 2 * px, 1);
    }
    // passages piétons, intersections (ligne d'arrêt, feu, voitures qui croisent)
    for (const p of R.passages) if (p > s0 - AR && p < s0 + AV) { const [lo, hi] = voies(p); c.fillStyle = '#e8e8e0'; for (let y = lo * LV - LV / 2 + .3; y < hi * LV + LV / 2 - .3; y += .9) c.fillRect(X(p - 2), Y(y + .5), 4 * px, Math.max(1, .45 * ym)); }
    for (const I of R.inters) {
      if (I.s < s0 - AR - 10 || I.s > s0 + AV + 10) continue;
      const [lo, hi] = voies(I.s - 4), yb = Y(lo * LV - LV / 2), yh = Y(hi * LV + LV / 2);
      c.fillStyle = '#4a4d52'; c.fillRect(X(I.s - 3.5), 0, 7 * px, H);   // la route qui croise
      const col = I.type === 'feu' ? { vert: '#2e9d57', orange: '#e0a030', rouge: '#d23b3b' }[feu(I, T0)] : I.type === 'stop' ? '#d23b3b' : I.type === 'cedez' ? '#e8e8e0' : null;
      if (col) { c.fillStyle = col; c.fillRect(X(I.s - 3) - 1.5, yh, 3, yb - yh); }
      if (I.type === 'feu' || I.type === 'stop') { c.fillStyle = col; c.beginPath(); c.arc(X(I.s - 3), yh - 8, 5, 0, 7); c.fill(); }
      if (I.type === 'stop') { c.fillStyle = '#fff'; c.font = 'bold 9px ' + css('--font-body'); c.textAlign = 'center'; c.fillText('STOP', X(I.s - 3), yh - 15); c.font = '11px ' + css('--font-body'); }
      if (I.voie_tourne !== undefined && I.voie_tourne !== null) { c.fillStyle = '#e8e8e0'; c.textAlign = 'center'; c.fillText(I.tourne > 0 ? '↰' : '↱', X(I.s - 14), Y(I.voie_tourne * LV) + 4); }
      if (I.tc) for (let j = 0; j < I.tc.length; j++) {
        const d = (T0 - I.tc[j]) * I.vc[j]; if (Math.abs(d) > 40) continue;
        c.fillStyle = '#b9bcc4'; c.fillRect(X(I.s) - .9 * px, Y(LV * (lo + hi) / 2 + d) - 2.25 * ym, 1.8 * px, 4.5 * ym);
      }
    }
    // piétons qui traversent
    for (const [ip, p] of Sc.p) { const cp = R.passages[ip], [lo, hi] = voies(cp); c.fillStyle = '#e07b2c'; c.beginPath(); c.arc(X(cp), Y(lo * LV - LV / 2 + p * (hi - lo + 1) * LV), 3.5, 0, 7); c.fill(); }
    // les usagers ; la voiture ; ses positions prévues sur l'horizon
    const veh = (s, y, L, l, col, contour) => { l *= .55; c.fillStyle = col; c.fillRect(X(s - L), Y(y + l / 2), L * px, l * ym); if (contour) { c.strokeStyle = contour; c.lineWidth = 1.5; c.strokeRect(X(s - L), Y(y + l / 2), L * px, l * ym); } };   // largeur réduite : l'échelle latérale est dilatée
    const clign = (s, L, y, vers) => { if (vers === null || vers === -1 || vers === undefined) return; const haut = vers * LV > y; c.fillStyle = '#f2b01e';
      for (const sx of [s - .3, s - L + .3]) { c.beginPath(); c.arc(X(sx), Y(y + (haut ? .9 : -.9)), 2.6, 0, 7); c.fill(); } };
    for (const [, ty, s, y, v, cl, arret] of Sc.u) {
      veh(s, y, LONG[ty], LARG[ty], arret ? css('--warn-soft') : ty === 1 ? '#8f939b' : ty === 2 ? '#c9a0dc' : '#c8cad0', arret ? css('--warn') : null); clign(s, LONG[ty], y, cl);
    }
    if (Sc.V) { let s = s0; c.fillStyle = J.statut[t] === 'garanti' ? css('--good') : css('--warn'); Sc.V.forEach((v, k) => { s += v * DT; if (k % 2) { c.beginPath(); c.arc(X(s), Y(Sc.y), 2, 0, 7); c.fill(); } }); }
    veh(s0, Sc.y, 4.5, 1.8, J.qui[t] === 'systeme' ? css('--good') : css('--series-1'), '#fff'); clign(s0, 4.5, Sc.y, Sc.clign);
    // légende du haut
    c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(0, 0, W, 18); c.fillStyle = '#fff'; c.textAlign = 'left';
    const vl = R.vlim[ix(s0)] * 3.6;
    c.fillText(`${fmt(J.v[t] * 3.6)} km/h (limite ${fmt(vl)}) · voie ${J.k[t] + 1}${J.cible[t] !== null ? ' → ' + (J.cible[t] + 1) : ''} · ${J.qui[t] === 'systeme' ? 'le système conduit' : 'le conducteur conduit'}${J.manoeuvre[t] ? ' · ' + J.manoeuvre[t] : ''}`, 6, 13);
    c.textAlign = 'right'; c.fillText(`t = ${fmt(J.t[t], 1)} s · ${fmt(s0)} m`, W - 6, 13);
  }


  // ---------------------------------------------------------------- la vue du conducteur, dans sa voie
  const lerp = (a, s) => { const i = Math.max(0, Math.min(N - 1.001, s / 2)), j = Math.floor(i), f = i - j; return a[j] * (1 - f) + a[Math.min(j + 1, N - 1)] * f; };
  const pt = s => [lerp(R.x, s), lerp(R.y, s), Z ? lerp(Z, s) : 0], cap = s => lerp(R.cap, s);
  function volant(cv) {
    const [c, W, H] = prepare(cv), s0 = J.s[t], Sc = J.scene[t], T0 = J.t[t], [cx0, cy0, cz0] = pt(s0), a0 = cap(s0), CAMH = 1.25, F = W * .9, hz = H * .42;
    const pente = Z ? (lerp(Z, s0 + 4) - lerp(Z, s0 - 4)) / 8 : 0, p = Math.atan(pente);
    const cam = [cx0 + Math.sin(a0) * -Sc.y, cy0 - Math.cos(a0) * -Sc.y, cz0 + CAMH];   // l'œil du conducteur, à sa place latérale
    const proj = (x, y, z) => {
      const dx = x - cam[0], dy = y - cam[1], dz = z - cam[2], f = dx * Math.cos(a0) + dy * Math.sin(a0), r = dx * Math.sin(a0) - dy * Math.cos(a0);
      const f2 = f * Math.cos(p) + dz * Math.sin(p), u2 = dz * Math.cos(p) - f * Math.sin(p);
      return f2 < .5 ? null : [W / 2 + F * r / f2, hz - F * u2 / f2, f2];
    };
    const P = (s, y, h = 0) => { const [x, yy, z] = pt(s), a = cap(s); return proj(x - Math.sin(a) * y, yy + Math.cos(a) * y, z + h); };   // y : latéral, > 0 à gauche
    const quad = (A, B, C2, D2, col) => { if (!A || !B || !C2 || !D2) return; c.fillStyle = col; c.beginPath(); c.moveTo(A[0], A[1]); c.lineTo(B[0], B[1]); c.lineTo(C2[0], C2[1]); c.lineTo(D2[0], D2[1]); c.fill(); };
    let g = c.createLinearGradient(0, 0, 0, hz); g.addColorStop(0, '#5b86b8'); g.addColorStop(1, '#b9cde0'); c.fillStyle = g; c.fillRect(0, 0, W, hz + 2);
    g = c.createLinearGradient(0, hz, 0, H); g.addColorStop(0, '#7d8f6a'); g.addColorStop(1, '#4d6140'); c.fillStyle = g; c.fillRect(0, hz, W, H - hz);
    // la chaussée, de loin vers près, avec ses voies là où elles existent
    const pas = []; for (let d = 280; d > -2; d -= d > 80 ? 4 : 2) pas.push(s0 + d);
    for (let k = 0; k < pas.length - 1; k++) {
      const s1 = pas[k], s2 = pas[k + 1]; if (s1 > R.n || s2 < 0) continue; const [lo, hi] = voies(s2), yb = lo * LV - LV / 2, yh = hi * LV + LV / 2;
      quad(P(s1, yb - 1.2), P(s1, yh + 1.2), P(s2, yh + 1.2), P(s2, yb - 1.2), Math.floor(s1 / 8) % 2 ? '#8a8f6e' : '#828866');
      quad(P(s1, yb), P(s1, yh), P(s2, yh), P(s2, yb), Math.floor(s1 / 8) % 2 ? '#4a4d52' : '#46494e');
      for (const o of [yb + .2, yh - .2]) quad(P(s1, o - .1), P(s1, o + .1), P(s2, o + .1), P(s2, o - .1), '#d8d8d0');
      if (Math.floor(s2 / 6) % 2 === 0) for (let v = lo; v < hi; v++) { const o = v * LV + LV / 2; quad(P(s1, o - .07), P(s1, o + .07), P(s2, o + .07), P(s2, o - .07), '#e8e8e0'); }
    }
    const objets = [];
    // les intersections : la route qui croise, la ligne d'arrêt, le feu ou le panneau, la flèche de la voie du tournant
    for (const I of R.inters) { const d = I.s - s0; if (d > -8 && d < 260) objets.push([d + 4, () => {
      const [lo, hi] = voies(I.s - 5), yb = lo * LV - LV / 2, yh = hi * LV + LV / 2, ls = I.s - 3;
      quad(P(I.s - 3.5, yb - 40), P(I.s - 3.5, yh + 40), P(I.s + 3.5, yh + 40), P(I.s + 3.5, yb - 40), '#4b4e54');
      if (I.type === 'cedez') for (let y = yb; y < yh; y += .9) quad(P(ls - .3, y), P(ls - .3, y + .5), P(ls + .2, y + .5), P(ls + .2, y), '#f0f0ea');
      else if (I.type !== 'priorite') quad(P(ls - .3, yb), P(ls - .3, yh), P(ls + .2, yh), P(ls + .2, yb), '#f0f0ea');
      if (I.voie_tourne !== undefined && I.voie_tourne !== null) { const a = P(ls - 12, I.voie_tourne * LV); if (a) { c.fillStyle = '#f0f0ea'; c.font = `bold ${Math.max(8, 900 / a[2])}px sans-serif`; c.textAlign = 'center'; c.fillText(I.tourne > 0 ? '↰' : '↱', a[0], a[1]); } }
      if (I.tc) for (let j = 0; j < I.tc.length; j++) { const dd = (T0 - I.tc[j]) * I.vc[j]; if (Math.abs(dd) > 45) continue; boite(I.s, (yb + yh) / 2 + dd, 1.8, 4.5, 1.45, ['#b23a48', '#e9c46a', '#5c677d', '#2a9d8f'][j % 4], true); }
      if (I.type === 'priorite') return;
      const bas = P(ls - 1, yb - 1.2), haut = P(ls - 1, yb - 1.2, 3.2); if (!bas || !haut) return;
      c.strokeStyle = '#2a2a2a'; c.lineWidth = Math.max(1, 60 / bas[2]); c.beginPath(); c.moveTo(bas[0], bas[1]); c.lineTo(haut[0], haut[1]); c.stroke();
      const r = Math.max(2, 220 / haut[2]);
      if (I.type === 'feu') { const e = feu(I, T0); c.fillStyle = '#1d1d1d'; c.fillRect(haut[0] - r * 1.1, haut[1] - r * 3.4, r * 2.2, r * 3.6);
        ['rouge', 'orange', 'vert'].forEach((k, i) => { c.fillStyle = e === k ? { rouge: '#ff3b30', orange: '#ffb000', vert: '#34d058' }[k] : '#3a3a3a'; c.beginPath(); c.arc(haut[0], haut[1] - r * (2.8 - i * 1.1), r * .45, 0, 7); c.fill(); }); }
      else if (I.type === 'cedez') { const q = r * 1.5; c.beginPath(); c.moveTo(haut[0] - q, haut[1] - r * 2.3); c.lineTo(haut[0] + q, haut[1] - r * 2.3); c.lineTo(haut[0], haut[1] + r * .2); c.closePath(); c.fillStyle = '#fff'; c.fill(); c.strokeStyle = '#c8102e'; c.lineWidth = Math.max(1, r * .45); c.stroke(); }
      else { c.fillStyle = '#c8102e'; c.beginPath(); for (let k = 0; k < 8; k++) { const q = Math.PI / 8 + k * Math.PI / 4; c.lineTo(haut[0] + r * 1.3 * Math.cos(q), haut[1] - r * 1.2 + r * 1.3 * Math.sin(q)); } c.fill();
        if (r > 6) { c.fillStyle = '#fff'; c.font = `bold ${Math.round(r * .7)}px sans-serif`; c.textAlign = 'center'; c.fillText('STOP', haut[0], haut[1] - r * 1.2 + r * .25); } }
    }]); }
    // passages piétons et piétons qui traversent
    for (const cp of R.passages) { const d = cp - s0; if (d > -4 && d < 220) objets.push([d + 2.5, () => { const [lo, hi] = voies(cp); for (let y = lo * LV - LV / 2 + .2; y < hi * LV + LV / 2 - .3; y += 1.1) quad(P(cp - 2, y), P(cp - 2, y + .55), P(cp + 2, y + .55), P(cp + 2, y), '#e9e9e2'); }]); }
    for (const [ip, q] of Sc.p) { const cp = R.passages[ip], d = cp - s0; if (d < -2 || d > 160) continue; const [lo, hi] = voies(cp), y = lo * LV - LV / 2 + q * (hi - lo + 1) * LV;
      objets.push([d + .5, () => { const pied = P(cp, y), tete = P(cp, y, 1.7); if (!pied || !tete) return; const h = pied[1] - tete[1], w = Math.max(1.5, h * .22);
        c.fillStyle = '#d9480f'; c.fillRect(pied[0] - w / 2, tete[1] + h * .18, w, h * .5); c.fillStyle = '#333'; c.fillRect(pied[0] - w / 2, tete[1] + h * .66, w * .4, h * .34); c.fillRect(pied[0] + w * .1, tete[1] + h * .66, w * .4, h * .34);
        c.fillStyle = '#f1c27d'; c.beginPath(); c.arc(pied[0], tete[1] + h * .09, Math.max(1, h * .09), 0, 7); c.fill(); }]); }
    for (const [sp, v] of PANNEAUX) { const d = sp - s0; if (d > 2 && d < 220) objets.push([d, () => {
      const [lo] = voies(sp), b = P(sp, lo * LV - LV / 2 - 1.5), h = P(sp, lo * LV - LV / 2 - 1.5, 2.4); if (!b || !h) return; const r = Math.max(2, 260 / h[2]);
      c.strokeStyle = '#555'; c.lineWidth = Math.max(1, 40 / b[2]); c.beginPath(); c.moveTo(b[0], b[1]); c.lineTo(h[0], h[1]); c.stroke();
      c.fillStyle = '#fff'; c.beginPath(); c.arc(h[0], h[1] - r, r, 0, 7); c.fill(); c.strokeStyle = '#d0021b'; c.lineWidth = r * .22; c.stroke();
      if (r > 5) { c.fillStyle = '#111'; c.font = `bold ${Math.round(r * .85)}px sans-serif`; c.textAlign = 'center'; c.fillText(String(v), h[0], h[1] - r + r * .3); } }]); }
    // une boîte : l'arrière d'un usager (ou le flanc d'une voiture qui croise), avec feux stop et clignotant
    function boite(s, y, l, L, ht, col, flanc, freine, cl) {
      const w0 = flanc ? L : l, A = P(s, y - w0 / 2), B = P(s, y + w0 / 2), Hh = P(s, y, ht); if (!A || !B || !Hh) return;
      const x0 = Math.min(A[0], B[0]), w = Math.abs(A[0] - B[0]), yb = (A[1] + B[1]) / 2, h = yb - Hh[1];
      c.fillStyle = 'rgba(0,0,0,.33)'; c.fillRect(x0 - w * .05, yb - h * .08, w * 1.1, h * .16);
      c.fillStyle = col; c.fillRect(x0, yb - h, w, h); c.fillStyle = 'rgba(20,30,45,.65)'; c.fillRect(x0 + w * .12, yb - h * .92, w * .76, h * (ht > 2 ? .2 : .32));
      if (flanc) return;
      c.fillStyle = freine ? '#ff2a2a' : '#8a1c1c'; c.fillRect(x0 + w * .04, yb - h * .45, w * .16, h * .13); c.fillRect(x0 + w * .8, yb - h * .45, w * .16, h * .13);
      if (cl !== null && cl !== -1 && cl !== undefined && Math.floor(T0 * 2) % 2 === 0) { c.fillStyle = '#ffb000'; const gauche = cl * LV > y; c.fillRect(gauche ? x0 - w * .02 : x0 + w * .86, yb - h * .6, w * .16, h * .14); }
    }
    const prec = {}; if (t > 0) for (const q of J.scene[t - 1].u) prec[q[0]] = q[4];
    for (const [id, ty, s, y, v, cl, arret] of Sc.u) { const d = s - s0 - LONG[ty]; if (d < .3 || d > 200) continue;   // seuls ceux de devant : l'arrière de leur caisse
      objets.push([d, () => boite(s - LONG[ty], y, LARG[ty], LONG[ty], [1.45, 3.2, 1.7][ty], arret ? '#d9a03b' : ty === 1 ? '#8f939b' : ty === 2 ? '#7a4f9a' : ['#3d5a80', '#6c757d', '#9d0208', '#e9ecef', '#264653'][id % 5], false, arret || (id in prec && v < prec[id] - .25), cl)]); }
    objets.sort((A, B) => B[0] - A[0]).forEach(([, f]) => f());
    // les rétroviseurs : intérieur (en haut), gauche et droit (au-dessus du tableau de bord) ; l'image est inversée, comme dans
    // un miroir. Un triangle ambre dans un rétroviseur latéral : quelqu'un dans l'angle mort, sur la voie de ce côté.
    const W3d = (s, y, h) => { const [x, yy, z] = pt(s), a = cap(s); return [x - Math.sin(a) * y, yy + Math.cos(a) * y, z + h]; };
    const eye = s0 - 2;
    function retro(rx, ry, rw, rh, lat, yaw, champ, cote) {
      const ab = a0 + Math.PI + yaw, cm = W3d(eye, Sc.y + lat, 1.2), F2 = rw / (2 * Math.tan(champ / 2)), hz2 = rh * .3;
      const pr = (s, y, h) => { const [x, yy, z] = W3d(s, y, h), dx = x - cm[0], dy = yy - cm[1], dz = z - cm[2], f = dx * Math.cos(ab) + dy * Math.sin(ab), r = dx * Math.sin(ab) - dy * Math.cos(ab); return f < .5 ? null : [rw / 2 + F2 * r / f, hz2 - F2 * dz / f, f]; };
      const q4 = (A, B, C2, D2, col) => { if (!A || !B || !C2 || !D2) return; c.fillStyle = col; c.beginPath(); c.moveTo(A[0], A[1]); c.lineTo(B[0], B[1]); c.lineTo(C2[0], C2[1]); c.lineTo(D2[0], D2[1]); c.fill(); };
      c.save(); c.beginPath(); c.roundRect(rx - 3, ry - 3, rw + 6, rh + 6, 8); c.fillStyle = '#16181b'; c.fill();
      c.beginPath(); c.roundRect(rx, ry, rw, rh, 6); c.clip(); c.translate(rx + rw, ry); c.scale(-1, 1);   // le miroir
      c.fillStyle = '#9fb9d4'; c.fillRect(0, 0, rw, hz2 + 1); c.fillStyle = '#6d7f5c'; c.fillRect(0, hz2, rw, rh - hz2);
      for (let d = 90; d > 0; d -= d > 30 ? 4 : 2) {
        const s1 = eye - d, s2 = eye - d + (d > 30 ? 4 : 2); if (s1 < 0) continue; const [lo, hi] = voies(s1), yb = lo * LV - LV / 2, yh = hi * LV + LV / 2;
        q4(pr(s1, yb, 0), pr(s1, yh, 0), pr(s2, yh, 0), pr(s2, yb, 0), '#4a4d52');
        if (Math.floor(s1 / 6) % 2 === 0) for (let v = lo; v < hi; v++) { const o = v * LV + LV / 2; q4(pr(s1, o - .08, 0), pr(s1, o + .08, 0), pr(s2, o + .08, 0), pr(s2, o - .08, 0), '#e8e8e0'); }
      }
      // les usagers derrière : leur face avant, phares ; leur clignotant
      Sc.u.filter(q => q[2] < eye - .5 && eye - q[2] < 90).sort((A, B) => A[2] - B[2]).forEach(([id, ty, sv, y, v, cl, arret]) => {
        const l = LARGEUR4[ty], ht = [1.45, 3.2, 1.7][ty], A = pr(sv, y + l / 2, 0), B = pr(sv, y - l / 2, 0), Hh = pr(sv, y, ht); if (!A || !B || !Hh) return;
        const x0 = Math.min(A[0], B[0]), w = Math.abs(A[0] - B[0]), yb = (A[1] + B[1]) / 2, h = yb - Hh[1];
        c.fillStyle = arret ? '#d9a03b' : ty === 1 ? '#8f939b' : ty === 2 ? '#7a4f9a' : ['#3d5a80', '#6c757d', '#9d0208', '#e9ecef', '#264653'][id % 5]; c.fillRect(x0, yb - h, w, h);
        c.fillStyle = 'rgba(20,30,45,.7)'; c.fillRect(x0 + w * .12, yb - h * .9, w * .76, h * .35);
        c.fillStyle = '#fff6c8'; c.fillRect(x0 + w * .05, yb - h * .4, w * .18, h * .12); c.fillRect(x0 + w * .77, yb - h * .4, w * .18, h * .12);
        if (cl !== -1 && Math.floor(T0 * 2) % 2 === 0) { c.fillStyle = '#ffb000'; const g = cl * LV > y; c.fillRect(g ? x0 + w * .82 : x0, yb - h * .55, w * .18, h * .15); }   // (l'image est retournée)
      });
      c.restore();
      if (cote) {   // l'angle mort : sur la voie de ce côté, de 15 m derrière à notre hauteur
        const kv = J.k[t] + cote, mort = Sc.u.some(q => Math.abs(q[3] - kv * LV) < 1.2 && q[2] > eye - 15 && q[2] - [4.5, 12, 1.8][q[1]] < s0);
        if (mort) { c.fillStyle = '#ffb000'; const xa = cote > 0 ? rx + 12 : rx + rw - 12; c.beginPath(); c.moveTo(xa, ry + 4); c.lineTo(xa - 8, ry + 18); c.lineTo(xa + 8, ry + 18); c.fill(); }
      }
    }
    const rwC = Math.min(W * .3, 260), rwL = Math.min(W * .19, 170), rhL = Math.min(H * .16, 72);
    retro((W - rwC) / 2, 8, rwC, Math.min(H * .13, 58), 0, 0, 1.2, 0);
    retro(10, H - 72 - rhL, rwL, rhL, .95, -.3, 1, 1);
    retro(W - 10 - rwL, H - 72 - rhL, rwL, rhL, -.95, .3, 1, -1);
    // le tableau de bord
    const v = J.v[t] * 3.6, cons = Sc.V ? Math.max(Sc.V[Math.min(3, Sc.V.length - 1)], 0) * 3.6 : null;
    c.fillStyle = 'rgba(15,17,20,.82)'; c.fillRect(0, H - 64, W, 64);
    c.textAlign = 'left'; c.fillStyle = '#fff'; c.font = `bold 30px ${css('--font-body')}`; c.fillText(fmt(v), 18, H - 22);
    c.font = `12px ${css('--font-body')}`; c.fillStyle = '#aab'; c.fillText(`km/h · limite ${Math.round(R.vlim[ix(s0)] * 3.6)} · voie ${J.k[t] + 1}`, 18, H - 8);
    const man = J.manoeuvre[t] || '', vers = /gauche/.test(man) ? '⇦ ' : /droite/.test(man) ? '⇨ ' : '';
    if (mode === 'partage' && cons !== null) {
      const sys = J.qui[t] === 'systeme', x0 = W * .34;
      c.fillStyle = sys ? '#34d058' : '#8a8f98'; c.font = `bold 24px ${css('--font-body')}`; c.fillText(`${vers}${fmt(cons)}`, x0, H - 24);
      c.font = `12px ${css('--font-body')}`; c.fillStyle = '#aab'; c.fillText(`conseil dans 2 s, km/h${man && man !== 'reste' ? ' · ' + man : ''}`, x0, H - 8);
      const dem = (J.demandes || []).some(dm => dm.i >= t - 2 && dm.i <= t);
      c.textAlign = 'right'; c.font = `bold 13px ${css('--font-body')}`;
      if (dem) { c.fillStyle = '#ffb000'; c.fillText('⚠ Reprenez la main', W - 14, H - 40); }
      c.fillStyle = sys ? '#34d058' : '#e6e6e6'; c.fillText(sys ? 'Le système conduit' : 'Le conducteur conduit', W - 14, H - 22);
      c.font = `12px ${css('--font-body')}`; c.fillStyle = '#aab'; c.fillText(J.statut[t] === 'garanti' ? 'plan garanti' : J.statut[t].startsWith('repli') ? 'plan non garanti (repli)' : J.statut[t] === 'intenable' ? 'aucun plan sûr' : J.statut[t], W - 14, H - 7);
    } else { c.textAlign = 'right'; c.fillStyle = '#e6e6e6'; c.font = `bold 13px ${css('--font-body')}`; c.fillText('Le conducteur seul', W - 14, H - 22); }
    // les voyants : clignotants (verts, ils battent), changement de voie en cours, plan garanti
    const cg = Sc.clign !== null && Sc.clign !== undefined && Sc.clign !== -1 ? (Sc.clign * LV > Sc.y ? 'g' : 'd') : null, bat = Math.floor(T0 * 2) % 2 === 0, xc = W * .62;
    const fleche = (x, sens, allume) => { c.fillStyle = allume ? '#34d058' : '#3a3f45'; c.beginPath(); c.moveTo(x + sens * 11, H - 40); c.lineTo(x, H - 50); c.lineTo(x, H - 44); c.lineTo(x - sens * 9, H - 44); c.lineTo(x - sens * 9, H - 36); c.lineTo(x, H - 36); c.lineTo(x, H - 30); c.closePath(); c.fill(); };
    fleche(xc - 22, -1, cg === 'g' && bat); fleche(xc + 22, 1, cg === 'd' && bat);
    c.font = `11px ${css('--font-body')}`; c.textAlign = 'center'; c.fillStyle = J.cible[t] !== null ? '#ffb000' : '#5b6168';
    c.fillText(J.cible[t] !== null ? `changement → voie ${J.cible[t] + 1}` : cg ? (/attend/.test(man) ? 'attend une place' : 'clignote') : '', xc, H - 14);
    if (J.viol[t].length) { c.textAlign = 'center'; c.fillStyle = '#ff3b30'; c.font = `bold 13px ${css('--font-body')}`; c.fillText('hors sûreté : ' + J.viol[t].join(', '), W / 2, 22); }
  }

  // ---------------------------------------------------------------- les agents contraintes et les criticités molles
  function agents(cv) {
    const [c, W, H] = prepare(cv), jx = J.jeux[t] || {}, C = J.crit[t], g = 132, d = 44, lignes = DUR.length + MOL.length + 1.3, h = (H - 8) / lignes;
    const crit = k => k in jx ? Math.max(0, Math.min(1, 1 - jx[k] / ECH[k])) : null, cs = DUR.map(crit), max = Math.max(...cs.filter(x => x !== null), 0);
    const barre = (i, nom, port, x, chaud) => {
      const y = 4 + i * h; c.fillStyle = css('--fg'); c.textAlign = 'left'; c.fillText(nom, 4, y + h / 2 + 1); if (port) { c.fillStyle = css('--muted'); c.fillText(port, 4, y + h / 2 + 12); }
      c.fillStyle = css('--line'); c.fillRect(g, y + h * .22, W - g - d, h * .45);
      if (x === null) { c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText('absent', W - 4, y + h / 2 + 4); return; }
      c.fillStyle = chaud ? css('--warn') : css('--series-1'); c.fillRect(g, y + h * .22, (W - g - d) * x, h * .45);
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(fmt(x, 2), W - 4, y + h / 2 + 4);
    };
    if (mode === 'conducteur') { c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('Conducteur seul : le système ne planifie pas.', 4, 16); return; }
    DUR.forEach((k, i) => barre(i, NOM_DUR[k][0], NOM_DUR[k][1], cs[i], cs[i] !== null && cs[i] === max && max > .05));
    const y = 4 + DUR.length * h + h * .35; c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(4, y); c.lineTo(W - 4, y); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('Molles : des coûts, jamais contre la sûreté', 4, y + 13);
    MOL.forEach(([k, nom], i) => barre(DUR.length + 1.3 + i, nom, '', k in C ? C[k] : null, false));
  }

  // ---------------------------------------------------------------- le trajet entier
  let geo = null;
  function trajet(cv) {
    const [c, W, H] = prepare(cv), A = D.conducteur, B = D.partage, smax = R.n;
    const g = 34, hv = H - 70, X = s => g + (W - g - 6) * s / smax, vmax = 20, Yv = v => 6 + hv * (1 - v / vmax);
    geo = { X, smax, g, W };
    c.fillStyle = css('--contra-soft'); c.beginPath(); c.moveTo(X(0), Yv(vmax));
    for (let i = 0; i < N; i += 2) c.lineTo(X(2 * i), Yv(Math.min(R.vlim[i], vmax))); c.lineTo(X(smax), Yv(vmax)); c.fill();
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (const v of [0, 30, 50, 70]) { const y = Yv(v / 3.6); c.beginPath(); c.moveTo(g, y); c.lineTo(W - 6, y); c.stroke(); c.fillText(v, g - 4, y + 4); }
    const ligne = (Q, col, w) => { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); Q.s.forEach((s, i) => i ? c.lineTo(X(s), Yv(Q.v[i])) : c.moveTo(X(s), Yv(Q.v[i]))); c.stroke(); c.lineWidth = 1; };
    ligne(A, '#9aa0a6', 1.2); ligne(B, css('--series-1'), 1.6);
    // la voie occupée (partage), qui conduit, les demandes, les pas hors sûreté
    const yk = hv + 12, yq = hv + 40;
    B.s.forEach((s, i) => { if (i) { const x0 = X(B.s[i - 1]), x1 = X(s); c.fillStyle = css('--series-1'); c.fillRect(x0, yk + 18 - 6 * (B.k[i] + 1), Math.max(x1 - x0, .7), 4);
      c.fillStyle = B.qui[i] === 'systeme' ? css('--good') : css('--line'); c.fillRect(x0, yq, Math.max(x1 - x0, .7), 6); } });
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText('voie', g - 4, yk + 12); c.fillText('qui', g - 4, yq + 7);
    for (const dm of B.demandes || []) { const x = X(B.s[dm.i]); c.fillStyle = css('--warn'); c.beginPath(); c.moveTo(x, yq - 2); c.lineTo(x - 4, yq - 9); c.lineTo(x + 4, yq - 9); c.fill(); }
    for (const [Q, y0] of [[A, hv + 54], [B, hv + 60]]) Q.viol.forEach((v, i) => { if (v.some(x => x !== 'coupé')) { c.fillStyle = css('--contra'); c.fillRect(X(Q.s[i]) - .5, y0, 1.5, 5); } });
    c.fillStyle = css('--muted'); c.fillText('hors sûreté', g - 4, hv + 62);
    const x = X(J.s[t]); c.strokeStyle = css('--fg'); c.beginPath(); c.moveTo(x, 4); c.lineTo(x, H - 4); c.stroke();
  }

  function texte() {
    const B = bilan(J), jx = J.jeux[t] || {}, serres = Object.entries(jx).filter(([, v]) => v < .5).map(([k]) => NOM_DUR[k] ? NOM_DUR[k][0].toLowerCase() : k);
    $('e4-etat').textContent = `${mode === 'partage' ? 'Partagé' : 'Conducteur seul'} — ${J.qui[t] === 'systeme' ? 'le système conduit' : 'le conducteur conduit'}`
      + (mode === 'partage' ? `, plan ${J.statut[t]}, γ ${fmt(J.gamma[t], 2)}, autres usagers γ ${fmt(J.gamma_autres[t], 2)}` : '')
      + (serres.length ? `. Serrés : ${serres.join(', ')}.` : '.')
      + (J.viol[t].length ? ` Ce pas : ${J.viol[t].join(', ')}.` : '')
      + ` Sur le trajet : ${B.hors_surete} pas hors sûreté (${B.hors_surete_systeme} quand le système conduisait), ${B.changements} changements de voie, ${veh === 've' ? fmt(B.kwh100, 1) + ' kWh/100 km' : fmt(B.l100, 2) + ' L/100 km'}.`
      + (source === 'direct' ? ` En direct : route ${D.graine}, voiture ${veh === 've' ? 'électrique' : 'à essence'}, trajet partagé n° ${Direct4.trajets()} de ces agents (${Direct4.agents()[0]} agents « voiture », ${Direct4.agents()[1]} agents « autres »)${J.essais && J.essais[t] ? ` ; à ce pas, ${J.essais[t].n} plans essayés, ${J.essais[t].garantis} garantis` : ''}.${Direct4.fini() ? '' : ' Le trajet partagé se calcule pendant la lecture.'}${Direct4.conducteurFini() ? '' : ` Le conducteur seul se calcule en fond (${fmt(D.conducteur.s.at(-1) || 0)} m sur ${fmt(R.n)}).`}` : '');
  }
  function tout() { if (!n()) return; t = Math.max(0, Math.min(t, n() - 1)); $('curseur4').max = n() - 1; volant($('c4-volant')); dessus($('c4-dessus')); agents($('c4-agents')); trajet($('c4-trajet')); texte(); $('curseur4').value = t; }

  // ---------------------------------------------------------------- commandes
  const groupe = (id, f) => $(id).querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
    $(id).querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); f(b.dataset.v);
  }));
  groupe('g4-mode', v => { const s = J.s[t]; mode = v; J = D[v]; t = Math.max(0, J.s.findIndex(x => x >= s)); $('curseur4').max = n() - 1; tout(); });
  groupe('g4-vit', v => { vitesse = +v; });
  // la source et la voiture ; en direct, une route neuve, sa longueur, et oublier ce que les agents ont appris
  const directSeul = () => document.querySelectorAll('.direct4-seul').forEach(e => e.hidden = source !== 'direct');
  const km = () => { const k = Math.max(1, Math.min(30, Math.round(+$('n4-km').value) || 3)); $('n4-km').value = k; return k; };
  function recharge() {
    if (source === 'direct') { if (!Direct4.etat() || Direct4.vehicule() !== veh || Direct4.etat().D.direct !== true) Direct4.nouvelle(graine, km(), veh); charge(Direct4.etat().D); if (!D.partage.t.length) Direct4.avance(); }
    else charge(RECS[veh] || RECS.ve);
    J = D[mode]; t = 0; directSeul(); tout();
  }
  const relance = () => { Direct4.nouvelle(graine, km(), veh); recharge(); };
  if (!Direct4) $('g4-source').hidden = true;
  groupe('g4-source', v => { source = v; recharge(); });
  groupe('g4-veh', v => { veh = v; if (source === 'enregistre' && !RECS[v]) { source = 'direct'; $('g4-source').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x.dataset.v === 'direct')); }
    if (source === 'direct') relance(); else recharge(); });
  $('b4-route').addEventListener('click', () => { graine++; relance(); });
  $('b4-oublie').addEventListener('click', () => { Direct4.oublie(); relance(); });
  $('n4-km').addEventListener('change', () => { if (source === 'direct') relance(); });
  $('curseur4').max = n() - 1; $('curseur4').addEventListener('input', e => { t = +e.target.value; tout(); });
  let dernier = 0, reste = 0;
  function boucle(ts) {
    if (!lecture) return; if (dernier) reste += (ts - dernier) / 1000 * vitesse / DT; dernier = ts;
    const t0 = performance.now(), vivant = () => source === 'direct' && ((mode === 'partage' && !Direct4.fini()) || (mode === 'conducteur' && !Direct4.conducteurFini()));
    while (reste >= 1) {
      // en direct, au bout de ce qui est calculé : un pas de plus, avec un budget de temps par image
      if (t >= n() - 1 && vivant()) { if (mode === 'conducteur' || performance.now() - t0 > 30 || !Direct4.avance()) { reste = 0; break; } }
      reste -= 1; t++;
    }
    if (t >= n() - 1 && !vivant()) { t = n() - 1; lecture = false; $('b4-lecture').textContent = 'Lecture'; }
    tout(); if (lecture) requestAnimationFrame(boucle);
  }
  $('b4-lecture').addEventListener('click', () => { lecture = !lecture; $('b4-lecture').textContent = lecture ? 'Pause' : 'Lecture'; dernier = 0; reste = 0; if (t >= n() - 1 && !(source === 'direct' && (!Direct4.fini() || !Direct4.conducteurFini()))) t = 0; if (lecture) requestAnimationFrame(boucle); });
  $('c4-trajet').addEventListener('click', e => { if (!geo) return; const r = e.target.getBoundingClientRect(), s = (e.clientX - r.left - geo.g) / (geo.W - geo.g - 6) * geo.smax;
    let best = 0; J.s.forEach((x, i) => { if (Math.abs(x - s) < Math.abs(J.s[best] - s)) best = i; }); t = best; tout(); });
  window.addEventListener('resize', tout);
  // en direct, le conducteur seul se calcule en fond, une tranche par image, lecture ou pas
  (function fond() { if (Direct4 && source === 'direct' && !Direct4.conducteurFini()) { Direct4.avanceConducteur(lecture && mode === 'partage' ? 8 : 20); if (!lecture) tout(); } requestAnimationFrame(fond); })();
  new MutationObserver(tout).observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'data-theme'] });
  tout();
})();
