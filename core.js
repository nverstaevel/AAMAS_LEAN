
/* ---------- Cœur de la simulation (aucun accès au DOM) ---------- */
const INF = 32767;
const GW = 24, GH = 16;

function buildMap(kind) {
  const W = GW, H = GH, n = W * H;
  const wall = new Uint8Array(n);
  const set = (x, y) => { wall[y * W + x] = 1; };
  if (kind === 'batiment') {
    for (let y = 0; y < H; y++) {
      if (y !== 3 && y !== 12) set(8, y);
      if (y !== 4 && y !== 11) set(16, y);
    }
    for (let x = 0; x < W; x++) if (x !== 4 && x !== 12 && x !== 20) set(x, 8);
  } else if (kind === 'couloirs') {
    for (let k = 0, y = 2; y < H; y += 2, k++) {
      for (let x = 0; x < W; x++) {
        const gap = (k % 2 === 0) ? (x === W - 1) : (x === 0 || x === 12);
        if (!gap) set(x, y);
      }
    }
  }
  const free = [];
  const neigh = [];
  for (let i = 0; i < n; i++) {
    neigh.push([]);
    if (!wall[i]) free.push(i);
  }
  for (const i of free) {
    const x = i % W, y = (i / W) | 0;
    const cand = [[x, y - 1], [x + 1, y], [x, y + 1], [x - 1, y]];
    for (const [a, b] of cand) {
      if (a >= 0 && a < W && b >= 0 && b < H && !wall[b * W + a]) neigh[i].push(b * W + a);
    }
  }
  const D = new Int16Array(n * n).fill(INF);
  const queue = new Int32Array(n);
  for (const s of free) {
    const base = s * n;
    D[base + s] = 0;
    let head = 0, tail = 0;
    queue[tail++] = s;
    while (head < tail) {
      const u = queue[head++];
      const du = D[base + u];
      for (const v of neigh[u]) {
        if (D[base + v] === INF) { D[base + v] = du + 1; queue[tail++] = v; }
      }
    }
  }
  return { W, H, n, wall, free, neigh, D };
}

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function chooseStart(map, N, seed) {
  const rng = mulberry32(seed);
  const pool = map.free.slice();
  const out = [];
  for (let r = 0; r < N && pool.length; r++) {
    const j = Math.floor(rng() * pool.length);
    out.push(pool[j]);
    pool.splice(j, 1);
  }
  return out;
}

function createSim(map, cfg, strategy, start, seed) {
  return {
    map, cfg, strategy,
    pos: start.slice(),
    ois: new Int32Array(map.n),
    rng: mulberry32(seed ^ 0x9e3779b9),
    t: 0,
    targets: new Array(start.length).fill(-1),
    redundant: new Array(start.length).fill(false),
    cum: { coll: 0, redL: 0, redG: 0, bloc: 0, att: 0 },
    cur: { max: 0, mean: 0 },
    worst: 0,
    hist: { max: [], mean: [] },
  };
}

function decide(sim) {
  const M = sim.map, D = M.D, n = M.n, pos = sim.pos, N = pos.length, cfg = sim.cfg;
  const k = cfg.demi ? Math.floor(cfg.rho / 2) : cfg.rho;
  const targets = new Array(N).fill(-1), props = new Array(N);
  for (let r = 0; r < N; r++) {
    const p = pos[r];
    if (sim.strategy === 'aleatoire') {
      const nb = M.neigh[p];
      props[r] = nb.length ? nb[Math.floor(sim.rng() * nb.length)] : p;
      continue;
    }
    const perceived = [];
    for (let r2 = 0; r2 < N; r2++) if (r2 !== r && D[p * n + pos[r2]] <= cfg.rho) perceived.push(r2);
    let best = -1, bo = -1, bd = 0;
    for (const c of M.free) {
      const dc = D[p * n + c];
      if (dc === 0 || dc > k) continue;
      const o = sim.ois[c];
      if (o <= 0) continue;
      if (sim.strategy === 'amas') {
        let responsable = true;
        for (const r2 of perceived) {
          const d2 = D[pos[r2] * n + c];
          if (!(dc < d2 || (dc === d2 && r < r2))) { responsable = false; break; }
        }
        if (!responsable) continue;
      }
      if (o > bo || (o === bo && (dc < bd || (dc === bd && c < best)))) { best = c; bo = o; bd = dc; }
    }
    targets[r] = best;
    if (best < 0) { props[r] = p; continue; }
    const dt = D[p * n + best];
    let nx = -1, no = -1;
    for (const q of M.neigh[p]) {
      if (D[q * n + best] === dt - 1) {
        const o = sim.ois[q];
        if (o > no || (o === no && q < nx)) { nx = q; no = o; }
      }
    }
    props[r] = nx >= 0 ? nx : p;
  }
  return { targets, props };
}

function step(sim) {
  const M = sim.map, D = M.D, n = M.n, pos = sim.pos, N = pos.length, cfg = sim.cfg;
  const occ = new Int16Array(n).fill(-1);
  for (let r = 0; r < N; r++) occ[pos[r]] = r;
  const { targets, props } = decide(sim);

  // P2 : cibles en double
  let redL = 0, redG = 0;
  const redundant = new Array(N).fill(false);
  for (let r = 0; r < N; r++) for (let r2 = r + 1; r2 < N; r2++) {
    if (targets[r] >= 0 && targets[r] === targets[r2]) {
      redG++;
      redundant[r] = redundant[r2] = true;
      if (D[pos[r] * n + pos[r2]] <= cfg.rho) redL++;
    }
  }
  // P3 : pas suivant occupé par un robot
  let bloc = 0;
  for (let r = 0; r < N; r++) if (props[r] !== pos[r] && occ[props[r]] !== -1) bloc++;

  // Arbitrage (Avance) : case libre et plus grand numéro parmi les demandeurs
  const win = new Map();
  for (let r = 0; r < N; r++) {
    const c = props[r];
    if (!win.has(c) || r > win.get(c)) win.set(c, r);
  }
  const next = new Array(N);
  let att = 0;
  for (let r = 0; r < N; r++) {
    const c = props[r];
    const libre = occ[c] === -1;
    if (c !== pos[r] && libre && win.get(c) === r) next[r] = c;
    else {
      next[r] = pos[r];
      if (c !== pos[r] && libre) att++;
    }
  }
  // P1 : collisions
  let coll = 0;
  const seen = new Set();
  for (let r = 0; r < N; r++) { if (seen.has(next[r])) coll++; else seen.add(next[r]); }

  // Oisiveté
  const occNext = new Uint8Array(n);
  for (let r = 0; r < N; r++) occNext[next[r]] = 1;
  let mx = 0, sum = 0;
  for (const c of M.free) {
    sim.ois[c] = occNext[c] ? 0 : sim.ois[c] + 1;
    if (sim.ois[c] > mx) mx = sim.ois[c];
    sum += sim.ois[c];
  }
  const mean = sum / M.free.length;

  sim.pos = next;
  sim.targets = targets;
  sim.redundant = redundant;
  sim.t++;
  sim.cum.coll += coll; sim.cum.redL += redL; sim.cum.redG += redG; sim.cum.bloc += bloc; sim.cum.att += att;
  sim.cur = { max: mx, mean };
  if (mx > sim.worst) sim.worst = mx;
  sim.hist.max.push(mx);
  sim.hist.mean.push(mean);
  if (sim.hist.max.length > 300) { sim.hist.max.shift(); sim.hist.mean.shift(); }
}

const res=[];
for (const mapk of ['batiment','couloirs','ouvert']) for (const demi of [true,false]) for (const N of [2,6,12]) for (const rho of [2,6,12]) {
  const map=buildMap(mapk); const cfg={N,rho,demi};
  for (const seed of [1,2,3]) {
    const start=chooseStart(map,N,seed);
    const a=createSim(map,cfg,'amas',start,seed), g=createSim(map,cfg,'glouton',start,seed), r=createSim(map,cfg,'aleatoire',start,seed);
    for(let i=0;i<800;i++){step(a);step(g);step(r);}
    if(a.cum.coll||a.cum.redL||a.cum.bloc||(demi&&a.cum.redG)) console.log('VIOLATION',mapk,demi,N,rho,seed,a.cum);
    if(g.cum.coll||r.cum.coll) console.log('COLL', mapk);
    res.push({mapk,demi,N,rho,seed,aw:a.worst,gw:g.worst,rw:r.worst,am:a.cur.mean,gm:g.cur.mean,ar:a.cum.redG,gr:g.cum.redL,gb:g.cum.bloc,rb:r.cum.bloc,att:a.cum.att});
  }
}
const pick=res.filter(x=>x.N===6&&x.rho===6&&x.seed===1);
console.table(pick);
let wins=0; for(const x of res) if(x.aw<=x.gw) wins++; console.log('AMAS worst <= glouton worst in',wins,'/',res.length);
