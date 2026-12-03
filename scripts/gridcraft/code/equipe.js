// Un groupe partage ce que ses membres voient (carte, monstres, états). Groupe de 1 = chacun pour soi. Même code pour toutes les tailles.
'use strict';const M=require('./monde'),{abris,voisins}=require('./abri');const{BOIS,PLANCHE,BATON,PIERRE,EPEE_B,EPEE_P,PIOCHE_B,PIOCHE_P,POMME,ARBRE,ROC}=M;
const INC=0,LIB=1,ARB=2,PIE=3,MUR=4;const OPT={pommes:5,tmax:150,seuil:4,relais:true,abri:true,marge:1,loin:1,pierres:3,regard:5};
class Groupe{
  constructor(w,ids,o={}){this.w=w;this.ids=ids;this.o={...OPT,...o};this.W=w.W;this.H=w.H;this.N=w.W*w.H;this.V=voisins(w.W,w.H);this.c=new Uint8Array(this.N);this.Z=null;this.st={};for(const i of ids)this.st[i]={fini:false,nout:0};this.tue=false;this.garde=new Map();this.ferme=new Set();}
  voit(){const w=this.w,r=w.c.vue>>1;this.A=this.ids.map(i=>w.agents[i]).filter(a=>a.vivant);const ps=new Set(this.A.map(a=>a.y*this.W+a.x));this.mob=new Map();this.aut=new Set();this.obj=new Map();
    for(const a of this.A)for(let y=Math.max(0,a.y-r);y<=Math.min(this.H-1,a.y+r);y++)for(let x=Math.max(0,a.x-r);x<=Math.min(this.W-1,a.x+r);x++){const k=y*this.W+x;this.c[k]=w.ter[k]===1?MUR:w.blo[k]===ARBRE?ARB:w.blo[k]===ROC?PIE:LIB;}
    const vu=(x,y)=>this.A.some(a=>Math.abs(a.x-x)<=r&&Math.abs(a.y-y)<=r);for(const m of w.mobs)if(vu(m.x,m.y))this.mob.set(m.y*this.W+m.x,m);for(const a of w.agents)if(a.vivant&&!ps.has(a.y*this.W+a.x)&&vu(a.x,a.y))this.aut.add(a.y*this.W+a.x);for(const o of w.items)if(vu(o.x,o.y))this.obj.set(o.y*this.W+o.x,o);if(w.equipe.has(8))this.tue=true;}
  bfs(src,ok,max=1e9){const d=new Int16Array(this.N).fill(-1),q=[...src];for(const s of q)d[s]=0;for(let h=0;h<q.length;h++){const i=q[h];if(d[i]>=max)continue;for(const j of this.V[i])if(d[j]<0&&this.c[j]===LIB&&ok(j)){d[j]=d[i]+1;q.push(j);}}return d;}
  // premier pas vers la case la plus proche vérifiant f
  vers(p,f,occ,tour=0){if(f(p))return{a:0,b:p,d:0};const par=new Int32Array(this.N).fill(-1);par[p]=p;const q=[p];for(let h=0;h<q.length;h++){const V=this.V[q[h]];for(let z=0;z<V.length;z++){const j=V[(z+tour)%V.length];if(par[j]>=0||this.c[j]!==LIB||occ.has(j))continue;par[j]=q[h];if(f(j)){let k=j,n=1;while(par[k]!==p){k=par[k];n++;}return{a:this.pas(p,k),b:j,d:n};}q.push(j);}}return null;}
  pas(p,k){return k===p-this.W?1:k===p+this.W?2:k===p-1?3:4;}
  cr(a){return(20-a.hp)+(20-a.faim)*.25;}
  choisitAbri(){const n=this.A.length,lib=new Uint8Array(this.N);for(let i=0;i<this.N;i++)lib[i]=this.c[i]===LIB||this.c[i]===INC?1:0;
    const d=this.A.map(a=>this.bfs([a.y*this.W+a.x],()=>true));const gr=[];for(let i=0;i<this.N;i++)if(this.c[i]===LIB&&d.every(x=>x[i]>=0))gr.push(i);let b=null;for(const z of abris(lib,this.W,this.H,n+this.o.marge,8,gr)){if(z.Z.some(i=>this.c[i]!==LIB))continue;let t=0;for(const x of d)t=Math.max(t,x[z.Z[0]]);const s=z.G.length*12+z.f*4+t*this.o.loin*.5+z.Z.length*.1;if(!b||s<b.v)b={...z,v:s};}return b;}
  actes(){this.voit();const act={},w=this.w,o=this.o;if(!this.A.length)return act;const pret=this.A.every(a=>this.st[a.i].fini);
    if(o.abri==='place'&&!this.Z&&(pret||w.t>=o.tmax)){this.Z=new Set(this.A.map(a=>a.y*this.W+a.x));this.ab={G:[...this.Z],f:9,Z:[...this.Z]};}
    if(o.abri&&!this.Z&&(pret||w.t>=o.tmax)){const z=this.choisitAbri();if(z)this.Z=new Set(z.Z),this.ab=z;}
    const occ=new Set([...this.aut,...this.mob.keys(),...this.A.map(a=>a.y*this.W+a.x)]);this.pris=new Set();
    if(this.Z)this.poste();
    if(this.Z)this.plan();for(const a of this.A)act[a.i]=this.decide(a,occ);return act;}
  // chacun vers sa place : qui gêne échange son but avec celui qui passe, puis se décale (héritage de priorité)
  plan(){const P=a=>a.y*this.W+a.x,Z=this.Z,D=new Map(),dist=b=>{let d=D.get(b);if(!d)D.set(b,d=this.bfs([b],()=>true));return d;};const par=new Map(this.A.map(a=>[P(a),a]));
    for(let z=0;z<this.A.length;z++){let ch=false;for(const a of this.A){const b=this.but.get(a.i),p=P(a);if(p===b||b===undefined)continue;const d=dist(b);const k=this.V[p].filter(j=>this.c[j]===LIB&&d[j]>=0&&d[j]<d[p])[0],q=k!==undefined&&par.get(k);if(q&&this.but.get(q.i)===k&&!this.ferme.has(q.i+':'+a.i)){this.but.set(a.i,k);this.but.set(q.i,b);ch=true;for(const[g,i]of this.garde){if(i===q.i&&g===k)this.garde.set(g,a.i);else if(i===a.i&&g===b)this.garde.set(g,q.i);}}}if(!ch)break;}
    this.nx=new Map();const res=new Map(),combat=new Set(this.A.filter(a=>[...this.mob.keys()].some(m=>Math.abs(m%this.W-a.x)+Math.abs((m/this.W|0)-a.y)===1)).map(a=>a.i));for(const a of this.A)if(combat.has(a.i)){this.nx.set(a.i,P(a));res.set(P(a),a.i);}
    const go=(a,de)=>{const p=P(a),d=dist(this.but.get(a.i)),C=[...this.V[p].filter(j=>this.c[j]===LIB&&!this.aut.has(j)&&!this.mob.has(j)&&(!Z.has(p)||Z.has(j))),p].sort((x,y)=>(d[x]<0?1e4:d[x])-(d[y]<0?1e4:d[y])||(par.has(x)?1:0)-(par.has(y)?1:0));
      for(const j of C){if(res.has(j)||j===de)continue;const q=par.get(j);res.set(j,a.i);this.nx.set(a.i,j);if(q&&q!==a&&!this.nx.has(q.i)){if(!go(q,p)){res.delete(j);this.nx.delete(a.i);continue;}}return true;}res.set(p,a.i);this.nx.set(a.i,p);return false;};
    for(const a of [...this.A].sort((x,y)=>(P(x)===this.but.get(x.i))-(P(y)===this.but.get(y.i))||this.cr(y)-this.cr(x)||x.i-y.i))if(!this.nx.has(a.i))go(a,-1);}
  // répartition dans l'abri : les entrées aux moins critiques, l'intérieur aux plus critiques
  poste(){const Z=this.Z,G=[...Z].filter(i=>this.V[i].some(j=>this.c[j]===LIB&&!Z.has(j)));this.G=G;const P=a=>a.y*this.W+a.x;const dedans=this.A.filter(a=>Z.has(P(a)));const dG=this.bfs(G,j=>Z.has(j));
    const menace=[...this.mob.keys()].some(m=>this.A.some(a=>Math.abs(a.x-m%this.W)+Math.abs(a.y-(m/this.W|0))<=2));
    for(const[g,i]of[...this.garde])if(!G.includes(g)||!w_(this,i))this.garde.delete(g);
    const S=[...this.A].sort((a,b)=>this.cr(a)-this.cr(b)||a.i-b.i),pris=new Set(this.garde.values());for(const g of G)if(!this.garde.has(g)){const a=S.filter(a=>!pris.has(a.i)&&this.arme(a)).sort((a,b)=>this.cr(a)-this.cr(b)+.3*(dist(this,a,g)-dist(this,b,g)))[0]||S.find(a=>!pris.has(a.i));if(a){this.garde.set(g,a.i);pris.add(a.i);}}
    if(this.o.relais&&!menace)for(const[g,i]of this.garde){const a=this.w.agents[i],b=S.find(b=>!pris.has(b.i)&&this.arme(b)&&Z.has(P(b)));if(b&&this.cr(a)-this.cr(b)>this.o.seuil){this.ferme.clear();this.ferme.add(a.i+':'+b.i);this.ferme.add(b.i+':'+a.i);this.relais=(this.relais||0)+1;this.garde.set(g,b.i);pris.delete(i);pris.add(b.i);break;}}
    // places intérieures, les plus profondes d'abord, au plus proche
    this.but=new Map();for(const[g,i]of this.garde)this.but.set(i,g);const L=[...Z].filter(i=>!G.includes(i)).sort((a,b)=>dG[b]-dG[a]),R=S.filter(a=>!pris.has(a.i)).reverse();for(const a of R){const p=P(a);let k=L.indexOf(p);if(k<0||k>=R.length+1)k=0;const c=L.splice(k,1)[0];this.but.set(a.i,c===undefined?G[0]:c);}}
  arme(a){return a.eq===EPEE_B||a.eq===EPEE_P||(a.inv[BATON]>0&&(a.inv[PIERRE]>0||a.inv[PLANCHE]>0));}
  epee(a){return a.inv[PIERRE]?12:11;}
  decide(a,occ){const W=this.W,p=a.y*W+a.x,I=a.inv,o=this.o,w=this.w,c=this.c,s=this.st[a.i],en=a.eq===EPEE_B||a.eq===EPEE_P,peut=I[BATON]>0&&(I[PIERRE]>0||I[PLANCHE]>0),man=m=>Math.abs(m%W-a.x)+Math.abs((m/W|0)-a.y);
    const ms=[...this.mob.keys()],adj=ms.some(m=>man(m)===1);let pr=99,mp=-1;for(const m of ms)if(man(m)<pr){pr=man(m);mp=m;}
    if(adj&&en)return 7;if(adj&&peut)return this.epee(a);
    const chez=this.Z&&this.Z.has(p);
    if(I[POMME]&&!adj&&(a.faim<=14||(a.hp<20&&a.faim<20&&(pr>3||chez))))return 8;
    if(this.Z){const k=this.nx.get(a.i);if(k!==p&&(chez||pr>2))return this.pas(p,k);if(chez){if(!en&&peut)return this.epee(a);if(I[BOIS]&&!I[PLANCHE])return 9;return 0;}}
    if(ms.length&&pr<=3){if(peut&&!en)return this.epee(a);if(en&&a.hp>6)return pr<=2?0:0;return this.recule(a,ms,occ);}
    if(I[BOIS]&&I[PLANCHE]<3)return 9;if(I[BATON]<3&&I[PLANCHE]>=3)return 10;
    const bp=I[PIERRE]>=o.pierres&&I[BATON]>=2;const pio=a.eq===PIOCHE_B||a.eq===PIOCHE_P;if(bp)s.roc=true;
    if(!s.roc&&!pio&&peut)return I[PIERRE]?14:13;if(s.roc&&a.eq!==EPEE_P&&I[PIERRE]&&I[BATON])return 12;
    const ici=this.V[p].map(j=>c[j]),bois=I[BOIS]+I[PLANCHE]/2+I[BATON]/4<2||I[POMME]<o.pommes;s.fini=s.roc&&!bois;
    if((ici.includes(ARB)&&bois)||(ici.includes(PIE)&&!s.roc&&pio))return 5;
    const f=(T)=>this.vers(p,j=>!this.pris.has(j)&&this.V[j].some(k=>c[k]===T),occ,a.i);let r=null;if(pio&&!s.roc)r=f(PIE);if(!r&&bois)r=f(ARB);if(!r&&(bois||!s.roc))r=f(INC);if(r){this.pris.add(r.b);if(r.a)return r.a;}else s.fini=true;return 0;}
  versZ(p,b,occ,chez){const o2=new Set(occ);o2.delete(b);const par=new Int32Array(this.N).fill(-1);par[p]=p;const q=[p];for(let h=0;h<q.length;h++){for(const j of this.V[q[h]]){if(par[j]>=0||this.c[j]!==LIB||o2.has(j)||(chez&&!this.Z.has(j)))continue;par[j]=q[h];if(j===b){let k=j;while(par[k]!==p)k=par[k];return{a:this.pas(p,k),k};}q.push(j);}}return null;}
  pousse(q,p){this.cede={i:q.i,p};}
  recule(a,ms,occ){const d=this.bfs(ms,()=>true,12),p=a.y*this.W+a.x;let b=0,bv=(d[p]<0?13:d[p]);for(const j of this.V[p]){if(this.c[j]!==LIB||occ.has(j))continue;const v=d[j]<0?13:d[j];if(v>bv){bv=v;b=this.pas(p,j);}}return b;}
}
const w_=(G,i)=>G.w.agents[i].vivant,dist=(G,a,g)=>Math.abs(a.x-g%G.W)+Math.abs(a.y-(g/G.W|0));
function partie(seed,cfg,o={},taille=6,vue=null){const w=new M.Monde(cfg,seed),G=[];if(o.depart){const a0=w.agents[0],V=voisins(w.W,w.H),q=[a0.y*w.W+a0.x],vu=new Set(q);for(let h=0;h<q.length&&q.length<w.c.n;h++)for(const j of V[q[h]])if(!vu.has(j)&&w.libre(j%w.W,j/w.W|0)){vu.add(j);q.push(j);}w.agents.forEach((a,i)=>{if(q[i]!==undefined){a.x=q[i]%w.W;a.y=q[i]/w.W|0;a.vis=new Set([q[i]]);}});}if(o.local)G.push(new(require('./local').Local)(w,o));else for(let i=0;i<w.c.n;i+=taille)G.push(new(o.unique?require('./unique').Groupe:Groupe)(w,Array.from({length:Math.min(taille,w.c.n-i)},(_,k)=>i+k),o));while(!w.fini){const act=new Array(w.c.n).fill(0);for(const g of G){const r=g.actes();for(const i in r)act[i]=r[i];}if(vue)vue(w,G,act);w.tour(act);}
  return{gr:G[0].taille?G[0].taille.reduce((x,y)=>x+y,0)/G[0].taille.length:taille,ret:w.ret,viv:w.agents.filter(a=>a.vivant).length/w.c.n,n8:+w.equipe.has(8),t:w.t,deg:w.degats,tues:w.tues||0,pv:w.agents.reduce((s,a)=>s+Math.max(0,a.hp)*a.vivant,0)/w.c.n,rel:G.reduce((s,g)=>s+(g.nact?g.nact.relais:g.relais||0),0),cha:G.reduce((s,g)=>s+(g.nact?g.nact.chasse:0),0),viv2:G.reduce((s,g)=>s+(g.nact?g.nact.vivres:0),0),pom:w.agents.reduce((s,a)=>s+a.inv[POMME]*a.vivant,0)/w.c.n};}
module.exports={Groupe,partie,OPT};
