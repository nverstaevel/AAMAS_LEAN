// Chapitre 4 : le drone en trois dimensions. Rejoue des vols enregistrés (DONNEES3D, écrit par DIM=3 page-drone/trace.py)
// avec le lecteur de page.js : deux vues à plat (de côté, de dessus) et les pistes des limites qui serrent.
(() => {
  if (typeof DONNEES3D === 'undefined') { const s = document.getElementById('ch4'); if (s) s.hidden = true; return; }
  const D = DONNEES3D, O = window.DRONE, LO = D.lo, HI = D.hi, T = D.T, NMAX = O.NMAX, DEB = D.vent.debut;
  const NOMS = ['x', 'ẋ', 'y', 'ẏ', 'z', 'ż', 'φ', 'θ', 'ψ', 'p', 'q', 'r'], UNITES = ['m', 'm/s', 'm', 'm/s', 'm', 'm/s', 'rad', 'rad', 'rad', 'rad/s', 'rad/s', 'rad/s'];
  const { css, fmt, prepare, hachures, longueur, couvert } = O;
  const $ = id => document.getElementById(id);

  // Rz(ψ) Ry(θ) Rx(φ), comme csRotXYZ du banc
  function rot(phi, th, psi) {
    const [cf, sf, ct, st, cp, sp] = [Math.cos(phi), Math.sin(phi), Math.cos(th), Math.sin(th), Math.cos(psi), Math.sin(psi)];
    return [[cp * ct, cp * st * sf - sp * cf, cp * st * cf + sp * sf], [sp * ct, sp * st * sf + cp * cf, sp * st * cf - cp * sf], [-st, ct * sf, ct * cf]];
  }
  const app = (R, v) => R.map(l => l[0] * v[0] + l[1] * v[1] + l[2] * v[2]);
  // deux vues à plat, à la même échelle et sur le même axe x : de côté (x, z), où souffle le vent, et de dessus (x, y).
  // La fenêtre est celle où volent les équipes (plus le but), pas toute la boîte de 4 m : sinon le drone n'est qu'un point.
  const TOUS = D.episodes.flatMap(e => e.X), BORNE = (k, a, b) => [Math.min(a, ...TOUS.map(s => s[k])), Math.max(b, ...TOUS.map(s => s[k]))];
  const [XA, XB] = BORNE(0, D.but[0] - 0.5, D.but[0] + 0.5), [YA, YB] = BORNE(2, -0.5, 0.5), [ZA, ZB] = BORNE(4, D.but[4] - 0.5, D.but[4] + 0.5);
  const M = 0.25, FX0 = [XA - M, XB + M]; let FX = FX0; const FY = [YA - M, YB + M], FZ = [Math.max(ZA - M, -0.1), ZB + M];
  function vues(W, H) {
    const g = 30, d = 8, haut = 18, entre = 26, bas = 22, hz = FZ[1] - FZ[0], hy = FY[1] - FY[0], lx = FX0[1] - FX0[0];
    const s = Math.min((W - g - d) / lx, (H - haut - entre - bas) / (hz + hy)), L = (W - g - d) / s, x0 = g;
    FX = [(FX0[0] + FX0[1] - L) / 2, (FX0[0] + FX0[1] + L) / 2];   // toute la largeur : la fenêtre s'élargit en x
    const yc = haut + s * hz, yd = yc + entre + s * hy;   // bas de la vue de côté, bas de la vue de dessus
    const X = x => x0 + s * (x - FX[0]);
    return { s, X, cote: (x, z) => [X(x), yc - s * (z - FZ[0])], dessus: (x, y) => [X(x), yd - s * (y - FY[0])],
      cadres: [[x0, haut, s * L, s * hz, 'de côté : x et z'], [x0, yc + entre, s * L, s * hy, 'de dessus : x et y']] };
  }
  const ligne = (c, pts) => { c.beginPath(); pts.forEach(p => c.lineTo(...p)); c.stroke(); };
  function fond(c, V) {
    // hors des limites (|x|, |y| ≤ 2, 0 ≤ z ≤ 2), hachuré ; le sol en trait plein
    const [[cx, cy, cw, ch], [dx, dy, dw, dh]] = V.cadres;
    const murs = (x, y, w, h, P, a0, a1, b0, b1, lo, hi) => {
      const [xl] = P(lo[0], 0), [xh] = P(hi[0], 0), yh = P(0, hi[1])[1], yl = P(0, lo[1])[1];
      c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
      hachures(c, x, y, xl - x, h, css('--contra')); hachures(c, xh, y, x + w - xh, h, css('--contra'));
      hachures(c, x, y, w, yh - y, css('--contra')); hachures(c, x, yl, w, y + h - yl, css('--contra')); c.restore();
      c.strokeStyle = css('--line'); c.lineWidth = 1; c.strokeRect(x, y, w, h);
    };
    murs(cx, cy, cw, ch, V.cote, 0, 0, 0, 0, [LO[0], LO[4]], [HI[0], HI[4]]);
    murs(dx, dy, dw, dh, V.dessus, 0, 0, 0, 0, [LO[0], LO[2]], [HI[0], HI[2]]);
    c.fillStyle = css('--muted'); c.textAlign = 'left'; V.cadres.forEach(([x, y, , , t]) => c.fillText(t, x + 4, y - 5));
    // graduations : un trait par mètre sur x, z et y
    c.textAlign = 'center';
    for (let x = Math.ceil(FX[0]); x <= FX[1]; x++) { const [X] = V.cote(x, 0); c.fillText(`${x} m`, X, dy + dh + 14); }
    c.textAlign = 'right';
    for (let z = Math.ceil(FZ[0]); z <= FZ[1]; z++) c.fillText(`z ${z}`, cx - 3, V.cote(0, z)[1] + 4);
    for (let y = Math.ceil(FY[0]); y <= FY[1]; y++) c.fillText(`y ${y}`, dx - 3, V.dessus(0, y)[1] + 4);
  }
  function drone(c, P, s, coul, taille, plein) {
    // projeté sur la vue P ; grossi (« taille » mètres de bras), pour qu'on voie l'attitude : de côté, le tangage θ penche les bras
    const R = rot(s[6], s[7], s[8]), o = [s[0], s[2], s[4]], a = taille / Math.SQRT2;
    const rotors = [[a, -a, 0], [-a, -a, 0], [-a, a, 0], [a, a, 0]].map(v => P(app(R, v).map((w, i) => w + o[i])));
    c.strokeStyle = coul; c.fillStyle = coul; c.lineWidth = plein ? 2.5 : 1.2;
    ligne(c, [rotors[0], rotors[2]]); ligne(c, [rotors[1], rotors[3]]);
    rotors.forEach((r, i) => { c.beginPath(); c.arc(r[0], r[1], plein ? 3.5 : 2, 0, 7); i === 0 && plein ? c.stroke() : plein ? c.fill() : c.stroke(); });
    if (plein) { const n = app(R, [0, 0, taille * 1.2]); c.lineWidth = 1.5; ligne(c, [P(o), P(o.map((w, i) => w + n[i]))]); }   // l'axe de poussée
  }
  function scene(cv, e, t) {
    const [c, W, H] = prepare(cv), V = vues(W, H), i = Math.min(t, e.X.length - 1), s = e.X[i], k = couvert(e.cg[Math.min(t, e.cg.length - 1)]);
    const PC = p => V.cote(p[0], p[2]), PD = p => V.dessus(p[0], p[1]), taille = Math.max(0.12, 14 / V.s);
    fond(c, V);
    const b = D.but; c.fillStyle = css('--good');
    for (const [X, Y] of [V.cote(b[0], b[4]), V.dessus(b[0], b[2])]) { c.beginPath(); c.arc(X, Y, 5, 0, 7); c.fill(); }
    for (const [P, frame] of [[PC, V.cadres[0]], [PD, V.cadres[1]]]) {
      c.save(); c.beginPath(); c.rect(...frame.slice(0, 4)); c.clip();
      c.strokeStyle = css('--muted'); c.lineWidth = 1; c.globalAlpha = 0.7; ligne(c, e.X.slice(0, i + 1).map(q => P([q[0], q[2], q[4]]))); c.globalAlpha = 1;
      const S = e.S[Math.min(t, e.S.length - 1)];
      if (t < e.S.length) for (let h = T - 1; h >= 0; h -= 4) { c.globalAlpha = 0.25 + 0.5 * (1 - h / T); drone(c, P, S[h], h < k ? css('--good') : css('--muted'), taille, false); }
      c.globalAlpha = 1; drone(c, P, s, s.some((v, j) => v < LO[j] || v > HI[j]) ? css('--contra') : css('--fg'), taille, true);
      c.restore();
    }
    if (t + 1 >= DEB) {   // le vent souffle selon +x
      const [x, y] = V.cadres[0]; c.strokeStyle = css('--series-1'); c.fillStyle = css('--series-1'); c.lineWidth = 2;
      ligne(c, [[x + 8, y + 16], [x + 34, y + 16]]); c.beginPath(); c.moveTo(x + 38, y + 16); c.lineTo(x + 31, y + 12); c.lineTo(x + 31, y + 20); c.fill();
      c.textAlign = 'left'; c.fillText(`vent ${fmt(D.vent.F, 2)} N`, x + 42, y + 20);
    }
    c.fillStyle = css('--muted'); c.textAlign = 'right';
    if (t < e.cg.length) c.fillText(k >= T ? 'plan couvert sur tout l\'horizon' : `plan couvert sur ${k} pas sur ${T}`, W - 8, 12);
  }

  // les pistes : les variables dont les limites serrent (φ, ψ, q à 0,2), plus z et θ, et la bande des statuts
  const PISTES = [4, 6, 7, 8, 10];
  function pistes(cv, e, t) {
    const [c, W, H] = prepare(cv), n = longueur(e), g = 34, d = 8, hs = 9, hp = (H - 22 - hs - 6) / PISTES.length, Xt = j => g + j / NMAX * (W - g - d);
    PISTES.forEach((v, k) => {
      const y0 = 4 + k * hp, a = LO[v], b = HI[v], m = 0.3 * (b - a), Y = z => y0 + (1 - (Math.max(a - m, Math.min(b + m, z)) - (a - m)) / (b - a + 2 * m)) * (hp - 3);
      hachures(c, g, y0, W - d - g, Y(b) - y0, css('--contra')); hachures(c, g, Y(a), W - d - g, y0 + hp - 3 - Y(a), css('--contra'));
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(NOMS[v], g - 6, Y((a + b) / 2) + 4);
      if (v === 4) { c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.beginPath(); c.moveTo(g, Y(1)); c.lineTo(W - d, Y(1)); c.stroke(); c.setLineDash([]); }
      c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.beginPath(); e.X.forEach((q, j) => c.lineTo(Xt(j), Y(q[v]))); c.stroke();
      c.fillStyle = css('--contra'); e.X.forEach((q, j) => { if (j && (q[v] < a || q[v] > b)) { c.beginPath(); c.arc(Xt(j), Y(q[v]), 2.5, 0, 7); c.fill(); } });
    });
    const y = H - 20 - hs, w = (W - g - d) / NMAX;
    e.st.forEach((st, j) => { c.fillStyle = O.couleurStatut(st); c.globalAlpha = 0.85; c.fillRect(Xt(j), y, Math.max(w - 0.3, 0.5), hs - 1); }); c.globalAlpha = 1;
    c.fillStyle = css('--contra'); e.viol.forEach((vv, j) => { if (vv) c.fillRect(Xt(j + 1) - 1, H - 19, 2.5, 6); });
    c.fillStyle = css('--series-1'); c.fillRect(Xt(DEB) - 1, 2, 2, H - 20);
    if (n < NMAX) { c.strokeStyle = css('--good'); c.lineWidth = 1; c.setLineDash([2, 2]); c.beginPath(); c.moveTo(Xt(n), 4); c.lineTo(Xt(n), H - 20); c.stroke(); c.setLineDash([]); }
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(Math.min(t, NMAX)), 2); c.lineTo(Xt(Math.min(t, NMAX)), H - 18); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 3); c.textAlign = 'right'; c.fillText(`${fmt(NMAX * D.dt, 0)} s`, W - d, H - 3);
  }

  const CHOIX = D.episodes.map(e => [O.TITRES[e.variante] || e.variante, e]);
  const L4 = O.lecteur('l4', CHOIX, (e, t) => {
    scene($('c-3d'), e, t); pistes($('c-pistes3d'), e, t);
    const n = longueur(e), gar = e.st.filter(s => s === 'garanti').length, i = Math.min(t, n - 1);
    const hors = e.X[Math.min(t + 1, e.X.length - 1)].map((v, j) => v < LO[j] || v > HI[j] ? NOMS[j] : null).filter(Boolean);
    $('e4').innerHTML = `${O.DESC[e.variante] || ''} <b>${e.bilan.violations}</b> pas hors limite sur ${n} · ${n < NMAX ? `au but en ${fmt(n * D.dt, 1)} s` : 'pas au but en 6 s'} · pas garantis : ${gar} sur ${n} (${Math.round(gar / n * 100)} %) · agents : ${e.agents[0]} → ${e.agents[1]}.<br>` +
      O.statutTexte(e.st[i]).replace('les six limites', 'les douze limites') + (hors.length ? ` <b>Le pas suivant sort de la limite sur ${hors.join(', ')}.</b>` : '');
  }, true, longueur);

  L4.tout();
})();
