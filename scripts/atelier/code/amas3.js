// AMAS : même condition d'acte qu'amas2 (la criticité globale baisse strictement).
// Négociation persistante : tant qu'il reste bloqué, l'agent critique sollicite plus loin (profondeur 1,2,4,… jusqu'à pmax).
// Dans une négociation, un agent sollicité tient sa parole quelques tours (`parole`) ; `une`=true : une seule fois par négociation.
'use strict';const A=require('./atelier');const{Calc,copie}=A;const{vecteur,trie,plusBas}=require('./amas2');const EPS=1e-9;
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
module.exports={amas,chaine,defait,Outil};
