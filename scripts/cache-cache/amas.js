/* ===== Les cacheurs AMAS ===== */
// Tâches : boucher chaque ouverture, mettre la rampe hors d'état de nuire. La plus critique est celle qui finirait le plus tard.
function listeTaches(G, rampeDedans) { const T = []; for (let j = 0; j < G.no; j++) if (!G.bouchee(j)) T.push({ t: 'ouv', j }); if (!G.rampeSure()) T.push({ t: rampeDedans ? 'rampe' : 'neutre' }); return T; }
const DG = [...Array(8)].map(() => new Int16Array(NC));
const autour = (G, k) => k === G.R ? [G.opos[k]] : DIR.map(d => G.opos[k] + d).filter(c => !G.opaque(c));
function planifier(G, rampeDedans, ordre = 0) {
  const T = listeTaches(G, rampeDedans), libres = []; for (let k = 0; k < G.nb; k++) { const c = G.opos[k]; if (c < 0) { if (!G.porte.some((q, p) => p < NH && q === k)) continue; } else if (G.verrou[k] === 1 && G.ouv.includes(c)) continue; libres.push(k); }
  const H = []; for (let h = 0; h < NH; h++) H.push({ c: G.pos[h], t: 0, q: [], porte: G.porte[h] });
  const D = (a, b) => { G.dist(a, DG[0]); let m = 1e4; for (const c of b) if (DG[0][c] >= 0 && DG[0][c] < m) m = DG[0][c]; return m; };
  const cout = (h, k) => h.porte === k ? 0 : (h.porte >= 0 ? 1 : 0) + D(h.c, G.opos[k] < 0 ? [h.c] : autour(G, k)) + 1;
  const reste = T.slice(), pris = new Set(); for (const h of H) if (h.porte >= 0) h.reserve = h.porte;
  while (reste.length) {
    let best = null; // la tâche la plus critique, puis le cacheur et la caisse qui la finissent au plus tôt
    for (const t of reste) { let o = null; H.forEach((h, i) => { if (t.t === 'ouv') for (const k of libres) { if (pris.has(k) || (G.opos[k] < 0 && h.porte !== k)) continue; const c1 = cout(h, k), a = h.porte === k ? h.c : G.opos[k], f = h.t + c1 + D(h.porte === k ? a : autour(G, k)[0] ?? a, [G.int[t.j]]) + 2; if (!o || f < o.f) o = { f, i, k, t, c: G.int[t.j] }; }
        else { const r = G.R; if (G.opos[r] < 0 && h.porte !== r) return; const a = h.porte === r ? h.c : G.opos[r], f = t.t === 'rampe' ? h.t + cout(h, r) + D(a, [G.int[0]]) + 1 : h.t + cout(h, r) + 2; if (!o || f < o.f) o = { f, i, k: r, t, c: t.t === 'rampe' ? G.int[0] : a }; } });
      if (!o) return null; if (!best || (ordre === 0 ? o.f > best.f : o.f < best.f)) best = o; }
    const h = H[best.i]; h.q.push({ t: best.t.t, j: best.t.j, k: best.k }); h.t = best.f; h.c = best.c; h.porte = -1; pris.add(best.k); reste.splice(reste.indexOf(best.t), 1);
  }
  if (T.some(t => t.t === 'neutre')) for (const k of libres) if (!pris.has(k) && !(G.opos[k] >= 0 && (G.dedans[G.opos[k]] || G.verrou[k] === 1))) { // défense contre le surf : verrouiller les caisses restantes
    const h = H[0].t <= H[1].t ? H[0] : H[1]; h.t += 1 + (G.opos[k] < 0 ? 1 : D(h.c, autour(G, k))); h.q.push({ t: 'verrou', k }); if (G.opos[k] >= 0) h.c = autour(G, k)[0]; }
  for (const h of H) h.q.sort((a, b) => (a.t === 'verrou' || a.t === 'neutre' ? 0 : 1) - (b.t === 'verrou' || b.t === 'neutre' ? 0 : 1)); // ce qui se fait dehors d'abord
  return H.map(h => h.q);
}
const faite = (G, x) => x.t === 'ouv' ? G.bouchee(x.j) : x.t === 'rampe' ? G.opos[G.R] >= 0 && G.dedans[G.opos[G.R]] === 1 : G.opos[x.k] >= 0 && G.verrou[x.k] === 1 && (x.t === 'verrou' || G.loin(G.opos[x.k]));
// Décision d'un cacheur : sa première tâche non faite. Il ne ferme pas la dernière porte tant qu'un coéquipier est dehors.
function agir(G, h, Q) {
  const x = Q[h].find(x => !faite(G, x)); if (!x) { if (G.porte[h] >= 0) return G.porte[h] === G.R || G.dedans[G.pos[h]] ? poserDedans(G, h) : poser(G, h); return rentrer(G, h); }
  if (x.t === 'verrou') { if (G.porte[h] >= 0) return poser(G, h); return verrouiller(G, h, x.k); }
  if (x.t === 'neutre') { const R = G.R, r = G.opos[R]; if (r < 0) { if (G.porte[h] !== R) return 0; const c = G.pos[h]; for (const i of SENS) { const e = c + DIR[i]; if (!G.opaque(e) && G.objCase[e] < 0 && !G.joueurEn(e, h) && G.loin(e) && !G.ouv.includes(e) && !G.ext.includes(e)) return 5 + i; } return fuirFort(G, h); }
    if (G.loin(r)) return G.porte[h] >= 0 ? poser(G, h) : verrouiller(G, h, R); return prendre(G, h, R); }
  if (x.t === 'rampe') return G.porte[h] === G.R ? poserDedans(G, h) : prendre(G, h, G.R);
  const o = G.objCase[G.ouv[x.j]]; if (o >= 0 && o !== G.R) return boucher(G, h, x.j);
  if (G.porte[h] !== x.k) return prendre(G, h, x.k);
  if (G.pos[h] === G.int[x.j]) { let ouvertes = 0, dehors = false; for (let j = 0; j < G.no; j++) { const k = G.objCase[G.ouv[j]]; if (k < 0 || k === G.R) ouvertes++; } for (let g = 0; g < NH; g++) if (g !== h && !G.dedans[G.pos[g]]) dehors = true; if (ouvertes === 1 && dehors) return 0; }
  return boucher(G, h, x.j);
}
function fuirFort(G, h) { const l = []; for (let c = 0; c < NC; c++) if (!G.opaque(c) && !G.dedans[c] && G.loin(c)) l.push(c); return vers(G, h, l) || 1 + SENS.find(i => !G.opaque(G.pos[h] + DIR[i])); }
// Nombre de tours avant que le fort soit fermé si l'on suit le plan, ou Infinity.
function delai(G0, Q, max) { const G = G0.copie(); for (let t = 0; t <= max; t++) { if (G.ferme()) return t; if (t < max) { const a = []; for (let h = 0; h < NH; h++) a.push(agir(G, h, Q)); for (let h = 0; h < NH; h++) G.jouer(h, a[h]); } } return Infinity; }
// Le meilleur de quelques plans : rampe rentrée ou verrouillée sur place, tâches dans un ordre ou dans l'autre.
function meilleurPlan(G, max) { let b = { Q: null, n: Infinity }; for (const [v, o] of [[true, 0], [false, 0], [true, 1], [false, 1]]) { const Q = planifier(G, v, o); if (!Q) continue; const n = delai(G, Q, Math.min(max, b.n)); if (n < b.n) b = { Q, n }; } return b; }
class CacheursAMAS {
  debut(G) { this.p = meilleurPlan(G, G.prepa); this.certifie = this.p.n <= G.prepa; this.t = 0; }
  agir(G, h) {
    if (G.ferme()) return 0;
    if (G.t >= G.prepa) return fuir(G, h);
    if (!this.certifie && G.t !== this.t) { this.t = G.t; const r = G.prepa - G.t, q = meilleurPlan(G, r); if (q.n <= r) { this.p = q; this.certifie = true; } else if (q.Q) this.p = q; } // rien de garanti : on cherche encore
    return this.p.Q ? agir(G, h, this.p.Q) : rentrer(G, h);
  }
}
