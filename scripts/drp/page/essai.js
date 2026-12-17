// Vérifie le moteur de la page contre Python : mêmes problèmes d'étude (graine 2000), mêmes coûts.
//   node page/essai.js [configurations...]      (depuis scripts/drp, après page/export.py etude)
// puis, avec « autres » : le coût moyen des autres politiques de la page sur les mêmes problèmes.
const fs = require('fs'), P = __dirname + '/';
const [DRP, DRP_CARTES_] = new Function(fs.readFileSync(P + 'cartes.js', 'utf8') + fs.readFileSync(P + 'coeur.js', 'utf8') + ';return [DRP, DRP_CARTES]')();
const etude = JSON.parse(fs.readFileSync(P + 'etude-2000.json', 'utf8'));
const args = process.argv.slice(2), autres = args.includes('autres'), choix = args.filter(a => a !== 'autres');
function joue(carte, l, mode) {
  const ep = DRP.episode(carte, l.depart, l.but, mode); let im = ep.premier(), mx = 0, coll = false;
  for (let t = 0; t < 100 && !im.fini; t++) { im = ep.pas(); mx = Math.max(mx, im.ms); coll = coll || im.collision; }
  return { couts: ep.A.plan.map((p, d) => ep.A.cout(d)), arrivee: im.arrivee, mx, coll };
}
for (const [cle, lignes] of Object.entries(etude)) {
  if (choix.length && !choix.some(c => cle.includes(c))) continue;
  const carte = cle.split(' ')[0], t0 = Date.now();
  let ecarts = 0, tot = 0, ref = 0, mx = 0, coll = 0;
  lignes.forEach((l, i) => {
    const r = joue(carte, l, 'amas');
    const c = r.couts.reduce((a, b) => a + b, 0), cp = l.couts.reduce((a, b) => a + b, 0);
    tot += c; ref += cp; mx = Math.max(mx, r.mx); coll += r.coll;
    if (JSON.stringify(r.couts) !== JSON.stringify(l.couts)) { ecarts++; if (ecarts <= 3) console.log('  écart', cle, i, r.couts.join(','), 'python', l.couts.join(',')); }
  });
  const res = { amas: { cout: tot / lignes.length, ecarts, collisions: coll } };
  let s = `${cle} JS ${(tot / lignes.length).toFixed(1)} Python ${(ref / lignes.length).toFixed(1)} problèmes différents ${ecarts} collisions ${coll} ` +
    `${((Date.now() - t0) / lignes.length / 1000).toFixed(2)} s/épisode, pas le plus long ${mx} ms`;
  if (autres) for (const m of ['amas20', 'seul', 'priorites', 'reservation']) {
    let tt = 0, cc = 0, arr = 0; for (const l of lignes) { const r = joue(carte, l, m); tt += r.arrivee.reduce((a, x) => a + (x === null ? 100 : x), 0); cc += r.coll; arr += r.arrivee.filter(x => x !== null).length; }
    s += ` | ${m} ${(tt / lignes.length).toFixed(1)} (arrivés ${(100 * arr / lignes.length / lignes[0].depart.length).toFixed(0)} %, collisions ${cc})`;
    res[m] = { cout: tt / lignes.length, arrives: arr / lignes.length / lignes[0].depart.length, collisions: cc };
  }
  console.log(s);
  if (autres) {
    // les coûts seuls (borne de D20) et les arrivées de l'AMAS, pour le tableau de la page
    const R = DRP.reseau(DRP_CARTES_[carte]); let so = 0, arr = 0;
    lignes.forEach(l => { l.depart.forEach((s0, d) => { so += Math.min(R.distVers(R.pointDuNoeud(l.but[d]))[R.pointDuNoeud(s0)], 100); }); arr += l.couts.filter(c => c < 100).length; });
    res.seuls = so / lignes.length; res.amas.arrives = arr / lignes.length / lignes[0].depart.length;
    const f = P + 'comparaison.json', tout = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
    tout[cle] = res; fs.writeFileSync(f, JSON.stringify(tout, null, 1));
  }
}
