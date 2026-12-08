// La recommandation de vitesse : rejoue un trajet enregistré (VITESSE, écrit par vitesse/page/trace.py), ou le calcule en
// direct dans le navigateur (Direct, direct.js). À gauche, la vue du conducteur ; à droite, ce qu'il faut pour comprendre le modèle.
(() => {
  const RECS = { ve: typeof VITESSE_VE !== 'undefined' ? VITESSE_VE : null, essence: typeof VITESSE_ESSENCE !== 'undefined' ? VITESSE_ESSENCE : null };
  let veh = 've', REC = RECS.ve || RECS.essence; const DT = REC.dt, $ = id => document.getElementById(id);
  let D, R, N, PANNEAUX, source = 'enregistre', graine = 1;
  // l'énergie : en Wh pour l'électrique ; en mL d'essence pour la voiture à essence (32 MJ par litre)
  const qte = wh => veh === 've' ? [wh, 'Wh'] : [wh * 3600 / 32e3, 'mL'];
  const conso100 = B => veh === 've' ? `${fmt(B.kwh100, 1)} kWh/100 km` : `${fmt(B.l100, 2)} L/100 km`;
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const fmt = (x, n = 0) => x.toLocaleString('fr-FR', { maximumFractionDigits: n, minimumFractionDigits: n });
  function prepare(cv) {
    const r = cv.getBoundingClientRect(), k = window.devicePixelRatio || 1, w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cv.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, r.width, r.height); c.font = '11px ' + css('--font-body'); return [c, r.width, r.height];
  }
  // la route, échantillonnée tous les 2 m ; les panneaux de limitation là où la limite change
  function charge(d) { D = d; R = D.route; N = R.x.length; PANNEAUX = []; for (let i = 1; i < N; i++) if (R.vlim[i] !== R.vlim[i - 1]) PANNEAUX.push([2 * i, Math.round(R.vlim[i] * 3.6)]); }
  charge(REC);
  const ix = s => Math.max(0, Math.min(N - 1.001, s / 2));
  const lerp = (a, s) => { const i = ix(s), j = Math.floor(i), f = i - j; return a[j] * (1 - f) + a[Math.min(j + 1, N - 1)] * f; };
  const pt = s => [lerp(R.x, s), lerp(R.y, s), lerp(R.z, s)], cap = s => lerp(R.cap, s), val = (a, s) => a[Math.round(ix(s))];
  function feu(I, t) { const c = I.cycle, v = I.vert * c, u = ((t + I.decal) % c + c) % c; return u < v ? 'vert' : u < v + 3 ? 'orange' : 'rouge'; }

  let J = D.partage, mode = 'partage', t = 0, lecture = false, vitesse = 4;
  const n = () => J.t.length;

  // ---------------------------------------------------------------- la vue du conducteur
  function volant(cv) {
    const [c, W, H] = prepare(cv), s0 = J.s[t], [cx0, cy0, cz0] = pt(s0), a0 = cap(s0), CAMH = 1.25, LAT = -1.75;   // voie de droite
    const pente = (lerp(R.z, s0 + 4) - lerp(R.z, s0 - 4)) / 8, p = Math.atan(pente), F = W * 0.9, hz = H * 0.42;
    const cam = [cx0 + Math.sin(a0) * -LAT, cy0 - Math.cos(a0) * -LAT, cz0 + CAMH];   // dans la voie de droite
    const proj = (x, y, z) => {
      const dx = x - cam[0], dy = y - cam[1], dz = z - cam[2], f = dx * Math.cos(a0) + dy * Math.sin(a0), r = dx * Math.sin(a0) - dy * Math.cos(a0);
      const f2 = f * Math.cos(p) + dz * Math.sin(p), u2 = dz * Math.cos(p) - f * Math.sin(p);
      return f2 < 0.5 ? null : [W / 2 + F * r / f2, hz - F * u2 / f2, f2];
    };
    const bord = (s, o) => { const [x, y, z] = pt(s), a = cap(s); return proj(x + Math.sin(a) * o, y - Math.cos(a) * o, z); };   // o > 0 : à droite
    // ciel et sol
    let g = c.createLinearGradient(0, 0, 0, hz); g.addColorStop(0, '#5b86b8'); g.addColorStop(1, '#b9cde0'); c.fillStyle = g; c.fillRect(0, 0, W, hz + 2);
    g = c.createLinearGradient(0, hz, 0, H); g.addColorStop(0, '#7d8f6a'); g.addColorStop(1, '#4d6140'); c.fillStyle = g; c.fillRect(0, hz, W, H - hz);
    // la route, de loin vers près
    const pas = []; for (let d = 300; d > 0; d -= d > 80 ? 6 : 2) pas.push(s0 + d); pas.push(s0 + 0.6);
    const quad = (A, B, C2, D2, col) => { if (!A || !B || !C2 || !D2) return; c.fillStyle = col; c.beginPath(); c.moveTo(A[0], A[1]); c.lineTo(B[0], B[1]); c.lineTo(C2[0], C2[1]); c.lineTo(D2[0], D2[1]); c.fill(); };
    for (let k = 0; k < pas.length - 1; k++) {
      const s1 = pas[k], s2 = pas[k + 1]; if (s1 > R.n) continue;
      quad(bord(s1, -4.5), bord(s1, 4.5), bord(s2, 4.5), bord(s2, -4.5), Math.floor(s1 / 8) % 2 ? '#8a8f6e' : '#828866');   // bas-côtés
      quad(bord(s1, -3.5), bord(s1, 3.5), bord(s2, 3.5), bord(s2, -3.5), Math.floor(s1 / 8) % 2 ? '#4a4d52' : '#46494e');
      for (const o of [-3.3, 3.3]) quad(bord(s1, o - .12), bord(s1, o + .12), bord(s2, o + .12), bord(s2, o - .12), '#d8d8d0');
      if (Math.floor(s2 / 6) % 2 === 0) quad(bord(s1, -.08), bord(s1, .08), bord(s2, .08), bord(s2, -.08), '#e8e8e0');
    }
    // objets, de loin vers près : intersections (route qui croise, ligne d'arrêt, feu, stop), panneaux, véhicule de devant
    const objets = [];
    for (const I of R.inters) { const d = I.s - s0; if (d > -5 && d < 300) objets.push([d, () => intersection(I)]); }
    for (const [sp, v] of PANNEAUX) { const d = sp - s0; if (d > 2 && d < 250) objets.push([d, () => panneau(sp, v)]); }
    for (const c of R.passages || []) { const d = c - s0; if (d > -4 && d < 250) objets.push([d + 4.5, () => passage(c)]); }
    for (const [c, p, cote] of (J.pietons && J.pietons[t]) || []) { const d = c - s0; if (d > -2 && d < 160) objets.push([d + 2, () => pieton(c + 2, p < 0 ? cote * 4.3 : cote * 4.3 * (1 - 2 * p), p >= 0)]); }
    for (const I of R.inters) if (I.tc && I.s - s0 > -3 && I.s - s0 < 220) objets.push([I.s - s0 + .5, () => croisent(I)]);
    const dv = J.devant[t]; if (dv) objets.push([dv[0] + 2, () => voiture(s0 + dv[0] + 2, t > 0 && J.devant[t - 1] && dv[1] < J.devant[t - 1][1] - .3)]);
    objets.sort((A, B) => B[0] - A[0]).forEach(([, f]) => f());
    function intersection(I) {
      const [x, y, z] = pt(I.s), a = cap(I.s - 10), nx = Math.sin(a), ny = -Math.cos(a), fx = Math.cos(a), fy = Math.sin(a);
      const P = (l, f) => proj(x + nx * l + fx * f, y + ny * l + fy * f, z);
      if (!I.tourne) quad(P(-40, -3.5), P(40, -3.5), P(40, 3.5), P(-40, 3.5), '#4b4e54');
      const st = -3.5;   // la ligne d'arrêt, 3 m avant le centre
      if (I.type === 'cedez') for (let k = 0; k < 4; k++) quad(P(k * .9, st - .3), P(k * .9 + .5, st - .3), P(k * .9 + .5, st + .2), P(k * .9, st + .2), '#f0f0ea');   // ligne pointillée
      else if (I.type !== 'priorite') quad(P(0, st - .3), P(3.4, st - .3), P(3.4, st + .2), P(0, st + .2), '#f0f0ea');
      const mat = P(5, st - 1), haut = proj(x + nx * 5 + fx * (st - 1), y + ny * 5 + fy * (st - 1), z + 3.2);
      if (!mat || !haut || I.type === 'priorite') return;
      c.strokeStyle = '#2a2a2a'; c.lineWidth = Math.max(1, 60 / mat[2]); c.beginPath(); c.moveTo(mat[0], mat[1]); c.lineTo(haut[0], haut[1]); c.stroke();
      const r = Math.max(2, 220 / haut[2]);
      if (I.type === 'feu') {
        const e = feu(I, J.t[t] - DT); c.fillStyle = '#1d1d1d'; c.fillRect(haut[0] - r * 1.1, haut[1] - r * 3.4, r * 2.2, r * 3.6);
        ['rouge', 'orange', 'vert'].forEach((k, i) => { c.fillStyle = e === k ? { rouge: '#ff3b30', orange: '#ffb000', vert: '#34d058' }[k] : '#3a3a3a'; c.beginPath(); c.arc(haut[0], haut[1] - r * (2.8 - i * 1.1), r * .45, 0, 7); c.fill(); });
      } else if (I.type === 'cedez') {   // triangle pointe en bas, bord rouge
        const q = r * 1.5; c.beginPath(); c.moveTo(haut[0] - q, haut[1] - r * 2.3); c.lineTo(haut[0] + q, haut[1] - r * 2.3); c.lineTo(haut[0], haut[1] + r * .2); c.closePath();
        c.fillStyle = '#fff'; c.fill(); c.strokeStyle = '#c8102e'; c.lineWidth = Math.max(1, r * .45); c.stroke();
      } else {
        c.fillStyle = '#c8102e'; c.beginPath(); for (let k = 0; k < 8; k++) { const q = Math.PI / 8 + k * Math.PI / 4; c.lineTo(haut[0] + r * 1.3 * Math.cos(q), haut[1] - r * 1.2 + r * 1.3 * Math.sin(q)); } c.fill();
        if (r > 6) { c.fillStyle = '#fff'; c.font = `bold ${Math.round(r * .7)}px sans-serif`; c.textAlign = 'center'; c.fillText('STOP', haut[0], haut[1] - r * 1.2 + r * .25); }
      }
    }
    // un passage piéton : des bandes blanches de 4 m, parallèles à la route
    function passage(cs) {
      for (let o = -3.1; o < 3.2; o += 1.1) quad(bord(cs, o), bord(cs, o + .55), bord(cs + 4, o + .55), bord(cs + 4, o), '#e9e9e2');
      for (const sg of [-1, 1]) {   // le panneau
        const [x, y, z] = pt(cs - 1), a = cap(cs - 1), b = proj(x + Math.sin(a) * 4.8 * sg, y - Math.cos(a) * 4.8 * sg, z + 2.3); if (!b) continue;
        const r = Math.max(2, 200 / b[2]); c.fillStyle = '#1f5fbf'; c.fillRect(b[0] - r, b[1] - r, 2 * r, 2 * r); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(b[0] - r * .7, b[1] + r * .7); c.lineTo(b[0] + r * .7, b[1] + r * .7); c.lineTo(b[0], b[1] - r * .7); c.fill();
      }
    }
    // un piéton : o, sa position latérale (m, > 0 à droite)
    function pieton(sp, o, marche) {
      const [x, y, z] = pt(sp), a = cap(sp), X0 = x + Math.sin(a) * o, Y0 = y - Math.cos(a) * o, pied = proj(X0, Y0, z), tete = proj(X0, Y0, z + 1.7); if (!pied || !tete) return;
      const h = pied[1] - tete[1], w = Math.max(1.5, h * .22);
      c.fillStyle = marche ? '#d9480f' : '#7048e8'; c.fillRect(pied[0] - w / 2, tete[1] + h * .18, w, h * .5);
      c.fillStyle = '#333'; c.fillRect(pied[0] - w / 2, tete[1] + h * .66, w * .4, h * .34); c.fillRect(pied[0] + w * .1, tete[1] + h * .66, w * .4, h * .34);
      c.fillStyle = '#f1c27d'; c.beginPath(); c.arc(pied[0], tete[1] + h * .09, Math.max(1, h * .09), 0, 7); c.fill();
    }
    // les voitures qui croisent : à un cédez-le-passage ou un stop, elles passent sans s'arrêter (prioritaires) ; à un feu, quand
    // le nôtre est rouge ; à une priorité, elles attendent à leur ligne
    function croisent(I) {
      const tt = J.t[t] - DT, [x, y, z] = pt(I.s), a = cap(I.s - 10), nx = Math.sin(a), ny = -Math.cos(a), fx = Math.cos(a), fy = Math.sin(a);
      const boite = (l, f, col) => {   // une voiture sur la route qui croise : l latéral (m), f le long de notre route
        const A = proj(x + nx * l + fx * f, y + ny * l + fy * f, z + .3), B = proj(x + nx * l + fx * f, y + ny * l + fy * f, z + 1.45), L1 = proj(x + nx * (l - 2.2) + fx * f, y + ny * (l - 2.2) + fy * f, z + .3), L2 = proj(x + nx * (l + 2.2) + fx * f, y + ny * (l + 2.2) + fy * f, z + .3);
        if (!A || !B || !L1 || !L2) return; const w = Math.max(Math.abs(L2[0] - L1[0]), (A[1] - B[1]) * 1.2), h = A[1] - B[1];
        c.fillStyle = 'rgba(0,0,0,.3)'; c.fillRect(A[0] - w / 2, A[1] - h * .08, w, h * .16); c.fillStyle = col; c.fillRect(A[0] - w / 2, B[1], w, h); c.fillStyle = 'rgba(20,30,45,.7)'; c.fillRect(A[0] - w * .3, B[1] + h * .1, w * .6, h * .3);
      };
      for (let j = 0; j < I.tc.length; j++) {
        const dt = tt - I.tc[j]; if (dt < -10 || dt > 6) continue;
        const sg = j % 2 ? 1 : -1, f = sg > 0 ? -1.75 : 1.75, col = ['#b23a48', '#e9c46a', '#5c677d', '#2a9d8f'][j % 4];
        const passe = I.type === 'cedez' || I.type === 'stop' || (I.type === 'feu' && feu(I, I.tc[j]) === 'rouge');
        const l = sg * (-3.5 - 2.25 + I.vc[j] * dt); if (passe && Math.abs(l) < 38) boite(l, f, col);
        else if (dt < 3) boite(-sg * 8.5, f, col);   // il attend à sa ligne
      }
    }
    function panneau(sp, v) {
      const [x, y, z] = pt(sp), a = cap(sp), b = proj(x + Math.sin(a) * 5, y - Math.cos(a) * 5, z), h = proj(x + Math.sin(a) * 5, y - Math.cos(a) * 5, z + 2.4);
      if (!b || !h) return; const r = Math.max(2, 260 / h[2]);
      c.strokeStyle = '#555'; c.lineWidth = Math.max(1, 40 / b[2]); c.beginPath(); c.moveTo(b[0], b[1]); c.lineTo(h[0], h[1]); c.stroke();
      c.fillStyle = '#fff'; c.beginPath(); c.arc(h[0], h[1] - r, r, 0, 7); c.fill(); c.strokeStyle = '#d0021b'; c.lineWidth = r * .22; c.stroke();
      if (r > 5) { c.fillStyle = '#111'; c.font = `bold ${Math.round(r * .85)}px sans-serif`; c.textAlign = 'center'; c.fillText(String(v), h[0], h[1] - r + r * .3); }
    }
    function voiture(sl, freine) {
      const [x, y, z] = pt(sl), a = cap(sl), o = 1.75, nx = Math.sin(a), ny = -Math.cos(a);
      const A = proj(x + nx * (o - .9), y + ny * (o - .9), z + .3), B = proj(x + nx * (o + .9), y + ny * (o + .9), z + 1.45); if (!A || !B) return;
      const w = B[0] - A[0], h = A[1] - B[1];
      c.fillStyle = 'rgba(0,0,0,.35)'; c.fillRect(A[0] - w * .05, A[1] - h * .08, w * 1.1, h * .16);
      c.fillStyle = '#3d5a80'; c.fillRect(A[0], B[1], w, h); c.fillStyle = '#26384f'; c.fillRect(A[0] + w * .12, B[1] + h * .08, w * .76, h * .32);
      c.fillStyle = freine ? '#ff2a2a' : '#8a1c1c'; c.fillRect(A[0] + w * .04, B[1] + h * .55, w * .16, h * .14); c.fillRect(A[0] + w * .8, B[1] + h * .55, w * .16, h * .14);
    }
    // le tableau de bord : vitesse, conseil, qui conduit
    const v = J.v[t] * 3.6, pl = J.plan && J.plan[t], conseil = pl ? Math.max(pl.V[Math.min(3, pl.V.length - 1)], 0) * 3.6 : null;
    c.fillStyle = 'rgba(15,17,20,.82)'; c.fillRect(0, H - 64, W, 64);
    c.textAlign = 'left'; c.fillStyle = '#fff'; c.font = `bold 30px ${css('--font-body')}`; c.fillText(fmt(v), 18, H - 22); c.font = `12px ${css('--font-body')}`; c.fillStyle = '#aab'; c.fillText('km/h', 18 + c.measureText(fmt(v)).width * 2.6 + 4, H - 22);
    c.fillText(`limite ${Math.round(val(R.vlim, J.s[t]) * 3.6)}${veh === 'essence' && J.rapport && J.rapport[t] ? ` · ${J.rapport[t]}${J.rapport[t] === 1 ? 're' : 'e'}` : ''}`, 18, H - 8);
    if (mode === 'partage' && conseil !== null) {
      const sys = J.qui[t] === 'systeme', x0 = W * .36;
      c.fillStyle = sys ? '#34d058' : '#8a8f98'; c.font = `bold 24px ${css('--font-body')}`; c.fillText(`${fmt(conseil)}`, x0, H - 24);
      c.font = `12px ${css('--font-body')}`; c.fillStyle = '#aab'; c.fillText(`conseil dans 2 s, km/h ${conseil > v + 2 ? '▲' : conseil < v - 2 ? '▼' : '='}`, x0, H - 8);
      const dem = J.demandes.some(d => d.i === t || d.i === t - 1 || d.i === t - 2);
      c.textAlign = 'right'; c.font = `bold 13px ${css('--font-body')}`;
      if (dem) { c.fillStyle = '#ffb000'; c.fillText('⚠ Reprenez la main', W - 14, H - 38); }
      c.fillStyle = sys ? '#34d058' : '#e6e6e6'; c.fillText(sys ? 'Le système conduit' : 'Le conducteur conduit', W - 14, H - 20);
      c.font = `12px ${css('--font-body')}`; c.fillStyle = '#aab'; c.fillText(J.statut[t] === 'garanti' ? 'plan garanti' : J.statut[t].startsWith('repli') ? 'plan non garanti (repli)' : J.statut[t] === 'intenable' ? 'aucun plan sûr' : J.statut[t], W - 14, H - 6);
    } else { c.textAlign = 'right'; c.fillStyle = '#e6e6e6'; c.font = `bold 13px ${css('--font-body')}`; c.fillText('Le conducteur seul', W - 14, H - 20); }
    if (J.viol[t].length) { c.textAlign = 'center'; c.fillStyle = '#ff3b30'; c.font = `bold 13px ${css('--font-body')}`; c.fillText('hors sûreté : ' + J.viol[t].join(', '), W / 2, 22); }
  }

  // ---------------------------------------------------------------- le plan sur l'horizon, en distance
  function horizon(cv) {
    const [c, W, H] = prepare(cv), s0 = J.s[t], L = 220, g = 40, d = 10, y0 = 14, y1 = H - 28, vm = 100 / 3.6;
    const X = s => g + (s - s0) / L * (W - g - d), Y = v => y1 - v / vm * (y1 - y0);
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (const k of [0, 30, 50, 70, 90]) { c.beginPath(); c.moveTo(g, Y(k / 3.6)); c.lineTo(W - d, Y(k / 3.6)); c.stroke(); c.fillText(String(k), g - 5, Y(k / 3.6) + 4); }
    // le plafond de sûreté (vitesse permise) : hachuré au-dessus
    c.save(); c.beginPath(); c.moveTo(g, y0);
    for (let s = s0; s <= s0 + L; s += 2) c.lineTo(X(s), Y(Math.min(val(R.vmax, s), vm)));
    c.lineTo(W - d, y0); c.closePath(); c.clip(); c.fillStyle = css('--contra-soft'); c.fillRect(g, y0, W, y1); c.strokeStyle = css('--contra'); c.globalAlpha = .3;
    for (let k = -H; k < W; k += 8) { c.beginPath(); c.moveTo(k, y1); c.lineTo(k + H, y1 - H); c.stroke(); } c.restore();
    c.strokeStyle = css('--contra'); c.lineWidth = 1.5; c.beginPath(); for (let s = s0; s <= s0 + L; s += 2) c.lineTo(X(s), Y(Math.min(val(R.vmax, s), vm))); c.stroke();
    c.strokeStyle = css('--muted'); c.setLineDash([4, 3]); c.lineWidth = 1; c.beginPath(); for (let s = s0; s <= s0 + L; s += 2) c.lineTo(X(s), Y(val(R.vdes, s))); c.stroke(); c.setLineDash([]);
    // arrêts : feux (rouge pendant l'horizon), stops ; véhicule de devant (son point d'arrêt au pire)
    // les zones où céder pendant l'horizon (une voiture qui croise, un piéton) : lues avant les lignes, pour savoir si un cédez-le-passage oblige
    const vus = new Map(); for (const [pin, , t0, t1, nat] of (J.cede && J.cede[t]) || []) { const now = J.t[t] - DT; if (t0 - 1 <= now + D.T * DT && t1 + 1 >= now && pin >= s0 - 1 && pin <= s0 + L) vus.set(pin, nat); }
    for (const I of R.inters) {
      const p = I.s - 3; if (p < s0 || p > s0 + L || I.type === 'priorite' || (I.type === 'cedez' && !vus.size)) continue;
      let rouge = false; for (let k = 1; k <= D.T; k++) if (feu(I, J.t[t] - DT + k * DT) !== 'vert') rouge = true;
      const col = I.type === 'stop' || I.type === 'cedez' ? css('--contra') : rouge ? css('--contra') : css('--good');
      c.fillStyle = col; c.fillRect(X(p) - 1.5, y0, 3, y1 - y0); c.textAlign = 'center'; c.fillText(I.type === 'stop' ? 'stop' : I.type === 'cedez' ? 'cédez' : rouge ? 'feu : rouge à venir' : 'feu vert', X(p), y0 - 3);
    }
    // céder : la ligne avant une zone occupée pendant l'horizon (une voiture qui croise, un piéton)
    for (const [pin, nat] of vus) { c.fillStyle = css('--contra'); c.fillRect(X(pin) - 1.5, y0, 3, y1 - y0); c.textAlign = 'center'; c.fillText(nat === 'piéton' ? 'piéton' : 'céder', X(pin), y0 + 10); }
    const dv = J.devant[t];
    if (dv) { const p = s0 + dv[0] + dv[1] * dv[1] / 16 - 2; if (p < s0 + L) { c.fillStyle = css('--warn'); c.fillRect(X(p) - 1, y0, 2, y1 - y0); c.textAlign = 'center'; c.fillText('arrêt du véhicule de devant, au pire', Math.max(Math.min(X(p), W - 90), g + 90), y1 + 24); } }
    // le plan : vitesses prévues, avec leur marge ; vert tant que les agents couvrent
    const pl = J.plan && J.plan[t];
    if (pl && pl.autres && mode === 'partage') {   // en direct : d'autres plans essayés (vert pâle : garantis aussi, gris : non)
      c.lineWidth = 1; pl.autres.forEach(q => { c.strokeStyle = q.ok ? css('--good') : css('--muted'); c.globalAlpha = q.ok ? .35 : .22; c.beginPath(); c.moveTo(X(s0), Y(J.v[t])); q.S.forEach((s, k) => c.lineTo(X(s), Y(Math.max(q.V[k], 0)))); c.stroke(); }); c.globalAlpha = 1;
    }
    if (pl && mode === 'partage') {
      c.fillStyle = css('--series-1'); c.globalAlpha = .18; c.beginPath();
      pl.S.forEach((s, k) => c.lineTo(X(s), Y(pl.V[k] + pl.Mv[k]))); for (let k = pl.S.length - 1; k >= 0; k--) c.lineTo(X(pl.S[k]), Y(Math.max(pl.V[k] - pl.Mv[k], 0))); c.fill(); c.globalAlpha = 1;
      c.strokeStyle = css('--series-1'); c.lineWidth = 2; c.beginPath(); c.moveTo(X(s0), Y(J.v[t])); pl.S.forEach((s, k) => c.lineTo(X(s), Y(pl.V[k]))); c.stroke();
      pl.S.forEach((s, k) => { c.fillStyle = pl.g[k] >= .5 ? css('--good') : css('--muted'); c.beginPath(); c.arc(X(s), Y(pl.V[k]), 2.6, 0, 7); c.fill(); });
    }
    c.fillStyle = css('--fg'); c.beginPath(); c.arc(X(s0), Y(J.v[t]), 4.5, 0, 7); c.fill();
    c.fillStyle = css('--muted'); c.textAlign = 'center'; [0, 50, 100, 150, 200].forEach(m => c.fillText(`${m} m`, X(s0 + m), y1 + 12));
    c.textAlign = 'left'; c.fillText('km/h', 4, y0 + 4);
  }

  // ---------------------------------------------------------------- les criticités
  const CRIT = [['surete', 'Sûreté', 'globale'], ['progres', 'Progression', 'globale'], ['energie', 'Énergie', 'globale'], ['confort', 'Confort', 'globale'], ['connaissance', 'Connaissance', 'locale']];
  function criticites(cv) {
    const [c, W, H] = prepare(cv), C = J.crit[t], g = 112, d = 46, h = (H - 10) / CRIT.length, max = Math.max(...CRIT.map(([k]) => C[k]));
    CRIT.forEach(([k, nom, port], i) => {
      const y = 6 + i * h, x = C[k];
      c.fillStyle = css('--fg'); c.textAlign = 'left'; c.fillText(nom, 4, y + h / 2 + 1); c.fillStyle = css('--muted'); c.fillText(port, 4, y + h / 2 + 13);
      c.fillStyle = css('--line'); c.fillRect(g, y + h * .25, W - g - d, h * .45);
      c.fillStyle = x === max && x > .05 ? css('--warn') : css('--series-1'); c.fillRect(g, y + h * .25, (W - g - d) * x, h * .45);
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(fmt(x, 2), W - 4, y + h / 2 + 4);
    });
  }

  // ---------------------------------------------------------------- le trajet entier : les deux conduites, l'énergie
  function trajet(cv) {
    const [c, W, H] = prepare(cv), g = 40, d = 10, hv = (H - 30) * .62, he = (H - 30) * .38 - 20, Ls = R.n, vm = 100 / 3.6;
    const X = s => g + s / Ls * (W - g - d), Y = v => 6 + hv - v / vm * hv;
    c.fillStyle = css('--contra-soft'); c.beginPath(); c.moveTo(g, 6); for (let s = 0; s < Ls; s += 6) c.lineTo(X(s), Y(Math.min(val(R.vmax, s), vm))); c.lineTo(W - d, 6); c.fill();
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right'; for (const k of [0, 50, 90]) { c.beginPath(); c.moveTo(g, Y(k / 3.6)); c.lineTo(W - d, Y(k / 3.6)); c.stroke(); c.fillText(String(k), g - 5, Y(k / 3.6) + 4); }
    const P = D.partage, Cd = D.conducteur;
    // qui conduit, sous la courbe
    for (let i = 0; i < P.s.length; i++) { c.fillStyle = P.qui[i] === 'systeme' ? css('--good') : css('--muted'); c.fillRect(X(P.s[i]), 6 + hv + 3, Math.max(X(P.s[i + 1] ?? P.s[i]) - X(P.s[i]), 1), 5); }
    for (const dm of P.demandes) { c.fillStyle = css('--warn'); c.beginPath(); c.moveTo(X(P.s[dm.i]), 6 + hv + 2); c.lineTo(X(P.s[dm.i]) - 3, 6 + hv - 4); c.lineTo(X(P.s[dm.i]) + 3, 6 + hv - 4); c.fill(); }
    [[Cd, css('--muted'), 1.2], [P, css('--series-1'), 1.6]].forEach(([Q, col, lw]) => { c.strokeStyle = col; c.lineWidth = lw; c.beginPath(); Q.s.forEach((s, i) => c.lineTo(X(s), Y(Q.v[i]))); c.stroke(); });
    // l'énergie : l'écart entre les deux conduites, à distance égale (Wh). Sous zéro, le partage économise.
    const { grille, delta } = ecart(), y2 = H - 22, y1 = y2 - he, ym = (y1 + y2) / 2, m = Math.max(10, ...delta.map(Math.abs)) * 1.15;
    const Ye = e => ym - e / m * (he / 2);
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(`${veh === 've' ? 'énergie' : 'essence'} : partagé moins conducteur seul, depuis le départ (${qte(1)[1]})`, g + 4, y1 - 3); c.fillText('km/h', 4, 14);
    c.textAlign = 'right'; c.fillText('+' + fmt(qte(m / 1.15)[0]), g - 5, y1 + 8); c.fillText('0', g - 5, ym + 4); c.fillText('−' + fmt(qte(m / 1.15)[0]), g - 5, y2);
    for (let k = 0; k < grille.length - 1; k++) {   // vert : économisé ; rouge : dépensé en plus
      const dd = delta[k]; c.fillStyle = dd > 0 ? css('--contra') : css('--good'); c.globalAlpha = .35;
      c.fillRect(X(grille[k]), Math.min(ym, Ye(dd)), Math.max(X(grille[k + 1]) - X(grille[k]), 1), Math.abs(Ye(dd) - ym)); c.globalAlpha = 1;
    }
    c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(g, ym); c.lineTo(W - d, ym); c.stroke();
    c.strokeStyle = css('--fg'); c.lineWidth = 1.4; c.beginPath(); grille.forEach((s, k) => c.lineTo(X(s), Ye(delta[k]))); c.stroke();
    if (grille.length) { const dl = delta.at(-1); c.fillStyle = css('--fg'); c.textAlign = 'left'; c.fillText(`${dl > 0 ? '+' : '−'}${fmt(qte(Math.abs(dl))[0])} ${qte(1)[1]}`, Math.min(X(grille.at(-1)) + 4, W - 60), Ye(dl) + (dl > 0 ? -4 : 12)); }
    c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText(`distance (${fmt(Ls / 1000, 1)} km)`, (g + W - d) / 2, H - 4);
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(X(J.s[t]), 4); c.lineTo(X(J.s[t]), y2); c.stroke();
  }

  // l'énergie cumulée de chaque conduite, lue à distance égale (les deux trajets n'ont pas les mêmes instants)
  function ecart() {
    const cum = Q => { let a = 0; return Q.e.map(x => a += x / 3.6); };   // kJ → Wh
    const P = D.partage, Cd = D.conducteur, Ep = cum(P), Ec = cum(Cd), smax = Math.min(P.s.at(-1) || 0, Cd.s.at(-1) || 0), grille = [], delta = [], ec = [], ep = [];
    const lit = (Q, Ee) => { let i = 0; return s => { while (i < Q.s.length - 1 && Q.s[i + 1] < s) i++; if (s <= Q.s[0]) return Ee[0] * s / Math.max(Q.s[0], 1e-9); const j = Math.min(i + 1, Q.s.length - 1), f = (s - Q.s[i]) / Math.max(Q.s[j] - Q.s[i], 1e-9); return Ee[i] + (Ee[j] - Ee[i]) * Math.max(0, Math.min(1, f)); }; };
    const lc = lit(Cd, Ec), lp = lit(P, Ep);
    for (let s = 0; s <= smax; s += 10) { const a = lc(s), b = lp(s); grille.push(s); ec.push(a); ep.push(b); delta.push(b - a); }
    return { grille, delta, ec, ep, smax };
  }

  // ---------------------------------------------------------------- les contraintes dans le temps : le jeu réellement laissé
  const FAM = [['vit', 'Vitesse permise', 'jeu en km/h', -20, 40], ['arr', "Lignes d'arrêt (stop, feu)", 'jeu en m', -30, 100], ['dev', 'Distance au véhicule de devant', 'jeu en m', -30, 100], ['ced', 'Céder (voitures qui croisent, piétons)', 'jeu en m', -30, 100]];
  function jeuxDe(Q) {
    const vit = [], arr = [], dev = [], ced = [], marque = new Map();
    for (let i = 0; i < Q.s.length; i++) {
      const s = Q.s[i], v = Q.v[i];
      vit.push((val(R.vmax, s) - v) * 3.6);
      let a = null;
      for (const I of R.inters) {
        if (I.type === 'priorite') continue; const dI = I.s - 3 - s;
        if (I.type === 'stop') {
          if (Math.abs(dI) < 6 && v < .5) marque.set(I, (marque.get(I) || 0) + DT);
          if ((marque.get(I) || 0) >= 2 || dI < -1 || dI > 150) continue;
        } else {
          const e = feu(I, Q.t[i]); if (dI < -1 || dI > 150) continue;
          if (!(e === 'rouge' || (e === 'orange' && dI - v * v / 12 >= 0))) continue;   // à l'orange, passer est permis si l'on ne peut plus s'arrêter
        }
        const j = dI - v * v / 12; a = a === null ? j : Math.min(a, j);   // la distance d'arrêt à 6 m/s²
      }
      arr.push(a);
      const dv = Q.devant[i]; dev.push(dv ? dv[0] - (.5 * v + v * v / 12 - dv[1] * dv[1] / 16 + 2) : null);   // la règle RSS du bouclier
      // céder : une zone occupée maintenant (à 1 s près) ; devant elle, la distance d'arrêt laissée ; dedans, hors sûreté
      let cj = null; const now = Q.t[i];
      for (const [pin, pout, t0, t1] of (Q.cede && Q.cede[i]) || []) {
        if (now < t0 - 1 || now > t1 + 1) continue;
        const j = s <= pin ? pin - s - v * v / 12 : s < pout && now >= t0 && now <= t1 ? -(s - pin) : null; if (j !== null) cj = cj === null ? j : Math.min(cj, j);
      }
      ced.push(cj);
    }
    return { vit, arr, dev, ced };
  }
  function contraintes(cv) {
    const [c, W, H] = prepare(cv), g = 40, d = 10, Ls = R.n, h = (H - 22) / FAM.length, X = s => g + s / Ls * (W - g - d);
    const runs = [[D.conducteur, jeuxDe(D.conducteur), css('--muted'), 1.1, 'conducteur seul'], [D.partage, jeuxDe(D.partage), css('--series-1'), 1.5, 'partagé']];
    FAM.forEach(([k, nom, unite, lo, hi], f) => {
      const top = f * h + 4, bas = top + h - 10, Y = x => bas - (Math.max(lo, Math.min(hi, x)) - lo) / (hi - lo) * (bas - top);
      c.fillStyle = css('--contra-soft'); c.fillRect(g, Y(0), W - g - d, bas - Y(0));   // sous zéro : hors sûreté
      c.strokeStyle = css('--contra'); c.lineWidth = 1; c.beginPath(); c.moveTo(g, Y(0)); c.lineTo(W - d, Y(0)); c.stroke();
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText('0', g - 5, Y(0) + 4); c.fillText(String(hi), g - 5, top + 8);
      runs.forEach(([Q, J2, col, lw]) => {
        c.strokeStyle = col; c.lineWidth = lw; c.beginPath(); let en = false;
        J2[k].forEach((x, i) => { if (x === null) { en = false; return; } const px = X(Q.s[i]), py = Y(x); if (en) c.lineTo(px, py); else c.moveTo(px, py); en = true; }); c.stroke();
      });
      const sous = runs.map(([, J2]) => J2[k].filter(x => x !== null && x < 0).length);
      c.textAlign = 'left'; c.fillStyle = css('--fg'); c.fillText(nom, g + 6, top + 10); c.fillStyle = css('--muted'); c.fillText(unite, g + 6 + c.measureText(nom).width + 8, top + 10);
      c.textAlign = 'right'; c.fillText(`pas sous zéro : conducteur seul ${sous[0]} · partagé ${sous[1]}`, W - d - 4, top + 10);
    });
    c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText(`distance (${fmt(Ls / 1000, 1)} km)`, (g + W - d) / 2, H - 4);
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(X(J.s[t]), 2); c.lineTo(X(J.s[t]), H - 16); c.stroke();
  }

  // ---------------------------------------------------------------- la carte, vue de dessus
  function carte(cv) {
    const [c, W, H] = prepare(cv), xs = R.x, ys = R.y, x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const k = Math.min((W - 16) / (x1 - x0 || 1), (H - 16) / (y1 - y0 || 1)), X = x => 8 + (x - x0) * k + ((W - 16) - (x1 - x0) * k) / 2, Y = y => H - 8 - (y - y0) * k - ((H - 16) - (y1 - y0) * k) / 2;
    c.strokeStyle = css('--muted'); c.lineWidth = 3; c.beginPath(); xs.forEach((x, i) => c.lineTo(X(x), Y(ys[i]))); c.stroke();
    for (const p of R.passages || []) { const [x, y] = pt(p); c.fillStyle = css('--series-1'); c.fillRect(X(x) - 2, Y(y) - 2, 4, 4); }
    for (const I of R.inters) { const [x, y] = pt(I.s); c.fillStyle = I.type === 'feu' ? css('--warn') : I.type === 'stop' || I.type === 'cedez' ? css('--contra') : css('--line'); c.beginPath(); c.arc(X(x), Y(y), 3.5, 0, 7); c.fill(); }
    const [x, y] = pt(J.s[t]); c.fillStyle = css('--series-1'); c.beginPath(); c.arc(X(x), Y(y), 5.5, 0, 7); c.fill();
  }

  // ---------------------------------------------------------------- les agents (en direct) : leurs régions dans le plan (vitesse, consigne)
  function agents(cv) {
    const [c, W, H] = prepare(cv), g = 40, d = 10, y0 = 10, y1 = H - 26, A = Direct.agents().A, E = Direct.ECH, sq = Math.sqrt(9.4877);
    const X = v => g + v / (110 / 3.6) * (W - g - d), Y = u => y1 - (u + 4.2) / 6.4 * (y1 - y0);
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (const u of [-4, -2, 0, 2]) { c.beginPath(); c.moveTo(g, Y(u)); c.lineTo(W - d, Y(u)); c.stroke(); c.fillText(String(u), g - 5, Y(u) + 4); }
    c.textAlign = 'center'; for (const v of [0, 30, 50, 70, 90]) c.fillText(String(v), X(v / 3.6), y1 + 13);
    c.fillText('vitesse (km/h)', (g + W) / 2, H - 1); c.save(); c.translate(10, (y0 + y1) / 2); c.rotate(-Math.PI / 2); c.fillText('consigne (m/s²)', 0, 0); c.restore();
    // la région de chaque agent : l'ombre de son ellipse (d² ≤ seuil) sur le plan (v, u) ; plus sombre, plus il se trompe sur Δv
    c.save(); c.beginPath(); c.rect(g, y0, W - g - d, y1 - y0); c.clip();
    for (const a of A) {
      const sv = a.S[0] * E[0] ** 2, su = a.S[10] * E[2] ** 2, cvu = a.S[2] * E[0] * E[2], tr = (sv + su) / 2, de = Math.sqrt(Math.max(tr * tr - (sv * su - cvu * cvu), 0));
      const l1 = Math.max(tr + de, 1e-6), l2 = Math.max(tr - de, 1e-6), th = Math.atan2(l1 - sv, cvu || 1e-9), kx = (W - g - d) / (110 / 3.6), ky = (y1 - y0) / 6.4;
      const err = Math.min(Math.sqrt(a.V[0]) * Direct.ey()[0] / .3, 1);
      c.save(); c.translate(X(a.mu[0] * E[0]), Y(a.mu[2] * E[2])); c.scale(kx, -ky); c.rotate(th); c.beginPath(); c.ellipse(0, 0, sq * Math.sqrt(l1), sq * Math.sqrt(l2), 0, 0, 7); c.restore();
      c.fillStyle = css('--series-1'); c.globalAlpha = .025 + .15 * err; c.fill(); c.globalAlpha = .35; c.strokeStyle = css('--series-1'); c.lineWidth = .7; c.stroke(); c.globalAlpha = 1;
    }
    for (const a of A) { c.fillStyle = css('--series-1'); c.beginPath(); c.arc(X(a.mu[0] * E[0]), Y(a.mu[2] * E[2]), 1.8, 0, 7); c.fill(); }
    // le plan : chaque pas prévu (vitesse, consigne), vert s'il est couvert (γ ≥ ½), gris sinon ; le point joué, en noir
    const pl = J.plan && J.plan[t];
    if (pl && pl.U) {
      pl.U.forEach((u, k) => { c.fillStyle = pl.g[k] >= .5 ? css('--good') : css('--warn'); c.beginPath(); c.arc(X(k ? pl.V[k - 1] : J.v[t]), Y(u), 3, 0, 7); c.fill(); });
      c.fillStyle = css('--fg'); c.beginPath(); c.arc(X(pl.x[0] * E[0]), Y(pl.x[2] * E[2]), 4.5, 0, 7); c.fill();
    }
    c.restore();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(`${A.length} agents`, g + 6, y0 + 12);
  }

  // ---------------------------------------------------------------- le lecteur
  const bil = Q => Q.bilan || Direct.chiffres(Q);
  function energie() {   // le bilan d'énergie en une phrase, lu sur les mêmes distances que le graphique
    const { ec, ep, smax } = ecart(); if (!ec.length) return; const a = ec.at(-1), b = ep.at(-1), dd = b - a, p = a > 0 ? dd / a * 100 : 0;
    const fin = smax >= Math.min(D.partage.s.at(-1), D.conducteur.s.at(-1)) - 10 && (D.partage.s.at(-1) || 0) > R.n - 20;
    const [qa, u] = qte(a), [qb] = qte(b), [qd] = qte(Math.abs(dd)), [ka] = qte(a / Math.max(smax, 1) * 1000), [kb] = qte(b / Math.max(smax, 1) * 1000);
    $('e-energie').innerHTML = `${fin ? 'Sur tout le trajet' : `Sur les ${fmt(smax / 1000, 1)} premiers km`} : conducteur seul ${fmt(qa)} ${u}, partagé ${fmt(qb)} ${u}${veh === 'essence' ? ' d\'essence' : ''}, soit <b>${dd <= 0 ? 'une économie' : 'une dépense en plus'} de ${fmt(qd)} ${u} (${dd <= 0 ? '−' : '+'}${fmt(Math.abs(p), 1)} %)</b>. Par kilomètre : ${fmt(ka)} contre ${fmt(kb)} ${u}.`;
  }
  function texte() {
    const P = bil(D.partage), Cd = bil(D.conducteur), es = J.essais && J.essais[t];
    const vivant = source === 'direct' ? ` <br><i>En direct, route ${D.graine} (${fmt(R.n / 1000, 1)} km, voiture ${veh === 've' ? 'électrique' : 'à essence'}), trajet partagé n° ${Direct.trajets()} depuis que les agents ont commencé ; ${Direct.agents().A.length} agents.${es ? ` À ce pas, ${es.n} plans essayés, dont ${es.garantis} garantis.` : ''}${Direct.fini() ? '' : ' Le trajet partagé se calcule pendant la lecture.'}</i>` : '';
    $('e-v').innerHTML = mode === 'partage'
      ? `Pas ${t + 1} sur ${n()} · ${fmt(J.t[t], 1)} s · ${fmt(J.s[t])} m. ${J.qui[t] === 'systeme' ? 'Le système conduit' : 'Le conducteur a la main'} ; plan ${J.statut[t] === 'garanti' ? '<b>garanti</b>' : 'non garanti'}${J.serrees[t].length ? ` (contraintes serrées : ${J.serrees[t].map(x => x === 'cede' ? 'céder' : x).join(', ')})` : ''} ; couverture du pas joué γ = ${fmt(J.gamma[t], 2)}.<br>Sur tout le trajet : le système conduit ${Math.round(P.systeme * 100)} % du temps, ${P.demandes} demande${P.demandes > 1 ? 's' : ''} de main (${P.utiles} utile${P.utiles > 1 ? 's' : ''}, ${P.fausses} fausse${P.fausses > 1 ? 's' : ''} alerte${P.fausses > 1 ? 's' : ''}${P.blocages ? `, ${P.blocages} blocage${P.blocages > 1 ? 's' : ''}` : ''}), ${P.hors_surete} pas hors sûreté (conducteur seul : ${Cd.hors_surete}) ; ${conso100(P)} (conducteur seul : ${conso100(Cd)}).${vivant}`
      : `Pas ${t + 1} sur ${n()} · ${fmt(J.t[t], 1)} s · ${fmt(J.s[t])} m. Le conducteur seul : ${Cd.hors_surete} pas hors sûreté, ${conso100(Cd)}, en ${fmt(Cd.duree)} s.${vivant}`;
  }
  function tout() {
    t = Math.max(0, Math.min(t, n() - 1)); if (!n()) return;
    volant($('c-volant')); horizon($('c-horizon')); criticites($('c-crit')); trajet($('c-trajet')); contraintes($('c-contraintes')); carte($('c-carte')); energie();
    if (source === 'direct') agents($('c-agents')); texte(); $('curseur').max = Math.max(n() - 1, 0); $('curseur').value = t;
  }
  // la source : le trajet enregistré (Python), ou le direct
  function choisit(src) {
    source = src; document.querySelectorAll('#g-source button').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.v === src)));
    document.querySelectorAll('.direct-seul').forEach(e => e.hidden = src !== 'direct');
    if (src === 'direct') { if (!Direct.etat() || Direct.vehicule() !== veh) Direct.nouvelle(graine, km(), veh); charge(Direct.etat().D); if (!D.partage.t.length) Direct.avance(); } else charge(REC);
    J = D[mode]; t = 0; tout();
  }
  document.querySelectorAll('#g-source button').forEach(b => b.onclick = () => choisit(b.dataset.v));
  const relance = () => { charge(Direct.etat().D); Direct.avance(); J = D[mode]; t = 0; tout(); };
  const km = () => Math.max(1, Math.min(30, +$('n-km').value || 4));
  $('b-route').onclick = () => { graine++; Direct.nouvelle(graine, km(), veh); relance(); };
  $('b-oublie').onclick = () => { Direct.oublie(); Direct.nouvelle(graine, km(), veh); relance(); };
  $('n-km').onchange = () => { if (source === 'direct') { Direct.nouvelle(graine, km(), veh); relance(); } };
  // la voiture : électrique ou à essence ; le trajet enregistré de chacune, ou le direct avec ses propres agents
  document.querySelectorAll('#g-veh button').forEach(b => b.onclick = () => {
    veh = b.dataset.v; document.querySelectorAll('#g-veh button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    REC = RECS[veh] || REC; if (D.journal) $('journal').innerHTML = '';
    if (source === 'direct') { Direct.nouvelle(graine, km(), veh); relance(); } else { charge(REC); J = D[mode]; t = 0; journal(); tout(); }
  });
  $('b-lecture').onclick = () => { lecture = !lecture; $('b-lecture').textContent = lecture ? 'Pause' : 'Lecture'; if (lecture && t >= n() - 1 && !(source === 'direct' && mode === 'partage' && !Direct.fini())) t = 0; };
  $('curseur').oninput = e => { t = +e.target.value; tout(); };
  document.querySelectorAll('#g-mode button').forEach(b => b.onclick = () => { mode = b.dataset.v; const s = J.s[t]; J = D[mode]; t = J.s.findIndex(x => x >= s); if (t < 0) t = n() - 1; document.querySelectorAll('#g-mode button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); tout(); });
  document.querySelectorAll('#g-vit button').forEach(b => b.onclick = () => { vitesse = +b.dataset.v; document.querySelectorAll('#g-vit button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); });
  $('c-contraintes').addEventListener('pointerdown', e => { const r = e.target.getBoundingClientRect(), s = (e.clientX - r.left - 40) / (r.width - 50) * R.n; t = Math.max(0, J.s.findIndex(x => x >= s)); tout(); });
  $('c-trajet').addEventListener('pointerdown', e => { const r = e.target.getBoundingClientRect(), s = (e.clientX - r.left - 40) / (r.width - 50) * R.n; t = Math.max(0, J.s.findIndex(x => x >= s)); tout(); });
  let acc = 0, prec = performance.now();
  const arret = () => { lecture = false; $('b-lecture').textContent = 'Lecture'; };
  (function boucle(now) {
    if (lecture) {
      acc += (now - prec) / 1000 * vitesse; const t0 = performance.now();
      while (acc >= DT) {
        acc -= DT;
        // en direct, au bout de ce qui est calculé : un pas de plus (avec un budget de temps par image)
        if (source === 'direct' && mode === 'partage' && t >= n() - 1) { if (performance.now() - t0 > 24 || !Direct.avance()) { acc = 0; if (Direct.fini()) arret(); break; } }
        t++; if (t >= n() - 1) { t = n() - 1; if (!(source === 'direct' && mode === 'partage' && !Direct.fini())) { arret(); break; } }
      }
      tout();
    }
    prec = now; requestAnimationFrame(boucle);
  })(prec);
  const journal = () => { if (REC.journal && REC.journal.length) $('journal').innerHTML = `<p>Le journal de l'apprentissage (voiture ${veh === 've' ? 'électrique' : 'à essence'}), trajet par trajet :</p><pre>` + REC.journal.map(l => veh === 've' ? l.replace(/ \([\d.]+ L\)/, '') : l.replace(/[\d.]+ kWh\/100 km \(([\d.]+) L\)/, '$1 L/100 km')).join('\n') + '</pre>'; };
  journal();
  new ResizeObserver(tout).observe(document.querySelector('#ch1')); tout();
})();
