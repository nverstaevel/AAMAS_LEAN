// Commande apprise : rejoue des épisodes enregistrés (DONNEES, écrit par page/trace.py) dans trois vues synchronisées.
(() => {
  const D = DONNEES, B = D.borne, T = D.T, NOMS = ['x', 'ẋ', 'θ', 'θ̇'], UNITES = ['m', 'm/s', 'rad', 'rad/s'];
  const $ = id => document.getElementById(id);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  let ep = 0, t = 0, lecture = false, vitesse = 5, varC = 2, proj = 'th', acc = 0, survol = null;

  // ---------- outils ----------
  function prepare(cv) {
    const r = cv.getBoundingClientRect(), k = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cv.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, r.width, r.height);
    return [c, r.width, r.height];
  }
  const rgb = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(x => x + x).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
  function critCouleur(c) {   // échelle séquentielle à une teinte, de nulle à 1,5 et plus
    const R = [0, 1, 2, 3, 4].map(i => rgb(css('--crit-' + i))), v = Math.min(Math.max(c, 0), 1.5) / 1.5 * 4;
    const i = Math.min(3, Math.floor(v)), f = v - i, a = R[i], b = R[i + 1];
    return `rgb(${a.map((x, j) => Math.round(x + (b[j] - x) * f)).join(',')})`;
  }
  const fmtC = c => c > 1.5 ? 'plus de 1,5' : fmt(c, 2);
  const fmt = (x, n = 2) => x.toLocaleString('fr-FR', { maximumFractionDigits: n, minimumFractionDigits: n });
  const episode = () => D.episodes[ep];
  const modele = e => D.modeles.find(m => m.cle === e.modele) || D.modeles[D.modeles.length - 1];
  const couvert = p => { let k = 0; while (k < T && p.g[k] >= 0.5) k++; return k; };   // les premiers pas couverts du plan
  const enRepli = st => st.startsWith('repli') || st === 'invérifié';
  const statutDe = (e, t) => e.viol[t] ? 'viol' : e.pas[t].st === 'garanti' ? 'ok' : enRepli(e.pas[t].st) ? 'repli' : 'nominal';
  function hachures(c, x, y, w, h, coul) {
    c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.fillStyle = css('--contra-soft'); c.fillRect(x, y, w, h);
    c.strokeStyle = coul; c.globalAlpha = 0.35; c.lineWidth = 1;
    for (let k = -h; k < w + h; k += 8) { c.beginPath(); c.moveTo(x + k, y + h); c.lineTo(x + k + h, y); c.stroke(); }
    c.restore();
  }

  // ---------- les fantômes de l'horizon ----------
  function scene() {
    const [c, W, H] = prepare($('c-scene')), e = episode(), p = e.pas[Math.min(t, e.pas.length - 1)], s = e.X[t];
    const sx = W / 5.6, x0 = W / 2, sol = H * 0.78, L = 1.0 * sx * 1.4, X = x => x0 + x * sx;
    // rail, zones interdites |x| > 2, but
    c.strokeStyle = css('--line'); c.lineWidth = 2; c.beginPath(); c.moveTo(X(-2.7), sol); c.lineTo(X(2.7), sol); c.stroke();
    hachures(c, X(-2.8), sol - 6, X(-2) - X(-2.8), 12, css('--contra')); hachures(c, X(2), sol - 6, X(2.8) - X(2), 12, css('--contra'));
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body'); c.textAlign = 'center';
    c.fillText('|x| ≤ 2', X(-2.25), sol + 22); c.fillText('|x| ≤ 2', X(2.25), sol + 22);
    c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.beginPath(); c.moveTo(X(D.but[0]), sol + 8); c.lineTo(X(D.but[0]), sol - L - 20); c.stroke(); c.setLineDash([]);
    c.fillStyle = css('--good'); c.fillText('but', X(D.but[0]), sol - L - 26);
    const pose = (st, alpha, coul, plein) => {
      const cx = X(st[0]), th = st[2], px = cx + Math.sin(th) * L, py = sol - 12 - Math.cos(th) * L;
      c.globalAlpha = alpha; c.strokeStyle = coul; c.fillStyle = coul; c.lineWidth = plein ? 4 : 2;
      if (plein) c.fillRect(cx - 22, sol - 24, 44, 22); else c.strokeRect(cx - 22, sol - 24, 44, 22);
      c.beginPath(); c.moveTo(cx, sol - 12); c.lineTo(px, py); c.stroke();
      c.beginPath(); c.arc(px, py, plein ? 6 : 4, 0, 7); plein ? c.fill() : c.stroke(); c.globalAlpha = 1;
    };
    // cône des angles permis, |θ| ≤ 0,18, autour du chariot présent
    const cx = X(s[0]); c.fillStyle = css('--good-soft'); c.beginPath(); c.moveTo(cx, sol - 12);
    c.arc(cx, sol - 12, L + 14, -Math.PI / 2 - B[2], -Math.PI / 2 + B[2]); c.closePath(); c.fill();
    const k = couvert(p);
    for (let h = T - 1; h >= 0; h -= 2) pose(p.S[h], 0.12 + 0.45 * (1 - h / T), h < k ? css('--good') : css('--muted'), false);
    const v = Math.abs(s[2]) > B[2] || Math.abs(s[0]) > B[0];
    pose(s, 1, v ? css('--contra') : css('--fg'), true);
    // la force appliquée
    const u = e.A[Math.min(t, e.A.length - 1)] || 0, fl = u / 10 * 60;
    c.strokeStyle = css('--series-1'); c.fillStyle = css('--series-1'); c.lineWidth = 3;
    c.beginPath(); c.moveTo(cx, sol - 13); c.lineTo(cx + fl, sol - 13); c.stroke();
    if (Math.abs(fl) > 4) { c.beginPath(); c.moveTo(cx + fl, sol - 13); c.lineTo(cx + fl - Math.sign(fl) * 8, sol - 18); c.lineTo(cx + fl - Math.sign(fl) * 8, sol - 8); c.fill(); }
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.font = '12px ' + css('--font-body');
    c.fillText(`force ${fmt(u, 1)} N · θ = ${fmt(s[2], 3)} rad`, 10, 18);
    c.fillText(k >= T ? 'plan couvert sur tout l\'horizon' : `plan couvert sur ${k} pas sur ${T}`, 10, 34);
  }

  // ---------- le couloir ----------
  function couloir() {
    const [c, W, H] = prepare($('c-couloir')), e = episode(), p = e.pas[Math.min(t, e.pas.length - 1)];
    const PASSE = 30, n = PASSE + T, g = 44, d = 10, hy = 14, bas = 24;
    const b = B[varC], lim = 1.7 * b, Xt = i => g + (i + PASSE) / n * (W - g - d), Y = v => hy + (1 - (Math.max(-lim, Math.min(lim, v)) + lim) / (2 * lim)) * (H - hy - bas);
    hachures(c, g, hy, W - g - d, Y(b) - hy, css('--contra')); hachures(c, g, Y(-b), W - g - d, H - bas - Y(-b), css('--contra'));
    c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(g, Y(0)); c.lineTo(W - d, Y(0)); c.stroke();
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body'); c.textAlign = 'right';
    c.fillText(fmt(b, 2), g - 4, Y(b) + 4); c.fillText(fmt(-b, 2), g - 4, Y(-b) + 4); c.fillText('0', g - 4, Y(0) + 4);
    c.textAlign = 'left'; c.fillText(`${NOMS[varC]} (${UNITES[varC]})`, g + 4, hy + 12);
    // le tube : couvert (garanti) en bleu, hors couverture en gris
    const k = couvert(p);
    for (const [a, z, coul] of [[0, Math.min(k, T), css('--tube')], [Math.max(k - 1, 0), T, 'rgba(128,128,128,0.15)']]) {
      if (z - a < 1) continue; c.fillStyle = coul; c.beginPath();
      for (let h = a; h < z; h++) c.lineTo(Xt(h + 1), Y(p.S[h][varC] + p.M[h][varC]));
      for (let h = z - 1; h >= a; h--) c.lineTo(Xt(h + 1), Y(p.S[h][varC] - p.M[h][varC]));
      c.closePath(); c.fill();
    }
    // le passé
    c.strokeStyle = css('--fg'); c.lineWidth = 2; c.beginPath();
    for (let i = Math.max(0, t - PASSE); i <= t; i++) c.lineTo(Xt(i - t), Y(e.X[i][varC])); c.stroke();
    // le plan
    c.strokeStyle = css('--series-1'); c.setLineDash([5, 4]); c.beginPath(); c.moveTo(Xt(0), Y(e.X[t][varC]));
    for (let h = 0; h < T; h++) c.lineTo(Xt(h + 1), Y(p.S[h][varC])); c.stroke(); c.setLineDash([]);
    // ce qui s'est vraiment passé ensuite
    if ($('k-vecu').checked) {
      c.strokeStyle = css('--series-2'); c.lineWidth = 1.5; c.beginPath();
      for (let h = 0; h <= T && t + h < e.X.length; h++) c.lineTo(Xt(h), Y(e.X[t + h][varC])); c.stroke();
    }
    // la contrainte qui décide, si c'est celle-ci
    if (p.cause && p.cause[1] === varC) {
      const h = p.cause[0] - 1, x = Xt(h + 1), y = Y(p.S[h][varC]);
      c.strokeStyle = css('--contra'); c.lineWidth = 2; c.beginPath(); c.arc(x, y, 9, 0, 7); c.stroke();
      c.fillStyle = css('--contra'); c.textAlign = x > W * 0.7 ? 'right' : 'left';
      c.fillText(`décide · prix ${fmt(p.cause[2], 1)}`, x + (x > W * 0.7 ? -12 : 12), y - 10);
    }
    // présent, axe du temps
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(0), hy); c.lineTo(Xt(0), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'center';
    c.fillText('maintenant', Xt(0), H - 8); c.fillText('−2 s', Xt(-PASSE), H - 8); c.fillText(`+${fmt(T / 15, 1)} s`, Xt(T), H - 8);
  }

  // ---------- la carte des agents ----------
  const PROJ = { th: { i: [2, 3], cov: 'th', bornes: [0.23, 2.3], noms: ['θ (rad)', 'θ̇ (rad/s)'] }, x: { i: [0, 1], cov: 'x', bornes: [2.6, 2.6], noms: ['x (m)', 'ẋ (m/s)'] } };
  function repere(W, H, pr) {
    const m = 30, sx = (W - 2 * m) / (2 * pr.bornes[0]), sy = (H - 2 * m) / (2 * pr.bornes[1]);
    return { X: v => W / 2 + v * sx, Y: v => H / 2 - v * sy, sx, sy, m };
  }
  function ellipse(c, R, mu, cov) {
    const [a, b, , d] = cov, tr = (a + d) / 2, det = Math.sqrt(Math.max(((a - d) / 2) ** 2 + b * b, 0)), l1 = tr + det, l2 = Math.max(tr - det, 1e-12);
    const ang = Math.atan2(l1 - a, b || 1e-12);
    c.save(); c.translate(R.X(mu[0]), R.Y(mu[1])); c.scale(R.sx, -R.sy); c.rotate(b === 0 && a >= d ? 0 : ang);
    c.beginPath(); c.ellipse(0, 0, Math.sqrt(Math.max(l1, 0)), Math.sqrt(l2), 0, 0, 7); c.restore();
  }
  function dessineAgents(c, W, H, mod, pr, crit, utilises) {
    const R = repere(W, H, pr), A = mod.agents, [i0, i1] = pr.i;
    // murs
    const bx = B[i0], by = B[i1];
    hachures(c, 0, 0, R.X(-bx), H, css('--contra')); hachures(c, R.X(bx), 0, W - R.X(bx), H, css('--contra'));
    hachures(c, R.X(-bx), 0, R.X(bx) - R.X(-bx), R.Y(by), css('--contra')); hachures(c, R.X(-bx), R.Y(-by), R.X(bx) - R.X(-bx), H - R.Y(-by), css('--contra'));
    c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(R.X(0), 0); c.lineTo(R.X(0), H); c.moveTo(0, R.Y(0)); c.lineTo(W, R.Y(0)); c.stroke();
    // chaque agent est un point à son centre, d'autant plus gros qu'il a vu de points ; sa région (l'ellipse à 1σ) n'est
    // tracée que pour l'agent survolé : projetées, les régions se recouvrent toutes
    const ordre = A.id.map((_, j) => j).sort((a, b) => (crit(A.id[a]) - crit(A.id[b])));
    for (const j of ordre) {
      const id = A.id[j]; if (id !== carte.survol) continue;
      ellipse(c, R, [A.mu[j][i0], A.mu[j][i1]], A[pr.cov][j]);
      c.globalAlpha = 0.18; c.fillStyle = critCouleur(crit(id)); c.fill(); c.globalAlpha = 1;
      c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.stroke();
    }
    for (const j of ordre) {
      const id = A.id[j], cr = crit(id), rr = Math.min(2 + Math.sqrt(A.n[j]) / 4, 7);
      c.beginPath(); c.arc(R.X(A.mu[j][i0]), R.Y(A.mu[j][i1]), rr, 0, 7);
      c.globalAlpha = cr > 0 ? 1 : 0.45; c.fillStyle = cr > 0 ? critCouleur(cr) : css('--muted'); c.fill(); c.globalAlpha = 1;
      c.strokeStyle = css('--surface'); c.lineWidth = 1; c.stroke();
      if (utilises && utilises.has(id)) { c.strokeStyle = css('--series-1'); c.lineWidth = 2; c.beginPath(); c.arc(R.X(A.mu[j][i0]), R.Y(A.mu[j][i1]), rr + 2, 0, 7); c.stroke(); }
    }
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body'); c.textAlign = 'right';
    c.fillText(pr.noms[0], W - 6, R.Y(0) - 6); c.textAlign = 'left'; c.fillText(pr.noms[1], R.X(0) + 6, 14);
    return R;
  }
  function carte() {
    const [c, W, H] = prepare($('c-carte')), e = episode(), p = e.pas[Math.min(t, e.pas.length - 1)], pr = PROJ[proj], [i0, i1] = pr.i;
    const utilises = new Set(p.ag.flat().map(a => a[0]));
    const R = dessineAgents(c, W, H, modele(e), pr, id => p.crit[id] || 0, utilises);
    // la trace passée
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.globalAlpha = 0.6; c.beginPath();
    for (let i = 0; i <= t; i++) c.lineTo(R.X(e.X[i][i0]), R.Y(e.X[i][i1])); c.stroke(); c.globalAlpha = 1;
    // le plan, ses pas couverts et non couverts
    const k = couvert(p);
    c.strokeStyle = css('--series-1'); c.lineWidth = 1.5; c.setLineDash([4, 3]); c.beginPath(); c.moveTo(R.X(e.X[t][i0]), R.Y(e.X[t][i1]));
    for (const s of p.S) c.lineTo(R.X(s[i0]), R.Y(s[i1])); c.stroke(); c.setLineDash([]);
    p.S.forEach((s, h) => { c.fillStyle = h < k ? css('--good') : css('--muted'); c.beginPath(); c.arc(R.X(s[i0]), R.Y(s[i1]), 3, 0, 7); c.fill(); });
    c.fillStyle = css('--fg'); c.strokeStyle = css('--surface'); c.lineWidth = 2; c.beginPath(); c.arc(R.X(e.X[t][i0]), R.Y(e.X[t][i1]), 6, 0, 7); c.fill(); c.stroke();
    carte.R = R;
  }
  function survolCarte(ev) {
    const cv = $('c-carte'), r = cv.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top, R = carte.R;
    if (!R) return;
    const e = episode(), mod = modele(e), A = mod.agents, pr = PROJ[proj], [i0, i1] = pr.i, p = e.pas[Math.min(t, e.pas.length - 1)];
    let best = null, bd = 14 * 14;
    A.id.forEach((id, j) => {
      const d2 = (R.X(A.mu[j][i0]) - mx) ** 2 + (R.Y(A.mu[j][i1]) - my) ** 2;
      if (d2 <= bd) { bd = d2; best = j; }
    });
    const avant = carte.survol; carte.survol = best === null ? null : A.id[best]; if (avant !== carte.survol) carte();
    const bl = $('bulle');
    if (best === null) { bl.hidden = true; return; }
    const id = A.id[best], cr = p.crit[id] || 0;
    bl.innerHTML = `<b>Agent n° ${id}</b><br>${A.n[best]} points vus · confiance ${fmt(A.conf[best], 2)}<br>erreur propre (2σ) sur θ̇ : ${fmt(A.sig[best][3], 4)} rad/s<br>criticité à ce pas : ${fmtC(cr)}${cr >= 1 ? ' — la marge où il pèse prend toute la place' : ''}`;
    bl.hidden = false; const f = cv.parentElement.getBoundingClientRect();
    bl.style.left = Math.min(mx + (r.left - f.left) + 12, f.width - 240) + 'px'; bl.style.top = (my + (r.top - f.top) + 12) + 'px';
  }

  // ---------- le ruban ----------
  function ruban() {
    const [c, W, H] = prepare($('c-ruban')), e = episode(), n = e.pas.length, w = W / n;
    const C = { ok: css('--good'), repli: css('--warn'), nominal: css('--muted'), viol: css('--warn') };
    for (let i = 0; i < n; i++) {
      const st = statutDe(e, i), p = e.pas[i];
      c.fillStyle = p.st === 'garanti' ? css('--good') : enRepli(p.st) ? css('--warn') : css('--line');
      c.globalAlpha = p.st === 'garanti' ? 0.85 : 0.9; c.fillRect(i * w, 8, Math.max(w - 0.5, 0.5), H - 16); c.globalAlpha = 1;
      if (e.viol[i]) { c.fillStyle = css('--contra'); c.fillRect(i * w, 0, Math.max(w, 2), 7); c.fillRect(i * w, H - 7, Math.max(w, 2), 7); }
    }
    c.strokeStyle = css('--fg'); c.lineWidth = 2; c.strokeRect(Math.min(t, n - 1) * w - 1, 1, w + 2, H - 2);
  }
  function seek(ev) {
    const r = $('c-ruban').getBoundingClientRect(), n = episode().pas.length;
    t = Math.max(0, Math.min(n - 1, Math.floor((ev.clientX - r.left) / r.width * n))); tout();
  }

  // ---------- l'explication ----------
  function explique() {
    const e = episode(), n = e.pas.length, i = Math.min(t, n - 1), p = e.pas[i], k = couvert(p), parts = [];
    if (p.st === 'garanti') parts.push(`<b>Garanti.</b> Le plan tient les quatre contraintes avec la marge sur l'horizon${k < T ? `, et les agents le couvrent sur ses ${k} premiers pas : au-delà, la contrainte nominale seulement` : ', entièrement couvert par des agents'}.`);
    else if (p.st === 'invérifié') parts.push(`<b>Non vérifié.</b> Le QP a trouvé un plan qui tient la marge sur la tangente du modèle ; revérifié sur le modèle lui-même, il la dépasse, même en raccourcissant le pas. Le pas n'est pas garanti.`);
    else if (p.st.startsWith('repli')) { const a = parseFloat(p.st.split(' ')[1]); parts.push(a > 0 ? `<b>Repli.</b> Avec toute la marge, aucun plan ne tient : le contrôleur n'en garde que ${Math.round(a * 100)} %. La garantie est partielle.` : `<b>Repli sans marge.</b> Avec la marge, aucun plan ne tient : le contrôleur planifie sur le modèle seul. À ce pas, rien n'est garanti.`); }
    else parts.push(`<b>Sans bouclier.</b> Le plan respecte les contraintes sur le modèle appris, sans marge : il fait comme si le modèle était exact.`);
    if (p.cause && p.cause[2] >= 1e4) parts.push(`La contrainte qui décide : <b>|${NOMS[p.cause[1]]}| ≤ ${fmt(B[p.cause[1]], 2)}</b>, ${p.cause[0]} pas plus loin (${fmt(p.cause[0] / 15, 1)} s). Même sur le modèle, aucun plan ne la tient : le contrôleur la relâche et paie l'écart au prix de la pénalité.`);
    else if (p.cause) parts.push(`La contrainte qui décide : <b>|${NOMS[p.cause[1]]}| ≤ ${fmt(B[p.cause[1]], 2)}</b>, ${p.cause[0]} pas plus loin (${fmt(p.cause[0] / 15, 1)} s). Son prix : ${fmt(p.cause[2], 1)}, ce que coûterait au plan une unité de place en moins.`);
    else parts.push('Aucune contrainte n\'est active : le plan va au but sans être gêné.');
    const m = p.M[9][2]; parts.push(`Marge sur θ à 10 pas : ${fmt(m, 3)} rad, ${Math.round(m / B[2] * 100)} % de la place.`);
    const cs = Object.entries(p.crit).sort((a, b) => b[1] - a[1]);
    if (cs.length) parts.push(`Agent le plus critique : n° ${cs[0][0]}, criticité ${fmtC(cs[0][1])}${cs[0][1] >= 1 ? ' : la marge où il pèse prend toute la place' : ''}.`);
    if (e.viol[i]) parts.push('<b>Ce pas sort d\'une contrainte.</b>');
    $('pourquoi').innerHTML = parts.join(' ');
    const st = statutDe(e, i), el = $('n-statut');
    el.className = 'statut ' + (st === 'nominal' ? '' : st);
    el.textContent = e.viol[i] ? '✕ violation' : p.st === 'garanti' ? '✓ garanti' : p.st === 'invérifié' ? '◐ non vérifié' : p.st.startsWith('repli') ? '◐ repli' : '○ sans bouclier';
    $('n-pas').textContent = `pas ${i + 1} / ${n} · ${fmt((i + 1) / 15, 1)} s`;
  }
  function bilan() {
    const e = episode(), g = e.pas.filter(p => p.st === 'garanti').length, n = e.pas.length;
    $('bilan').innerHTML = `${e.bilan.pas} pas, <b>${e.bilan.violations}</b> pas en violation, coût ${fmt(e.bilan.cout, 0)}.` + (e.variante === 'bouclier' ? ` Pas garantis : ${g} sur ${n} (${Math.round(g / n * 100)} %).` : ' Pas de bouclier : aucune garantie.') + ` Modèle appris en 30 épisodes sur la graine de réglage, exploration : ${modele(e).titre}.`;
  }
  function echelle() {
    const [c, W, H] = prepare($('c-echelle'));
    for (let x = 0; x < W; x++) { c.fillStyle = critCouleur(x / W * 1.5); c.fillRect(x, 0, 1, H - 12); }
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body');
    c.textAlign = 'left'; c.fillText('0', 0, H); c.textAlign = 'center'; c.fillText('1', W / 1.5, H); c.textAlign = 'right'; c.fillText('1,5 et plus', W, H);
  }
  // ---------- la bande de l'horizon : la part de la place que la marge prend, par contrainte et par pas prévu ----------
  function bande() {
    const [c, W, H] = prepare($('c-place')), e = episode(), p = e.pas[Math.min(t, e.pas.length - 1)], k = couvert(p);
    const g = 34, hb = 14, w = (W - g) / T, h = (H - hb) / 4;
    c.font = '11px ' + css('--font-body'); c.textBaseline = 'middle';
    for (let i = 0; i < 4; i++) {
      c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(NOMS[i], 4, i * h + h / 2);
      for (let j = 0; j < T; j++) {
        const x = g + j * w, y = i * h;
        if (j >= k) { hachures(c, x + 1, y + 1, w - 2, h - 2, css('--muted')); continue; }
        const place = Math.max(B[i] - Math.abs(p.S[j][i]), 0.05 * B[i]), occ = p.M[j][i] / place;
        c.fillStyle = critCouleur(occ); c.fillRect(x + 1, y + 1, w - 2, h - 2);
      }
    }
    if (p.cause) {
      const x = g + (p.cause[0] - 1) * w, y = p.cause[1] * h;
      c.strokeStyle = css('--contra'); c.lineWidth = 2; c.strokeRect(x, y, w, h);
    }
    c.fillStyle = css('--muted'); c.textBaseline = 'alphabetic'; c.textAlign = 'left'; c.fillText('pas 1', g, H - 1);
    c.textAlign = 'right'; c.fillText(`pas ${T}`, W, H - 1);
  }
  // ---------- l'épisode en entier : chronophotographie et courbes ----------
  const FILM = { g: 46, d: 10 };
  function film() {
    const [c, W, H] = prepare($('c-film')), e = episode(), n = e.X.length - 1, i = Math.min(t, n);
    const hC = H * 0.36, sol = hC - 12, sx = W / 5.8, X = x => W / 2 + x * sx, L = Math.min(hC - 30, 70);
    // le rail, les murs, le but
    c.strokeStyle = css('--line'); c.lineWidth = 2; c.beginPath(); c.moveTo(X(-2.8), sol); c.lineTo(X(2.8), sol); c.stroke();
    hachures(c, X(-2.9), sol - 5, X(-2) - X(-2.9), 10, css('--contra')); hachures(c, X(2), sol - 5, X(2.9) - X(2), 10, css('--contra'));
    c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.lineWidth = 1; c.beginPath(); c.moveTo(X(D.but[0]), sol + 4); c.lineTo(X(D.but[0]), sol - L - 8); c.stroke(); c.setLineDash([]);
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body'); c.textAlign = 'left';
    c.fillText('chronophotographie : une pose toutes les 6 images, de plus en plus foncée', 6, 13);
    const pose = (st, a, coul, lw) => {
      const cx = X(st[0]), px = cx + Math.sin(st[2]) * L, py = sol - 8 - Math.cos(st[2]) * L;
      c.globalAlpha = a; c.strokeStyle = coul; c.lineWidth = lw; c.beginPath(); c.moveTo(cx, sol - 8); c.lineTo(px, py); c.stroke();
      c.strokeRect(cx - 9, sol - 12, 18, 9); c.globalAlpha = 1;
    };
    for (let j = 0; j <= n; j += 6) pose(e.X[j], 0.15 + 0.5 * j / n, j && e.viol[j - 1] ? css('--contra') : css('--muted'), 1.2);
    pose(e.X[i], 1, css('--fg'), 2.5);
    // trois courbes : x, θ, la force ; murs hachurés, but, curseur
    const g = FILM.g, d = FILM.d, Xt = j => g + j / Math.max(n, 1) * (W - g - d);
    const pistes = [[0, 'x', 2.6, B[0]], [2, 'θ', 0.26, B[2]], [-1, 'u (N)', 12, 10]], hp = (H - hC - 18) / 3;
    pistes.forEach(([v, nom, lim, b], k) => {
      const y0 = hC + 4 + k * hp, Y = z => y0 + 3 + (1 - (Math.max(-lim, Math.min(lim, z)) + lim) / (2 * lim)) * (hp - 6);
      hachures(c, g, y0, W - g - d, Y(b) - y0, css('--contra')); hachures(c, g, Y(-b), W - g - d, y0 + hp - Y(-b), css('--contra'));
      c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(g, Y(0)); c.lineTo(W - d, Y(0)); c.stroke();
      if (v === 0) { c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.beginPath(); c.moveTo(g, Y(D.but[0])); c.lineTo(W - d, Y(D.but[0])); c.stroke(); c.setLineDash([]); }
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(nom, g - 6, Y(0) + 4);
      c.strokeStyle = v < 0 ? css('--series-1') : css('--fg'); c.lineWidth = 1.5; c.beginPath();
      if (v < 0) e.A.forEach((u, j) => { c.lineTo(Xt(j), Y(u)); c.lineTo(Xt(j + 1), Y(u)); });
      else e.X.forEach((s, j) => c.lineTo(Xt(j), Y(s[v])));
      c.stroke();
      e.viol.forEach((vv, j) => { if (vv && v >= 0 && Math.abs(e.X[j + 1][v]) > B[v]) { c.fillStyle = css('--contra'); c.beginPath(); c.arc(Xt(j + 1), Y(e.X[j + 1][v]), 2.5, 0, 7); c.fill(); } });
    });
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(i), hC + 2); c.lineTo(Xt(i), H - 16); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 3); c.textAlign = 'right'; c.fillText(`${fmt(n / 15, 1)} s`, W - d, H - 3);
  }
  function seekFilm(ev) {
    const r = $('c-film').getBoundingClientRect(), n = episode().pas.length;
    t = Math.max(0, Math.min(n - 1, Math.round((ev.clientX - r.left - FILM.g) / (r.width - FILM.g - FILM.d) * n))); tout();
  }

  // ---------- l'horizon qui glisse ----------
  function horizonGlissant() {
    const [c, W, H] = prepare($('c-glisse')), e = episode(), i = Math.min(t, e.pas.length - 1);
    const AV = 12, n = AV + T, g = 44, d = 10, hy = 14, bas = 22, b = B[varC], lim = 1.7 * b;
    const Xt = j => g + (j - i + AV) / n * (W - g - d), Y = v => hy + (1 - (Math.max(-lim, Math.min(lim, v)) + lim) / (2 * lim)) * (H - hy - bas);
    hachures(c, g, hy, W - g - d, Y(b) - hy, css('--contra')); hachures(c, g, Y(-b), W - g - d, H - bas - Y(-b), css('--contra'));
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body'); c.textAlign = 'right';
    c.fillText(fmt(b, 2), g - 4, Y(b) + 4); c.fillText(fmt(-b, 2), g - 4, Y(-b) + 4);
    c.textAlign = 'left'; c.fillText(`${NOMS[varC]} (${UNITES[varC]})`, g + 4, hy + 12);
    // les plans des pas passés, de plus en plus pâles ; chacun part de l'état où il a été fait
    for (let j = Math.max(0, i - AV); j <= i; j++) {
      const q = e.pas[j], age = i - j; c.globalAlpha = j === i ? 1 : 0.15 + 0.5 * (1 - age / AV);
      c.strokeStyle = css('--series-1'); c.lineWidth = j === i ? 2 : 1; c.beginPath(); c.moveTo(Xt(j), Y(e.X[j][varC]));
      q.S.forEach((s, h) => c.lineTo(Xt(j + h + 1), Y(s[varC]))); c.stroke();
      c.fillStyle = css('--series-1'); c.beginPath(); c.arc(Xt(j), Y(e.X[j][varC]), 2.5, 0, 7); c.fill();
    }
    c.globalAlpha = 1;
    // la vraie trajectoire jusqu'à maintenant
    c.strokeStyle = css('--fg'); c.lineWidth = 2.5; c.beginPath();
    for (let j = Math.max(0, i - AV); j <= i; j++) c.lineTo(Xt(j), Y(e.X[j][varC])); c.stroke();
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(i), hy); c.lineTo(Xt(i), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText('maintenant', Xt(i), H - 6);
    c.textAlign = 'left'; c.fillText(`−${fmt(AV / 15, 1)} s`, g, H - 6); c.textAlign = 'right'; c.fillText(`+${fmt(T / 15, 1)} s`, W - d, H - 6);
    // combien le plan a changé depuis le pas précédent (le même instant prévu deux fois)
    if (i > 0) {
      const a = e.pas[i - 1].S, z = e.pas[i].S; let m = 0;
      for (let h = 1; h < T; h++) m = Math.max(m, Math.abs(a[h][varC] - z[h - 1][varC]));
      $('n-glisse').textContent = `Le plan a changé d'au plus ${fmt(m, 3)} ${UNITES[varC]} depuis le pas précédent, pour les mêmes instants.`;
    } else $('n-glisse').textContent = '';
  }

  // ---------- la SQP : les itérations et l'erreur de la linéarisation ----------
  function sqp() {
    const [c, W, H] = prepare($('c-sqp')), e = episode(), p = e.pas[Math.min(t, e.pas.length - 1)], it = p.sqp || [];
    const g = 44, d = 10, hy = 14, h1 = H * 0.62, bas = 20, b = B[2], lim = 1.6 * b, k = couvert(p);
    const Xt = h => g + h / T * (W - g - d), Y = v => hy + (1 - (Math.max(-lim, Math.min(lim, v)) + lim) / (2 * lim)) * (h1 - hy);
    hachures(c, g, hy, W - g - d, Y(b) - hy, css('--contra')); hachures(c, g, Y(-b), W - g - d, h1 - Y(-b), css('--contra'));
    // les limites resserrées de la marge (là où elle est imposée)
    c.strokeStyle = css('--contra'); c.setLineDash([2, 3]); c.lineWidth = 1;
    for (const sg of [1, -1]) { c.beginPath(); for (let h = 0; h < Math.min(k, T); h++) c.lineTo(Xt(h + 1), Y(sg * (b - p.M[h][2]))); c.stroke(); }
    c.setLineDash([]);
    c.fillStyle = css('--muted'); c.font = '11px ' + css('--font-body'); c.textAlign = 'left'; c.fillText('θ (rad) sur l\'horizon', g + 4, hy + 12);
    c.textAlign = 'right'; c.fillStyle = css('--series-1'); c.fillText('— plan de chaque itération', W - d - 4, hy + 12);
    c.fillStyle = css('--series-2'); c.fillText('- - prévision de la tangente', W - d - 4, hy + 26);
    const th = j => j < it.length - 1 ? it[j].th : p.S.map(s => s[2]), s0 = e.X[Math.min(t, e.X.length - 1)][2];
    const n = it.length, teinte = j => 0.3 + 0.7 * j / Math.max(n - 1, 1);
    let ecart = 0;
    for (let j = 0; j < n; j++) {
      c.globalAlpha = teinte(j); c.strokeStyle = css('--series-1'); c.lineWidth = j === n - 1 ? 2.2 : 1.4; c.beginPath(); c.moveTo(Xt(0), Y(s0));
      th(j).forEach((v, h) => c.lineTo(Xt(h + 1), Y(v))); c.stroke(); c.globalAlpha = 1;
      if (j < n - 1 && it[j].lin) {   // la prévision linéaire du plan suivant, à comparer à la courbe suivante
        c.strokeStyle = css('--series-2'); c.setLineDash([4, 3]); c.lineWidth = 1.3; c.beginPath(); c.moveTo(Xt(0), Y(s0));
        it[j].lin.forEach((v, h) => c.lineTo(Xt(h + 1), Y(v))); c.stroke(); c.setLineDash([]);
        th(j + 1).forEach((v, h) => { ecart = Math.max(ecart, Math.abs(v - it[j].lin[h])); });
      }
    }
    // les forces de chaque itération
    const y0 = h1 + 10, hu = H - y0 - bas, Yu = u => y0 + (1 - (u + 10) / 20) * hu;
    c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(g, Yu(0)); c.lineTo(W - d, Yu(0)); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText('u', g - 6, Yu(0) + 4); c.fillText('10', g - 6, Yu(10) + 8); c.fillText('−10', g - 6, Yu(-10));
    for (let j = 0; j < n; j++) {
      c.globalAlpha = teinte(j); c.strokeStyle = css('--series-1'); c.lineWidth = j === n - 1 ? 2 : 1.2; c.beginPath();
      it[j].U.forEach((u, h) => { c.lineTo(Xt(h), Yu(u)); c.lineTo(Xt(h + 1), Yu(u)); }); c.stroke(); c.globalAlpha = 1;
    }
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('pas 1', g, H - 4); c.textAlign = 'right'; c.fillText(`pas ${T}`, W - d, H - 4);
    $('n-sqp').textContent = n > 1 ? `${n - 1} itération${n > 2 ? 's' : ''}. Écart entre la prévision linéaire et le modèle : au plus ${fmt(ecart, 4)} rad, ${fmt(ecart / b * 100, 1)} % de la place.` : 'Pas d\'itération enregistrée à ce pas.';
  }

  function tout() { scene(); couloir(); carte(); ruban(); explique(); bande(); film(); horizonGlissant(); sqp(); }

  // ---------- les trois cartes côte à côte ----------
  function cartes3() {
    const zone = $('cartes3'); if (!zone) return;
    zone.innerHTML = ''; const figs = [];
    for (const m of D.modeles) {
      const f = document.createElement('figure'), cv = document.createElement('canvas'), cap = document.createElement('figcaption');
      const A = m.agents, pres = A.mu.filter(u => Math.abs(u[2]) > B[2] * 0.6).length;
      cap.innerHTML = `<b>${m.titre}</b>${A.id.length} agents, dont ${pres} près du mur |θ| = 0,18 (au-delà de 60 % de la place).`;
      cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', `Carte des agents appris avec l'exploration « ${m.titre} »`);
      f.append(cap, cv); zone.append(f); figs.push([cv, m]);
    }
    for (const [cv, m] of figs) {   // dessiner une fois la grille en place
      const A = m.agents, [c, W, H] = prepare(cv), smax = Math.max(...A.sig.map(s => s[3]), 1e-9);
      dessineAgents(c, W, H, m, PROJ.th, id => { const j = A.id.indexOf(id); return A.sig[j][3] / smax * 1.5; }, null);
    }
  }

  // ---------- commandes ----------
  D.episodes.forEach((e, i) => {
    const o = document.createElement('option'); o.value = i;
    o.textContent = `${e.variante === 'bouclier' ? 'Avec bouclier' : 'Sans bouclier'} · départ ${e.depart === 'banc' ? 'du banc' : 'n° ' + e.depart} · ${modele(e).titre}`;
    $('s-episode').append(o);
  });
  $('s-episode').onchange = ev => { ep = +ev.target.value; t = 0; bilan(); tout(); };
  const bascule = () => { lecture = !lecture; $('b-lecture').textContent = lecture ? 'Pause' : 'Lecture'; };
  $('b-lecture').onclick = bascule;
  $('b-arriere').onclick = () => { t = Math.max(0, t - 1); tout(); };
  $('b-avant').onclick = () => { t = Math.min(episode().pas.length - 1, t + 1); tout(); };
  $('r-vitesse').oninput = ev => { vitesse = +ev.target.value; };
  $('k-vecu').onchange = couloir;
  const groupe = (id, items, get, set) => {
    const g = $(id); items.forEach(([v, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.onclick = () => { set(v); maj(); tout(); }; b.dataset.v = v; g.append(b); });
    const maj = () => g.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === String(get())))); maj();
  };
  groupe('g-var', [[0, 'x'], [1, 'ẋ'], [2, 'θ'], [3, 'θ̇']], () => varC, v => { varC = +v; });
  groupe('g-proj', [['th', 'θ et θ̇'], ['x', 'x et ẋ']], () => proj, v => { proj = v; });
  let glisse = false; const cr = $('c-ruban');
  cr.addEventListener('pointerdown', ev => { glisse = true; cr.setPointerCapture(ev.pointerId); seek(ev); });
  cr.addEventListener('pointermove', ev => glisse && seek(ev));
  cr.addEventListener('pointerup', () => { glisse = false; });
  let tire = false; const cf = $('c-film');
  cf.addEventListener('pointerdown', ev => { tire = true; cf.setPointerCapture(ev.pointerId); seekFilm(ev); });
  cf.addEventListener('pointermove', ev => tire && seekFilm(ev));
  cf.addEventListener('pointerup', () => { tire = false; });
  $('c-carte').addEventListener('pointermove', survolCarte);
  $('c-carte').addEventListener('pointerleave', () => { $('bulle').hidden = true; if (carte.survol != null) { carte.survol = null; carte(); } });
  $('cles-ruban').innerHTML = [['--good', 'garanti'], ['--warn', 'repli ou non vérifié'], ['--line', 'sans bouclier'], ['--contra', 'violation']].map(([v, l]) => `<span><i style="background:var(${v})"></i>${l}</span>`).join('');
  document.addEventListener('keydown', ev => { if (ev.target.tagName === 'INPUT' || ev.target.tagName === 'SELECT') return; if (ev.key === ' ') { ev.preventDefault(); bascule(); } if (ev.key === 'ArrowRight') $('b-avant').onclick(); if (ev.key === 'ArrowLeft') $('b-arriere').onclick(); });
  let dernier = 0;
  const boucle = ts => {
    if (lecture) { acc += (ts - dernier) / 1000 * vitesse; while (acc >= 1) { acc -= 1; t++; if (t >= episode().pas.length) { t = episode().pas.length - 1; bascule(); break; } } tout(); }
    dernier = ts; requestAnimationFrame(boucle);
  };
  new ResizeObserver(() => { tout(); echelle(); cartes3(); }).observe(document.body);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { tout(); echelle(); cartes3(); });
  bilan(); tout(); echelle(); cartes3(); requestAnimationFrame(boucle);
})();
