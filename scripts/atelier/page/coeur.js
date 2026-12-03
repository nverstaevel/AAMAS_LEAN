'use strict';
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
const trie=x=>Float64Array.from(x).sort().reverse();
function plusBas(a,b){for(let i=0;i<a.length;i++){if(a[i]<b[i]-EPS)return true;if(a[i]>b[i]+EPS)return false;}return false;}
const EPS=1e-9;
function vecteur(E,P,c){const x=new Float64Array(E.N);for(let v=0;v<E.N;v++)x[v]=c.r[v]+P.p[v]+c.q[v];return x;}
// plan chaîné : pm, sm, mach, p ; tête de machine prem[k]
function chaine(E,P){const R={pm:new Int32Array(E.N).fill(-1),sm:new Int32Array(E.N).fill(-1),prem:new Int32Array(E.m).fill(-1),mach:Int32Array.from(P.mach),p:Float64Array.from(P.p)};P.seq.forEach((S,k)=>{let a=-1;for(const v of S){R.pm[v]=a;if(a>=0)R.sm[a]=v;else R.prem[k]=v;a=v;}});return R;}
const dup=R=>({pm:R.pm.slice(),sm:R.sm.slice(),prem:R.prem.slice(),mach:R.mach.slice(),p:R.p.slice()});
function met(X,R){X.pm.set(R.pm);X.sm.set(R.sm);X.prem.set(R.prem);X.mach.set(R.mach);X.p.set(R.p);}
function defait(R){const seq=Array.from(R.prem,v=>{const S=[];while(v>=0){S.push(v);v=R.sm[v];}return S;});return{mach:R.mach.slice(),p:R.p.slice(),seq};}
function ote(R,v){const a=R.pm[v],b=R.sm[v];if(a>=0)R.sm[a]=b;else R.prem[R.mach[v]]=b;if(b>=0)R.pm[b]=a;}
function pose(R,v,k,pk,av,ap){R.mach[v]=k;R.p[v]=pk;R.pm[v]=av;R.sm[v]=ap;if(av>=0)R.sm[av]=v;else R.prem[k]=v;if(ap>=0)R.pm[ap]=v;}
function remet(R,v,k,pk,av,ap){pose(R,v,k,pk,av,ap);}
class Outil{constructor(E){this.E=E;const N=E.N;this.jp=Int32Array.from(E.jp);this.js=Int32Array.from(E.js);this.te=Float64Array.from(E.tete);this.q0=Float64Array.from(E.q0);this.di=Float64Array.from(E.dispo);this.deg=new Int8Array(N);this.ord=new Int32Array(N);this.o1=new Int32Array(N);this.pos=new Int32Array(N);}
  fige(){this.o1.set(this.ord);for(let i=0;i<this.E.N;i++)this.pos[this.o1[i]]=i;}
  // retrait de x : l'ordre figé reste valable ; seules les têtes après x et les queues avant x changent
  sans(R,r,q,r2,q2,x){const{jp,js,te,q0,di,o1,pos}=this,N=this.E.N,{pm,sm,mach,p}=R,px=pos[x];let C=-Infinity;
    for(let i=0;i<px;i++){const v=o1[i];r2[v]=r[v];}for(let i=px+1;i<N;i++){const v=o1[i];q2[v]=q[v];let t=te[v];const d=di[mach[v]];if(d>t)t=d;const a=jp[v],b=pm[v];if(a>=0&&a!==x){const y=r2[a]+p[a];if(y>t)t=y;}if(b>=0){const y=r2[b]+p[b];if(y>t)t=y;}r2[v]=t;const c=t+p[v]+q[v];if(c>C)C=c;}
    for(let i=px-1;i>=0;i--){const v=o1[i];let t=q0[v];const s=js[v],u=sm[v];if(s>=0&&s!==x){const y=q2[s]+p[s];if(y>t)t=y;}if(u>=0){const y=q2[u]+p[u];if(y>t)t=y;}q2[v]=t;const c=r2[v]+p[v]+t;if(c>C)C=c;}return C;}
  // x : op ôtée (déjà hors des chaînes machine)
  prop(R,r,q,x=-1){const{jp,js,te,q0,di,deg,ord}=this,N=this.E.N,{pm,sm,mach,p}=R;let h=0,f=0;
    for(let v=0;v<N;v++){if(v===x)continue;const a=jp[v];deg[v]=(a>=0&&a!==x?1:0)+(pm[v]>=0?1:0);if(deg[v]===0)ord[f++]=v;}
    while(h<f){const v=ord[h++];let t=te[v];const d=di[mach[v]];if(d>t)t=d;const a=jp[v],b=pm[v];if(a>=0&&a!==x){const y=r[a]+p[a];if(y>t)t=y;}if(b>=0){const y=r[b]+p[b];if(y>t)t=y;}r[v]=t;
      const s=js[v],u=sm[v];if(s>=0&&s!==x&&--deg[s]===0)ord[f++]=s;if(u>=0&&--deg[u]===0)ord[f++]=u;}
    if(f<N-(x>=0?1:0))throw Error('cycle');let C=-Infinity;
    for(let i=f-1;i>=0;i--){const v=ord[i];let t=q0[v];const s=js[v],u=sm[v];if(s>=0&&s!==x){const y=q[s]+p[s];if(y>t)t=y;}if(u>=0){const y=q[u]+p[u];if(y>t)t=y;}q[v]=t;const c=r[v]+p[v]+t;if(c>C)C=c;}return C;}}
function amas(E,P0,{pmax=64,n0=16,une=false,ms=1000,alea=Math.random,rank='meilleure',trace=null,cible=-Infinity,saut=2,libre=false,lam=0,mu=0,exp=4,mix=null,acc='lex',chemin=false,groupes=0,oubli=256,ta=5,tb=1,tc=5,commun=null,secousse=0,mediation=false,mem=0}={}){
  const t0=performance.now(),O=new Outil(E),N=E.N,r=new Float64Array(N),q=new Float64Array(N),r2=new Float64Array(N),q2=new Float64Array(N);
  let P=chaine(E,P0);const Q=dup(P);let C=O.prop(P,r,q);const vec=(R)=>{const x=new Float64Array(N);for(let v=0;v<N;v++)x[v]=r[v]+R.p[v]+q[v];return trie(x);};const lo=new Float64Array(E.m);
  // seconde clé de la criticité globale : 'lex' ops triées ; 'charge' machines triées (travail+dispo) puis ops ; 'carre' somme des carrés des charges ; 'nb' nombre d'ops au maximum puis charge
  const cle=R=>{if(acc==='pieces'){const f=[];for(let v=0;v<N;v++)if(O.js[v]<0)f.push(r[v]+R.p[v]+O.q0[v]);return Float64Array.from([...f.sort((a,b)=>b-a),...vec(R)]);}if(acc==='lex')return vec(R);lo.fill(0);for(let v=0;v<N;v++)lo[R.mach[v]]+=R.p[v];if(acc==='charge')return Float64Array.from([...trie(lo),...vec(R)]);let z=0;for(let k=0;k<E.m;k++)z+=lo[k]*lo[k];if(acc==='carre')return Float64Array.from([z,...vec(R)]);let M=-Infinity,n=0;for(let v=0;v<N;v++){const x=r[v]+R.p[v]+q[v];if(x>M+EPS){M=x;n=1;}else if(x>M-EPS)n++;}return acc==='nb'?Float64Array.from([n,z]):Float64Array.from([z,n]);};let V=cle(P);
  let actes=0,nego=0;const longueurs=[];const eng=new Int32Array(N);const tard=()=>performance.now()-t0>ms;
  // propositions des agents critiques de R (r,q à jour). liste ou meilleure seule
  const crit=new Int32Array(N);
  const sat=new Float64Array(E.m);
  // criticité d'une machine : part du temps (de sa disponibilité à la fin la plus tardive) déjà prise par du travail
  const FR=mem>0?new Float64Array(N*E.m):null;let FT=1,PB=0;if(mem>0){let n=0;for(const a of E.alt)for(const x of a){PB+=x[1];n++;}PB/=n;}
  // souvenir : part des sollicitations récentes où v est allée sur k sans qu'un acte en sorte (effacé à chaque acte)
  const propose=(R,CR,h,liste)=>{O.fige();let nc=0;if(mu>0){sat.fill(0);let F=0;for(let v=0;v<N;v++){sat[R.mach[v]]+=R.p[v];const f=r[v]+R.p[v];if(f>F)F=f;}for(let k=0;k<E.m;k++)sat[k]=Math.pow(Math.min(1,sat[k]/Math.max(1,F-O.di[k])),exp);}for(let v=0;v<N;v++)if(r[v]+R.p[v]+q[v]>=CR-EPS)crit[nc++]=v;if(chemin&&!liste){let m=0,v=-1;for(let i=0;i<nc;i++){const u=crit[i],a=O.jp[u],b=R.pm[u];if((a<0||r[a]+R.p[a]<r[u]-EPS)&&(b<0||r[b]+R.p[b]<r[u]-EPS)&&alea()<1/++m)v=u;}
      const tot=nc;nc=0;while(v>=0){crit[nc++]=v;const s=O.js[v],u=R.sm[v],e=r[v]+R.p[v],x=s>=0&&Math.abs(r[s]-e)<EPS&&r[s]+R.p[s]+q[s]>=CR-EPS,y=u>=0&&Math.abs(r[u]-e)<EPS&&r[u]+R.p[u]+q[u]>=CR-EPS;v=x&&y?(alea()<.5?s:u):x?s:y?u:-1;}
      propose.tot=tot;}
    let bm=Infinity,bc=Infinity,n=1,b=null;
    for(let i=0;i<nc;i++){const v=crit[i];if(eng[v]>h)continue;const km=R.mach[v],pv=R.p[v],a0=R.pm[v],b0=R.sm[v];ote(R,v);const base=O.sans(R,r,q,r2,q2,v),a=O.jp[v],s=O.js[v],p=R.p;
      let rj=O.te[v],qj=O.q0[v],ra=-Infinity,fs=Infinity;if(a>=0){ra=r2[a];rj=Math.max(rj,ra+p[a]);}if(s>=0){fs=r2[s]+p[s];qj=Math.max(qj,q2[s]+p[s]);}
      for(const[k,pk]of E.alt[v]){let av=-1,u=R.prem[k];const di=Math.max(rj,O.di[k]);while(true){
          if((u<0||(u!==a&&r2[u]+p[u]>ra))&&(av<0||(av!==s&&r2[av]<fs))&&!(k===km&&av===a0)){
            let x=di,y=qj;if(av>=0&&r2[av]+p[av]>x)x=r2[av]+p[av];if(u>=0&&q2[u]+p[u]>y)y=q2[u]+p[u];const c=x+pk+y,vr=c>base?c:base,m=vr+(FR?mem*PB*N*FR[v*E.m+k]/(FT+N):0)+lam*(pk-pv)+(mu>0?mu*(sat[k]*pk-sat[km]*pv):0);
            if(liste)liste.push([v,k,pk,av,u,m,c,alea(),vr]);
            else if(m<bm-EPS||(m<bm+EPS&&(c<bc-EPS||(c<bc+EPS&&alea()<1/++n)))){if(m<bm-EPS||c<bc-EPS)n=1;bm=m;bc=c;b=[v,k,pk,av,u,m,c];}}
          if(u<0)break;av=u;u=R.sm[u];}}
      pose(R,v,km,pv,a0,b0);}
    propose.nc=nc;return b;};
  if(libre){let h=0;met(Q,P);let CQ=C;while(!tard()&&C>cible+EPS){h++;nego++;const b=propose(Q,CQ,h,null);if(!b){eng.fill(0);continue;}ote(Q,b[0]);pose(Q,b[0],b[1],b[2],b[3],b[4]);eng[b[0]]=h+5+Math.floor(alea()*(5+propose.nc));CQ=O.prop(Q,r,q);if(CQ<C-EPS){C=CQ;met(P,Q);if(trace)trace.push([performance.now()-t0,C,trace.plans?defait(P):null]);}}return{P:defait(P),C,actes,nego,fini:false,ms:performance.now()-t0,longueurs};}
  if(groupes>0){const G=[];for(let g=0;g<groupes;g++)G.push({Q:dup(P),C,e:new Int32Array(N),h:0,d:0,B:dup(P),bC:Infinity});const ra=new Float64Array(N),rb=new Float64Array(N);
    // compromis : machine tirée chez l'un ou l'autre, horaire entre les deux ; l'ordre des horaires respecte les pièces, donc jamais de cycle
    const compromis=(X,Y,Z)=>{O.prop(X,ra,q);O.prop(Y,rb,q);const a=.3+.4*alea(),S=Array.from({length:E.m},()=>[]);for(let v=0;v<N;v++){const W=alea()<a?X:Y;Z.mach[v]=W.mach[v];Z.p[v]=W.p[v];S[Z.mach[v]].push(v);}const t=v=>a*ra[v]+(1-a)*rb[v];for(let k=0;k<E.m;k++){S[k].sort((u,v)=>t(u)-t(v)||u-v);let p=-1;Z.prem[k]=-1;for(const v of S[k]){Z.pm[v]=p;if(p>=0)Z.sm[p]=v;else Z.prem[k]=v;p=v;}if(p>=0)Z.sm[p]=-1;}};const autre=dup(P);const moi=eng;let t=0;
    while(!tard()&&C>cible+EPS){const g=G[t++%groupes];if(commun&&commun.neuf()){commun.lit(P);const C1=O.prop(P,r,q);C=C1;V=cle(P);}eng.set(g.e);O.prop(g.Q,r,q);let CQ=g.C;
      for(let z=0;z<32&&!tard();z++){g.h++;nego++;const b=propose(g.Q,CQ,g.h,null);if(!b){eng.fill(0);continue;}ote(g.Q,b[0]);pose(g.Q,b[0],b[1],b[2],b[3],b[4]);if(FR){FR[b[0]*E.m+b[1]]++;FT++;}eng[b[0]]=g.h+ta+Math.floor(alea()*(tc+tb*propose.nc));CQ=O.prop(g.Q,r,q);if(CQ<g.bC-EPS){g.bC=CQ;met(g.B,g.Q);if(mediation)g.d=g.h;}
        if(CQ<C-EPS||(CQ<C+EPS&&plusBas(cle(g.Q),V))){met(P,g.Q);C=CQ;V=cle(P);if(commun&&!commun.depose(P,C,V,plusBas)){commun.lit(P);C=O.prop(P,r,q);V=cle(P);O.prop(g.Q,r,q);}else actes++;if(FR){FR.fill(0);FT=1;}longueurs.push(g.h-g.d);g.d=g.h;if(trace)trace.push([performance.now()-t0,C,trace.plans?defait(P):null]);}}
      g.C=CQ;g.e.set(eng);if(g.h-g.d>oubli){if(mediation&&commun){commun.publie(g.B,g.bC);const ok=commun.pioche(autre,alea);compromis(ok?autre:P,g.B,g.Q);g.C=O.prop(g.Q,r,q);if(alea()<.5)g.bC=Infinity;else{g.bC=Infinity;}}else{met(g.Q,P);g.C=C;}g.d=g.h;g.e.fill(0);if(secousse)for(let z=0;z<secousse;z++){O.prop(g.Q,r,q);const L=[];/* détour : quelques sollicitations au hasard parmi les critiques */propose(g.Q,g.C,g.h,L);if(!L.length)break;L.sort((a,b)=>a[5]-b[5]);const b=L[Math.floor(alea()*Math.min(L.length,12))];ote(g.Q,b[0]);pose(g.Q,b[0],b[1],b[2],b[3],b[4]);g.C=O.prop(g.Q,r,q);}}}
    return{P:defait(P),C,actes,nego,fini:false,ms:performance.now()-t0,longueurs};}
  let prof=1;
  vie:while(!tard()&&C>cible+EPS){prof=1;eng.fill(0);O.prop(P,r,q);const L=[];propose(P,C,0,L);if(!L.length)break;L.sort((a,b)=>a[5]-b[5]||a[6]-b[6]||a[7]-b[7]);let i0=0;
    while(true){const n=prof===1?L.length:Math.min(L.length,n0);for(let z=0;z<n;z++){if(tard())break vie;const a0=L[prof===1?z:(i0++%L.length)];if(mix)lam=mix[Math.floor(alea()*mix.length)];met(Q,P);eng.fill(0);ote(Q,a0[0]);pose(Q,...a0.slice(0,5));eng[a0[0]]=une?1e9:1+5+Math.floor(alea()*10);
        for(let h=1;;h++){nego++;if(prof===1&&a0[8]>C+EPS)break;const CQ=O.prop(Q,r,q);if(CQ<C-EPS||(CQ<C+EPS&&plusBas(cle(Q),V))){met(P,Q);C=CQ;V=cle(P);actes++;longueurs.push(h);if(trace)trace.push([performance.now()-t0,C,trace.plans?defait(P):null]);continue vie;}
          if(h>=prof||((h&15)===0&&tard()))break;const b=propose(Q,CQ,h,null);if(!b)break;ote(Q,b[0]);pose(Q,b[0],b[1],b[2],b[3],b[4]);eng[b[0]]=une?1e9:h+1+5+Math.floor(alea()*(5+propose.nc));}}
      prof=prof>=pmax?saut:prof===1?saut:prof*2;}}
  return{P:defait(P),C,actes,nego,fini:false,ms:performance.now()-t0,longueurs};}
function suite(E,prec){if(!prec)return regle(E,'EET','MWKR');const P={mach:new Int32Array(E.N),p:new Float64Array(E.N),seq:Array.from({length:E.m},()=>[])},neuf=[];
 for(let v=0;v<E.N;v++){const k=prec.get(E.job[v]*1000+E.num[v]);if(k){P.mach[v]=k.k;P.p[v]=duree(E,v,k.k);P.seq[k.k].push([k.x,v]);}else neuf.push(v);}
 P.seq=P.seq.map(s=>s.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));for(const v of neuf){let b=null;for(const[k,p]of E.alt[v]){const c=P.seq[k].reduce((s,u)=>s+P.p[u],E.dispo[k])+p;if(!b||c<b[0])b=[c,k,p];}P.mach[v]=b[1];P.p[v]=b[2];P.seq[b[1]].push(v);}return P;}
