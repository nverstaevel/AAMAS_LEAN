// Criticités locales d'un foyer, toutes calculées depuis ce que perçoit l'équipe : traits résumés, réseau appris, futurs simulés.
'use strict';const M=require('./monde');
const TRAITS=['cases','vues','m1','m2','m3','m5','m8','hdmin','D','Dmax','intens','pnonvu','fuel','fort','maisons3','maisons6','reste','ecrite'];
// traits d'une option d'un camion : le foyer, plus sa position, son eau et les autres camions qui y sont
const TRAITS_G=[...TRAITS,'dist','eau','autres','dautres','procheautres'];
function traitsG(w,C,D,g,vu,pd,c,cible,eux){const x=traits(w,C,D,g,vu,pd),p=c.y*w.W+c.x,d=cible>=0?Math.min(99,C.vers(cible)[p]):99;let m=99,s=0;for(const b of eux){const e=Math.min(99,C.vers(cible)[b.y*w.W+b.x]);m=Math.min(m,e);s+=1/(1+e);}
  return[...x,d,c.eau/c.cap,eux.length,m,s];}
function traits(w,C,D,g,vu,pd){const x=new Array(TRAITS.length).fill(0);x[7]=99;const m3=new Set(),m6=new Set();
  for(const i of g.cases){x[0]++;const h=C.hd[i];[1,2,3,5,8].forEach((k,q)=>x[2+q]+=Math.exp(-h/k));x[7]=Math.min(x[7],h);x[8]+=D[i];x[9]=Math.max(x[9],D[i]);
    if(vu[i]){x[1]++;x[10]+=w.feu[i];x[12]+=w.fuel[i]/M.FUEL[w.ter[i]];if(w.feu[i]===3)x[13]++;}else x[11]+=pd[i];
    w.autour(i,3,j=>{if(w.ter[j]===M.MAISON)m3.add(j);});w.autour(i,6,j=>{if(w.ter[j]===M.MAISON)m6.add(j);});}
  x[14]=m3.size;x[15]=m6.size;x[16]=w.c.T-w.t;x[17]=g.c;return x;}
// le réseau appris (apprend-criticite.py) : log1p(traits) normalisés -> log1p(perte en points)
function reseau(P,brut){return x=>{const z=x.map((v,i)=>(Math.log1p(Math.max(0,v))-P.mu[i])/P.sg[i]),h=P.b1.map((b,j)=>Math.tanh(z.reduce((s,v,i)=>s+v*P.W1[i][j],b))),h2=P.b2.map((b,j)=>Math.tanh(h.reduce((s,v,i)=>s+v*P.W2[i][j],b)));const y=h2.reduce((s,v,i)=>s+v*P.W3[i],P.b3);return brut?y*(P.ys||1)+(P.ym||0):Math.expm1(y);};}
// la perte du foyer s'il brûlait sans camion, simulée depuis la perception : cases vues avec leur intensité, crues à intensité 1
function simulee(w,F,g,vu,S,graine){const E={feu:new Uint8Array(w.N),fuel:w.fuel,mou:w.mouille};let n=0;for(const i of g.cases)if(E.feu[i]=vu[i]?w.feu[i]:1)n++;if(!n)return 0;let L=0;for(let k=0;k<S;k++)L+=.1*F.un(E,[],[],k+graine,w.c.T-w.t,w.vent)/S;return L;}
module.exports={TRAITS_G,traitsG,TRAITS,traits,reseau,simulee};

// Perception brute d'une option, autour de la case visée : 15 × 15 cases, 9 couches, plus les traits de l'option et le vent.
// Couches : feu du foyer vu (intensité / 3), feu du foyer cru, autres feux perçus, valeur de la case (maison = 1), inflammabilité,
// case mouillée, moi, les autres camions sur ce foyer, dans la carte. Rien de caché : tout est perçu ou connu de la carte.
const RF=7,PF=2*RF+1,NC=9;
function fenetre(w,g,vu,pd,seuil,c,cible,eux){const{W,H}=w,X=new Float32Array(NC*PF*PF),cy=cible/W|0,cx=cible%W,dans=new Set(g.cases);
  const met=(k,y,x,v)=>{const Y=y-cy+RF,Z=x-cx+RF;if(Y>=0&&Z>=0&&Y<PF&&Z<PF)X[k*PF*PF+Y*PF+Z]=v;};
  for(let Y=0;Y<PF;Y++)for(let Z=0;Z<PF;Z++){const y=cy+Y-RF,x=cx+Z-RF;if(y<0||x<0||y>=H||x>=W)continue;const i=y*W+x,o=Y*PF+Z,P2=PF*PF;
    if(dans.has(i)){if(vu[i])X[o]=w.feu[i]/3;else X[P2+o]=1;}else X[2*P2+o]=vu[i]?w.feu[i]/3:pd[i]>=seuil?.5:0;
    const F0=M.FUEL[w.ter[i]];X[3*P2+o]=F0?M.VAL[w.ter[i]]*w.fuel[i]/F0/30:0;X[4*P2+o]=M.FLAM[w.ter[i]];X[5*P2+o]=w.mouille[i]?1:0;X[8*P2+o]=1;}
  met(6,c.y,c.x,1);for(const b of eux)met(7,b.y,b.x,1);return X;}
// petit réseau convolutif (apprend-fenetre.py) : 3 convolutions 3×3, un regroupement, puis deux couches denses avec les traits et le vent
function conv(X,C,Hh,Wd,K,b,Co,relu){const Y=new Float32Array(Co*Hh*Wd);for(let o=0;o<Co;o++)for(let y=0;y<Hh;y++)for(let x=0;x<Wd;x++){let s=b[o];for(let c=0;c<C;c++)for(let dy=-1;dy<=1;dy++){const yy=y+dy;if(yy<0||yy>=Hh)continue;for(let dx=-1;dx<=1;dx++){const xx=x+dx;if(xx<0||xx>=Wd)continue;s+=X[(c*Hh+yy)*Wd+xx]*K[(((dy+1)*3+dx+1)*C+c)*Co+o];}}Y[(o*Hh+y)*Wd+x]=relu?Math.max(0,s):s;}return Y;}
function pool(X,C,Hh,Wd){const h=Hh>>1,w2=Wd>>1,Y=new Float32Array(C*h*w2);for(let c=0;c<C;c++)for(let y=0;y<h;y++)for(let x=0;x<w2;x++){let m=-1e9;for(let a=0;a<2;a++)for(let b=0;b<2;b++)m=Math.max(m,X[(c*Hh+2*y+a)*Wd+2*x+b]);Y[(c*h+y)*w2+x]=m;}return Y;}
function dense(x,Wt,b,relu){const n=b.length,y=new Float32Array(n);for(let j=0;j<n;j++){let s=b[j];for(let i=0;i<x.length;i++)s+=x[i]*Wt[i*n+j];y[j]=relu?Math.max(0,s):s;}return y;}
function reseauF(P){const f=a=>Float32Array.from(a.flat(9));const K1=f(P.K1),K2=f(P.K2),K3=f(P.K3),D1=f(P.D1),D2=f(P.D2),c1=P.K1[0][0][0].length,c2=P.K2[0][0][0].length,c3=P.K3[0][0][0].length;
  return(X,t,vent)=>{let a=conv(X,NC,PF,PF,K1,P.b1,c1,true);a=conv(a,c1,PF,PF,K2,P.b2,c2,true);a=pool(a,c2,PF,PF);const h=PF>>1;a=conv(a,c2,h,h,K3,P.b3,c3,true);
    // ordre des cases comme en JAX (lignes, colonnes, couches)
    const fl=new Float32Array(c3*h*h);for(let c=0;c<c3;c++)for(let i=0;i<h*h;i++)fl[i*c3+c]=a[c*h*h+i];
    const z=t.map((v,i)=>(Math.log1p(Math.max(0,v))-P.mu[i])/P.sg[i]),ve=Array.from({length:8},(_,k)=>k===vent?1:0);
    const u=dense(Float32Array.from([...fl,...z,...ve]),D1,P.d1,true);return dense(u,D2,P.d2,false)[0]*P.ys+P.ym;};}
module.exports.fenetre=fenetre;module.exports.reseauF=reseauF;module.exports.FEN={RF,PF,NC};
