/* Le jeu et les cuisiniers de la page « Cuisine », avec des règles que l'on peut changer. */
const fs = require('fs'), lis = f => fs.readFileSync(__dirname + '/../cuisine/' + f, 'utf8');
let jeu = lis('jeu.js').replace('const CUISSON = 20, DUREE', 'const REGLES = { cuisson: 20, n: 3, ing: 1, plat: 2 };\nconst DUREE')
  .replace(/>= CUISSON/g, '>= REGLES.cuisson').replace(/< CUISSON/g, '< REGLES.cuisson').replace('this.nb[f] < 3', 'this.nb[f] < REGLES.n').replace('this.nb[f] === 3)', 'this.nb[f] === REGLES.n)')
  .replace('h === ASSIETTE && this.pret(f)', 'h === REGLES.plat && this.pret(f)').replace('h === OIGNON && this.tic[f] < 0', 'h === REGLES.ing && this.tic[f] < 0');
// Les cuisiniers lisent la recette APPRISE, jamais les règles du jeu.
let amas = lis('amas.js').replace('const LOIN = 999', 'const RECETTE = {};\nconst LOIN = 999').replace('const r = CUISSON - tic;', 'const r = RECETTE.cuisson - tic;')
  .replace('for (let k = n; k < 3; k++)', 'for (let k = n; k < RECETTE.n; k++)').replace('for (let k = 0; k < 3; k++)', 'for (let k = 0; k < RECETTE.n; k++)')
  .replace("return b.t === 'oignon' ? avec(OIGNON, c.O, [[b.p]]) : avec(ASSIETTE, c.D, [[b.p]]);", "const src = o => o === OIGNON ? c.O : c.D, o = b.t === 'oignon' ? RECETTE.ing : RECETTE.plat; return avec(o, src(o), [[b.p]]);")
  .replace("o = b.t === 'oignon' ? OIGNON : b.t === 'soupe' ? ASSIETTE : SOUPE, autre", "o = b.t === 'oignon' ? RECETTE.ing : b.t === 'soupe' ? RECETTE.plat : SOUPE, autre");
const u0 = 'const utile = (G, p) => { const K = G.copie(); return K.interagir(p) > 0; };'; if (!amas.includes(u0)) throw Error('utile');
amas = amas.replace(u0, 'const CROIT = {}; const utile = (G, p) => CROIT.utile(G, p);'); // ce geste sert-il, d\'après ce que l\'équipe a appris ?
/* Les habitudes : ce que l'équipe ajuste entre les parties. Toutes nulles, on retrouve le cuisinier de départ.
   part   : part apprise ajoutée à l'attente d'une commande, plafonnée (elle change l'ordre des besoins)
   marge  : quand s'avancer vers un besoin qui n'est pas encore critique
   qui    : à qui revient un besoin, en tours de trajet
   sens   : ce que coûte d'entrer dans une case par un côté, pour chaque cuisinier */
const rempl = (a, b) => { if (amas.split(a).length !== 2) throw Error('habitude : ' + a.slice(0, 50)); amas = amas.replace(a, () => b); };
rempl("function criticite(G, b, t) {", "const HAB = { on: false, part: null, marge: null, qui: null, sens: null };\nconst numB = (G, b) => (b.t === 'oignon' ? Math.min(3, b.k) : b.t === 'soupe' ? 4 : 5) * 2 + Math.max(0, G.c.pots.indexOf(b.p));\nfunction criticite(G, b, t) { const c = criticite0(G, b, t); return c > 0 && HAB.on ? c + HAB.part[numB(G, b)] : c; }\nfunction criticite0(G, b, t) {");
rempl("t + R.mS >= b.delai", "t + R.mS + (HAB.on ? HAB.marge[numB(G, b)] : 0) >= b.delai");
rempl("return t + R.mO >= b.delai", "return t + R.mO + (HAB.on ? HAB.marge[numB(G, b)] : 0) >= b.delai");
rempl("const t = T(b, a) - (avant[a]", "const t = T(b, a) + (HAB.on ? HAB.qui[a * 12 + numB(G, b)] : 0) - (avant[a]");
rempl("for (let i = 0; i < q.length; i++) for (const e of geo.pred.get(q[i]) || []) if (D[e] === LOIN && !(evite >= 0 && (e >> 2) === evite)) { if (evite >= 0 && (q[i] >> 2) === evite) continue; D[e] = D[q[i]] + 1; q.push(e); }",
  "const W = HAB.on ? HAB.sens[a] : null, cout = z => W ? 1 + W[z] : 1; for (let i = 0; i < q.length; i++) for (const e of geo.pred.get(q[i]) || []) { if (evite >= 0 && ((e >> 2) === evite || (q[i] >> 2) === evite)) continue; const v = D[q[i]] + ((e >> 2) === (q[i] >> 2) ? 1 : cout(q[i])); if (v < D[e]) { D[e] = v; q.push(e); } }");
rempl("if (e !== s && D[e] < m) { m = D[e]; b = x; } }", "const v = D[e] + ((e >> 2) === (s >> 2) ? 0 : cout(e) - 1); if (e !== s && v < m) { m = v; b = x; } }");
module.exports = new Function(jeu + amas + ';return {HAB,REGLAGE,CROIT,REGLES,RECETTE,CARTES,Carte,Cuisine,alea,Geo,CuisinierAMAS,DUREE,LOIN,AGIR,RESTE,X0:0}')();
module.exports.SOURCE = jeu + amas; // recopié dans docs/apprenti.html
