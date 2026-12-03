// Une seule criticité, en points de vie manquants ; un acte n'est permis que si la liste triée des criticités prédites baisse.
'use strict';const M=require('./monde'),E=require('./equipe');const{BOIS,PLANCHE,BATON,PIERRE,EPEE_B,EPEE_P,POMME}=M;
const OPT={att:150,th:0,dep:.01,S:1,h:0,e:6,tau:150,hz:0,r0:.08,n0:100,marge:3,pommes:5,relais:true,chasse:true,vivres:false,repli:true};
const baisse=(av,ap)=>{const a=[...av].sort((x,y)=>y-x),b=[...ap].sort((x,y)=>y-x);for(let i=0;i<Math.max(a.length,b.length);i++){const u=a[i]??0,v=b[i]??0;if(v<u-1e-9)return true;if(v>u+1e-9)return false;}return false;};
class Groupe extends E.Groupe{
  constructor(w,ids,o={}){super(w,ids,{...OPT,...o});this.sortie=new Map();this.vu=false;this.guet=0;this.venus=new Set();this.D=0;this.Nt=0;this.hp=new Map();this.nact={relais:0,chasse:0,vivres:0,repli:0};}
  // criticité d'un agent : la vie qui lui manque pour tenir S points d'assaut, sa capacité de guérir comptant pour h
  c1(hp,f,p){return Math.max(0,this.o.S-hp-(f+6*p>=20?this.o.h:0));}
  cr(a){return this.c1(a.hp,a.faim,a.inv[POMME])+this.o.dep*((20-a.hp)+(20-a.faim)*.25);}  // à criticité égale, le plus solide d'abord
  risque(){return this.vu?this.o.e:0;}               // dégâts attendus d'un combat, dès qu'on a vu un monstre
  dehors(T){return this.vu?T*(this.o.r0*this.o.n0+this.D)/(this.o.n0+this.Nt):0;}  // dégâts attendus en T tours dehors, d'après l'expérience du groupe
  apprend(){const P=a=>a.y*this.W+a.x;for(const i of this.ids){const a=this.w.agents[i],h=this.hp.get(i)??20;if(this.vu&&h>0&&(!this.Z||this.sortie.has(i))){this.Nt++;this.D+=Math.max(0,h-a.hp);}this.hp.set(i,a.vivant?a.hp:0);}}
  // besoin d'équipe (tuer un premier monstre) : retard prévu, en tours, si l'on attend à l'abri au rythme d'arrivée observé
  attente(){const o=this.o;return o.th||(o.att+this.guet)/(1+this.venus.size);}
  palier(){const o=this.o,w=this.w;if(this.tue||!o.chasse)return 0;if(o.chasse==='tot')return w.t/o.tau;return Math.max(0,this.attente()-(w.c.T-w.t));}
  actes(){this.voit();const act={},w=this.w,o=this.o;if(!this.A.length)return act;if(this.mob.size)this.vu=true;if(w.t>=50||this.vu)this.guet++;for(const m of this.mob.values())this.venus.add(m);this.apprend();const cap=this.A.every(a=>this.st[a.i].fini),e=this.risque();
    for(const i of[...this.sortie.keys()])if(!w.agents[i].vivant)this.sortie.delete(i);
    if(!this.Z&&(cap||(o.repli&&this.vu))){const z=this.choisitAbri();if(z){const d=this.dehors(o.hz||w.c.T-w.t),S=[...this.A].sort((x,y)=>y.hp-x.hp),c=(a,x)=>this.c1(a.hp-x,a.faim,a.inv[POMME]);if(cap||baisse(S.map(a=>c(a,d)),S.map((a,k)=>c(a,k<z.G.length?e:0)))){this.Z=new Set(z.Z);this.ab=z;this.nact.repli++;}}}
    const P=a=>a.y*this.W+a.x,occ=new Set([...this.aut,...this.mob.keys(),...this.A.map(P)]);this.pris=new Set();
    this.retours(e);this.sorties(e);if(this.Z){const tous=this.A;this.A=tous.filter(a=>!this.sortie.has(a.i));this.but=new Map();this.nx=new Map();if(this.A.length){this.poste();this.plan();}this.A=tous;}
    for(const a of this.A){const s=this.sortie.get(a.i);if(s){const z=this.Z;this.Z=null;act[a.i]=s==='chasse'?this.chasse(a,occ):this.cueille(a,occ);this.Z=z;}else act[a.i]=this.decide(a,occ);}return act;}
  cueille(a,occ){const r=this.o.pommes;this.st[a.i].roc=true;return this.decide(a,occ);}
  chasse(a,occ){const p=a.y*this.W+a.x,I=a.inv,ms=[...this.mob.keys()],en=a.eq===EPEE_B||a.eq===EPEE_P,man=m=>Math.abs(m%this.W-a.x)+Math.abs((m/this.W|0)-a.y);if(!en&&this.arme(a))return this.epee(a);if(ms.some(m=>man(m)===1))return 7;if(I[POMME]&&a.faim<=14)return 8;
    if(ms.length){const C=new Set(ms.flatMap(m=>this.V[m])),r=this.vers(p,j=>C.has(j),occ);if(r&&r.a)return r.a;}
    const aut=[...this.sortie].filter(([i,s])=>s==='chasse'&&i<a.i).length;const r=this.vers(p,j=>!this.pris.has(j)&&this.V[j].some(k=>this.c[k]===0),occ,a.i+aut);if(r){this.pris.add(r.b);if(r.a)return r.a;}
    // tout est connu : faire une ronde vers un point éloigné
    const s=this.st[a.i];if(s.ronde===undefined||s.ronde===p||!s.n--){const L=[];for(let i=0;i<this.N;i++)if(this.c[i]===1)L.push(i);s.ronde=L[(w_h(this.w.t*31+a.i*17))%L.length];s.n=60;}const q=this.vers(p,j=>j===s.ronde,occ);return q?q.a:(s.ronde=undefined,0);}
  retours(e){for(const[i,s]of[...this.sortie]){const a=this.w.agents[i];if(s==='chasse'){if(this.tue||this.c1(a.hp-e,a.faim,a.inv[POMME])>=this.palier())this.sortie.delete(i);}else if(a.inv[POMME]>=3&&a.faim>=14||this.st[i].fini){this.sortie.delete(i);this.st[i].pas=this.w.t+30;}}}
  sorties(e){const P=a=>a.y*this.W+a.x,o=this.o,c=new Map(this.A.map(a=>[a.i,this.c1(a.hp,a.faim,a.inv[POMME])]));const cal=[...this.mob.keys()].every(m=>this.A.every(a=>Math.abs(a.x-m%this.W)+Math.abs((m/this.W|0)-a.y)>6));
    const ch=[...this.sortie.values()].filter(x=>x==='chasse').length,pal=this.palier(),dedans=this.A.filter(a=>!this.sortie.has(a.i)&&(this.Z?this.Z.has(P(a)):this.st[a.i].fini));
    const c1=(a,d,f=0)=>this.c1(a.hp-d,a.faim-f,a.inv[POMME]),pl=pal/(ch+1);
    if(pal>0){const a=dedans.filter(a=>this.arme(a)).sort((x,y)=>c1(x,e)-c1(y,e)||y.hp-x.hp)[0];if(a&&baisse([pl,c.get(a.i)],[pal/(ch+2),c1(a,e,2)])&&c1(a,e,2)<pl){this.sortie.set(a.i,'chasse');this.nact.chasse++;return;}}
    if(o.vivres&&cal&&this.Z)for(const a of dedans){if(!c.get(a.i)||a.faim+6*a.inv[POMME]>=20||this.st[a.i].pas>this.w.t)continue;const r=this.vers(P(a),j=>this.V[j].some(k=>this.c[k]===2),new Set());if(!r){this.st[a.i].pas=this.w.t+50;continue;}const x=this.dehors(2*r.d+15);if(baisse([c.get(a.i)],[this.c1(a.hp-x,20,1)])){this.st[a.i].fini=false;this.sortie.set(a.i,'vivres');this.nact.vivres++;return;}}}
  arbre(){for(let i=0;i<this.N;i++)if(this.c[i]===2)return true;return false;}
  // relais : comparer la liste triée des criticités prédites, avec et sans
  poste(){const o=this.o,rel=o.relais;this.o={...o,relais:false};super.poste();this.o=o;if(!rel)return;const P=a=>a.y*this.W+a.x,e=this.risque(),men=[...this.mob.keys()].some(m=>this.A.some(a=>Math.abs(a.x-m%this.W)+Math.abs((m/this.W|0)-a.y)<=2));if(men)return;
    const G=new Set(this.garde.values()),c=(a,d,f)=>this.c1(a.hp-d,a.faim-f,a.inv[POMME]);let best=null;for(const[g,i]of this.garde){const a=this.w.agents[i];for(const b of this.A){if(G.has(b.i)||!this.Z.has(P(b))||!this.arme(b))continue;const av=[c(a,e,1),c(b,0,0)],ap=[c(a,0,1),c(b,e,2)];if(baisse(av,ap)){const v=Math.max(...av)-Math.max(...ap)-o.dep*(20-b.hp);if(!best||v>best.v)best={v,g,a,b};}}}
    if(best){const{g,a,b}=best;this.ferme.clear();this.ferme.add(a.i+':'+b.i);this.ferme.add(b.i+':'+a.i);const t=this.but.get(b.i);this.garde.set(g,b.i);this.but.set(b.i,g);this.but.set(a.i,t);this.nact.relais++;}}
}
const w_h=x=>{x=Math.imul(x^x>>>15,0x2c1b3c6d);x=Math.imul(x^x>>>12,0x297a2d39);return(x^x>>>15)>>>0;};
module.exports={Groupe,baisse,OPT};
