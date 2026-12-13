// Commande apprise : rejoue des épisodes enregistrés (DONNEES, écrit par page/trace.py), en quatre chapitres indépendants.
// Chaque chapitre a son lecteur (son épisode, son pas) ; les vues d'un chapitre ne lisent que l'état de son lecteur.
(() => {
  const D = DONNEES, B = D.borne, T = D.T, NOMS = ['x', 'ẋ', 'θ', 'θ̇'], UNITES = ['m', 'm/s', 'rad', 'rad/s'], NMAX = 150;
  const $ = id => document.getElementById(id);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const MODELE = D.modele_mesure;   // le modèle des épisodes rejoués : celui de la mesure (graine 16, tube appris)
  const gpJoue = (e, t) => e.variante === 'gp_mpc' || !!(e.secours && e.secours[t]);   // ce pas est joué par GP-MPC

  // ---------- outils ----------
  function prepare(cv) {
    const r = cv.getBoundingClientRect(), k = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cv.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, r.width, r.height);
    c.font = '11px ' + css('--font-body');
    return [c, r.width, r.height];
  }
  const rgb = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(x => x + x).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
  function critCouleur(c) {   // échelle séquentielle à une teinte, de nulle à 1,5 et plus
    const R = [0, 1, 2, 3, 4].map(i => rgb(css('--crit-' + i))), v = Math.min(Math.max(c, 0), 1.5) / 1.5 * 4;
    const i = Math.min(3, Math.floor(v)), f = v - i, a = R[i], b = R[i + 1];
    return `rgb(${a.map((x, j) => Math.round(x + (b[j] - x) * f)).join(',')})`;
  }
  const fmt = (x, n = 2) => x.toLocaleString('fr-FR', { maximumFractionDigits: n, minimumFractionDigits: n });
  const fmtC = c => c > 1.5 ? 'plus de 1,5' : fmt(c, 2);
  const couvert = p => { let k = 0; while (k < T && p.g[k] >= 0.5) k++; return k; };   // les premiers pas couverts du plan
  const enRepli = st => st.startsWith('repli') || st === 'invérifié' || st === 'non couvert';
  const longueur = e => e.st.length;
  // comment l'épisode finit : le banc l'arrête au but, mais aussi quand le chariot quitte la piste (2,4 m) ou que le pendule tombe
  const auBut = e => Math.hypot(...e.X[e.X.length - 1].map((v, i) => v - D.but[i])) < 0.11;
  const finTexte = e => auBut(e) ? `au but en ${fmt(longueur(e) / 15, 1)} s` : longueur(e) < NMAX ? `échec en ${fmt(longueur(e) / 15, 1)} s` : 'pas au but en 10 s';
  const pasDe = (e, t) => e.pas[Math.min(t, e.pas.length - 1)];
  function hachures(c, x, y, w, h, coul) {
    if (w <= 0 || h <= 0) return;
    c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.fillStyle = css('--contra-soft'); c.fillRect(x, y, w, h);
    c.strokeStyle = coul; c.globalAlpha = 0.35; c.lineWidth = 1;
    for (let k = -h; k < w + h; k += 8) { c.beginPath(); c.moveTo(x + k, y + h); c.lineTo(x + k + h, y); c.stroke(); }
    c.restore();
  }
  const echelleY = (y0, h, lim) => v => y0 + (1 - (Math.max(-lim, Math.min(lim, v)) + lim) / (2 * lim)) * h;
  const couleurPas = (e, t) => gpJoue(e, t) ? css('--muted') : couleurStatut(e.st[t]);
  function couleurStatut(st) { return st === 'garanti' ? css('--good') : enRepli(st) ? css('--warn') : css('--line'); }

  // ---------- le lecteur : un par chapitre ----------
  const lecteurs = []; let actif = null;
  function lecteur(id, choix, dessine, avecRuban) {
    // choix : [[étiquette, objet]] ; dessine(L) redessine les vues du chapitre ; L.e est l'objet choisi, L.t le pas
    const L = { i: 0, t: 0, lecture: false, acc: 0, choix, dessine, n: () => L.long(L.e) };
    L.long = o => o.st ? longueur(o) : Math.max(...TROIS.map(([v]) => longueur(o[v])));
    const z = $(id);
    z.innerHTML = `<div class="segs"><span class="sous">${id === 'l1' ? 'Départ' : 'Épisode'}</span><span class="segs departs" role="group" aria-label="Départ"></span></div>
      <div class="segs commandes"><button type="button" class="primary">Lecture</button><button type="button" aria-label="Pas précédent">‹</button><button type="button" aria-label="Pas suivant">›</button><span class="sous pas"></span><span class="statut"></span></div>` +
      (avecRuban ? `<div class="ruban-wrap"><canvas class="ruban" role="img" aria-label="L'épisode, un trait par pas : vert s'il est garanti, ambre s'il ne l'est pas, une marque rouge s'il sort d'une limite. Touchez pour vous placer."></canvas>
      <div class="cles">${[['--good', 'garanti'], ['--warn', 'pas garanti : repli, non vérifié ou non couvert'], ['--muted', 'pas garanti, joué par GP-MPC (hybride)'], ['--contra', 'hors limite']].map(([v, l]) => `<span><i style="background:var(${v})"></i>${l}</span>`).join('')}</div></div>` : '');
    const g = z.querySelector('.departs'), b = z.querySelector('.commandes'), [bl, ba, bv] = b.querySelectorAll('button');
    L.statut = b.querySelector('.statut'); L.pas = b.querySelector('.pas'); L.ruban = z.querySelector('canvas.ruban');
    const boutons = choix.map(([lab], i) => { const x = document.createElement('button'); x.type = 'button'; x.textContent = lab; x.onclick = () => { L.i = i; L.t = 0; maj(); }; g.append(x); return x; });
    L.e = choix[0][1];
    L.bascule = () => { L.lecture = !L.lecture; if (L.lecture && L.t >= L.n() - 1) L.t = 0; bl.textContent = L.lecture ? 'Pause' : 'Lecture'; actif = L; };
    L.va = t => { L.t = Math.max(0, Math.min(L.n() - 1, t)); actif = L; L.tout(); };
    bl.onclick = L.bascule; ba.onclick = () => L.va(L.t - 1); bv.onclick = () => L.va(L.t + 1);
    const maj = () => { L.e = choix[L.i][1]; boutons.forEach((x, i) => x.setAttribute('aria-pressed', String(i === L.i))); actif = L; L.tout(); };
    L.tout = () => {
      const n = L.n(), t = Math.min(L.t, n - 1);
      L.pas.textContent = `pas ${t + 1} / ${n} · ${fmt((t + 1) / 15, 1)} s`;
      if (L.e.st) {
        const st = L.e.st[t], v = L.e.viol[t];
        L.statut.className = 'statut ' + (v ? 'viol' : st === 'garanti' ? 'ok' : enRepli(st) ? 'repli' : '');
        L.statut.textContent = v ? '✕ hors limite' : gpJoue(L.e, t) ? '⇄ GP-MPC joue' : st === 'garanti' ? '✓ garanti' : st === 'invérifié' ? '◐ non vérifié' : st === 'non couvert' ? '◐ non couvert' : st.startsWith('repli') ? '◐ repli' : '○';
      } else L.statut.hidden = true;
      if (L.ruban) ruban(L.ruban, L.e, t);
      dessine(L.e, t, L);
    };
    if (L.ruban) {
      let tire = false; const seek = ev => { const r = L.ruban.getBoundingClientRect(); L.va(Math.floor((ev.clientX - r.left) / r.width * L.n())); };
      L.ruban.addEventListener('pointerdown', ev => { tire = true; L.ruban.setPointerCapture(ev.pointerId); seek(ev); });
      L.ruban.addEventListener('pointermove', ev => tire && seek(ev));
      L.ruban.addEventListener('pointerup', () => { tire = false; });
    }
    boutons[0].setAttribute('aria-pressed', 'true');
    lecteurs.push(L); return L;
  }
  function ruban(cv, e, t) {
    const [c, W, H] = prepare(cv), n = longueur(e), w = W / n;
    for (let i = 0; i < n; i++) {
      c.fillStyle = couleurPas(e, i); c.globalAlpha = 0.85; c.fillRect(i * w, 7, Math.max(w - 0.5, 0.5), H - 14); c.globalAlpha = 1;
      if (e.viol[i]) { c.fillStyle = css('--contra'); c.fillRect(i * w, 0, Math.max(w, 2), 6); c.fillRect(i * w, H - 6, Math.max(w, 2), 6); }
    }
    c.strokeStyle = css('--fg'); c.lineWidth = 2; c.strokeRect(Math.min(t, n - 1) * w - 1, 1, w + 2, H - 2);
  }

  // ---------- chapitre 1 : les contrôleurs de la mesure, sur ses dix départs ----------
  const TROIS = [
    ['a_priori', 'Modèle faux seul', "Les équations fausses d'un facteur 1,5, sans agents, avec une marge fixe. Le point de départ."],
    ['bouclier', 'kCELL avec bouclier', "Le modèle corrigé par les agents, et une marge faite des erreurs qu'ils s'attribuent (le tube appris)."],
    ['gp_mpc', 'GP-MPC du banc', 'Le concurrent : même modèle faux, corrigé par un processus gaussien. Il ne dit pas s\'il garantit.'],
    ['hybride', 'Hybride : kCELL et GP-MPC', 'kCELL joue quand il garantit le pas ; sinon GP-MPC joue ce pas-là. La version retenue.']];
  const M = MESURES, DEP = D.compares.map(o => +o.depart); let vueM = 'bouclier';
  const genre = o => { const s = o.bouclier.X[0], hors = s.some((v, i) => Math.abs(v) > B[i]); return (s[0] > 0.5 ? 'à droite' : s[0] < -0.5 ? 'à gauche' : 'au centre') + (hors ? ', hors limites' : ''); };
  const minis = DEP.map((d, k) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'mini';
    b.innerHTML = `<b>${k + 1}. ${genre(D.compares[k])}</b><canvas aria-hidden="true"></canvas><span></span>`;
    b.onclick = () => choisitDepart(k); $('cartes-mesure').append(b); return { b, d, k, cv: b.querySelector('canvas'), t: b.querySelector('span') };
  });
  function mini(m) {   // le plan (x, θ) : les quatre épisodes du contrôleur choisi depuis ce départ, un par graine
    const [c, W, H] = prepare(m.cv), V = M.quarante[vueM].filter(q => q.d === m.d), X = x => W / 2 + x / 2.5 * W / 2, Y = y => H / 2 - y / 0.27 * H / 2, n = V.filter(q => q.f.length).length;
    hachures(c, 0, 0, W, Y(B[2]), css('--contra')); hachures(c, 0, Y(-B[2]), W, H - Y(-B[2]), css('--contra')); hachures(c, 0, Y(B[2]), X(-B[0]), Y(-B[2]) - Y(B[2]), css('--contra')); hachures(c, X(B[0]), Y(B[2]), W - X(B[0]), Y(-B[2]) - Y(B[2]), css('--contra'));
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.globalAlpha = 0.5; V.forEach(q => { c.beginPath(); q.x.forEach((x, j) => c.lineTo(X(x), Y(q.th[j]))); c.stroke(); }); c.globalAlpha = 1;
    c.fillStyle = css('--good'); c.beginPath(); c.arc(X(D.but[0]), Y(0), 4, 0, 7); c.fill();
    c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.beginPath(); c.arc(X(V[0].x[0]), Y(V[0].th[0]), 4, 0, 7); c.stroke();
    c.fillStyle = css('--contra'); V.forEach(q => q.f.forEach(j => { c.beginPath(); c.arc(X(q.x[j + 1]), Y(q.th[j + 1]), 2.2, 0, 7); c.fill(); }));
    const ech = V.filter(q => q.n < 150 && Math.hypot(q.x[q.x.length - 1] - D.but[0], q.th[q.th.length - 1]) > 0.11).length;
    m.t.textContent = (ech ? `${ech} échec, ` : '') + (n ? `${n} épisode${n > 1 ? 's' : ''} sur ${V.length} hors limite` : 'aucune sortie');
  }
  const dessineMinis = () => minis.forEach(mini);
  function choisitDepart(k) { minis.forEach(m => m.b.setAttribute('aria-pressed', String(m.k === k))); if (l1.lecture) l1.bascule(); $('l1').querySelectorAll('.departs button')[k].click(); }
  const trio = $('trio'), rangees = TROIS.map(([v, nom, desc]) => {
    const f = document.createElement('figure'); f.className = 'vue rangee';
    f.innerHTML = `<figcaption><b>${nom}</b>${desc}</figcaption><canvas role="img" aria-label="${nom} : le chariot, puis θ et x sur tout l'épisode"></canvas><p class="bilan"></p>`;
    trio.append(f); return { v, cv: f.querySelector('canvas'), bilan: f.querySelector('.bilan') };
  });
  const GEO = { g: 34, d: 8 };
  function rangee(cv, e, t, avecStatut) {
    const [c, W, H] = prepare(cv), n = longueur(e), i = Math.min(t, n), s = e.X[i], hs = avecStatut ? 9 : 0;
    // le chariot, à gauche
    const ws = Math.min(W * 0.3, 240), sol = H - 22, sx = ws / 5.6, X = x => ws / 2 + x * sx, L = Math.min(H - 50, 0.9 * sx * 1.4 * 1.3);
    c.strokeStyle = css('--line'); c.lineWidth = 2; c.beginPath(); c.moveTo(X(-2.7), sol); c.lineTo(X(2.7), sol); c.stroke();
    hachures(c, X(-2.8), sol - 5, X(-2) - X(-2.8), 10, css('--contra')); hachures(c, X(2), sol - 5, X(2.8) - X(2), 10, css('--contra'));
    c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.lineWidth = 1; c.beginPath(); c.moveTo(X(D.but[0]), sol + 4); c.lineTo(X(D.but[0]), sol - L - 14); c.stroke(); c.setLineDash([]);
    const cx = X(s[0]); c.fillStyle = css('--good-soft'); c.beginPath(); c.moveTo(cx, sol - 8);
    c.arc(cx, sol - 8, L + 8, -Math.PI / 2 - B[2], -Math.PI / 2 + B[2]); c.closePath(); c.fill();
    const hors = Math.abs(s[2]) > B[2] || Math.abs(s[0]) > B[0], coul = hors ? css('--contra') : css('--fg');
    c.strokeStyle = coul; c.fillStyle = coul; c.lineWidth = 3; c.fillRect(cx - 14, sol - 14, 28, 12);
    const px = cx + Math.sin(s[2]) * L, py = sol - 8 - Math.cos(s[2]) * L;
    c.beginPath(); c.moveTo(cx, sol - 8); c.lineTo(px, py); c.stroke(); c.beginPath(); c.arc(px, py, 4.5, 0, 7); c.fill();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(`θ = ${fmt(s[2], 3)}`, 4, 13);
    if (t >= n && n < NMAX) { c.fillStyle = css(auBut(e) ? '--good' : '--contra'); c.fillText(finTexte(e), 4, 27); }
    // θ et x sur tout l'épisode, sur une échelle de temps commune aux trois rangées
    const g = ws + GEO.g, d = GEO.d, Xt = j => g + j / NMAX * (W - g - d), hp = (H - 20 - hs - 6) / 2;
    [[2, 'θ', 0.26], [0, 'x', 2.6]].forEach(([v, nom, lim], k) => {
      const y0 = 4 + k * (hp + 2), Y = echelleY(y0, hp, lim), b = B[v];
      hachures(c, g, y0, W - g - d, Y(b) - y0, css('--contra')); hachures(c, g, Y(-b), W - g - d, y0 + hp - Y(-b), css('--contra'));
      c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(g, Y(0)); c.lineTo(W - d, Y(0)); c.stroke();
      if (v === 0) { c.strokeStyle = css('--good'); c.setLineDash([3, 3]); c.beginPath(); c.moveTo(g, Y(D.but[0])); c.lineTo(W - d, Y(D.but[0])); c.stroke(); c.setLineDash([]); }
      c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(nom, g - 6, Y(0) + 4);
      c.strokeStyle = css('--fg'); c.lineWidth = 1.5; c.beginPath(); e.X.forEach((q, j) => c.lineTo(Xt(j), Y(q[v]))); c.stroke();
      c.fillStyle = css('--contra');
      e.viol.forEach((vv, j) => { if (vv && Math.abs(e.X[j + 1][v]) > B[v]) { c.beginPath(); c.arc(Xt(j + 1), Y(e.X[j + 1][v]), 2.8, 0, 7); c.fill(); } });
    });
    if (avecStatut) {   // la bande du bouclier : pas garantis ou non
      const y = H - 20 - hs, w = (W - g - d) / NMAX;
      e.st.forEach((st, j) => { c.fillStyle = couleurPas(e, j); c.globalAlpha = 0.85; c.fillRect(Xt(j), y, Math.max(w - 0.3, 0.5), hs - 1); });
      c.globalAlpha = 1;
    }
    c.fillStyle = css('--contra');   // tous les pas hors limite, quelle que soit la variable (ẋ et θ̇ comprises)
    e.viol.forEach((vv, j) => { if (vv) c.fillRect(Xt(j + 1) - 1, H - 17, 2.5, 6); });
    if (n < NMAX) { c.strokeStyle = css(auBut(e) ? '--good' : '--contra'); c.lineWidth = 1; c.setLineDash([2, 2]); c.beginPath(); c.moveTo(Xt(n), 4); c.lineTo(Xt(n), H - 18); c.stroke(); c.setLineDash([]); }
    c.strokeStyle = css('--fg'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(Math.min(t, NMAX)), 2); c.lineTo(Xt(Math.min(t, NMAX)), H - 16); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0 s', g, H - 4); c.textAlign = 'right'; c.fillText(`${fmt(NMAX / 15, 0)} s`, W - d, H - 4);
    return { g, d };
  }
  const nomDepart = e => `${DEP.indexOf(+e.depart) + 1}, ${e.variante === 'hybride' ? 'hybride' : 'bouclier seul'}${e.X[0].some((v, i) => Math.abs(v) > B[i]) ? ', parti hors limites' : ''}`;
  const l1 = lecteur('l1', D.compares.map((o, k) => [String(k + 1), o]), (o, t) => {
    rangees.forEach(R => {
      const e = o[R.v]; rangee(R.cv, e, t, R.v !== 'a_priori');
      const n = longueur(e), gar = e.st.filter(s => s === 'garanti').length;
      R.bilan.innerHTML = `<b>${e.bilan.violations}</b> pas hors limite sur ${n} · ${finTexte(e)} · coût ${fmt(e.bilan.cout, 0)}` +
        (R.v === 'bouclier' || R.v === 'hybride' ? ` · pas garantis : ${gar} sur ${n} (${Math.round(gar / n * 100)} %)` : '') + (R.v === 'hybride' ? `, les ${n - gar} autres joués par GP-MPC` : '');
    });
    minis.forEach(m => m.b.setAttribute('aria-pressed', String(D.compares[m.k] === o)));
  });
  rangees.forEach(R => {   // toucher une courbe pour se placer
    let tire = false; const seek = ev => { const r = R.cv.getBoundingClientRect(), g = Math.min(r.width * 0.3, 240) + GEO.g; l1.va(Math.round((ev.clientX - r.left - g) / (r.width - g - GEO.d) * NMAX)); };
    R.cv.addEventListener('pointerdown', ev => { tire = true; R.cv.setPointerCapture(ev.pointerId); seek(ev); });
    R.cv.addEventListener('pointermove', ev => tire && seek(ev)); R.cv.addEventListener('pointerup', () => { tire = false; });
  });

  // ---------- chapitre 2 : le bouclier à l'œuvre ----------
  function scene(cv, e, t) {
    const [c, W, H] = prepare(cv), p = pasDe(e, t), s = e.X[t];
    const sx = W / 5.6, x0 = W / 2, sol = H * 0.78, L = Math.min(1.4 * sx, sol - 50), X = x => x0 + x * sx;
    c.strokeStyle = css('--line'); c.lineWidth = 2; c.beginPath(); c.moveTo(X(-2.7), sol); c.lineTo(X(2.7), sol); c.stroke();
    hachures(c, X(-2.8), sol - 6, X(-2) - X(-2.8), 12, css('--contra')); hachures(c, X(2), sol - 6, X(2.8) - X(2), 12, css('--contra'));
    c.fillStyle = css('--muted'); c.textAlign = 'center';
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
    const cx = X(s[0]); c.fillStyle = css('--good-soft'); c.beginPath(); c.moveTo(cx, sol - 12);
    c.arc(cx, sol - 12, L + 14, -Math.PI / 2 - B[2], -Math.PI / 2 + B[2]); c.closePath(); c.fill();
    const k = couvert(p);
    for (let h = T - 1; h >= 0; h -= 2) pose(p.S[h], 0.12 + 0.45 * (1 - h / T), h < k ? css('--good') : css('--muted'), false);
    pose(s, 1, Math.abs(s[2]) > B[2] || Math.abs(s[0]) > B[0] ? css('--contra') : css('--fg'), true);
    const u = e.A[Math.min(t, e.A.length - 1)] || 0, fl = u / 10 * 60;
    c.strokeStyle = css('--series-1'); c.fillStyle = css('--series-1'); c.lineWidth = 3;
    c.beginPath(); c.moveTo(cx, sol - 13); c.lineTo(cx + fl, sol - 13); c.stroke();
    if (Math.abs(fl) > 4) { c.beginPath(); c.moveTo(cx + fl, sol - 13); c.lineTo(cx + fl - Math.sign(fl) * 8, sol - 18); c.lineTo(cx + fl - Math.sign(fl) * 8, sol - 8); c.fill(); }
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.font = '12px ' + css('--font-body');
    c.fillText(`force ${fmt(u, 1)} N · θ = ${fmt(s[2], 3)} rad`, 10, 18);
    c.fillText(k >= T ? 'plan couvert par des agents sur tout l\'horizon' : `plan couvert sur ${k} pas sur ${T}`, 10, 34);
  }
  function couloir(cv, e, t, v, vecu) {
    const [c, W, H] = prepare(cv), p = pasDe(e, t);
    const PASSE = 30, n = PASSE + T, g = 44, d = 10, hy = 14, bas = 24;
    const b = B[v], lim = 1.7 * b, Xt = i => g + (i + PASSE) / n * (W - g - d), Y = echelleY(hy, H - hy - bas, lim);
    hachures(c, g, hy, W - g - d, Y(b) - hy, css('--contra')); hachures(c, g, Y(-b), W - g - d, H - bas - Y(-b), css('--contra'));
    c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(g, Y(0)); c.lineTo(W - d, Y(0)); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'right';
    c.fillText(fmt(b, 2), g - 4, Y(b) + 4); c.fillText(fmt(-b, 2), g - 4, Y(-b) + 4); c.fillText('0', g - 4, Y(0) + 4);
    c.textAlign = 'left'; c.fillText(`${NOMS[v]} (${UNITES[v]})`, g + 4, hy + 12);
    const k = couvert(p);
    for (const [a, z, coul] of [[0, Math.min(k, T), css('--tube')], [Math.max(k - 1, 0), T, 'rgba(128,128,128,0.15)']]) {
      if (z - a < 1) continue; c.fillStyle = coul; c.beginPath();
      for (let h = a; h < z; h++) c.lineTo(Xt(h + 1), Y(p.S[h][v] + p.M[h][v]));
      for (let h = z - 1; h >= a; h--) c.lineTo(Xt(h + 1), Y(p.S[h][v] - p.M[h][v]));
      c.closePath(); c.fill();
    }
    c.strokeStyle = css('--fg'); c.lineWidth = 2; c.beginPath();
    for (let i = Math.max(0, t - PASSE); i <= t; i++) c.lineTo(Xt(i - t), Y(e.X[i][v])); c.stroke();
    c.strokeStyle = css('--series-1'); c.setLineDash([5, 4]); c.beginPath(); c.moveTo(Xt(0), Y(e.X[t][v]));
    for (let h = 0; h < T; h++) c.lineTo(Xt(h + 1), Y(p.S[h][v])); c.stroke(); c.setLineDash([]);
    if (vecu) {
      c.strokeStyle = css('--series-2'); c.lineWidth = 1.5; c.beginPath();
      for (let h = 0; h <= T && t + h < e.X.length; h++) c.lineTo(Xt(h), Y(e.X[t + h][v])); c.stroke();
    }
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(0), hy); c.lineTo(Xt(0), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'center';
    c.fillText('maintenant', Xt(0), H - 8); c.fillText('−2 s', Xt(-PASSE), H - 8); c.fillText(`+${fmt(T / 15, 1)} s`, Xt(T), H - 8);
  }
  function statutTexte(p) {
    const k = couvert(p);
    if (p.st === 'garanti') return `<b>Garanti.</b> Le plan tient les quatre limites avec toute la marge, revérifié sur le modèle${k < T ? `. Les agents le couvrent sur ses ${k} premiers pas ; au-delà, seule la limite nominale est imposée` : ', et les agents le couvrent sur tout l\'horizon'}.`;
    if (p.st === 'non couvert') return '<b>Non couvert.</b> Aucun agent ne couvre le pas qu\'on applique : le modèle y est le modèle faux, la marge est nulle sur tout l\'horizon. Le plan tient les limites nominales, mais rien n\'est garanti.';
    if (p.st === 'invérifié') return '<b>Non vérifié.</b> Le QP a trouvé un plan qui tient la marge sur la tangente du modèle ; revérifié sur le modèle lui-même, il la dépasse. Le pas n\'est pas garanti.';
    const a = parseFloat(p.st.split(' ')[1]);
    return a > 0 ? `<b>Repli.</b> Avec toute la marge, aucun plan ne tient : le contrôleur n'en garde que ${Math.round(a * 100)} %. Le pas n'est pas garanti.` : '<b>Repli sans marge.</b> Avec la marge, aucun plan ne tient : le contrôleur planifie sur le modèle seul. Rien n\'est garanti à ce pas.';
  }
  const DEPARTS = D.episodes.map(e => [nomDepart(e), e]);
  let var2 = 2, vecu = true;
  const l2 = lecteur('l2', DEPARTS, (e, t) => {
    scene($('c-scene'), e, t); couloir($('c-couloir'), e, t, var2, vecu);
    $('e2').innerHTML = statutTexte(pasDe(e, t)) + (gpJoue(e, t) ? ' <b>GP-MPC joue ce pas</b> : le plan montré est celui que kCELL proposait, pas celui qui est joué.' : '') + (e.viol[t] ? ' <b>Ce pas sort d\'une limite.</b>' : '');
  }, true);

  // ---------- chapitre 3 : d'où vient la marge ----------
  const PROJ = { th: { i: [2, 3], cov: 'th', bornes: [0.23, 2.3], noms: ['θ (rad)', 'θ̇ (rad/s)'] }, x: { i: [0, 1], cov: 'x', bornes: [2.6, 2.6], noms: ['x (m)', 'ẋ (m/s)'] } };
  let proj = 'th', survol = null, R3 = null;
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
  function dessineAgents(c, W, H, mod, pr, crit, utilises, montre) {
    const R = repere(W, H, pr), A = mod.agents, [i0, i1] = pr.i, bx = B[i0], by = B[i1];
    hachures(c, 0, 0, R.X(-bx), H, css('--contra')); hachures(c, R.X(bx), 0, W - R.X(bx), H, css('--contra'));
    hachures(c, R.X(-bx), 0, R.X(bx) - R.X(-bx), R.Y(by), css('--contra')); hachures(c, R.X(-bx), R.Y(-by), R.X(bx) - R.X(-bx), H - R.Y(-by), css('--contra'));
    c.strokeStyle = css('--line'); c.lineWidth = 1; c.beginPath(); c.moveTo(R.X(0), 0); c.lineTo(R.X(0), H); c.moveTo(0, R.Y(0)); c.lineTo(W, R.Y(0)); c.stroke();
    const ordre = A.id.map((_, j) => j).sort((a, b) => crit(A.id[a]) - crit(A.id[b]));
    for (const j of ordre) {   // la région (ellipse à 1σ) de l'agent survolé seulement : projetées, elles se recouvrent toutes
      const id = A.id[j]; if (id !== montre) continue;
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
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(pr.noms[0], W - 6, R.Y(0) - 6); c.textAlign = 'left'; c.fillText(pr.noms[1], R.X(0) + 6, 14);
    return R;
  }
  function carte(cv, e, t) {
    const [c, W, H] = prepare(cv), p = pasDe(e, t), pr = PROJ[proj], [i0, i1] = pr.i;
    const R = dessineAgents(c, W, H, MODELE, pr, id => p.crit[id] || 0, new Set(p.ag.flat().map(a => a[0])), survol);
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.globalAlpha = 0.6; c.beginPath();
    for (let i = 0; i <= t; i++) c.lineTo(R.X(e.X[i][i0]), R.Y(e.X[i][i1])); c.stroke(); c.globalAlpha = 1;
    const k = couvert(p);
    c.strokeStyle = css('--series-1'); c.lineWidth = 1.5; c.setLineDash([4, 3]); c.beginPath(); c.moveTo(R.X(e.X[t][i0]), R.Y(e.X[t][i1]));
    for (const s of p.S) c.lineTo(R.X(s[i0]), R.Y(s[i1])); c.stroke(); c.setLineDash([]);
    p.S.forEach((s, h) => { c.fillStyle = h < k ? css('--good') : css('--muted'); c.beginPath(); c.arc(R.X(s[i0]), R.Y(s[i1]), 3, 0, 7); c.fill(); });
    c.fillStyle = css('--fg'); c.strokeStyle = css('--surface'); c.lineWidth = 2; c.beginPath(); c.arc(R.X(e.X[t][i0]), R.Y(e.X[t][i1]), 6, 0, 7); c.fill(); c.stroke();
    R3 = R;
  }
  function bande(cv, e, t) {
    const [c, W, H] = prepare(cv), p = pasDe(e, t), k = couvert(p);
    const g = 34, hb = 14, w = (W - g) / T, h = (H - hb) / 4;
    c.textBaseline = 'middle';
    for (let i = 0; i < 4; i++) {
      c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText(NOMS[i], 4, i * h + h / 2);
      for (let j = 0; j < T; j++) {
        const x = g + j * w, y = i * h;
        if (j >= k) { hachures(c, x + 1, y + 1, w - 2, h - 2, css('--muted')); continue; }
        const place = Math.max(B[i] - Math.abs(p.S[j][i]), 0.05 * B[i]);
        c.fillStyle = critCouleur(p.M[j][i] / place); c.fillRect(x + 1, y + 1, w - 2, h - 2);
      }
    }
    if (p.cause) { c.strokeStyle = css('--contra'); c.lineWidth = 2; c.strokeRect(g + (p.cause[0] - 1) * w, p.cause[1] * h, w, h); }
    c.fillStyle = css('--muted'); c.textBaseline = 'alphabetic'; c.textAlign = 'left'; c.fillText('pas 1', g, H - 1);
    c.textAlign = 'right'; c.fillText(`pas ${T}`, W, H - 1);
  }
  function echelle() {
    const [c, W, H] = prepare($('c-echelle'));
    for (let x = 0; x < W; x++) { c.fillStyle = critCouleur(x / W * 1.5); c.fillRect(x, 0, 1, H - 12); }
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('0', 0, H); c.textAlign = 'center'; c.fillText('1', W / 1.5, H); c.textAlign = 'right'; c.fillText('1,5 et plus', W, H);
  }
  const l3 = lecteur('l3', DEPARTS, (e, t) => {
    carte($('c-carte'), e, t); bande($('c-place'), e, t);
    const p = pasDe(e, t), m = p.M[9][2], cs = Object.entries(p.crit).sort((a, b) => b[1] - a[1]);
    $('e3').innerHTML = `Marge sur θ, 10 pas plus loin : ${fmt(m, 3)} rad, ${Math.round(m / B[2] * 100)} % de la place.` +
      (cs.length ? ` Agent le plus critique : n° ${cs[0][0]}, criticité ${fmtC(cs[0][1])}${cs[0][1] >= 1 ? ' : la marge où il pèse prend toute la place.' : '.'}` : '');
  }, true);
  function survolCarte(ev) {
    const cv = $('c-carte'), r = cv.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top, R = R3;
    if (!R) return;
    const A = MODELE.agents, [i0, i1] = PROJ[proj].i, p = pasDe(l3.e, l3.t);
    let best = null, bd = 14 * 14;
    A.id.forEach((id, j) => { const d2 = (R.X(A.mu[j][i0]) - mx) ** 2 + (R.Y(A.mu[j][i1]) - my) ** 2; if (d2 <= bd) { bd = d2; best = j; } });
    const avant = survol; survol = best === null ? null : A.id[best]; if (avant !== survol) carte(cv, l3.e, l3.t);
    const bl = $('bulle');
    if (best === null) { bl.hidden = true; return; }
    const id = A.id[best], cr = p.crit[id] || 0;
    bl.innerHTML = `<b>Agent n° ${id}</b><br>${A.n[best]} points vus · confiance ${fmt(A.conf[best], 2)}<br>erreur propre (2σ) sur θ̇ : ${fmt(A.sig[best][3], 4)} rad/s<br>criticité à ce pas : ${fmtC(cr)}${cr >= 1 ? ' : la marge où il pèse prend toute la place' : ''}`;
    bl.hidden = false; const f = cv.parentElement.getBoundingClientRect();
    bl.style.left = Math.min(mx + (r.left - f.left) + 12, f.width - 240) + 'px'; bl.style.top = (my + (r.top - f.top) + 12) + 'px';
  }

  // ---------- chapitre 4 : comment le plan est choisi ----------
  let var4 = 2;
  function horizonGlissant(cv, e, i, v) {
    const [c, W, H] = prepare(cv), AV = 12, n = AV + T, g = 44, d = 10, hy = 14, bas = 22, b = B[v], lim = 1.7 * b;
    const Xt = j => g + (j - i + AV) / n * (W - g - d), Y = echelleY(hy, H - hy - bas, lim);
    hachures(c, g, hy, W - g - d, Y(b) - hy, css('--contra')); hachures(c, g, Y(-b), W - g - d, H - bas - Y(-b), css('--contra'));
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(fmt(b, 2), g - 4, Y(b) + 4); c.fillText(fmt(-b, 2), g - 4, Y(-b) + 4);
    c.textAlign = 'left'; c.fillText(`${NOMS[v]} (${UNITES[v]})`, g + 4, hy + 12);
    for (let j = Math.max(0, i - AV); j <= i; j++) {
      const q = e.pas[j], age = i - j; c.globalAlpha = j === i ? 1 : 0.15 + 0.5 * (1 - age / AV);
      c.strokeStyle = css('--series-1'); c.lineWidth = j === i ? 2 : 1; c.beginPath(); c.moveTo(Xt(j), Y(e.X[j][v]));
      q.S.forEach((s, h) => c.lineTo(Xt(j + h + 1), Y(s[v]))); c.stroke();
      c.fillStyle = css('--series-1'); c.beginPath(); c.arc(Xt(j), Y(e.X[j][v]), 2.5, 0, 7); c.fill();
    }
    c.globalAlpha = 1; c.strokeStyle = css('--fg'); c.lineWidth = 2.5; c.beginPath();
    for (let j = Math.max(0, i - AV); j <= i; j++) c.lineTo(Xt(j), Y(e.X[j][v])); c.stroke();
    c.strokeStyle = css('--muted'); c.lineWidth = 1; c.beginPath(); c.moveTo(Xt(i), hy); c.lineTo(Xt(i), H - bas); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText('maintenant', Xt(i), H - 6);
    c.textAlign = 'left'; c.fillText(`−${fmt(AV / 15, 1)} s`, g, H - 6); c.textAlign = 'right'; c.fillText(`+${fmt(T / 15, 1)} s`, W - d, H - 6);
    if (i > 0) {
      const a = e.pas[i - 1].S, z = e.pas[i].S; let m = 0;
      for (let h = 1; h < T; h++) m = Math.max(m, Math.abs(a[h][v] - z[h - 1][v]));
      $('n-glisse').textContent = `Le plan a changé d'au plus ${fmt(m, 3)} ${UNITES[v]} depuis le pas précédent, pour les mêmes instants.`;
    } else $('n-glisse').textContent = '';
  }
  function sqp(cv, e, t) {
    const [c, W, H] = prepare(cv), p = pasDe(e, t), it = p.sqp || [];
    const g = 44, d = 10, hy = 14, h1 = H * 0.62, bas = 20, b = B[2], lim = 1.6 * b, k = couvert(p);
    const Xt = h => g + h / T * (W - g - d), Y = echelleY(hy, h1 - hy, lim);
    hachures(c, g, hy, W - g - d, Y(b) - hy, css('--contra')); hachures(c, g, Y(-b), W - g - d, h1 - Y(-b), css('--contra'));
    c.strokeStyle = css('--contra'); c.setLineDash([2, 3]); c.lineWidth = 1;
    for (const sg of [1, -1]) { c.beginPath(); for (let h = 0; h < Math.min(k, T); h++) c.lineTo(Xt(h + 1), Y(sg * (b - p.M[h][2]))); c.stroke(); }
    c.setLineDash([]);
    c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('θ (rad) sur l\'horizon', g + 4, hy + 12);
    c.textAlign = 'right'; c.fillStyle = css('--series-1'); c.fillText('— plan de chaque itération', W - d - 4, hy + 12);
    c.fillStyle = css('--series-2'); c.fillText('- - prévision de la tangente', W - d - 4, hy + 26);
    const th = j => j < it.length - 1 ? it[j].th : p.S.map(s => s[2]), s0 = e.X[t][2];
    const n = it.length, teinte = j => 0.3 + 0.7 * j / Math.max(n - 1, 1);
    let ecart = 0;
    for (let j = 0; j < n; j++) {
      c.globalAlpha = teinte(j); c.strokeStyle = css('--series-1'); c.lineWidth = j === n - 1 ? 2.2 : 1.4; c.beginPath(); c.moveTo(Xt(0), Y(s0));
      th(j).forEach((v, h) => c.lineTo(Xt(h + 1), Y(v))); c.stroke(); c.globalAlpha = 1;
      if (j < n - 1 && it[j].lin) {
        c.strokeStyle = css('--series-2'); c.setLineDash([4, 3]); c.lineWidth = 1.3; c.beginPath(); c.moveTo(Xt(0), Y(s0));
        it[j].lin.forEach((v, h) => c.lineTo(Xt(h + 1), Y(v))); c.stroke(); c.setLineDash([]);
        th(j + 1).forEach((v, h) => { ecart = Math.max(ecart, Math.abs(v - it[j].lin[h])); });
      }
    }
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
  function causeTexte(p) {
    if (!p.cause) return 'Aucune limite n\'est active : le plan va au but sans être gêné.';
    const [h, i, prix] = p.cause, lim = `<b>|${NOMS[i]}| ≤ ${fmt(B[i], 2)}</b>, ${h} pas plus loin (${fmt(h / 15, 1)} s)`;
    return prix >= 1e4 ? `La limite qui décide : ${lim}. Même sur le modèle, aucun plan ne la tient : le contrôleur la relâche et paie l'écart au prix de la pénalité (10⁵ par unité).`
      : `La limite qui décide : ${lim}. Son prix : ${fmt(prix, 1)}, ce que coûterait au plan une unité de place en moins (multiplicateur du QP).`;
  }
  const l4 = lecteur('l4', DEPARTS, (e, t) => {
    horizonGlissant($('c-glisse'), e, t, var4); sqp($('c-sqp'), e, t);
    const p = pasDe(e, t); let hors = null;
    p.S.forEach((q, h) => q.forEach((v, i) => { if (!hors && Math.abs(v) > B[i]) hors = [h + 1, i]; }));
    $('pourquoi').innerHTML = (gpJoue(e, t) ? '<b>GP-MPC joue ce pas :</b> le plan ci-dessus est celui que kCELL proposait. ' : '') + `Force appliquée : ${fmt(e.A[Math.min(t, e.A.length - 1)], 1)} N. ` + causeTexte(p) +
      (hors ? ` <b>Mais sur le modèle, le plan retenu sort de |${NOMS[hors[1]]}| ≤ ${fmt(B[hors[1]], 2)} au pas ${hors[0]}</b> : le QP l'a jugé dans les limites sur la tangente, qui se trompe loin dans l'horizon. Seule la première force est appliquée, le plan est refait au pas suivant, et ce pas n'est pas garanti.` : '');
  }, true);

  // ---------- les cartes côte à côte (section « Apprendre là où c'est critique ») ----------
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
    for (const [cv, m] of figs) {
      const A = m.agents, [c, W, H] = prepare(cv), smax = Math.max(...A.sig.map(s => s[3]), 1e-9);
      dessineAgents(c, W, H, m, PROJ.th, id => A.sig[A.id.indexOf(id)][3] / smax * 1.5, null, null);
    }
  }

  // ---------- commandes ----------
  const groupe = (id, items, get, set, L) => {
    const g = $(id); items.forEach(([v, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.dataset.v = v; b.onclick = () => { set(v); maj(); L.tout(); }; g.append(b); });
    const maj = () => g.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === String(get())))); maj();
  };
  const VARS = [[0, 'x'], [1, 'ẋ'], [2, 'θ'], [3, 'θ̇']];
  groupe('g-var', VARS, () => var2, v => { var2 = +v; }, l2);
  groupe('g-var4', VARS, () => var4, v => { var4 = +v; }, l4);
  groupe('g-mesure', [['bouclier', 'kCELL avec bouclier'], ['gp_mpc', 'GP-MPC'], ['hybride', 'Hybride']], () => vueM, v => { vueM = v; dessineMinis(); }, { tout() {} });
  groupe('g-proj', [['th', 'θ et θ̇'], ['x', 'x et ẋ']], () => proj, v => { proj = v; }, l3);
  $('k-vecu').onchange = ev => { vecu = ev.target.checked; l2.tout(); };
  $('c-carte').addEventListener('pointermove', survolCarte);
  $('c-carte').addEventListener('pointerleave', () => { $('bulle').hidden = true; if (survol != null) { survol = null; l3.tout(); } });
  document.addEventListener('keydown', ev => {
    if (!actif || /INPUT|SELECT|TEXTAREA/.test(ev.target.tagName)) return;
    if (ev.key === ' ' && ev.target.tagName !== 'BUTTON') { ev.preventDefault(); actif.bascule(); }
    if (ev.key === 'ArrowRight') actif.va(actif.t + 1); if (ev.key === 'ArrowLeft') actif.va(actif.t - 1);
  });
  let dernier = 0;
  const boucle = ts => {   // 6 pas par seconde, chaque lecteur pour lui-même
    for (const L of lecteurs) if (L.lecture) {
      L.acc += (ts - dernier) / 1000 * 6;
      while (L.acc >= 1) { L.acc -= 1; L.t++; if (L.t >= L.n()) { L.t = L.n() - 1; L.bascule(); break; } }
      L.tout();
    } else L.acc = 0;
    dernier = ts; requestAnimationFrame(boucle);
  };
  const toutDessiner = () => { lecteurs.forEach(L => L.tout()); echelle(); cartes3(); dessineMinis(); };
  new ResizeObserver(toutDessiner).observe(document.body);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', toutDessiner);
  toutDessiner(); requestAnimationFrame(boucle);
})();
