// Le drone dans le vent : rejoue des vols enregistrés (DONNEES, écrit par page-drone/trace.py), en chapitres indépendants.
(() => {
  const D = DONNEES, LO = D.lo, HI = D.hi, T = D.T, NMAX = 300, DEB = D.vent.debut;
  const NOMS = ['x', 'ẋ', 'z', 'ż', 'θ', 'θ̇'], UNITES = ['m', 'm/s', 'm', 'm/s', 'rad', 'rad/s'];
  const TITRES = { fige: 'Agents figés', apprend: 'Agents qui apprennent en vol', oubli: 'Agents qui apprennent et oublient', 'apprend:agnostique': 'Agnostiques, exploration au hasard', 'apprend:demo': 'Agnostiques, appris par démonstration' };
  const DESC = { fige: "Le modèle appris avant le vent, qui n'apprend plus rien en vol.", apprend: 'Les agents apprennent chaque point du vol, sans jamais oublier.', oubli: 'Les agents apprennent en vol ; surpris trop souvent, un agent oublie son modèle et réapprend.',
    'apprend:agnostique': "Aucune physique donnée : les agents ont appris toute la dynamique en partant de « rien ne bouge », d'abord sur des poussées tirées au hasard, et apprennent en vol.",
    'apprend:demo': "Aucune physique donnée : les agents ont d'abord regardé voler le PID du banc, puis ont piloté eux-mêmes, et apprennent en vol." };
  const $ = id => document.getElementById(id);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const ep = v => D.episodes.find(e => e.variante === v);

  function prepare(cv) {
    const r = cv.getBoundingClientRect(), k = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cv.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, r.width, r.height);
    c.font = '11px ' + css('--font-body'); return [c, r.width, r.height];
  }
  const fmt = (x, n = 2) => x.toLocaleString('fr-FR', { maximumFractionDigits: n, minimumFractionDigits: n });
  const avecVent = e => !(e && e.calme);
  const enRepli = st => st.startsWith('repli') || st === 'invérifié' || st === 'non couvert';
  const couleurStatut = st => st === 'garanti' ? css('--good') : st === 'pilote' || st === 'secours' ? css('--muted') : enRepli(st) ? css('--warn') : css('--line');
  const longueur = e => e.st.length;
  const couvert = cg => { let k = 0; while (k < T && cg[k] >= 0.5) k++; return k; };
  function hachures(c, x, y, w, h, coul) {
    if (w <= 0 || h <= 0) return;
    c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.fillStyle = css('--contra-soft'); c.fillRect(x, y, w, h);
    c.strokeStyle = coul; c.globalAlpha = 0.35; c.lineWidth = 1;
    for (let k = -h; k < w + h; k += 8) { c.beginPath(); c.moveTo(x + k, y + h); c.lineTo(x + k + h, y); c.stroke(); }
    c.restore();
  }
  // une piste : variable v de LO à HI (avec un peu de marge), sur la bande [y0, y0 + h]
  const piste = (v, y0, h) => { const a = LO[v], b = HI[v], m = 0.3 * (b - a); return z => y0 + (1 - (Math.max(a - m, Math.min(b + m, z)) - (a - m)) / (b - a + 2 * m)) * h; };
  function murs(c, Y, v, x0, x1, y0, h) { hachures(c, x0, y0, x1 - x0, Y(HI[v]) - y0, css('--contra')); hachures(c, x0, Y(LO[v]), x1 - x0, y0 + h - Y(LO[v]), css('--contra')); }

  // ---------- le lecteur ----------
  const lecteurs = []; let actif = null;
  function lecteur(id, choix, dessine, avecRuban, n, options = {}) {
    const L = { i: 0, t: 0, lecture: false, acc: 0, n };
    const z = $(id);
    z.innerHTML = `<div class="segs"><span class="sous">${choix.length > 1 ? options.titre || 'Équipe' : ''}</span><span class="segs choix" role="group"></span></div>
      <div class="segs commandes"><button type="button" class="primary">Lecture</button><button type="button" aria-label="Pas précédent">‹</button><button type="button" aria-label="Pas suivant">›</button><span class="sous pas"></span><span class="statut"></span></div>` +
      (avecRuban ? `<div class="ruban-wrap"><canvas class="ruban" role="img" aria-label="Le vol, un trait par pas : vert s'il est garanti, ambre sinon, une marque rouge s'il sort d'une limite. Touchez pour vous placer."></canvas>
      <div class="cles">${[['--good', 'garanti'], ['--warn', 'pas garanti : repli, non vérifié ou non couvert'], ['--muted', options.calme ? 'contrôleur du banc' : 'pilote (relais)'], ['--contra', 'hors limite'], ...(options.calme ? [] : [['--series-1', 'lever du vent']])].map(([v, l]) => `<span><i style="background:var(${v})"></i>${l}</span>`).join('')}</div></div>` : '');
    const g = z.querySelector('.choix'), b = z.querySelector('.commandes'), [bl, ba, bv] = b.querySelectorAll('button');
    L.statut = b.querySelector('.statut'); L.pas = b.querySelector('.pas'); L.ruban = z.querySelector('canvas.ruban');
    const boutons = choix.length > 1 ? choix.map(([lab], i) => { const x = document.createElement('button'); x.type = 'button'; x.textContent = lab; x.onclick = () => { L.i = i; maj(); }; g.append(x); return x; }) : [];
    L.e = choix[0][1];
    L.bascule = () => { L.lecture = !L.lecture; if (L.lecture && L.t >= L.n(L.e) - 1) L.t = 0; bl.textContent = L.lecture ? 'Pause' : 'Lecture'; actif = L; };
    L.va = t => { L.t = Math.max(0, Math.min(L.n(L.e) - 1, t)); actif = L; L.tout(); };
    bl.onclick = L.bascule; ba.onclick = () => L.va(L.t - 1); bv.onclick = () => L.va(L.t + 1);
    const maj = () => { L.e = choix[L.i][1]; L.t = Math.min(L.t, L.n(L.e) - 1); boutons.forEach((x, i) => x.setAttribute('aria-pressed', String(i === L.i))); actif = L; L.tout(); };
    L.maj = maj;
    L.tout = () => {
      const t = Math.min(L.t, L.n(L.e) - 1);
      L.pas.textContent = `pas ${t + 1} / ${L.n(L.e)} · ${fmt((t + 1) * D.dt, 2)} s${avecVent(L.e) && t + 1 >= DEB ? ' · vent' : ''}`;
      if (L.e && L.e.st) {
        const st = L.e.st[t], v = L.e.viol[t];
        L.statut.className = 'statut ' + (v ? 'viol' : st === 'garanti' ? 'ok' : enRepli(st) ? 'repli' : '');
        L.statut.textContent = v ? '✕ hors limite' : st === 'garanti' ? '✓ garanti' : st === 'invérifié' ? '◐ non vérifié' : st === 'non couvert' ? '◐ non couvert' : st === 'pilote' ? '⇄ pilote' : st === 'secours' ? '⇄ contrôleur du banc' : '◐ repli';
      } else L.statut.hidden = true;
      if (L.ruban) ruban(L.ruban, L.e, t);
      dessine(L.e, t);
    };
    if (L.ruban) {
      let tire = false; const seek = ev => { const r = L.ruban.getBoundingClientRect(); L.va(Math.floor((ev.clientX - r.left) / r.width * L.n(L.e))); };
      L.ruban.addEventListener('pointerdown', ev => { tire = true; try { L.ruban.setPointerCapture(ev.pointerId); } catch (_) {} seek(ev); });
      L.ruban.addEventListener('pointermove', ev => tire && seek(ev)); L.ruban.addEventListener('pointerup', () => { tire = false; });
    }
    if (boutons.length) boutons[0].setAttribute('aria-pressed', 'true');
    lecteurs.push(L); return L;
  }
  function ruban(cv, e, t) {
    const [c, W, H] = prepare(cv), n = longueur(e), w = W / n;
    for (let i = 0; i < n; i++) {
      c.fillStyle = couleurStatut(e.st[i]); c.globalAlpha = 0.85; c.fillRect(i * w, 7, Math.max(w - 0.3, 0.5), H - 14); c.globalAlpha = 1;
      if (e.viol[i]) { c.fillStyle = css('--contra'); c.fillRect(i * w, 0, Math.max(w, 2), 6); c.fillRect(i * w, H - 6, Math.max(w, 2), 6); }
    }
    if (avecVent(e)) { c.fillStyle = css('--series-1'); c.fillRect(DEB * w - 1, 0, 2, H); }
    c.strokeStyle = css('--fg'); c.lineWidth = 2; c.strokeRect(Math.min(t, n - 1) * w - 1, 1, w + 2, H - 2);
  }

  // ---------- le drone dans son plan (x, z) ----------
  function repereScene(W, H) {
    const s = Math.min((W - 20) / 5, (H - 30) / 2.6);
    return { X: x => W / 2 + x * s, Z: z => H - 16 - (z + 0.2) * s, s };
  }
  function cadreScene(c, W, H, R) {
    // l'espace permis : |x| ≤ 2, 0 ≤ z ≤ 2 ; hors de lui, hachuré
    hachures(c, 0, 0, R.X(-2), H, css('--contra')); hachures(c, R.X(2), 0, W - R.X(2), H, css('--contra'));
    hachures(c, R.X(-2), 0, R.X(2) - R.X(-2), R.Z(2), css('--contra')); hachures(c, R.X(-2), R.Z(0), R.X(2) - R.X(-2), H - R.Z(0), css('--contra'));
    c.fillStyle = css('--good'); c.beginPath(); c.arc(R.X(D.but[0]), R.Z(D.but[2]), 5, 0, 7); c.fill();
    c.strokeStyle = css('--good'); c.globalAlpha = 0.5; c.beginPath(); c.arc(R.X(D.but[0]), R.Z(D.but[2]), 0.1 * R.s, 0, 7); c.stroke(); c.globalAlpha = 1;
  }
  function drone(c, R, s, coul, taille, plein) {
    const cx = R.X(s[0]), cz = R.Z(s[2]), th = s[4], l = taille, dx = Math.cos(th) * l, dz = Math.sin(th) * l;
    c.strokeStyle = coul; c.fillStyle = coul; c.lineWidth = plein ? 3 : 1.5;
    c.beginPath(); c.moveTo(cx - dx, cz - dz); c.lineTo(cx + dx, cz + dz); c.stroke();   // θ > 0 : poussée penchée vers +x, rotor de droite plus bas
    for (const sg of [-1, 1]) { const px = cx + sg * dx, pz = cz + sg * dz; c.beginPath(); c.ellipse(px + Math.sin(th) * 4, pz - Math.cos(th) * 4, l * 0.35, 2, th, 0, 7); plein ? c.fill() : c.stroke(); }
  }
  function vent(c, R, W, actif) {
    if (!actif) return;
    c.strokeStyle = css('--series-1'); c.fillStyle = css('--series-1'); c.lineWidth = 2;
    for (const y of [0.25, 0.55]) { const z = R.Z(2.3 * y + 0.1), x0 = 12, x1 = 48; c.beginPath(); c.moveTo(x0, z); c.lineTo(x1, z); c.stroke(); c.beginPath(); c.moveTo(x1 + 6, z); c.lineTo(x1 - 2, z - 4); c.lineTo(x1 - 2, z + 4); c.fill(); }
    c.textAlign = 'left'; c.fillText(`vent ${fmt(D.vent.F, 2)} N`, 12, R.Z(2.3 * 0.55 + 0.1) - 8);
  }

  // ---------- chapitre 2 : les équipes sous le vent ----------
  const VAR = D.episodes.map(e => e.variante);
  const trio = $('trio'), rangees = VAR.map(v => {
    const f = document.createElement('figure'); f.className = 'vue rangee';
    f.innerHTML = `<figcaption><b>${TITRES[v]}</b>${DESC[v]}</figcaption><canvas role="img" aria-label="${TITRES[v]} : le drone, puis x, θ et θ̇ sur tout le vol"></canvas><p class="bilan"></p>`;
    trio.append(f); return { v, cv: f.querySelector('canvas'), bilan: f.querySelector('.bilan') };
  });
  const GEO = { g: 34, d: 8 };
  function rangee(cv, e, t) {
    const [c, W, H] = prepare(cv), n = longueur(e), i = Math.min(t, n), s = e.X[i];
    const ws = Math.min(W * 0.3, 230), R0 = repereScene(ws, H);
    cadreScene(c, ws, H, R0); vent(c, R0, ws, t + 1 >= DEB);
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.globalAlpha = 0.6; c.beginPath(); for (let j = 0; j <= i; j++) c.lineTo(R0.X(e.X[j][0]), R0.Z(e.X[j][2])); c.stroke(); c.globalAlpha = 1;
    const hors = s.some((v, k) => v < LO[k] || v > HI[k]); drone(c, R0, s, hors ? css('--contra') : css('--fg'), 12, true);
    if (t >= n && n < NMAX) { c.fillStyle = css('--good'); c.textAlign = 'left'; c.fillText(`au but en ${fmt(n * D.dt, 1)} s`, 4, 13); }
    const g = ws + GEO.g, d = GEO.d, Xt = j => g + j / NMAX * (W - g - d), hs = 9, hp = (H - 20 - hs - 8) / 3;
    [[0, 'x'], [4, 'θ'], [5, 'θ̇']].forEach(([v, nom], k) => {
      const y0 = 4 + k * (hp + 2), Y = piste(v, y0, hp); murs(c, Y, v, g, W - d, y0, hp);
      c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(g, Y(0)); c.lineTo(W - d, Y(0)); c.stroke();
      if (v === 0) { c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.beginPath(); c.moveTo(g, Y(D.but[0])); c.lineTo(W - d, Y(D.but[0])); c.stroke(); c.setLineDash([]); }
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(nom, g - 6, Y(0) + 4);
      c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.beginPath(); e.X.forEach((q, j) => c.lineTo(Xt(j), Y(q[v]))); c.stroke();
      c.fillStyle = css('--contra'); e.X.forEach((q, j) => { if (j && (q[v] < LO[v] || q[v] > HI[v])) { c.beginPath(); c.arc(Xt(j), Y(q[v]), 2.5, 0, 7); c.fill(); } });
    });
    const y = H - 20 - hs, w = (W - g - d) / NMAX;
    e.st.forEach((st, j) => { c.fillStyle = couleurStatut(st); c.globalAlpha = 0.85; c.fillRect(Xt(j), y, Math.max(w - 0.3, 0.5), hs - 1); }); c.globalAlpha = 1;
    c.fillStyle = css('--contra'); e.viol.forEach((vv, j) => { if (vv) c.fillRect(Xt(j + 1) - 1, H - 19, 2.5, 6); });
    c.fillStyle = css('--series-1'); c.fillRect(Xt(DEB) - 1, 2, 2, H - 20);
    if (n < NMAX) { c.strokeStyle = css('--good'); c.lineWidth = 1; c.setLineDash([2, 2]); c.beginPath(); c.moveTo(Xt(n), 4); c.lineTo(Xt(n), H - 20); c.stroke(); c.setLineDash([]); }
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(Math.min(t, NMAX)), 2); c.lineTo(Xt(Math.min(t, NMAX)), H - 18); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 3); c.textAlign = 'right'; c.fillText(`${fmt(NMAX * D.dt, 0)} s`, W - d, H - 3);
  }
  const l1 = lecteur('l1', [['', null]], (_, t) => {
    rangees.forEach(R => {
      const e = ep(R.v); rangee(R.cv, e, t); const n = longueur(e), gar = e.st.filter(s => s === 'garanti').length;
      R.bilan.innerHTML = `<b>${e.bilan.violations}</b> pas hors limite sur ${n} · ${n < NMAX ? `au but en ${fmt(n * D.dt, 1)} s` : 'pas au but en 6 s'} · pas garantis : ${gar} sur ${n} (${Math.round(gar / n * 100)} %) · agents : ${e.agents[0]} → ${e.agents[1]}${e.reveils.length && e.reveils[e.reveils.length - 1] ? ` · ${e.reveils[e.reveils.length - 1]} réveils` : ''}`;
    });
  }, false, () => Math.max(...D.episodes.map(longueur)));
  rangees.forEach(R => {
    let tire = false; const seek = ev => { const r = R.cv.getBoundingClientRect(), g = Math.min(r.width * 0.3, 230) + GEO.g; l1.va(Math.round((ev.clientX - r.left - g) / (r.width - g - GEO.d) * NMAX)); };
    R.cv.addEventListener('pointerdown', ev => { tire = true; try { R.cv.setPointerCapture(ev.pointerId); } catch (_) {} seek(ev); });
    R.cv.addEventListener('pointermove', ev => tire && seek(ev)); R.cv.addEventListener('pointerup', () => { tire = false; });
  });

  // ---------- chapitre 3 : erreur réelle et erreur annoncée ----------
  let var2 = 3;
  function erreur(cv, e, t, v) {
    const [c, W, H] = prepare(cv), n = longueur(e), g = 50, d = 10, hy = 10, hb = 64, h1 = H - hb - hy - 18;
    const Xt = j => g + j / NMAX * (W - g - d);
    const vals = e.err.map(x => x[v]).concat(e.eps.map(x => x[v])).filter(x => x > 0);
    const hautv = Math.log10(Math.max(...vals, 1e-6)) + 0.2, basv = Math.max(hautv - 4.5, Math.log10(Math.min(...vals, 1)));
    const Y = x => hy + (1 - (Math.log10(Math.max(x, 10 ** basv)) - basv) / (hautv - basv)) * h1;
    c.strokeStyle = css('--line'); c.lineWidth = 1; c.fillStyle = css('--muted'); c.textAlign = 'right';
    for (let k = Math.ceil(basv); k <= hautv; k++) { c.beginPath(); c.moveTo(g, Y(10 ** k)); c.lineTo(W - d, Y(10 ** k)); c.stroke(); c.fillText(`10${'⁻'.repeat(k < 0)}${String(Math.abs(k)).split('').map(ch => '⁰¹²³⁴⁵⁶⁷⁸⁹'[ch]).join('')}`, g - 6, Y(10 ** k) + 4); }
    c.textAlign = 'left'; c.fillText(`${NOMS[v]} (${UNITES[v]}), erreur d'un pas`, g + 4, hy + 12);
    // annoncée (bleu), réelle (noir) ; les pas où la réelle dépasse l'annoncée, en rouge
    c.strokeStyle = css('--series-1'); c.lineWidth = 2; c.beginPath(); e.eps.forEach((x, j) => c.lineTo(Xt(j), Y(x[v]))); c.stroke();
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); e.err.forEach((x, j) => c.lineTo(Xt(j), Y(x[v]))); c.stroke();
    c.fillStyle = css('--contra'); e.err.forEach((x, j) => { if (x[v] > e.eps[j][v]) c.fillRect(Xt(j) - 1, hy + h1 + 2, 2.5, 5); });
    // couverture γ et réveils
    const y0 = hy + h1 + 12, Yg = x => y0 + (1 - x) * (hb - 18);
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText('γ', g - 6, Yg(0.5) + 4);
    c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(g, Yg(0)); c.lineTo(W - d, Yg(0)); c.moveTo(g, Yg(1)); c.lineTo(W - d, Yg(1)); c.stroke();
    c.strokeStyle = css('--good'); c.lineWidth = 1.5; c.beginPath(); e.gam.forEach((x, j) => c.lineTo(Xt(j), Yg(x))); c.stroke();
    c.strokeStyle = css('--series-2'); c.lineWidth = 2;
    e.reveils.forEach((r, j) => { const avant = j ? e.reveils[j - 1] : 0; if (r > avant) { c.beginPath(); c.moveTo(Xt(j), Yg(1) - 2); c.lineTo(Xt(j), Yg(0)); c.stroke(); } });
    c.fillStyle = css('--series-1'); c.fillRect(Xt(DEB) - 1, hy, 2, H - hy - 16);
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(t), hy); c.lineTo(Xt(t), H - 16); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 3); c.textAlign = 'right'; c.fillText(`${fmt(NMAX * D.dt, 0)} s`, W - d, H - 3);
    if (n < NMAX) { c.textAlign = 'left'; c.fillStyle = css('--good'); c.fillText('au but', Xt(n) + 4, hy + 24); }
  }
  function detection(e, v) {   // premier pas après le vent où l'erreur annoncée couvre de nouveau l'erreur réelle 10 pas d'affilée
    let k = 0; for (let j = DEB; j < longueur(e); j++) { k = e.err[j][v] <= e.eps[j][v] ? k + 1 : 0; if (k >= 10) return j - 9; } return null;
  }
  const CHOIX = VAR.map(v => [TITRES[v], ep(v)]);
  const l2 = lecteur('l2', CHOIX, (e, t) => {
    erreur($('c-erreur'), e, t, var2);
    const dep = e.err.slice(DEB).filter((x, j) => x[var2] > e.eps[DEB + j][var2]).length, n = longueur(e) - DEB, d = detection(e, var2);
    const av = e.err.slice(0, DEB).filter((x, j) => x[var2] > e.eps[j][var2]).length;
    $('e2').innerHTML = `Sur ${NOMS[var2]} : avant le vent, l'erreur annoncée est dépassée ${av} fois sur ${DEB} pas ; après, ${dep} fois sur ${n} (${Math.round(dep / Math.max(n, 1) * 100)} %). ` +
      (d === null ? 'Elle ne couvre plus jamais l\'erreur réelle dix pas d\'affilée.' : `Elle couvre de nouveau l'erreur réelle dix pas d'affilée à partir du pas ${d + 1}, ${fmt((d - DEB) * D.dt, 2)} s après le lever du vent.`) +
      ` À ce pas : réelle ${fmt(e.err[t][var2], 4)}, annoncée ${fmt(e.eps[t][var2], 4)} ${UNITES[var2]}, couverture γ = ${fmt(e.gam[t], 2)}.`;
  }, true, longueur);

  // ---------- chapitre 4 : le bouclier sous le vent ----------
  let var3 = 4;
  function scene(cv, e, t) {
    const [c, W, H] = prepare(cv), R = repereScene(W, H), s = e.X[t], S = e.S[t], k = couvert(e.cg[t]);
    cadreScene(c, W, H, R); vent(c, R, W, t + 1 >= DEB);
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.globalAlpha = 0.5; c.beginPath(); for (let j = 0; j <= t; j++) c.lineTo(R.X(e.X[j][0]), R.Z(e.X[j][2])); c.stroke(); c.globalAlpha = 1;
    for (let h = T - 1; h >= 0; h -= 2) { c.globalAlpha = 0.2 + 0.5 * (1 - h / T); drone(c, R, S[h], h < k ? css('--good') : css('--muted'), 16, false); }
    c.globalAlpha = 1; drone(c, R, s, s.some((v, i) => v < LO[i] || v > HI[i]) ? css('--contra') : css('--fg'), 16, true);
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.font = '12px ' + css('--font-body');
    c.fillText(`θ = ${fmt(s[4], 3)} rad · poussées ${fmt(e.A[Math.min(t, e.A.length - 1)][0], 3)} et ${fmt(e.A[Math.min(t, e.A.length - 1)][1], 3)} N`, 10, H - 4);
    c.fillText(k >= T ? 'plan couvert par des agents sur tout l\'horizon' : `plan couvert sur ${k} pas sur ${T}`, 10, 16);
  }
  function couloir(cv, e, t, v) {
    const [c, W, H] = prepare(cv), S = e.S[t], M = e.M[t], k = couvert(e.cg[t]);
    const PASSE = 40, n = PASSE + T, g = 44, d = 10, hy = 14, bas = 24, Xt = i => g + (i + PASSE) / n * (W - g - d), Y = piste(v, hy, H - hy - bas);
    murs(c, Y, v, g, W - d, hy, H - hy - bas);
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(fmt(HI[v], 1), g - 4, Y(HI[v]) + 4); c.fillText(fmt(LO[v], 1), g - 4, Y(LO[v]) + 4);
    c.textAlign = 'left'; c.fillText(`${NOMS[v]} (${UNITES[v]})`, g + 4, hy + 12);
    for (const [a, z, coul] of [[0, Math.min(k, T), css('--tube')], [Math.max(k - 1, 0), T, 'rgba(128,128,128,0.15)']]) {
      if (z - a < 1) continue; c.fillStyle = coul; c.beginPath();
      for (let h = a; h < z; h++) c.lineTo(Xt(h + 1), Y(S[h][v] + M[h][v]));
      for (let h = z - 1; h >= a; h--) c.lineTo(Xt(h + 1), Y(S[h][v] - M[h][v]));
      c.closePath(); c.fill();
    }
    c.strokeStyle = css('--fg'); c.lineWidth = 2; c.beginPath(); for (let i = Math.max(0, t - PASSE); i <= t; i++) c.lineTo(Xt(i - t), Y(e.X[i][v])); c.stroke();
    c.strokeStyle = css('--series-1'); c.setLineDash([5, 4]); c.beginPath(); c.moveTo(Xt(0), Y(e.X[t][v])); for (let h = 0; h < T; h++) c.lineTo(Xt(h + 1), Y(S[h][v])); c.stroke(); c.setLineDash([]);
    c.strokeStyle = css('--series-2'); c.lineWidth = 1.5; c.beginPath(); for (let h = 0; h <= T && t + h < e.X.length; h++) c.lineTo(Xt(h), Y(e.X[t + h][v])); c.stroke();
    if (DEB - t >= -PASSE && DEB - t <= T) { c.fillStyle = css('--series-1'); c.fillRect(Xt(DEB - t) - 1, hy, 2, H - hy - bas); }
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(0), hy); c.lineTo(Xt(0), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText('maintenant', Xt(0), H - 8); c.fillText(`−${fmt(PASSE * D.dt, 1)} s`, Xt(-PASSE), H - 8); c.fillText(`+${fmt(T * D.dt, 1)} s`, Xt(T), H - 8);
  }
  function statutTexte(st) {
    if (st === 'garanti') return '<b>Garanti.</b> Le plan tient les six limites avec toute la marge, revérifié sur le modèle.';
    if (st === 'pilote') return '<b>Pilote.</b> Le contrôleur ne se sait pas couvert pour ce pas : il rend la main au pilote, qui joue ce pas.';
    if (st === 'secours') return '<b>Contrôleur du banc.</b> C\'est lui qui joue ce pas ; il n\'annonce aucune garantie.';
    if (st === 'non couvert') return '<b>Non couvert.</b> Aucun agent ne couvre le pas appliqué : la marge est nulle, rien n\'est garanti.';
    if (st === 'invérifié') return '<b>Non vérifié.</b> Le plan tenait la marge sur la tangente du modèle, pas sur le modèle : pas garanti.';
    const a = parseFloat(st.split(' ')[1]);
    return a > 0 ? `<b>Repli.</b> Avec toute la marge, aucun plan ne tient : le contrôleur n'en garde que ${Math.round(a * 100)} %. Pas garanti.` : '<b>Repli sans marge.</b> Aucun plan ne tient la marge : le contrôleur planifie sur le modèle seul. Rien n\'est garanti.';
  }
  const l3 = lecteur('l3', CHOIX, (e, t) => {
    scene($('c-scene'), e, t); couloir($('c-couloir'), e, t, var3);
    let sort = null; for (let h = 0; h < T && t + h + 1 < e.X.length; h++) { const x = e.X[t + h + 1][var3], p = e.S[t][h][var3]; if (h < couvert(e.cg[t]) && Math.abs(x - p) > e.M[t][h][var3] + 1e-9) { sort = h + 1; break; } }
    $('e3').innerHTML = statutTexte(e.st[t]) + (e.viol[t] ? ' <b>Ce pas sort d\'une limite.</b>' : '') + (sort ? ` Sur ${NOMS[var3]}, le vrai vol sort du tube ${sort} pas plus loin : l'erreur annoncée était trop petite.` : '');
  }, true, longueur);

  // ---------- commandes ----------
  const groupe = (id, items, get, set, L) => {
    const g = $(id); items.forEach(([v, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.dataset.v = v; b.onclick = () => { set(v); maj(); L.tout(); }; g.append(b); });
    const maj = () => g.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === String(get())))); maj();
  };
  const VARS = NOMS.map((n, i) => [i, n]);
  groupe('g-var2', VARS, () => var2, v => { var2 = +v; }, l2);
  groupe('g-var3', VARS, () => var3, v => { var3 = +v; }, l3);
  document.addEventListener('keydown', ev => {
    if (!actif || /INPUT|SELECT|TEXTAREA/.test(ev.target.tagName)) return;
    if (ev.key === ' ' && ev.target.tagName !== 'BUTTON') { ev.preventDefault(); actif.bascule(); }
    if (ev.key === 'ArrowRight') actif.va(actif.t + 1); if (ev.key === 'ArrowLeft') actif.va(actif.t - 1);
  });
  let dernier = 0;
  const boucle = ts => {   // 15 pas par seconde, chaque lecteur pour lui-même
    for (const L of lecteurs) if (L.lecture) {
      L.acc += (ts - dernier) / 1000 * 15;
      while (L.acc >= 1) { L.acc -= 1; L.t++; if (L.t >= L.n(L.e)) { L.t = L.n(L.e) - 1; L.bascule(); break; } }
      L.tout();
    } else L.acc = 0;
    dernier = ts; requestAnimationFrame(boucle);
  };
  // pour le chapitre en 3D (page3d.js) : le même lecteur, les mêmes outils
  window.DRONE = { drone, lecteurs, lecteur, prepare, hachures, css, fmt, couleurStatut, enRepli, longueur, couvert, statutTexte, TITRES, DESC, NMAX };
  const toutDessiner = () => lecteurs.forEach(L => L.tout());
  new ResizeObserver(toutDessiner).observe(document.body);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', toutDessiner);
  toutDessiner(); requestAnimationFrame(boucle);
})();
