// Un seul AMAS. Agents : opérations. Criticité d'une op = r+p+q (plus long chemin qui passe par elle, en temps).
// Criticité globale = liste des criticités triée, comparée en commençant par la plus haute.
// Acte = action concertée d'au plus `prof` agents, négociée à blanc, exécutée SEULEMENT si la criticité globale baisse.
// `choix` (premiere|hasard|meilleure) : façon de parcourir les propositions ; n'entre pas dans la garantie.
'use strict';const A=require('./atelier');const{propage,Calc,copie}=A;const EPS=1e-9;
function vecteur(E,P,c){const x=new Float64Array(E.N);for(let v=0;v<E.N;v++)x[v]=c.r[v]+P.p[v]+c.q[v];return x;}
const trie=x=>Float64Array.from(x).sort().reverse();
function plusBas(a,b){for(let i=0;i<a.length;i++){if(a[i]<b[i]-EPS)return true;if(a[i]>b[i]+EPS)return false;}return false;}
function places(E,P,c,v,cb){ // toutes les places sans cycle de v, avec la criticité qui en résulterait
  const base=propage(E,P,c,v),{r,q}=c,p=P.p,a=E.jp[v],s=E.js[v],km=P.mach[v],ici=P.seq[km].indexOf(v);
  const rj=Math.max(E.tete[v],a>=0?r[a]+p[a]:-Infinity),qj=Math.max(E.q0[v],s>=0?q[s]+p[s]:-Infinity),ra=a>=0?r[a]:-Infinity,fs=s>=0?r[s]+p[s]:Infinity;
  for(const[k,pk]of E.alt[v]){const S=P.seq[k];let av=-1,pos=0;for(let i=0;i<=S.length;i++){const u=i<S.length?S[i]:-1;if(u===v)continue;
    if((u<0||(u!==a&&r[u]+p[u]>ra))&&(av<0||(av!==s&&r[av]<fs))&&!(k===km&&pos===ici)){const crit=Math.max(rj,E.dispo[k],av>=0?r[av]+p[av]:-Infinity)+pk+Math.max(qj,u>=0?q[u]+p[u]:-Infinity);cb(v,k,pk,pos,crit,Math.max(crit,base));}
    av=u;pos++;}}}
function bouge(P,v,k,pk,pos){const S=P.seq[P.mach[v]];S.splice(S.indexOf(v),1);P.seq[k].splice(pos,0,v);P.mach[v]=k;P.p[v]=pk;}
function amas(E,P0,{prof=1,choix='meilleure',ms=1000,alea=Math.random,trace=null,large=Infinity}={}){
  const t0=performance.now(),c=new Calc(E.N),d=new Calc(E.N);let P=copie(P0),C=propage(E,P,c),V=trie(vecteur(E,P,c)),actes=0,nego=0,fini=false;const longueurs=[];const tard=()=>performance.now()-t0>ms;
  const propose=(Q,x,M,eng)=>{const L=[];for(let v=0;v<E.N;v++)if(x[v]>=M-EPS&&!eng.has(v))places(E,Q,d,v,(...a)=>L.push(a));return L;};
  const range=L=>{if(choix==='hasard')for(let i=L.length-1;i>0;i--){const j=Math.floor(alea()*(i+1));[L[i],L[j]]=[L[j],L[i]];}else if(choix==='meilleure'){for(const a of L)a.push(alea());L.sort((a,b)=>a[5]-b[5]||a[4]-b[4]||a[6]-b[6]);}return L;};
  const tete=L=>{if(!L.length)return null;if(choix==='premiere')return L[0];if(choix==='hasard')return L[Math.floor(alea()*L.length)];let b=null,n=1;for(const a of L){const s=b?a[5]-b[5]||a[4]-b[4]:-1;if(s<0){b=a;n=1;}else if(s===0&&alea()<1/++n)b=a;}return b;};
  vie:while(!tard()){const x=vecteur(E,P,(propage(E,P,c),c)),M=C;const L=range(propose(P,x,M,new Set()));let n=0;
    for(const a0 of L){if(n++>=large)break;if(tard())break vie;const Q=copie(P),eng=new Set([a0[0]]);bouge(Q,...a0.slice(0,4));
      for(let h=1;;h++){nego++;const CQ=propage(E,Q,c);if(CQ===null)throw Error('cycle');
        if(CQ<C-EPS||(CQ<C+EPS&&plusBas(trie(vecteur(E,Q,c)),V))){P=Q;C=CQ;V=trie(vecteur(E,P,c));actes++;longueurs.push(h);if(trace)trace.push([performance.now()-t0,C]);continue vie;}
        if(h>=prof||tard())break;const b=tete(propose(Q,vecteur(E,Q,c),CQ,eng));if(!b)break;bouge(Q,...b.slice(0,4));eng.add(b[0]);}}
    if(!tard())fini=true;break;}
  return{P,C,actes,nego,fini,ms:performance.now()-t0,longueurs};}
module.exports={amas,vecteur,trie,plusBas,places,bouge};
