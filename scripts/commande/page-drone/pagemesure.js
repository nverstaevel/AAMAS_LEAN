// Chapitre 1 : les vols de la mesure (MESURES, écrit par page-drone/donnees_mesure.py). En haut, les 100 vols des agents, un cadre par
// départ ; en dessous, le départ choisi, rejoué avec le plan des agents ou par un autre contrôleur du même départ.
(() => {
  const M = MESURES, O = window.DRONE, { css, fmt, prepare, hachures, couvert } = O, T = DONNEES.T, DT = DONNEES.dt;
  const $ = id => document.getElementById(id), rad = x => fmt(x, 2);
  const DEP = M.agents.map(e => e.depart), NB = DEP.length;
  const NOMS = { apprend: 'Les agents', hybride: 'Hybride (agents + MPC)', mpc_faux: 'MPC, modèle faux', mpc_vrai: 'MPC, vrai modèle', pid: 'PID' };
  const CADRE = { x0: -0.35, x1: 1.1, z0: 0.7, z1: 2.12 };
  let choix = 0;   // 0..9 : un départ ; 10 : le pire vol des cent
  const repere = (W, H, g = 0, h = 0) => { const s = Math.min((W - 2 * g) / (CADRE.x1 - CADRE.x0), (H - 2 * h) / (CADRE.z1 - CADRE.z0)), mx = (W - s * (CADRE.x1 - CADRE.x0)) / 2, mz = (H - s * (CADRE.z1 - CADRE.z0)) / 2;
    return { X: x => mx + (x - CADRE.x0) * s, Z: z => H - mz - (z - CADRE.z0) * s, s }; };
  function fond(c, W, H, R) {
    hachures(c, 0, 0, W, R.Z(2), css('--contra'));
    c.strokeStyle = css('--good'); c.lineWidth = 1; c.beginPath(); c.arc(R.X(0), R.Z(1), 0.1 * R.s, 0, 7); c.stroke(); c.fillStyle = css('--good'); c.beginPath(); c.arc(R.X(0), R.Z(1), 2.5, 0, 7); c.fill();
  }
  function trait(c, R, x, z, n = x.length) { c.beginPath(); for (let j = 0; j < n; j++) c.lineTo(R.X(x[j]), R.Z(z[j])); c.stroke(); }

  // ---------- les cent vols ----------
  const de = k => k < NB ? M.cent.filter(v => v.d === DEP[k]) : M.cent.filter(v => v.g === M.pire.graine && v.d === M.pire.depart);
  const genre = e => { const s = e.X[0], ou = s[0] > 0.5 ? 'loin du but' : s[0] > 0.3 ? 'de côté' : 'presque au-dessus'; return ou + (Math.abs(s[4]) > 0.15 ? ', penché' : ''); };
  const cartes = $('cartes-mesure'), boutons = [...DEP.map((_, k) => k), NB].map(k => {
    const b = document.createElement('button'), V = de(k), sortis = V.filter(v => v.f.length).length; b.type = 'button'; b.className = 'mini';
    b.innerHTML = k < NB ? `<b>${k + 1}. ${genre(M.agents[k])}</b><canvas aria-hidden="true"></canvas><span>${sortis ? `${sortis} vol${sortis > 1 ? 's' : ''} sur ${V.length} hors limite` : 'aucune sortie'}</span>`
      : `<b>Le pire des cent</b><canvas aria-hidden="true"></canvas><span>${V[0].f.length} pas hors limite</span>`;
    b.onclick = () => { choix = k; choisit(); }; cartes.append(b); return { b, k, cv: b.querySelector('canvas'), V };
  });
  function mini({ cv, V }) {
    const [c, W, H] = prepare(cv), R = repere(W, H, 2, 2); fond(c, W, H, R);
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.globalAlpha = V.length > 1 ? 0.35 : 0.8; V.forEach(v => trait(c, R, v.x, v.z)); c.globalAlpha = 1;
    c.fillStyle = css('--contra'); V.forEach(v => v.f.forEach(j => { c.beginPath(); c.arc(R.X(v.x[j + 1]), R.Z(v.z[j + 1]), 2, 0, 7); c.fill(); }));
  }

  // ---------- le départ choisi ----------
  const vols = () => choix < NB ? { apprend: M.agents[choix], ...Object.fromEntries(Object.entries(M.autres).map(([v, l]) => [v, l[choix]])) }
    : { apprend: M.pire, ...Object.fromEntries(Object.entries(M.autres).filter(([v]) => v !== 'hybride').map(([v, l]) => [v, l.find(e => e.depart === M.pire.depart)])) };
  function scene(cv, e, t) {
    const [c, W, H] = prepare(cv), R = repere(W, H, 6, 14), s = e.X[t]; fond(c, W, H, R);
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.globalAlpha = 0.4; trait(c, R, e.X.map(q => q[0]), e.X.map(q => q[2]));
    c.globalAlpha = 1; c.strokeStyle = css('--fg'); c.lineWidth = 1.8; trait(c, R, e.X.map(q => q[0]), e.X.map(q => q[2]), t + 1);
    c.fillStyle = css('--contra'); e.franc.forEach((f, j) => { if (f && j < t) { c.beginPath(); c.arc(R.X(e.X[j + 1][0]), R.Z(e.X[j + 1][2]), 2.5, 0, 7); c.fill(); } });
    if (e.S) { const k = couvert(e.cg[t]); for (let h = T - 1; h >= 0; h -= 3) { c.globalAlpha = 0.2 + 0.5 * (1 - h / T); O.drone(c, R, e.S[t][h], h < k ? css('--good') : css('--muted'), 18, false); } c.globalAlpha = 1; }
    O.drone(c, R, s, t && e.franc[t - 1] ? css('--contra') : css('--fg'), 18, true);
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('z = 2 m : limite haute', 8, R.Z(2) + 14); c.textAlign = 'center'; c.fillText('but', R.X(0), R.Z(1) + 0.1 * R.s + 14);
  }
  // x et z vers le but, θ et θ̇ entre leurs murs. Échelle de temps : le plus long des vols du départ choisi.
  const PISTES = [[0, 'x', -0.3, 1.1], [2, 'z', 0.7, 2.15], [4, 'θ', -0.26, 0.26], [5, 'θ̇', -2.1, 2.1]];
  function pistes(cv, e, t) {
    const [c, W, H] = prepare(cv), g = 46, d = 8, bas = 18, h = (H - bas) / 4, N = Math.max(...Object.values(vols()).map(v => v.st.length)), Xt = j => g + j / N * (W - g - d), LO = DONNEES.lo, HI = DONNEES.hi;
    PISTES.forEach(([v, nom, a, b], k) => {
      const y0 = k * h + 4, hp = h - 8, Y = q => y0 + (1 - (Math.max(a, Math.min(b, q)) - a) / (b - a)) * hp;
      if (HI[v] < b) hachures(c, g, y0, W - g - d, Y(HI[v]) - y0, css('--contra')); if (LO[v] > a) hachures(c, g, Y(LO[v]), W - g - d, y0 + hp - Y(LO[v]), css('--contra'));
      if (v < 4) { c.strokeStyle = css('--good'); c.lineWidth = 1; c.setLineDash([3, 3]); c.beginPath(); c.moveTo(g, Y(DONNEES.but[v])); c.lineTo(W - d, Y(DONNEES.but[v])); c.stroke(); c.setLineDash([]); }
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(nom, g - 30, y0 + hp / 2 + 4);
      for (const q of v < 4 ? [DONNEES.but[v]] : [LO[v], HI[v]]) c.fillText(fmt(q, v === 4 ? 1 : 0), g - 5, Y(q) + 4);
      if (e.S && v >= 4) { const k2 = Math.max(couvert(e.cg[t]), 1); c.save(); c.beginPath(); c.rect(g, y0, W - g - d, hp); c.clip(); c.fillStyle = css('--tube'); c.beginPath();
        for (let i = 0; i < k2; i++) c.lineTo(Xt(t + i + 1), Y(e.S[t][i][v] + e.M[t][i][v])); for (let i = k2 - 1; i >= 0; i--) c.lineTo(Xt(t + i + 1), Y(e.S[t][i][v] - e.M[t][i][v])); c.closePath(); c.fill(); c.restore(); }
      c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.beginPath(); e.X.forEach((q, j) => c.lineTo(Xt(j), Y(q[v]))); c.stroke();
      c.fillStyle = css('--contra'); e.X.forEach((q, j) => { if (j && Math.max(q[v] - HI[v], LO[v] - q[v]) / ((HI[v] - LO[v]) / 2) > 0.01) { c.beginPath(); c.arc(Xt(j), Y(q[v]), 2.5, 0, 7); c.fill(); } });
    });
    const n = e.st.length; c.strokeStyle = css('--good'); c.setLineDash([2, 2]); c.beginPath(); c.moveTo(Xt(n), 4); c.lineTo(Xt(n), H - bas); c.stroke(); c.setLineDash([]);
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(t), 2); c.lineTo(Xt(t), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 4); c.textAlign = 'right'; c.fillText(`${fmt(N * DT, 1)} s`, W - d, H - 4);
  }
  const listes = Object.keys(NOMS).map(v => [NOMS[v], vols()[v]]);
  const L = O.lecteur('lm', listes, (e, t) => {
    scene($('c-vol'), e, t); pistes($('c-volpistes'), e, t);
    const n = e.st.length, f = e.franc.filter(Boolean).length, gar = e.st.filter(s => s === 'garanti').length, s = e.X[0], sec = e.st.filter(x => x === 'secours').length;
    $('em').innerHTML = `<b>${NOMS[e.variante]}</b>, départ ${e.depart} (x = ${rad(s[0])} m, z = ${rad(s[2])} m, θ = ${rad(s[4])} rad) : au but en ${fmt(n * DT, 2)} s ; ${f ? `<b>${f} pas au-delà de 1 %</b> d'une limite` : 'aucun pas au-delà de 1 % d\'une limite'}` +
      (e.variante === 'apprend' || e.variante === 'hybride' ? ` ; ${gar} pas garantis sur ${n}` : '') + (e.variante === 'hybride' ? `, ${sec} joué${sec > 1 ? 's' : ''} par le MPC` : '') + `. À ce pas : ${O.statutTexte(e.st[t])}`;
  }, true, e => e.st.length, { titre: 'Contrôleur', calme: true });
  function choisit() {
    const V = vols(); Object.keys(NOMS).forEach((v, i) => { listes[i][1] = V[v]; }); const bs = $('lm').querySelectorAll('.choix button');
    Object.keys(NOMS).forEach((v, i) => { bs[i].hidden = !V[v]; }); if (!listes[L.i][1]) L.i = 0;
    boutons.forEach(x => x.b.setAttribute('aria-pressed', String(x.k === choix))); if (L.lecture) L.bascule(); L.t = 0; L.maj();
  }
  const minis = () => boutons.forEach(mini);
  new ResizeObserver(() => { minis(); L.tout(); }).observe(cartes); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { minis(); L.tout(); });
  choisit(); minis();
})();
