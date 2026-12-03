// Chacun sa mémoire ; à chaque tour, les agents à portée R se parlent, de proche en proche. Rien d'autre n'est partagé.
// Aucune position absolue n'est exploitée : deux agents qui se voient recalent leurs repères.
'use strict';const U=require('./unique'),{baisse}=U;
const OPT={R:3,chercher:true,prevoir:true,rdv:true,rejoindre:false,tard:0,sait:true,bande:false,ecart:3,renouv:true,Tr:60};const o_=g=>g.o;
class Memoire{constructor(N){this.c=new Uint8Array(N);this.ts=new Int16Array(N).fill(-1);this.prop=null;this.adh=new Map();this.dedans=false;this.garde=new Map();this.sortie=null;this.st={fini:false,nout:0};this.tue=false;this.vu=false;this.guet=0;this.venus=new Set();this.D=0;this.Nt=0;this.hp=20;this.essai=-99;this.ferme=new Set();this.pause=0;this.lib=true;this.ech=0;}}
class Voisinage extends U.Groupe{
  constructor(w,ids,o,mem){super(w,ids,{...OPT,...o});this.mem=mem;const M=ids.map(i=>mem[i]);this.n=w.c.n;
    if(M.length===1){this.c=M[0].c;this.ts=M[0].ts;}else{this.ts=new Int16Array(this.N).fill(-1);for(const m of M)for(let k=0;k<this.N;k++)if(m.ts[k]>this.ts[k]){this.ts[k]=m.ts[k];this.c[k]=m.c[k];}}
    this.adh=new Map();for(const m of M)for(const[i,x]of m.adh){const y=this.adh.get(i);if(!y||x.t>y.t)this.adh.set(i,x);}
    for(const i of ids){const m=mem[i];this.st[i]=m.st;this.hp.set(i,m.hp);if(m.sortie)this.sortie.set(i,m.sortie);for(const v of m.venus)this.venus.add(v);if(m.Nt>this.Nt){this.Nt=m.Nt;this.D=m.D;}this.guet=Math.max(this.guet,m.guet);this.tue=this.tue||m.tue;this.vu=this.vu||m.vu;}
    // rendez-vous : celui qui réunit le plus de monde connu, puis le meilleur abri
    const P=new Map();for(const m of M)if(m.prop)P.set(m.prop.k,m);const nb=k=>{let s=0;for(const x of this.adh.values())if(x.k===k)s++;return s;};let b=null;
    for(const[k,m]of P){const s=[nb(k),-m.prop.v,-k];if(!b||s[0]>b.s[0]||s[0]===b.s[0]&&(s[1]>b.s[1]||s[1]===b.s[1]&&s[2]>b.s[2]))b={s,k,m};}
    this.prop=b?b.m.prop:null;if(this.prop){for(const x of b.m.ferme)this.ferme.add(x);if(M.some(m=>m.dedans))this.Z=new Set(this.prop.Z),this.ab=this.prop;for(const m of M)if(m.prop&&m.prop.k===b.k)for(const[g,i]of m.garde)if(ids.includes(i)&&!this.garde.has(g)&&![...this.garde.values()].includes(i))this.garde.set(g,i);}}
  voit(){const t=this.tue;super.voit();this.tue=t||this.A.some(a=>a.cpt.tue>0);const r=this.w.c.vue>>1,T=this.w.t;for(const a of this.A)for(let y=Math.max(0,a.y-r);y<=Math.min(this.H-1,a.y+r);y++)for(let x=Math.max(0,a.x-r);x<=Math.min(this.W-1,a.x+r);x++)this.ts[y*this.W+x]=T;}
  // l'abri est dimensionné pour toute l'équipe si l'on compte la rassembler
  choisitAbri(){const m=this.o.marge;if(this.o.prevoir)this.o.marge=m+this.n-this.A.length;const z=super.choisitAbri();this.o.marge=m;if(z)z.k=Math.min(...z.Z);return z;}
  atteint(z){const d=this.bfs([z.Z[0]],()=>true);return this.A.every(a=>d[a.y*this.W+a.x]>=0);}
  propose(neuf){const tousLa=this.prop&&[...this.adh].every(([i,x])=>x.k!==this.prop.k||this.ids.includes(i)||!this.w.agents[i]);if(!(neuf&&tousLa&&o_(this).renouv)&&this.prop&&this.prop.Z.length>=this.A.length+1&&this.atteint(this.prop))return this.prop;const M=this.ids.map(i=>this.mem[i]);if(M.every(m=>this.w.t-m.essai<15))return null;for(const m of M)m.essai=this.w.t;const z=this.choisitAbri();return z?this.prop=z:this.prop&&this.atteint(this.prop)?this.prop:null;}
  actes(){const o=this.o,w=this.w;this.voit();if(this.mob.size)this.vu=true;const seuls=this.A.length<this.n,act={};
    if(o.rdv&&!this.prop&&this.A.length>1)this.propose();
    const pret=this.A.every(a=>this.st[a.i].fini);const tousSavent=o.sait&&this.prop&&[...this.adh.values()].filter(x=>x.k===this.prop.k).length>=this.n;
    if(!this.Z&&(this.vu&&(!seuls||w.t>=o.tard||this.A.some(a=>a.hp<=o.S+2*o.e))||pret&&(!seuls||!o.chercher||tousSavent))){const z=this.propose(true);if(z){this.Z=new Set(z.Z);this.ab=z;}}
    this.apprend();if(w.t>=50||this.vu)this.guet++;for(const m of this.mob.values())this.venus.add(m.id);
    const e=this.risque(),P=a=>a.y*this.W+a.x,occ=new Set([...this.aut,...this.mob.keys(),...this.A.map(P)]);this.pris=new Set();
    this.retours(e);this.sorties(e);this.rejoint(e);if(this.Z){const tous=this.A;this.A=tous.filter(a=>!this.sortie.has(a.i));this.but=new Map();this.nx=new Map();if(this.A.length){this.poste();this.plan();}this.A=tous;}
    for(const a of this.A){const s=this.sortie.get(a.i);if(s){const z=this.Z;this.Z=null;act[a.i]=s==='chasse'?this.chasse(a,occ):this.cherche(a,occ);this.Z=z;}else{act[a.i]=this.decide(a,occ);if(!this.Z&&this.st[a.i].fini&&!act[a.i]&&!this.mob.size)act[a.i]=this.cherche(a,occ);}}
    if(o.bande&&!this.Z&&this.A.length>1)this.ensemble(act,occ);this.range();return act;}
  // sortir chercher les autres : dégâts prévus en route, contre dégâts à venir partagés à un de plus
  rejoint(e){const o=this.o,w=this.w,k=this.A.length;if(!o.rejoindre)return;for(const[i,s]of[...this.sortie])if(s==='cherche'){const a=w.agents[i],m=this.mem[i];if(k<m.kk)m.kk=k;if(k>m.kk||this.c1(a.hp-e,a.faim,0)>0&&a.hp<m.hs-e||w.t>m.fin){this.sortie.delete(i);m.pause=w.t+o.Tr;}}
    if(!this.Z||k>=this.n||this.mob.size||[...this.sortie.values()].includes('cherche'))return;const lam=(this.venus.size+1)/(this.guet+50),F=e*lam*(w.c.T-w.t),x=this.dehors(o.Tr);
    const a=this.A.filter(a=>!this.sortie.has(a.i)&&this.arme(a)&&this.mem[a.i].pause<=w.t&&this.Z.has(a.y*this.W+a.x)).sort((a,b)=>b.hp-a.hp||a.i-b.i)[0];if(!a)return;const L=this.A.map(b=>b.hp),av=L.map(h=>this.c1(h-F/k,0,0)),ap=this.A.map(b=>this.c1(b.hp-(b===a?x:0)-F/(k+1),0,0));if(this.c1(a.hp-e,0,0)===0&&baisse(av,ap)){this.sortie.set(a.i,'cherche');const m=this.mem[a.i];m.kk=k;m.hs=a.hp;m.fin=w.t+o.Tr*2;m.seul=false;this.nact.vivres++;}}
  // rester à portée : on suit celui dont le besoin n'est pas comblé ; un pas qui romprait le contact est remplacé
  ensemble(act,occ){const o=this.o,R=o.R,pos=new Map(this.A.map(a=>[a.i,[a.x,a.y]])),lie=()=>{const L=[...pos.values()],vu=new Set([0]),q=[0];for(const h of q)for(let j=0;j<L.length;j++)if(!vu.has(j)&&Math.max(Math.abs(L[j][0]-L[h][0]),Math.abs(L[j][1]-L[h][1]))<=R){vu.add(j);q.push(j);}return vu.size===L.length;};
    const S=[...this.A].sort((a,b)=>this.st[a.i].fini-this.st[b.i].fini||a.i-b.i),c=S[0],DX=[0,0,0,-1,1],DY=[0,-1,1,0,0];const va=(a,k)=>{const p=pos.get(a.i);pos.set(a.i,[a.x+DX[k],a.y+DY[k]]);if(lie())return true;pos.set(a.i,p);return false;};
    for(const a of S){let k=act[a.i];if(k>4)continue;if(a!==c&&this.st[a.i].fini||k&&!va(a,k)){if(a===c){act[a.i]=0;continue;}const d=Math.max(Math.abs(a.x-c.x),Math.abs(a.y-c.y));k=0;if(d>=o.ecart){const oc=new Set(occ),q=c.y*this.W+c.x;oc.delete(q);const r=this.vers(a.y*this.W+a.x,j=>j===q,oc);if(r&&r.d>1&&va(a,r.a))k=r.a;}act[a.i]=k;}}}
  // chercher les autres : vers l'inconnu, chacun de son côté ; sinon vers le lieu vu il y a le plus longtemps
  cherche(a,occ){const p=P(a,this.W);const man=m=>Math.abs(m%this.W-a.x)+Math.abs((m/this.W|0)-a.y);if([...this.mob.keys()].some(m=>man(m)===1))return a.eq===4||a.eq===5?7:this.arme(a)?this.epee(a):0;if(a.inv[8]&&a.faim<=14)return 8;
    let r=this.vers(p,j=>!this.pris.has(j)&&this.V[j].some(k=>this.c[k]===0),occ,a.i);if(!r){const d=this.bfs([p],j=>!occ.has(j));let b=-1,bv=-1e9;for(let j=0;j<this.N;j++)if(d[j]>0){const v=(this.w.t-this.ts[j])-2*d[j];if(v>bv){bv=v;b=j;}}if(b>=0)r=this.vers(p,j=>j===b,occ);}
    if(r){for(let k=0;k<this.N;k++)if(Math.abs(k%this.W-r.b%this.W)<=3&&Math.abs((k/this.W|0)-(r.b/this.W|0))<=3)this.pris.add(k);return r.a;}return 0;}
  range(){const t=this.w.t,k=this.prop?this.prop.k:null;if(k!==null)for(const i of this.ids)this.adh.set(i,{k,t});for(const i of this.ids){const m=this.mem[i];if(this.ids.length>1){m.c.set(this.c);m.ts.set(this.ts);m.ech++;}m.adh=new Map(this.adh);m.prop=this.prop;m.dedans=!!this.Z;m.garde=new Map(this.garde);m.sortie=this.sortie.get(i)||null;m.st=this.st[i];m.tue=this.tue;m.vu=this.vu;m.guet=this.guet;m.venus=new Set(this.venus);m.D=this.D;m.Nt=this.Nt;m.hp=this.hp.get(i)??20;m.ferme=this.ferme;}}
}
const P=(a,W)=>a.y*W+a.x;
function composantes(w,R){const L=w.agents.filter(a=>a.vivant),vu=new Set(),C=[];for(const a of L){if(vu.has(a.i))continue;const q=[a];vu.add(a.i);for(let h=0;h<q.length;h++)for(const b of L)if(!vu.has(b.i)&&Math.max(Math.abs(b.x-q[h].x),Math.abs(b.y-q[h].y))<=R){vu.add(b.i);q.push(b);}C.push(q.map(x=>x.i).sort((x,y)=>x-y));}return C;}
class Local{constructor(w,o){this.w=w;this.o={...OPT,...o};this.mem=w.agents.map(()=>new Memoire(w.W*w.H));this.nact={relais:0,chasse:0,vivres:0,repli:0};this.taille=[];}
  actes(){const act={},C=composantes(this.w,this.o.R);let s=0,n=0;for(const ids of C){const g=new Voisinage(this.w,ids,this.o,this.mem);Object.assign(act,g.actes());for(const k in this.nact)this.nact[k]+=g.nact[k];s+=ids.length**2;n+=ids.length;}this.taille.push(s/n);return act;}}
module.exports={Local,composantes,Voisinage,OPT};
