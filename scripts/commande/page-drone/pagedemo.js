// Chapitre 5 : apprendre en regardant un pilote. Données : APP2 (et APP3 s'il existe), écrites par page-drone/apprentissage.py.
(() => {
  const sec = document.getElementById('ch5');
  if (typeof APP2 === 'undefined') { if (sec) sec.hidden = true; return; }
  const O = window.DRONE, { css, fmt, prepare, hachures } = O, $ = id => document.getElementById(id);
  const JEUX = { 2: APP2, 3: typeof APP3 === 'undefined' ? null : APP3 };
  let A = APP2, ik = 0, v = null, plan = 1;
  const varDefaut = a => a.dim === 2 ? 5 : 10;   // θ̇, ou q en 3D : là où les limites serrent
  v = varDefaut(A);
  const COUL = { faux: '--muted', hasard: '--series-2', demo: '--series-1' };
  const NOMC = { faux: 'Modèle faux, puis agents', hasard: 'Agnostique, exploration au hasard', demo: 'Agnostique, par démonstration' };
  const sup = k => `10${k < 0 ? '⁻' : ''}${String(Math.abs(k)).split('').map(c => '⁰¹²³⁴⁵⁶⁷⁸⁹'[c]).join('')}`;

  // ---------- A : ce que le pilote montre, et les agents qui naissent ----------
  // l'étendue d'un axe : les limites, et là où le pilote va vraiment (5 % à 95 % de ses pas) ; le pilote sort souvent des limites
  function etendue(k) {
    const xs = A.demos.flatMap(D => D.X.map(s => s[k])).sort((p, q) => p - q), qu = p => xs.length ? xs[Math.floor(p * (xs.length - 1))] : 0;
    const a = Math.min(A.lo[k], qu(0.05)), b = Math.max(A.hi[k], qu(0.95)), m = 0.08 * (b - a); return [a - m, b + m];
  }
  function carte(cv, j) {
    const [c, W, H] = prepare(cv), I = A.instants[ik], [a, b] = A.plans[j], lo = A.lo, hi = A.hi;
    const [xa, xb] = etendue(a), [ya, yb] = etendue(b), g = 40, d = 8, h0 = 8, h1 = H - 22;
    const X = x => g + (x - xa) / (xb - xa) * (W - g - d), Y = y => h1 - (y - ya) / (yb - ya) * (h1 - h0);
    const kx = (W - g - d) / (xb - xa), ky = (h1 - h0) / (yb - ya);
    c.save(); c.beginPath(); c.rect(g, h0, W - d - g, h1 - h0); c.clip();
    const xl = Math.max(X(lo[a]), g), xh = Math.min(X(hi[a]), W - d), yh = Math.max(Y(hi[b]), h0), yl = Math.min(Y(lo[b]), h1);
    hachures(c, g, h0, xl - g, h1 - h0, css('--contra')); hachures(c, xh, h0, W - d - xh, h1 - h0, css('--contra'));
    hachures(c, xl, h0, xh - xl, yh - h0, css('--contra')); hachures(c, xl, yl, xh - xl, h1 - yl, css('--contra'));
    // les vols du pilote jusqu'ici
    c.lineWidth = 1; c.strokeStyle = css('--muted');
    A.demos.slice(0, I.k).forEach((D, n) => { c.globalAlpha = n === I.k - 1 ? 0.9 : 0.2; c.beginPath(); D.X.forEach(s => c.lineTo(X(s[a]), Y(s[b]))); c.stroke(); });
    c.globalAlpha = 1;
    // les agents : l'ellipse à un écart-type (au moins 2 px, pour qu'on voie les plus fins), foncée si l'agent se sait précis
    const Vs = I.V.slice().sort((p, q) => p - q), rang = x => Vs.length > 1 ? Vs.indexOf(x) / (Vs.length - 1) : 0;
    const ordre = I.carte[j].map((_, n) => n).sort((p, q) => I.V[q] - I.V[p]);   // les moins précis dessous
    ordre.forEach(n => {
      const [mx, my, sxx, sxy, syy] = I.carte[j][n];
      // la covariance en pixels, puis ses axes propres
      const pxx = sxx * kx * kx, pyy = syy * ky * ky, pxy = -sxy * kx * ky, tr = pxx + pyy, de = Math.sqrt(Math.max((pxx - pyy) ** 2 / 4 + pxy * pxy, 0));
      const l1 = Math.max(Math.sqrt(Math.max(tr / 2 + de, 0)), 2), l2 = Math.max(Math.sqrt(Math.max(tr / 2 - de, 0)), 2), ang = 0.5 * Math.atan2(2 * pxy, pxx - pyy);
      const al = 0.25 + 0.7 * (1 - rang(I.V[n]));
      if (rang(I.V[n]) <= 0.5) { c.beginPath(); c.ellipse(X(mx), Y(my), l1, l2, ang, 0, 7); c.globalAlpha = 0.1 + 0.3 * al; c.strokeStyle = css('--series-1'); c.lineWidth = 1; c.stroke(); } 
      c.globalAlpha = 0.4 + 0.6 * al; c.fillStyle = css('--series-1'); c.beginPath(); c.arc(X(mx), Y(my), 2.2, 0, 7); c.fill();
    });
    c.globalAlpha = 1; c.fillStyle = css('--good'); c.beginPath(); c.arc(X(A.but[a]), Y(A.but[b]), 4, 0, 7); c.fill();
    c.restore();
    c.strokeStyle = css('--line'); c.strokeRect(g, h0, W - d - g, h1 - h0);
    c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText(A.noms[a], (g + W - d) / 2, H - 4);
    c.fillText(fmt(xa, 2), g + 12, h1 + 13); c.fillText(fmt(xb, 2), W - d - 14, h1 + 13);
    c.textAlign = 'right'; c.fillText(A.noms[b], g - 6, (h0 + h1) / 2 + 4); c.fillText(fmt(yb, 1), g - 4, h0 + 10); c.fillText(fmt(ya, 1), g - 4, h1);
    c.textAlign = 'left'; c.fillText(`${I.agents} agents`, g + 6, h0 + 14);
  }

  // ---------- B : le modèle seul, sur des vols jamais vus ----------
  const Ks = () => A.instants.map(I => I.k), kmax = () => Math.max(...Ks());
  function axeK(c, W, H, g, d, y1) {
    const Xk = k => g + k / kmax() * (W - g - d); c.fillStyle = css('--muted'); c.textAlign = 'center';
    [0, 5, 10, 15, 20, 25, 30].filter(k => k <= kmax()).forEach(k => c.fillText(String(k), Xk(k), y1 + 14));
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xk(A.instants[ik].k), 4); c.lineTo(Xk(A.instants[ik].k), y1); c.stroke(); return Xk;
  }
  function erreurs(cv) {
    const [c, W, H] = prepare(cv), g = 52, d = 10, y1 = H - 34, Xk = axeK(c, W, H, g, d, y1);
    const refs = [['err_apriori', '« rien ne bouge »', '--muted', [2, 3]], ['err_faux', 'modèle faux seul', '--series-2', [6, 4]], ['err_faux_agents', 'modèle faux + agents', '--series-2', []]].filter(([k]) => A[k]);
    const vals = A.instants.map(I => I.err[v]).concat(refs.map(([k]) => A[k][v])).filter(x => x > 0);
    const hv = Math.log10(Math.max(...vals)) + 0.3, bv = Math.min(Math.log10(Math.min(...vals)) - 0.3, hv - 1.5);
    const Y = x => 44 + (1 - (Math.log10(Math.max(x, 10 ** bv)) - bv) / (hv - bv)) * (y1 - 50);
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (let k = Math.ceil(bv); k <= hv; k++) { c.beginPath(); c.moveTo(g, Y(10 ** k)); c.lineTo(W - d, Y(10 ** k)); c.stroke(); c.fillText(sup(k), g - 6, Y(10 ** k) + 4); }
    refs.forEach(([k, nom, co, dash], n) => {
      c.strokeStyle = css(co); c.lineWidth = 1.5; c.setLineDash(dash); c.beginPath(); c.moveTo(g, Y(A[k][v])); c.lineTo(W - d, Y(A[k][v])); c.stroke();
      const lx = g + 8 + refs.slice(0, n).reduce((t, r) => t + c.measureText(r[1]).width + 36, 0); c.beginPath(); c.moveTo(lx, 30); c.lineTo(lx + 18, 30); c.stroke(); c.setLineDash([]);
      c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(nom, lx + 22, 34);
    });
    c.strokeStyle = css('--series-1'); c.lineWidth = 2; c.beginPath(); A.instants.forEach(I => c.lineTo(Xk(I.k), Y(I.err[v]))); c.stroke();
    c.fillStyle = css('--series-1'); A.instants.forEach(I => { c.beginPath(); c.arc(Xk(I.k), Y(I.err[v]), 3.5, 0, 7); c.fill(); });
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(`${A.noms[v]} : erreur médiane d'un pas, vols de test`, g + 4, 16);
    c.textAlign = 'center'; c.fillText('vols de démonstration vus', (g + W - d) / 2, H - 4);
  }
  function honnetete(cv) {
    const [c, W, H] = prepare(cv), g = 52, d = 10, y1 = H - 34, Xk = axeK(c, W, H, g, d, y1), Y = x => 8 + (1 - x) * (y1 - 14);
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    [0, 0.5, 1].forEach(x => { c.beginPath(); c.moveTo(g, Y(x)); c.lineTo(W - d, Y(x)); c.stroke(); c.fillText(`${x * 100} %`, g - 6, Y(x) + 4); });
    c.strokeStyle = css('--good'); c.setLineDash([4, 3]); c.beginPath(); c.moveTo(g, Y(0.95)); c.lineTo(W - d, Y(0.95)); c.stroke(); c.setLineDash([]);
    const series = [['honnete', css('--series-1'), I => I.honnete[v], `erreur réelle ≤ annoncée, sur ${A.noms[v]}`], ['couverts', css('--fg'), I => I.couverts, 'pas couverts (γ ≥ ½)']];
    series.forEach(([_, co, f, nom], n) => {
      c.strokeStyle = co; c.lineWidth = 2; c.beginPath(); A.instants.forEach(I => c.lineTo(Xk(I.k), Y(f(I)))); c.stroke();
      c.fillStyle = co; A.instants.forEach(I => { c.beginPath(); c.arc(Xk(I.k), Y(f(I)), 3, 0, 7); c.fill(); });
      const lx = W - d - 190; c.fillRect(lx, Y(0.2) + n * 15 - 4, 14, 3); c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(nom, lx + 20, Y(0.2) + n * 15);
    });
    c.textAlign = 'center'; c.fillStyle = css('--muted'); c.fillText('vols de démonstration vus', (g + W - d) / 2, H - 4);
  }

  // ---------- C : sur l'horizon du MPC ----------
  function horizon(cv) {
    const [c, W, H] = prepare(cv), g = 52, d = 10, y1 = H - 34, T = A.T, Xh = h => g + h / T * (W - g - d);
    const L = A.instants.filter(I => I.k > 0), vals = L.flatMap(I => I.horizon.map(x => x[v])).filter(x => x > 0);
    const hv = Math.log10(Math.max(...vals)) + 0.2, bv = Math.min(Math.log10(Math.min(...vals)) - 0.2, hv - 1.5);
    const Y = x => 6 + (1 - (Math.log10(Math.max(x, 10 ** bv)) - bv) / (hv - bv)) * (y1 - 12);
    c.strokeStyle = css('--line'); c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (let k = Math.ceil(bv); k <= hv; k++) { c.beginPath(); c.moveTo(g, Y(10 ** k)); c.lineTo(W - d, Y(10 ** k)); c.stroke(); c.fillText(sup(k), g - 6, Y(10 ** k) + 4); }
    L.forEach((I, n) => {
      const ici = I === A.instants[ik]; c.strokeStyle = css('--series-1'); c.globalAlpha = ici ? 1 : 0.15 + 0.35 * n / L.length; c.lineWidth = ici ? 2.5 : 1;
      c.beginPath(); I.horizon.forEach((x, h) => c.lineTo(Xh(h + 1), Y(x[v]))); c.stroke();
    });
    c.globalAlpha = 1; c.fillStyle = css('--muted'); c.textAlign = 'center';
    [1, 5, 10, 15, 20].forEach(h => c.fillText(String(h), Xh(h), y1 + 14)); c.fillText('pas de l\'horizon (20 ms chacun)', (g + W - d) / 2, H - 4);
    c.textAlign = 'left'; c.fillText(`${A.noms[v]} : écart médian entre le plan prévu et le vrai vol`, g + 4, 16);
  }

  // ---------- D : dans le MPC ----------
  function mpc(cv) {
    const [c, W, H] = prepare(cv), C = A.courbes, noms = Object.keys(C).filter(k => C[k] && C[k].length);
    const met = [['violations', 'pas hors limite par vol', x => x], ['garantis', 'pas garantis (%)', x => x], ['gamma', 'couverture moyenne γ', x => x]];
    const g = 44, d = 10, hb = (H - 40) / met.length, n = Math.max(1, ...noms.map(k => C[k].length)), Xv = i => g + i / Math.max(n - 1, 1) * (W - g - d);
    met.forEach(([cle, titre], m) => {
      const y0 = 6 + m * hb, y1 = y0 + hb - 14, max = Math.max(1e-9, ...noms.flatMap(k => C[k].map(x => x[cle]))), Y = x => y1 - x / max * (y1 - y0 - 12);
      c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(g, y1); c.lineTo(W - d, y1); c.stroke();
      c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(titre, g + 4, y0 + 10); c.textAlign = 'right'; c.fillText(fmt(max, cle === 'gamma' ? 2 : 0), g - 6, Y(max) + 4); c.fillText('0', g - 6, y1 + 4);
      noms.forEach(k => { c.strokeStyle = css(COUL[k]); c.fillStyle = css(COUL[k]); c.lineWidth = 2; c.beginPath(); C[k].forEach((x, i) => c.lineTo(Xv(i), Y(x[cle]))); c.stroke();
        C[k].forEach((x, i) => { c.beginPath(); c.arc(Xv(i), Y(x[cle]), 2.5, 0, 7); c.fill(); }); });
    });
    c.fillStyle = css('--muted'); c.textAlign = 'center'; [0, 4, 9, 14, 19, 24, 29].filter(i => i < n).forEach(i => c.fillText(String(i + 1), Xv(i), H - 18));
    c.fillText('vols pilotés par le contrôleur, dans l\'ordre de l\'apprentissage', (g + W - d) / 2, H - 4);
    $('cles5').innerHTML = Object.keys(NOMC).map(k => C[k] && C[k].length ? `<span><i style="background:var(${COUL[k]})"></i>${NOMC[k]} (${C[k].length} vol${C[k].length > 1 ? 's' : ''})</span>` : `<span style="opacity:.6">${NOMC[k]} : pas encore de vol</span>`).join('');
  }

  // ---------- commandes et texte ----------
  function texte() {
    const I = A.instants[ik], eq = I.equilibre;
    $('e5').innerHTML = `Après <b>${I.k}</b> vol${I.k > 1 ? 's' : ''} de démonstration : ${I.agents} agents ; sur les ${A.tests.pas} pas des vols de test, ${Math.round(I.couverts * 100)} % sont couverts, et sur ${A.noms[v]} l'erreur réelle reste sous l'erreur annoncée dans ${Math.round(I.honnete[v] * 100)} % des pas. ` +
      (eq ? `Le modèle propose un équilibre de ${eq.map(x => fmt(x, 4)).join(', ')} N (vrai : ${fmt(A.uvrai, 4)} N).` : 'Le modèle ne propose encore aucun équilibre utilisable : le contrôleur garderait un régulateur neutre.');
  }
  const tout = () => { carte($('c-carte1'), 0); carte($('c-carte2'), 1); erreurs($('c-erreurs5')); honnetete($('c-honnete5')); horizon($('c-horizon5')); mpc($('c-mpc5')); texte(); };
  function boutons(id, items, get, set) {
    const z = $(id); z.innerHTML = ''; items.forEach(([val, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.dataset.v = val; b.onclick = () => { set(val); maj(); tout(); }; z.append(b); });
    const maj = () => z.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === String(get())))); maj();
  }
  function commandes() {
    boutons('g-k5', A.instants.map((I, n) => [n, String(I.k)]), () => ik, x => { ik = +x; });
    boutons('g-var5', A.noms.map((n, i) => [i, n]), () => v, x => { v = +x; });
    $('t-carte1').textContent = `${A.noms[A.plans[0][0]]} et ${A.noms[A.plans[0][1]]}`; $('t-carte2').textContent = `${A.noms[A.plans[1][0]]} et ${A.noms[A.plans[1][1]]}`;
  }
  if (JEUX[3]) boutons('g-dim5', [[2, '2D'], [3, '3D']], () => A.dim, x => { A = JEUX[x]; ik = Math.min(ik, A.instants.length - 1); v = varDefaut(A); commandes(); });
  else $('g-dim5').hidden = true;
  commandes();
  new ResizeObserver(tout).observe(sec); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', tout);
  ik = A.instants.length - 1; commandes(); tout();
})();
