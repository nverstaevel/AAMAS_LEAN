
/* ---------- Interface ---------- */
(function () {
  const $ = (id) => document.getElementById(id);
  const cfg = { map: 'batiment', comp: 'glouton', N: 6, rho: 6, demi: true, speed: 8, overlay: false };
  let seed = 7;
  let simA, simB, playing = true, metric = 'max';
  const maps = {};
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const COMP = {
    glouton: { name: 'Glouton sans coopération', desc: 'Chaque robot vise la case la plus oisive qu’il perçoit, sans tenir compte des autres robots. Même rayon de visée, même arbitrage.' },
    aleatoire: { name: 'Marche aléatoire', desc: 'Chaque robot se déplace vers une case voisine tirée au hasard. Même arbitrage que l’AMAS.' },
  };

  function mapOf(kind) { return maps[kind] || (maps[kind] = buildMap(kind)); }

  function reset(prerun) {
    const map = mapOf(cfg.map);
    const start = chooseStart(map, cfg.N, seed);
    simA = createSim(map, cfg, 'amas', start, seed);
    simB = createSim(map, cfg, cfg.comp, start, seed);
    for (let i = 0; i < (prerun || 0); i++) { step(simA); step(simB); }
    $('name-b').textContent = COMP[cfg.comp].name;
    $('desc-b').textContent = COMP[cfg.comp].desc;
    buildMetrics();
    render();
  }

  /* ----- Métriques ----- */
  const ROWS = [
    { key: 'coll', label: 'Collisions (deux robots sur une case)' },
    { key: 'redL', label: 'Cibles en double, robots qui se voient' },
    { key: 'redG', label: 'Cibles en double, toutes paires' },
    { key: 'bloc', label: 'Pas bloqués par un robot' },
    { key: 'att', label: 'Attentes d’arbitrage (un prioritaire passe)' },
  ];
  function badgeFor(strategy, key) {
    const P = (lean) => ['b-proved', 'Prouvé', lean];
    const NG = ['b-none', 'Non garanti', null];
    if (key === 'coll') return strategy === 'amas' ? P('surete') : ['b-proved', 'Prouvé (même arbitrage)', 'surete'];
    if (key === 'att') return ['b-measured', 'Autorisé', strategy === 'amas' ? 'progres_local' : null];
    if (strategy === 'aleatoire' && (key === 'redL' || key === 'redG')) return ['b-measured', 'Sans objet', null];
    if (strategy !== 'amas') return NG;
    if (key === 'redL') return P('non_redondance');
    if (key === 'redG') return cfg.demi ? P('non_redondance_globale') : ['b-none', 'Non garanti (visée > ρ/2)', null];
    if (key === 'bloc') return P('case_suivante_libre');
    return NG;
  }
  function buildMetrics() {
    for (const [id, sim] of [['a', simA], ['b', simB]]) {
      const box = $('met-' + id);
      box.innerHTML = '';
      for (const row of ROWS) {
        const [cls, txt, lean] = badgeFor(sim.strategy, row.key);
        const el = document.createElement('div');
        el.className = 'metric';
        el.innerHTML = '<span class="label"></span><span class="value" id="v-' + id + '-' + row.key + '">0</span><span class="badge ' + cls + '"></span>';
        el.querySelector('.label').textContent = row.label;
        el.querySelector('.badge').innerHTML = txt + (lean ? ' · <span class="mono">' + lean + '</span>' : '');
        el.dataset.proved = cls === 'b-proved' ? '1' : '0';
        box.appendChild(el);
      }
      const idle = $('idle-' + id);
      idle.innerHTML = '<div><span>Oisiveté max</span><strong id="i-' + id + '-max">0</strong></div>' +
        '<div><span>Pire observée</span><strong id="i-' + id + '-worst">0</strong></div>' +
        '<div><span>Moyenne</span><strong id="i-' + id + '-mean">0</strong></div>';
    }
  }
  function updateMetrics() {
    for (const [id, sim] of [['a', simA], ['b', simB]]) {
      for (const row of ROWS) {
        const v = $('v-' + id + '-' + row.key);
        const val = sim.cum[row.key];
        v.textContent = val;
        const proved = v.parentElement.dataset.proved === '1';
        v.classList.toggle('bad', !proved && val > 0 && row.key !== 'att');
      }
      $('i-' + id + '-max').textContent = sim.cur.max;
      $('i-' + id + '-worst').textContent = sim.worst;
      $('i-' + id + '-mean').textContent = sim.cur.mean.toFixed(1);
    }
    $('cycle').textContent = 'cycle ' + simA.t;
  }

  /* ----- Couleurs du thème ----- */
  function tok(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  function hex(h) {
    h = h.replace('#', '');
    if (h.length === 3) h = h.split('').map((c) => c + c).join('');
    const v = parseInt(h, 16);
    return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
  }
  function palette() {
    return {
      lo: hex(tok('--heat-lo')), hi: hex(tok('--heat-hi')), wall: tok('--wall'), bg: tok('--bg'),
      s1: tok('--series-1'), s2: tok('--series-2'), on: tok('--on-series'), contra: tok('--contra'),
      fg: tok('--fg'), muted: tok('--muted'), line: tok('--line'),
    };
  }

  /* ----- Grilles ----- */
  function drawGrid(canvas, sim, color, scale, pal) {
    const M = sim.map, n = M.n, D = M.D;
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth;
    if (!w) return;
    const cs = w / M.W, h = cs * M.H;
    const pw = Math.round(w * dpr), ph = Math.round(h * dpr);
    if (canvas.width !== pw || canvas.height !== ph) { canvas.width = pw; canvas.height = ph; }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, w, h);
    const gap = cs > 12 ? 1 : 0.5;
    for (let i = 0; i < n; i++) {
      const x = (i % M.W) * cs, y = ((i / M.W) | 0) * cs;
      if (M.wall[i]) { ctx.fillStyle = pal.wall; ctx.fillRect(x, y, cs, cs); continue; }
      const f = Math.min(1, sim.ois[i] / scale);
      const c = [0, 1, 2].map((j) => Math.round(pal.lo[j] + (pal.hi[j] - pal.lo[j]) * f));
      ctx.fillStyle = 'rgb(' + c.join(',') + ')';
      ctx.fillRect(x + gap / 2, y + gap / 2, cs - gap, cs - gap);
    }
    const center = (i) => [(i % M.W) * cs + cs / 2, ((i / M.W) | 0) * cs + cs / 2];

    // Perception du robot 1
    if (cfg.overlay && sim.pos.length) {
      const p = sim.pos[0];
      const k = cfg.demi ? Math.floor(cfg.rho / 2) : cfg.rho;
      ctx.save();
      for (const c of M.free) {
        const d = D[p * n + c];
        if (d <= cfg.rho) {
          const x = (c % M.W) * cs, y = ((c / M.W) | 0) * cs;
          ctx.globalAlpha = d <= k ? 0.28 : 0.12;
          ctx.fillStyle = color;
          ctx.fillRect(x, y, cs, cs);
        }
      }
      ctx.restore();
    }

    // Cibles
    ctx.lineWidth = Math.max(1.5, cs * 0.08);
    for (let r = 0; r < sim.pos.length; r++) {
      const t = sim.targets[r];
      if (t < 0) continue;
      const [x0, y0] = center(sim.pos[r]);
      const [x1, y1] = center(t);
      const red = sim.redundant[r];
      ctx.strokeStyle = red ? pal.contra : color;
      ctx.setLineDash(red ? [] : [cs * 0.25, cs * 0.2]);
      ctx.globalAlpha = red ? 0.95 : 0.7;
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      ctx.setLineDash([]);
      ctx.beginPath(); ctx.arc(x1, y1, cs * 0.28, 0, Math.PI * 2); ctx.stroke();
      ctx.globalAlpha = 1;
    }

    // Robots
    const rad = cs * 0.4;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '600 ' + Math.max(8, Math.round(cs * 0.45)) + 'px "IBM Plex Sans", system-ui, sans-serif';
    for (let r = 0; r < sim.pos.length; r++) {
      const [x, y] = center(sim.pos[r]);
      ctx.beginPath(); ctx.arc(x, y, rad, 0, Math.PI * 2);
      ctx.fillStyle = color; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = pal.bg; ctx.stroke();
      if (cs >= 14) { ctx.fillStyle = pal.on; ctx.fillText(String(r + 1), x, y + 0.5); }
    }
  }

  /* ----- Courbe ----- */
  const svgNS = 'http://www.w3.org/2000/svg';
  function el(name, attrs, parent) {
    const e = document.createElementNS(svgNS, name);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function niceMax(v) {
    if (v <= 10) return 10;
    const p = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= v) return m * p;
    return 10 * p;
  }
  let chartGeom = null;
  function drawChart(pal) {
    const svg = $('chart');
    const W = svg.clientWidth || 600, H = 240;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    const A = simA.hist[metric], B = simB.hist[metric];
    const len = Math.max(A.length, B.length);
    const m = { l: 40, r: 96, t: 12, b: 26 };
    const iw = Math.max(10, W - m.l - m.r), ih = H - m.t - m.b;
    const ymax = niceMax(Math.max(1, ...A, ...B));
    const x = (i) => m.l + (len <= 1 ? 0 : (i / 299) * iw);
    const y = (v) => m.t + ih - (v / ymax) * ih;
    for (let j = 0; j <= 4; j++) {
      const v = (ymax / 4) * j;
      el('line', { x1: m.l, x2: m.l + iw, y1: y(v), y2: y(v), class: 'gridline' }, svg);
      const t = el('text', { x: m.l - 6, y: y(v) + 4, 'text-anchor': 'end', class: 'axis' }, svg);
      t.textContent = Number.isInteger(v) ? v : v.toFixed(1);
    }
    const t0 = simA.t - len + 1;
    for (const frac of [0, 0.5, 1]) {
      const i = Math.round(frac * 299);
      const t = el('text', { x: x(i), y: H - 6, 'text-anchor': frac === 0 ? 'start' : frac === 1 ? 'end' : 'middle', class: 'axis' }, svg);
      t.textContent = 'cycle ' + Math.max(0, t0 + i);
    }
    const path = (arr) => arr.map((v, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1)).join(' ');
    if (len) {
      el('path', { d: path(B), fill: 'none', stroke: pal.s2, 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
      el('path', { d: path(A), fill: 'none', stroke: pal.s1, 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
      // étiquettes de fin
      let ya = y(A[A.length - 1]), yb = y(B[B.length - 1]);
      if (Math.abs(ya - yb) < 14) { if (ya <= yb) { ya -= 7; yb += 7; } else { ya += 7; yb -= 7; } }
      const xe = x(len - 1);
      el('circle', { cx: xe, cy: y(A[A.length - 1]), r: 4, fill: pal.s1, stroke: pal.bg, 'stroke-width': 2 }, svg);
      el('circle', { cx: xe, cy: y(B[B.length - 1]), r: 4, fill: pal.s2, stroke: pal.bg, 'stroke-width': 2 }, svg);
      const la = el('text', { x: xe + 8, y: ya + 4, class: 'endlabel' }, svg); la.textContent = 'AMAS ' + fmt(A[A.length - 1]);
      const lb = el('text', { x: xe + 8, y: yb + 4, class: 'endlabel' }, svg); lb.textContent = shortName() + ' ' + fmt(B[B.length - 1]);
    }
    chartGeom = { x, y, len, t0, m, iw, A, B };
    if (hoverIdx != null) drawCross(svg, pal);
  }
  function fmt(v) { return metric === 'max' ? String(v) : v.toFixed(1); }
  function shortName() { return cfg.comp === 'glouton' ? 'Glouton' : 'Aléatoire'; }
  let hoverIdx = null;
  function drawCross(svg, pal) {
    const g = chartGeom;
    if (!g || hoverIdx == null || hoverIdx >= g.len) { $('tip').hidden = true; return; }
    const xi = g.x(hoverIdx);
    el('line', { x1: xi, x2: xi, y1: g.m.t, y2: g.m.t + 240 - g.m.t - g.m.b, class: 'cross' }, svg);
    el('circle', { cx: xi, cy: g.y(g.A[hoverIdx]), r: 4, fill: pal.s1, stroke: pal.bg, 'stroke-width': 2 }, svg);
    el('circle', { cx: xi, cy: g.y(g.B[hoverIdx]), r: 4, fill: pal.s2, stroke: pal.bg, 'stroke-width': 2 }, svg);
    const tip = $('tip');
    tip.innerHTML = 'Cycle <b>' + (g.t0 + hoverIdx) + '</b><br>AMAS : <b>' + fmt(g.A[hoverIdx]) + '</b><br>' + COMP[cfg.comp].name + ' : <b>' + fmt(g.B[hoverIdx]) + '</b>';
    tip.hidden = false;
    const wrap = $('chart').getBoundingClientRect();
    const scale = wrap.width / ($('chart').viewBox.baseVal.width || wrap.width);
    let left = xi * scale + 12;
    if (left + tip.offsetWidth > wrap.width) left = xi * scale - tip.offsetWidth - 12;
    tip.style.left = Math.max(0, left) + 'px';
    tip.style.top = '8px';
  }
  $('chart').addEventListener('pointermove', (e) => {
    const g = chartGeom; if (!g || !g.len) return;
    const rect = $('chart').getBoundingClientRect();
    const scale = ($('chart').viewBox.baseVal.width || rect.width) / rect.width;
    const px = (e.clientX - rect.left) * scale;
    const i = Math.round(((px - g.m.l) / g.iw) * 299);
    hoverIdx = Math.max(0, Math.min(g.len - 1, i));
    drawChart(palette());
  });
  $('chart').addEventListener('pointerleave', () => { hoverIdx = null; $('tip').hidden = true; drawChart(palette()); });

  function legend(pal) {
    $('legend').innerHTML = '<span><i style="background:var(--series-1)"></i>AMAS coopératif</span><span><i style="background:var(--series-2)"></i>' + COMP[cfg.comp].name + '</span>';
  }

  /* ----- Rendu ----- */
  function render() {
    const pal = palette();
    const scale = Math.max(30, simA.cur.max, simB.cur.max);
    drawGrid($('cv-a'), simA, pal.s1, scale, pal);
    drawGrid($('cv-b'), simB, pal.s2, scale, pal);
    updateMetrics();
    legend(pal);
    drawChart(pal);
  }

  /* ----- Boucle ----- */
  let last = performance.now(), acc = 0;
  function loop(now) {
    const dt = Math.min(250, now - last); last = now;
    if (playing) {
      acc += (dt / 1000) * cfg.speed;
      let k = 0;
      while (acc >= 1 && k < 20) { step(simA); step(simB); acc -= 1; k++; }
      if (k) render();
    }
    requestAnimationFrame(loop);
  }

  /* ----- Contrôles ----- */
  function setPlaying(p) { playing = p; $('play').textContent = p ? 'Pause' : 'Lecture'; acc = 0; }
  $('play').addEventListener('click', () => setPlaying(!playing));
  $('step').addEventListener('click', () => { setPlaying(false); step(simA); step(simB); render(); });
  $('reset').addEventListener('click', () => reset(0));
  $('reseed').addEventListener('click', () => { seed++; reset(0); });
  $('map').addEventListener('change', (e) => { cfg.map = e.target.value; reset(0); });
  $('comp').addEventListener('change', (e) => { cfg.comp = e.target.value; reset(0); });
  const bindRange = (id, key, live) => {
    const inp = $(id);
    inp.addEventListener('input', () => {
      cfg[key] = +inp.value; $(id + '-out').textContent = inp.value;
      if (!live) reset(0);
    });
  };
  bindRange('nrob', 'N', false);
  bindRange('rho', 'rho', false);
  bindRange('speed', 'speed', true);
  $('demi').addEventListener('change', (e) => { cfg.demi = e.target.checked; reset(0); });
  $('overlay').addEventListener('change', (e) => { cfg.overlay = e.target.checked; render(); });
  for (const [id, val] of [['m-max', 'max'], ['m-mean', 'mean']]) {
    $(id).addEventListener('click', () => {
      metric = val;
      $('m-max').setAttribute('aria-pressed', String(val === 'max'));
      $('m-mean').setAttribute('aria-pressed', String(val === 'mean'));
      drawChart(palette());
    });
  }
  window.addEventListener('resize', () => render());
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => render());
  new MutationObserver(() => render()).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

  reset(150);
  if (reduceMotion) setPlaying(false);
  requestAnimationFrame(loop);
})();
