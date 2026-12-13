// Chapitre 5 : le drone en trois dimensions. Les vols de la mesure 3D (DONNEES3D, écrit par page-drone/trace_mesure3d.py), dans une vue
// en perspective qu'on fait tourner au doigt ou à la souris ; en haut, un cadre par départ avec les cinq vols des agents superposés.
(() => {
  if (typeof DONNEES3D === 'undefined') { const s = document.getElementById('ch4'); if (s) s.hidden = true; return; }
  const D = DONNEES3D, O = window.DRONE, { css, fmt, prepare, hachures } = O, LO = D.lo, HI = D.hi, $ = id => document.getElementById(id);
  const NOMS = ['x', 'ẋ', 'y', 'ẏ', 'z', 'ż', 'φ', 'θ', 'ψ', 'p', 'q', 'r'], DEP = D.agents.map(e => e.depart);
  [D.agents, ...Object.values(D.autres)].flat().forEach(e => { e.calme = true; });   // sans vent
  const QUI = { apprend: 'Les agents', a_priori: 'Modèle faux seul', vrai: 'Notre contrôleur, vrai modèle', mpc_vrai: 'MPC du banc, vrai modèle', pid: 'PID du banc' };
  let az = -0.6, el = 0.38, choix = 0;

  // la caméra : en orbite autour du milieu de la scène. Rend [X, Y, profondeur]
  const C = [0, 0, 1.4];
  function camera(W, H, k = 1) {
    const ca = Math.cos(az), sa = Math.sin(az), ce = Math.cos(el), se = Math.sin(el), f = Math.min(W / 3.1, H / 2.5) * 5 * k;
    return p => { const x = p[0] - C[0], y = p[1] - C[1], z = p[2] - C[2], u = ca * x + sa * y, v = -sa * x + ca * y, d = 5 + ce * v - se * z; return [W / 2 + f * u / d, H / 2 - f * (se * v + ce * z) / d, d]; };
  }
  const ligne = (c, pts) => { c.beginPath(); pts.forEach(p => c.lineTo(p[0], p[1])); c.stroke(); };
  function decor(c, P, detail) {
    // le plan du but (z = 1), quadrillé tous les 0,5 m, et la limite haute (z = 2) en rouge
    c.lineWidth = 1; c.strokeStyle = css('--line'); for (let a = -1; a <= 1.01; a += detail ? 0.5 : 1) { ligne(c, [P([a, -1, 1]), P([a, 1, 1])]); ligne(c, [P([-1, a, 1]), P([1, a, 1])]); }
    const haut = [[-1, -1, 2], [1, -1, 2], [1, 1, 2], [-1, 1, 2], [-1, -1, 2]].map(P);
    c.fillStyle = css('--contra'); c.globalAlpha = 0.08; c.beginPath(); haut.forEach(p => c.lineTo(p[0], p[1])); c.fill(); c.globalAlpha = 0.6; c.strokeStyle = css('--contra'); ligne(c, haut); c.globalAlpha = 1;
    if (detail) { c.strokeStyle = css('--line'); for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) ligne(c, [P([a, b, 1]), P([a, b, 2])]); }
    const b = P([0, 0, 1]); c.fillStyle = css('--good'); c.beginPath(); c.arc(b[0], b[1], detail ? 5 : 3, 0, 7); c.fill();
  }
  function rot(phi, th, psi) {   // Rz(ψ) Ry(θ) Rx(φ), comme csRotXYZ du banc
    const [cf, sf, ct, st, cp, sp] = [Math.cos(phi), Math.sin(phi), Math.cos(th), Math.sin(th), Math.cos(psi), Math.sin(psi)];
    return [[cp * ct, cp * st * sf - sp * cf, cp * st * cf + sp * sf], [sp * ct, sp * st * sf + cp * cf, sp * st * cf - cp * sf], [-st, ct * sf, ct * cf]];
  }
  function drone(c, P, o, ang, coul, plein) {   // grossi : 17 cm de bras au lieu de 4 environ, pour qu'on voie son attitude
    const R = rot(...ang), a = plein ? 0.12 : 0.07, q = v => P(R.map((l, i) => o[i] + l[0] * v[0] + l[1] * v[1] + l[2] * v[2]));
    c.strokeStyle = coul; c.lineWidth = plein ? 3 : 1.2; const r = [[a, -a, 0], [-a, -a, 0], [-a, a, 0], [a, a, 0]]; ligne(c, [q(r[0]), q(r[2])]); ligne(c, [q(r[1]), q(r[3])]);
    if (!plein) return; c.lineWidth = 1.6;
    r.forEach(([x, y]) => { const pts = []; for (let i = 0; i <= 16; i++) { const w = i / 16 * 2 * Math.PI; pts.push(q([x + 0.065 * Math.cos(w), y + 0.065 * Math.sin(w), 0.015])); } c.fillStyle = css('--surface'); c.globalAlpha = 0.7; c.beginPath(); pts.forEach(p => c.lineTo(p[0], p[1])); c.fill(); c.globalAlpha = 1; ligne(c, pts); });
    ligne(c, [q([0, 0, 0]), q([0, 0, 0.16])]);
  }
  const pos = s => [s[0], s[2], s[4]];
  function scene(cv, e, t) {
    const [c, W, H] = prepare(cv), P = camera(W, H), s = e.X[t], o = pos(s); decor(c, P, true);
    c.strokeStyle = css('--muted'); c.lineWidth = 1.2; c.globalAlpha = 0.35; ligne(c, e.X.slice(0, t + 1).map(q => P([q[0], q[2], 1])));   // la trace au sol, sur le plan du but
    c.globalAlpha = 0.45; ligne(c, e.X.map(q => P(pos(q)))); c.setLineDash([3, 3]); ligne(c, [P(o), P([o[0], o[1], 1])]); c.setLineDash([]); c.globalAlpha = 1;
    c.strokeStyle = css('--fg'); c.lineWidth = 2.2; ligne(c, e.X.slice(0, t + 1).map(q => P(pos(q))));
    c.fillStyle = css('--contra'); e.franc.forEach((f, j) => { if (f && j < t) { const p = P(pos(e.X[j + 1])); c.beginPath(); c.arc(p[0], p[1], 3, 0, 7); c.fill(); } });
    if (e.S) for (let i = D.HP.length - 1; i >= 0; i--) { const g = e.S[t][i]; c.globalAlpha = 0.75 - 0.1 * i; drone(c, P, g.slice(0, 3), g.slice(3), D.HP[i] < e.k[t] ? css('--good') : css('--muted'), false); }
    c.globalAlpha = 1; drone(c, P, o, [s[6], s[7], s[8]], t && e.franc[t - 1] ? css('--contra') : css('--fg'), true);
    c.fillStyle = css('--muted'); c.textAlign = 'left'; let p = P([1, -1, 2]); c.fillText('z = 2 m, limite haute', Math.min(p[0] + 4, W - 130), p[1] - 5); p = P([0, 0, 1]); c.fillText('but, z = 1 m', p[0] + 9, p[1] + 14);
    for (const [q, n] of [[[1.1, 0, 1], 'x'], [[0, 1.1, 1], 'y']]) { const w = P(q); c.fillText(n, w[0], w[1]); }
    if (e.k && t < e.k.length) { c.textAlign = 'right'; c.fillText(e.k[t] >= D.T ? 'plan couvert sur tout l\'horizon' : `plan couvert sur ${e.k[t]} pas sur ${D.T}`, W - 8, H - 8); }
  }
  const cam = $('c-3d'); let tire = null; cam.style.touchAction = 'pan-y'; cam.style.cursor = 'grab';
  cam.addEventListener('pointerdown', ev => { tire = [ev.clientX, ev.clientY, az, el]; try { cam.setPointerCapture(ev.pointerId); } catch (_) {} });
  cam.addEventListener('pointermove', ev => { if (tire) { az = tire[2] - (ev.clientX - tire[0]) / 150; el = Math.max(0.02, Math.min(1.5, tire[3] + (ev.clientY - tire[1]) / 150)); L.tout(); minis(); } });
  for (const n of ['pointerup', 'pointercancel']) cam.addEventListener(n, () => { tire = null; });

  // les limites qui serrent : les trois angles et leurs vitesses
  const PISTES = [6, 7, 8, 9, 10, 11];
  function pistes(cv, e, t) {
    const [c, W, H] = prepare(cv), g = 46, d = 8, bas = 18, h = (H - bas) / PISTES.length, N = Math.max(...Object.values(vols()).filter(v => /mpc|pid/.test(e.variante) || !/mpc|pid/.test(v.variante)).map(v => v.n)), Xt = j => g + j / N * (W - g - d);
    PISTES.forEach((v, k) => {
      const y0 = k * h + 3, hp = h - 6, b = HI[v] * 1.35, Y = q => y0 + (1 - (Math.max(-b, Math.min(b, q)) + b) / (2 * b)) * hp;
      hachures(c, g, y0, W - g - d, Y(HI[v]) - y0, css('--contra')); hachures(c, g, Y(LO[v]), W - g - d, y0 + hp - Y(LO[v]), css('--contra'));
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(NOMS[v], g - 30, y0 + hp / 2 + 4); for (const q of [LO[v], HI[v]]) c.fillText(fmt(q, v < 9 ? 1 : 0), g - 5, Y(q) + 4);
      c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.beginPath(); e.X.forEach((q, j) => c.lineTo(Xt(j), Y(q[v]))); c.stroke();
      c.fillStyle = css('--contra'); e.X.forEach((q, j) => { if (j && Math.abs(q[v]) > HI[v] * 1.01) { c.beginPath(); c.arc(Xt(j), Y(q[v]), 2.5, 0, 7); c.fill(); } });
    });
    c.strokeStyle = css('--good'); c.lineWidth = 1; c.setLineDash([2, 2]); c.beginPath(); c.moveTo(Xt(e.n), 4); c.lineTo(Xt(e.n), H - bas); c.stroke(); c.setLineDash([]);
    c.strokeStyle = css('--fg'); c.beginPath(); c.moveTo(Xt(t), 2); c.lineTo(Xt(t), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 4); c.textAlign = 'right'; c.fillText(`${fmt(N * D.dt, 1)} s`, W - d, H - 4);
  }

  const auBut = e => Math.hypot(...e.X[e.X.length - 1].map((v, i) => v - (i === 4 ? 1 : 0))) < 0.12;
  const vols = () => ({ apprend: D.agents[choix], ...Object.fromEntries(Object.entries(D.autres).map(([v, l]) => [v, l[choix]])) });
  const boutons = DEP.map((d, k) => {
    const b = document.createElement('button'), V = D.cinquante.filter(v => v.d === d), n = V.filter(v => v.f.length).length, s = D.agents[k].X[0]; b.type = 'button'; b.className = 'mini';
    b.innerHTML = `<b>${k + 1}. ${fmt(Math.hypot(s[0], s[2]), 1)} m de côté${Math.max(Math.abs(s[6]), Math.abs(s[7])) > 0.15 ? ', penché' : ''}</b><canvas aria-hidden="true"></canvas><span>${n ? `${n} vol${n > 1 ? 's' : ''} sur ${V.length} hors limite` : 'aucune sortie'}</span>`;
    b.onclick = () => { choix = k; choisit(); }; $('cartes-3d').append(b); return { b, k, V, cv: b.querySelector('canvas') };
  });
  const minis = () => boutons.forEach(({ cv, V }) => {
    const [c, W, H] = prepare(cv), P = camera(W, H, 1.1); decor(c, P, false); c.strokeStyle = css('--fg'); c.lineWidth = 1.1; c.globalAlpha = 0.55; V.forEach(v => ligne(c, v.p.map(P))); c.globalAlpha = 1;
    c.fillStyle = css('--contra'); V.forEach(v => v.f.forEach(j => { const p = P(v.p[j + 1]); c.beginPath(); c.arc(p[0], p[1], 2, 0, 7); c.fill(); }));
  });
  const listes = Object.keys(QUI).map(v => [QUI[v], vols()[v]]);
  const L = O.lecteur('l4', listes, (e, t) => {
    scene(cam, e, t); pistes($('c-pistes3d'), e, t);
    const f = e.franc.filter(Boolean).length, gar = e.st.filter(s => s === 'garanti').length, s = e.X[t + 1], hors = s.map((v, j) => v < LO[j] || v > HI[j] ? NOMS[j] : null).filter(Boolean);
    $('e4').innerHTML = `<b>${QUI[e.variante]}</b>, départ ${choix + 1} : ${auBut(e) ? `au but en ${fmt(e.n * D.dt, 2)} s` : e.n < 300 ? `arrêté à ${fmt(e.n * D.dt, 2)} s` : 'pas au but en 6 s'} ; ${f ? `<b>${f} pas au-delà de 1 %</b> d'une limite` : 'aucun pas au-delà de 1 % d\'une limite'}` +
      (e.variante === 'apprend' ? ` ; ${gar} pas garantis sur ${e.n}. À ce pas : ${O.statutTexte(e.st[t]).replace('les six limites', 'les douze limites')}` : '.') + (hors.length ? ` <b>Le pas suivant sort sur ${hors.join(', ')}.</b>` : '');
  }, true, e => e.n, { titre: 'Contrôleur', calme: true });
  function choisit() { const V = vols(); Object.keys(QUI).forEach((v, i) => { listes[i][1] = V[v]; }); boutons.forEach(x => x.b.setAttribute('aria-pressed', String(x.k === choix))); if (L.lecture) L.bascule(); L.t = 0; L.maj(); }
  new ResizeObserver(() => { minis(); L.tout(); }).observe($('cartes-3d')); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { minis(); L.tout(); });
  choisit(); minis();
})();
