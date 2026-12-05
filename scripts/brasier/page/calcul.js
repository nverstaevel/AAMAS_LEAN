// Un camp : une carte, une équipe, et un tour calculé à la demande. Tourne dans un fil à part, ou dans la page si ce n'est pas permis.
const CAMP = (() => {
const { monde: M, alea: A, scripted: Sc, equipe: Eq, classique: Cl, appris: Ap } = BR, N0 = { S: 24, P: 24 }; // 24 futurs au lieu de 48 dans les mesures, pour aller plus vite
const MODES = { connus: { ...N0 }, inconnus: { ...N0, autres: 'effets' }, jeu: { ...N0, autres: 'rien', obs: 'jeu' }, muet: { ...N0, autres: 'rien', obs: 'rien' } };
let poids = null; const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
function ouvre(carte, mode) {
  const c = { ...carte, ter: b64(carte.ter), alt: new Float32Array(b64(carte.alt).buffer) }, [k0, k1] = A.divise(c.cle), w = new M.Monde(c, k0, {}), K = A.divise(k1, w.c.T), cap = w.ca.map(() => 4), P = mode === 'ref' ? Sc.scripted(w) : mode === 'idle' ? M.rien(w) : mode === 'ppo' ? Ap.appris(w, { poids: poids = poids || Ap.lit(PPO) }) : mode === 'classique' ? Cl.classique(w, { P: 24 }) : mode === 'apprise' ? Cl.classique(w, { P: 24, cf: 'gain', gain: 'gain.json' }) : Eq.equipe(w, MODES[mode]);
  const image = () => { let maisons = 0; for (let i = 0; i < w.N; i++) if (w.ter[i] === M.MAISON && w.fuel[i] < M.FUEL[M.MAISON]) maisons++; const L = w.W / 4, ag = P.but ? P.but.map((b, i) => { const c = b < L * L ? ((b / L | 0) * 4 + 2) * w.W + b % L * 4 + 2 : w.base; return i < w.dr.length ? { but: c, re: P.re[i] } : { plan: { k: b < L * L && w.ca[i - w.dr.length].eau ? 1 : 3, c } }; }) : P.ag;
    return { t: w.t, feu: w.feu.slice(), brule: w.brule.slice(), fuel: w.fuel.slice(), eteints: w.st.eteints, mou: w.mouille.slice(), vu: w.vu.slice(), al: Array.from(w.alerte.keys()).filter(i => w.alerte[i] >= 0), vent: w.vent, force: w.force, ret: w.ret, maisons, fini: w.fini,
      dr: w.dr.map((d, i) => ({ x: d.x, y: d.y, e: d.e, cap: d.cap, ok: d.ok, but: ag ? ag[i].but : -1, crit: ag ? ag[i].crit || 0 : 0, re: ag ? ag[i].re : false })),
      ca: w.ca.map((a, j) => { const g = ag && ag[w.dr.length + j], ann = []; if (g && g.ann) { const m = new Map(); g.ann.forEach(l => { for (const [t, z] of l) if (t < 10) m.set(z, (m.get(z) || 0) + 1); }); for (const [z, n] of m) if (n >= 6) ann.push(z); } return { x: a.x, y: a.y, eau: a.eau, cap: a.cap, droite: cap[j] !== 3, jet: a.jet, plan: g ? { k: g.plan.k, c: g.plan.c } : null, crit: g ? g.crit || 0 : 0, ann }; }),
      cru: ag && ag[0].B ? ag.map(a => Uint8Array.from(a.B.proba(false), p => Math.round(p * 255))) : null }; };
  return { image, tour(feux) { for (const i of feux || []) if (M.FLAM[w.ter[i]] > 0 && !w.feu[i] && w.fuel[i] > 0) w.feu[i] = 2; if (feux && feux.length) w.regarde(); if (!w.fini) { const [ka, ks] = A.divise(K[w.t]), [da, fa] = P(w, ka); fa.forEach((a, j) => { if (a >= 1 && a <= 4) cap[j] = a; }); w.tour(da, fa, ks); } return image(); } };
}
return { ouvre };
})();
if (typeof document === 'undefined' && typeof self !== 'undefined') { let c = null; self.onmessage = e => { const m = e.data; if (m.carte) c = CAMP.ouvre(m.carte, m.mode); self.postMessage({ id: m.id, im: m.carte ? c.image() : c.tour(m.feux) }); }; }
