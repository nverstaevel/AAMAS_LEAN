// Atelier flexible : état résiduel -> plan (séquence par machine) -> exécution, pannes, arrivées.
'use strict';
const fs=require('fs');
function lire(f){const L=fs.readFileSync(f,'utf8').trim().split(/\n/).map(l=>l.trim().split(/\s+/).map(Number));
  const [n,m]=L[0];const jobs=[];for(let j=0;j<n;j++){const a=L[j+1];let i=1;const ops=[];for(let o=0;o<a[0];o++){const k=a[i++];const alt=[];for(let x=0;x<k;x++){alt.push([a[i],a[i+1]]);i+=2;}ops.push(alt);}
    if(i!==a.length)throw Error('format '+f+' '+j);jobs.push(ops);}return{n,m,jobs};}
function rng(s){let a=s>>>0;return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
// état résiduel E: ops restantes à plat. {N,m,job[],alt[],jp[],js[],relJ[](tête minimale),queue[](−échéance pour la dernière op),dispo[m]}
function residuel(I,etat){ // etat:{t,fait[j]=nb ops démarrées,pret[j]=fin de la dernière op démarrée,dispo[k],connu[j],due[j]}
  const E={m:I.m,job:[],num:[],alt:[],jp:[],js:[],tete:[],q0:[],dispo:etat.dispo.map(x=>Math.max(x,etat.t)),id:new Map(),t:etat.t};
  for(let j=0;j<I.n;j++){if(!etat.connu[j])continue;for(let o=etat.fait[j];o<I.jobs[j].length;o++){const v=E.job.length;E.id.set(j*1000+o,v);
    E.job.push(j);E.num.push(o);E.alt.push(I.jobs[j][o]);E.jp.push(o>etat.fait[j]?v-1:-1);E.js.push(o+1<I.jobs[j].length?v+1:-1);
    E.tete.push(o===etat.fait[j]?Math.max(etat.pret[j],etat.t):etat.t);E.q0.push(o+1===I.jobs[j].length?-etat.due[j]:-1e9);}}
  E.N=E.job.length;return E;}
const duree=(E,v,k)=>{for(const a of E.alt[v])if(a[0]===k)return a[1];return NaN;};
// têtes r et queues q du plan P (P.seq[k]=liste d'ops), en ignorant éventuellement l'op x. Renvoie Cmax (= retard max), null si cycle.
class Calc{constructor(N){this.r=new Float64Array(N);this.q=new Float64Array(N);this.pm=new Int32Array(N);this.sm=new Int32Array(N);this.deg=new Int8Array(N);this.ord=new Int32Array(N);}}
function propage(E,P,c,x=-1){const N=E.N,{r,q,pm,sm,deg,ord}=c,p=P.p;
  for(let k=0;k<E.m;k++){let a=-1;for(const v of P.seq[k]){if(v===x)continue;pm[v]=a;if(a>=0)sm[a]=v;a=v;}if(a>=0)sm[a]=-1;}
  let h=0,f=0;for(let v=0;v<N;v++){if(v===x)continue;const a=E.jp[v];deg[v]=(a>=0&&a!==x?1:0)+(pm[v]>=0?1:0);if(!deg[v])ord[f++]=v;}
  while(h<f){const v=ord[h++];let t=Math.max(E.tete[v],E.dispo[P.mach[v]]);const a=E.jp[v],b=pm[v];
    if(a>=0&&a!==x)t=Math.max(t,r[a]+p[a]);if(b>=0)t=Math.max(t,r[b]+p[b]);r[v]=t;
    const s=E.js[v],u=sm[v];if(s>=0&&s!==x&&--deg[s]===0)ord[f++]=s;if(u>=0&&--deg[u]===0)ord[f++]=u;}
  if(f<N-(x>=0?1:0))return null;let C=-Infinity;
  for(let i=f-1;i>=0;i--){const v=ord[i];let t=E.q0[v];const s=E.js[v],u=sm[v];if(s>=0&&s!==x)t=Math.max(t,q[s]+p[s]);if(u>=0)t=Math.max(t,q[u]+p[u]);q[v]=t;const c=r[v]+p[v]+t;if(c>C)C=c;}
  return C;}
// Règles de priorité : aiguillage à l'arrivée de l'op (EET ou SPT) puis choix dans la file.
const REGLES={FIFO:(E,v,t,w)=>w.arr[v],SPT:(E,v,t,w)=>w.pk,MWKR:(E,v,t,w)=>-w.rest[v],LWKR:(E,v,t,w)=>w.rest[v],MOPNR:(E,v,t,w)=>-w.nb[v],EDD:(E,v,t,w)=>w.due[E.job[v]],MS:(E,v,t,w)=>w.due[E.job[v]]-w.rest[v]};
function prepare(E){const rest=new Float64Array(E.N),nb=new Float64Array(E.N),due={};for(let v=E.N-1;v>=0;v--){const a=E.alt[v];const moy=a.reduce((s,x)=>s+x[1],0)/a.length;const s=E.js[v];rest[v]=moy+(s>=0?rest[s]:0);nb[v]=1+(s>=0?nb[s]:0);if(s<0)due[E.job[v]]=-E.q0[v];}return{rest,nb,due,arr:new Float64Array(E.N)};}
function regle(E,route,prio){const w=prepare(E),f=REGLES[prio],P={mach:new Int32Array(E.N),p:new Float64Array(E.N),seq:Array.from({length:E.m},()=>[])};
  const file=P.seq.map(()=>[]),charge=new Float64Array(E.m),libre=E.dispo.slice();const pret=[];for(let v=0;v<E.N;v++)if(E.jp[v]<0)pret.push([E.tete[v],v]);
  let reste=E.N,t=E.t;while(reste){ // prochain instant
    pret.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
    while(pret.length&&pret[0][0]<=t){const[,v]=pret.shift();let best=null;for(const[k,p]of E.alt[v]){const fin=route==='SPT'?p*1e6+Math.max(libre[k],t)+charge[k]:Math.max(libre[k],t)+charge[k]+p;if(!best||fin<best[0])best=[fin,k,p];}
      P.mach[v]=best[1];P.p[v]=best[2];w.arr[v]=t;file[best[1]].push(v);charge[best[1]]+=best[2];}
    for(let k=0;k<E.m;k++)if(libre[k]<=t&&file[k].length){let b=-1,bv=Infinity;for(let i=0;i<file[k].length;i++){const v=file[k][i];w.pk=P.p[v];const s=f(E,v,t,w);if(s<bv){bv=s;b=i;}}
      const v=file[k].splice(b,1)[0];charge[k]-=P.p[v];P.seq[k].push(v);libre[k]=t+P.p[v];reste--;if(E.js[v]>=0)pret.push([libre[k],E.js[v]]);}
    let nt=Infinity;for(const a of pret)nt=Math.min(nt,a[0]);for(let k=0;k<E.m;k++)if(file[k].length)nt=Math.min(nt,libre[k]);if(reste)t=Math.max(nt,t);
  }return P;}
// Meilleure place pour v : hors de v, chacun annonce tête et queue ; v lit les deux voisins de chaque place.
function meilleuresPlaces(E,P,c,v,cb){const base=propage(E,P,c,v);const{r,q}=c,p=P.p,a=E.jp[v],s=E.js[v];
  const rj=Math.max(E.tete[v],a>=0?r[a]+p[a]:-Infinity),qj=Math.max(E.q0[v],s>=0?q[s]+p[s]:-Infinity);
  const ra=a>=0?r[a]:-Infinity,fs_=s>=0?r[s]+p[s]:Infinity;
  for(const[k,pk]of E.alt[v]){const S=P.seq[k];let av=-1,pos=0;for(let i=0;i<=S.length;i++){const u=i<S.length?S[i]:-1;if(u===v)continue;
      // sans cycle : u ne précède pas le prédécesseur de v ; av ne suit pas son successeur
      if((u<0||(u!==a&&r[u]+p[u]>ra))&&(av<0||(av!==s&&r[av]<fs_))){const crit=Math.max(rj,E.dispo[k],av>=0?r[av]+p[av]:-Infinity)+pk+Math.max(qj,u>=0?q[u]+p[u]:-Infinity);cb(k,pk,pos,crit,base,av,u);}
      av=u;pos++;}}}
function deplace(P,v,k,pk,pos){const S=P.seq[P.mach[v]];S.splice(S.indexOf(v),1);P.seq[k].splice(pos,0,v);P.mach[v]=k;P.p[v]=pk;}
const copie=P=>({mach:P.mach.slice(),p:P.p.slice(),seq:P.seq.map(s=>s.slice())});
// AMAS. mode 'prudent' : une op critique ne bouge que si sa criticité tombe strictement sous le maximum (descente garantie).
// mode 'obstine' : bloquée, elle prend la moins mauvaise place puis s'y engage quelque temps ; on garde le meilleur plan vu.
// qui='critique' | 'hasard' (témoin : même action, mais l'op n'est pas choisie par sa criticité)
function amas(E,P0,{mode='prudent',ms=1000,pas=Infinity,alea=Math.random,qui='critique',trace=null}={}){
  const P=copie(P0),c=new Calc(E.N),d=new Calc(E.N);let C=propage(E,P,c),best=copie(P),bC=C,n=0,depl=0;const eng=new Int32Array(E.N);const t0=performance.now();
  while(n<pas&&performance.now()-t0<ms){n++;let cr=[];for(let v=0;v<E.N;v++)if(qui==='hasard'||c.r[v]+P.p[v]+c.q[v]>=C-1e-9)cr.push(v);
    if(qui==='hasard'){const z=[];for(let i=0;i<12;i++)z.push(cr[Math.floor(alea()*cr.length)]);cr=z;}
    let b=null;for(const v of cr){const km=P.mach[v],pos0=P.seq[km].indexOf(v);if(mode==='obstine'&&eng[v]>n)continue;
      meilleuresPlaces(E,P,d,v,(k,pk,pos,crit,base)=>{if(k===km&&pos===pos0)return;const m=Math.max(crit,base);
        if(!b||m<b.m-1e-9||(m<b.m+1e-9&&(crit<b.crit-1e-9||(crit<b.crit+1e-9&&alea()<1/(++b.ex)))))b={m,crit,v,k,pk,pos,ex:b&&Math.abs(m-b.m)<1e-9&&Math.abs(crit-b.crit)<1e-9?b.ex:1};});}
    if(mode==='prudent'){if(!b||b.crit>=C-1e-9)break;}
    if(!b){for(let v=0;v<E.N;v++)eng[v]=0;if(!cr.length)break;if(++depl>1e7)break;continue;}
    deplace(P,b.v,b.k,b.pk,b.pos);eng[b.v]=n+5+Math.floor(alea()*(5+cr.length));depl++;
    const C2=propage(E,P,c);if(C2===null)throw Error('cycle');if(C2>b.m+1e-6)throw Error('estimation fausse '+C2+' '+b.m);
    C=C2;if(C<bC-1e-9){bC=C;best=copie(P);if(trace)trace.push([performance.now()-t0,C]);}
  }return{P:best,C:bC,pas:n,ms:performance.now()-t0};}
// Scénario : événements {t,type:'panne',k,d} ou {t,type:'arrivee',j}
function scenario(I,s,{dispo=1,arrivees=false,UB}){const a=rng(s),ex=m=>-m*Math.log(1-a());let S=0,n=0;for(const J of I.jobs)for(const o of J)for(const x of o){S+=x[1];n++;}const pb=S/n,ev=[];
  if(dispo<1){const mttr=5*pb,mtbf=mttr*dispo/(1-dispo);for(let k=0;k<I.m;k++){let t=ex(mtbf);while(t<6*UB){const d=Math.max(1,Math.round(ex(mttr)));ev.push({t:Math.max(1,Math.round(t)),type:'panne',k,d});t+=d+ex(mtbf);}}}
  const rel=I.jobs.map(()=>0),due=I.jobs.map(()=>0),urg=I.jobs.map(()=>false);
  if(arrivees)I.jobs.forEach((J,j)=>{if(a()<.5){rel[j]=1+Math.floor(a()*.6*UB);ev.push({t:rel[j],type:'arrivee',j});}const w=J.reduce((s,o)=>s+o.reduce((u,x)=>u+x[1],0)/o.length,0);urg[j]=a()<.2;due[j]=rel[j]+Math.round(w*(urg[j]?1.5:3));});
  ev.sort((x,y)=>x.t-y.t);return{ev,rel,due,urg};}
// Exécute : le planificateur est rappelé à chaque événement ; tout ce qui a démarré est figé.
async function execute(I,sc,planif){const etat={t:0,fait:I.jobs.map(()=>0),pret:sc.rel.slice(),dispo:new Array(I.m).fill(0),connu:sc.rel.map(r=>r===0),due:sc.due};
  const journal=[];let cours=new Array(I.m).fill(null),prec=null,bouge=0,cpu=0,appels=0,maxms=0;const fin=I.jobs.map(()=>0);
  const pannes=[];let i=0;while(true){const E=residuel(I,etat);let P=null,c=null;
    if(E.N){const t0=performance.now();P=await planif(E,prec);const dt=performance.now()-t0;cpu+=dt;maxms=Math.max(maxms,dt);appels++;c=new Calc(E.N);if(propage(E,P,c)===null)throw Error('plan cyclique');
      if(prec)for(let v=0;v<E.N;v++){const k=prec.get(E.job[v]*1000+E.num[v]);if(k!==undefined&&k.k!==P.mach[v])bouge++;}
      prec=new Map();for(let k=0;k<E.m;k++)P.seq[k].forEach((v,x)=>prec.set(E.job[v]*1000+E.num[v],{k,x}));}
    while(i<sc.ev.length&&sc.ev[i].t<=etat.t)i++; // sécurité
    const T=i<sc.ev.length?sc.ev[i].t:Infinity;
    if(P)for(const v of Array.from({length:E.N},(_,v)=>v).sort((a,b)=>c.r[a]-c.r[b]))if(c.r[v]<T){const j=E.job[v],k=P.mach[v],e={j,o:E.num[v],k,s:c.r[v],f:c.r[v]+P.p[v],p:P.p[v],arret:0};journal.push(e);etat.fait[j]=e.o+1;etat.pret[j]=Math.max(etat.pret[j],e.f);etat.dispo[k]=Math.max(etat.dispo[k],e.f);if(!cours[k]||cours[k].f<=e.f)cours[k]=e;}
    const fini=etat.fait.every((f,j)=>f===I.jobs[j].length);if(T===Infinity)break;
    if(fini){const reste=journal.some(e=>e.f>T);if(!reste)break;}
    while(i<sc.ev.length&&sc.ev[i].t===T){const e=sc.ev[i++];if(e.type==='arrivee')etat.connu[e.j]=true;else{pannes.push(e);const u=cours[e.k];if(u&&u.f>T){u.f+=e.d;u.arret+=e.d;etat.pret[u.j]=u.f;etat.dispo[e.k]=u.f;}else etat.dispo[e.k]=Math.max(etat.dispo[e.k],T+e.d);}}
    etat.t=T;}
  for(const e of journal)fin[e.j]=Math.max(fin[e.j],e.f);verifie(I,sc,journal,pannes);
  const ret=fin.map((f,j)=>f-sc.due[j]);return{cmax:Math.max(...fin),lmax:Math.max(...ret),tmoy:ret.reduce((s,x)=>s+Math.max(0,x),0)/I.n,tard:ret.filter(x=>x>0).length/I.n,bouge,cpu,appels,maxms,journal};}
// Contrôle indépendant du planificateur.
function verifie(I,sc,J,pannes){const vu=new Set();const pm=Array.from({length:I.m},()=>[]),pj=I.jobs.map(()=>[]);
  for(const e of J){const id=e.j*1000+e.o;if(vu.has(id))throw Error('double');vu.add(id);const a=I.jobs[e.j][e.o].find(x=>x[0]===e.k);if(!a||Math.abs(e.f-e.s-a[1]-e.arret)>1e-9)throw Error('durée');if(e.s<sc.rel[e.j])throw Error('avant arrivée');pm[e.k].push(e);pj[e.j].push(e);}
  if(vu.size!==I.jobs.reduce((s,x)=>s+x.length,0))throw Error('incomplet');
  for(const L of pm){L.sort((a,b)=>a.s-b.s);for(let i=1;i<L.length;i++)if(L[i].s<L[i-1].f-1e-9)throw Error('machine');}
  for(const L of pj){L.sort((a,b)=>a.o-b.o);for(let i=1;i<L.length;i++)if(L[i].s<L[i-1].f-1e-9)throw Error('pièce');}
  for(const b of pannes)for(const e of pm[b.k]){const dans=e.s>b.t-1e-9&&e.s<b.t+b.d-1e-9;if(dans)throw Error('démarre en panne');}}
// AMAS « au suivant ». Agents : les pièces ; criticité d'une pièce = son retard prévu (fin − échéance).
// La plus critique agit ; si elle ne peut plus rien, la suivante agit, etc. Une action de j n'est permise que si sa criticité baisse
// et que toute pièce dont la criticité monte reste strictement sous l'ancienne criticité de j : le vecteur trié décroît lexicographiquement.
function retards(E,P,c,fin){for(let v=0;v<E.N;v++)if(E.js[v]<0)fin[v]=c.r[v]+P.p[v]+E.q0[v];}
function auSuivant(E,P0,{ms=1000,alea=Math.random,ordre='critique',trace=null}={}){const t0=performance.now(),P=copie(P0),c=new Calc(E.N),d=new Calc(E.N),e=new Calc(E.N);propage(E,P,c);
  const D=[];for(let v=0;v<E.N;v++)if(E.js[v]<0)D.push(v);const f=new Float64Array(E.N),g=new Float64Array(E.N);retards(E,P,c,f);let n=0,fini=true;
  boucle:while(true){const O=D.slice();if(ordre==='critique')O.sort((a,b)=>f[b]-f[a]);else for(let i=O.length-1;i>0;i--){const j=Math.floor(alea()*(i+1));[O[i],O[j]]=[O[j],O[i]];}
    for(const z of O){const cj=f[z];let b=null;
      // chaîne qui retient z : on remonte vers le voisin qui finit exactement quand on commence (lecture locale)
      const ch=[],pile=[z],vu=new Uint8Array(E.N);vu[z]=1;while(pile.length){const v=pile.pop();ch.push(v);for(const u of[E.jp[v],c.pm[v]])if(u>=0&&!vu[u]&&c.r[u]+P.p[u]>=c.r[v]-1e-9){vu[u]=1;pile.push(u);}}
      for(const v of ch){if(performance.now()-t0>ms){fini=false;break boucle;}
        const k0=P.mach[v],p0=P.p[v],pos0=P.seq[k0].indexOf(v),L=[];meilleuresPlaces(E,P,d,v,(k,pk,pos)=>{if(k!==k0||pos!==pos0)L.push([k,pk,pos]);});
        for(const[k,pk,pos]of L){deplace(P,v,k,pk,pos);if(propage(E,P,e)===null)throw Error('cycle');retards(E,P,e,g);
          let ok=g[z]<cj-1e-9,pire=-Infinity,som=0;if(ok)for(const y of D){if(g[y]>f[y]+1e-9&&g[y]>=cj-1e-9){ok=false;break;}som+=g[y];if(g[y]!==f[y]&&g[y]>pire)pire=g[y];}
          deplace(P,v,k0,p0,pos0);if(ok&&(!b||pire<b.pire-1e-9||(pire<b.pire+1e-9&&som<b.som)))b={v,k,pk,pos,pire,som};}}
      if(b){deplace(P,b.v,b.k,b.pk,b.pos);propage(E,P,c);retards(E,P,c,f);n++;if(trace)trace.push([performance.now()-t0,0,trace.plans?copie(P):null]);continue boucle;}}
    break;}
  return{P,pas:n,fini,ms:performance.now()-t0};}
module.exports={lire,rng,residuel,propage,Calc,regle,REGLES,amas,auSuivant,scenario,execute,verifie,copie,duree};
