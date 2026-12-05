// Un AMAS classique : aucune perte globale, aucun futur simulé. Chaque difficulté a sa criticité locale, chaque agent annonce
// la sienne, et un agent aide la plus critique, s'il la baisse plus qu'il n'élève celle qu'il quitte.
// Difficultés : un foyer (cases en feu voisines, vues ou crues), de criticité  c(f) = somme sur ses cases de exp(-distance aux maisons / 3), / (1 + camions qui y sont).
// Camion : sa criticité est celle du foyer qu'il combat. Il en change pour g si, même avec lui, g reste plus critique que f sans lui.
// Drone : sa criticité est celle de ce qu'il ignore, case par case  u(i) = probabilité de feu crue × exp(-distance aux maisons / 3),
//         plus une aide aux foyers combattus : leurs abords non vus valent une part de leur criticité.
// La perception est celle de l'AMAS « rôles connus » (vues partagées, mêmes croyances) : seule la décision change.
'use strict';const M=require('./monde'),{Carte,Futur}=require('./futur'),{Croyance}=require('./croyance'),{dirige}=require('./scripted'),{COUT}=M,f=Math.fround;
const OPT={vise:'maisons',cf:'maisons',du:'maisons',hm:3,P:48,essais:10,seuil:.4,hd:4,lnD:0,ecart:5,rho:4,tau:4,garde:1.2,retour:6,lien:2,marge:.2,dTau:20,aide:1,ray:2,obs:'tout',compte:1};
function classique(w,o={}){o={...OPT,...o};const C=new Carte(w),F=new Futur(C,o),{W,H,N}=w,nh=f(f(w.c.cStat)+f(w.c.elan*f(w.c.cVol)));let vent=w.vent;
  const ag=[...w.dr.map((_,i)=>({drone:true,i,but:-1,re:false})),...w.ca.map((_,i)=>({drone:false,i,f:null,cible:-1,plan:{k:0,c:-1},crit:0}))];
  const perso=a=>{const m=new Uint8Array(N),d=a.drone?w.dr[a.i]:w.ca[a.i];if(!a.drone||d.ok)w.autour(d.y*W+d.x,a.drone?w.c.vueD:w.c.vueF,j=>m[j]=2);return m;};
  function masques(){const own=ag.map(perso);if(o.obs==='rien')return own;return own.map((m,q)=>{const r=m.slice();own.forEach((u,z)=>{if(z!==q)for(let i=0;i<N;i++)if(u[i])r[i]=2;});return r;});}
  const jets=()=>w.ca.filter(c=>c.jet>=0).map(c=>c.jet);
  // les foyers d'un agent : composantes des cases en feu (vues, ou crues avec une probabilité d'au moins « seuil »), à « lien » cases près
  function foyers(a){const B=a.B,pd=B.proba(true),D=C.danger(w.vent),L=[];for(let i=0;i<N;i++)if(a.vu[i]?w.feu[i]:pd[i]>=o.seuil)L.push(i);
    const id=new Int32Array(N).fill(-1),R=[];for(const s of L){if(id[s]>=0)continue;const q=[s];id[s]=R.length;const g={cases:[],c:0,y:0,x:0};for(let k=0;k<q.length;k++){const i=q[k];g.cases.push(i);g.c=o.cf==='max'?Math.max(g.c,D[i]):g.c+(o.cf==='maisons'?Math.exp(-C.hd[i]/o.hm):D[i]);w.autour(i,o.lien,j=>{if(id[j]<0&&(a.vu[j]?w.feu[j]:pd[j]>=o.seuil)){id[j]=R.length;q.push(j);}});}
      for(const i of g.cases){g.y+=(i/W|0)/g.cases.length;g.x+=i%W/g.cases.length;}R.push(g);}return{R,id};}
  // combien d'autres camions annoncent ce foyer (leur cible est dans le foyer)
  const aides=(a,g,id,k)=>ag.filter(b=>!b.drone&&b!==a&&b.cible>=0&&id[b.cible]===k).length;
  const crit=(g,n)=>g.c/(1+(o.compte?n:0));
  function camion(a){const c=w.ca[a.i],p=c.y*W+c.x,D=C.danger(w.vent),{R,id}=foyers(a);a.R=R;
    let x={p,eau:c.eau,cap:c.cap,cd:c.cd,k:0,c:-1,a:0};
    if(!R.length){a.cible=-1;a.crit=0;if(c.eau<c.cap)x.k=3;}
    else{const n=R.map((g,k)=>aides(a,g,id,k)),loin=g=>1+Math.abs(g.y-c.y)+Math.abs(g.x-c.x),k0=a.cible>=0?id[a.cible]:-1;
      // foyer actuel f (s'il existe encore) : je reste, sauf si un autre g, même avec moi, resterait plus critique que f sans moi
      let k=k0;if(k0<0){let bv=-1;R.forEach((g,q)=>{const v=crit(g,n[q])/(1+loin(g)/o.dTau);if(v>bv){bv=v;k=q;}});}
      else{const reste=crit(R[k0],n[k0]);let bv=0;R.forEach((g,q)=>{if(q===k0)return;const v=crit(g,n[q]+1);if(v>(1+o.marge)*reste&&v/(1+loin(g)/o.dTau)>bv){bv=v/(1+loin(g)/o.dTau);k=q;}});}
      const g=R[k];a.crit=crit(g,n[k]+1);
      // dans le foyer : la case qui vaut le plus, près de moi, loin des cibles des autres
      let b=-1,bv=-1e9;for(const i of g.cases){let v=o.vise==='maisons'?-o.hd*C.hd[i]-2*(Math.abs((i/W|0)-c.y)+Math.abs(i%W-c.x)):6*Math.log(D[i]+.01)-C.vers(i)[p];for(const u of ag)if(u!==a&&!u.drone&&u.cible>=0){const d=Math.abs((i/W|0)-(u.cible/W|0))+Math.abs(i%W-u.cible%W);if(d<3)v-=o.ecart*(3-d);}if(v>bv){bv=v;b=i;}}
      a.cible=b;x.k=1;x.c=b;}
    if(x.k!==1)a.cible=-1;a.plan={k:x.k,c:x.c};
    const carte=new Uint8Array(N);let n=0;for(const g of R)for(const i of g.cases){carte[i]=a.vu[i]?w.feu[i]:2;F.L[n++]=i;}F.feu.set(carte);F.n_=n;F.A=[x];const r=F.acte(x,0,D);
    if(r>=5){const z=C.n4[p*5+r-5];if(z<0||!w.feu[z])return 0;}return r;}
  const I=new Float64Array((H+1)*(W+1));
  function drone(a){const d=w.dr[a.i],r=w.c.vueD;if(!d.ok){a.but=-1;return 0;}const by=w.base/W|0,bx=w.base%W,trip=Math.abs(d.y-by)+Math.abs(d.x-bx),need=f(f(f(trip/w.c.elan)+2)*nh)+o.retour,ab=d.y*W+d.x===w.base;a.re=(a.re||d.e<need)&&!(ab&&d.e>=.95*d.cap);if(a.re){a.but=-1;return ab?0:dirige([d.y,d.x],[by,bx],w.c.elan);}
    const D=C.danger(w.vent),pr=a.B.proba(false),U=new Float64Array(N);for(let i=0;i<N;i++)if(!a.vu[i])U[i]=pr[i]*(o.du==='maisons'?Math.exp(-C.hd[i]/o.hm):o.du==='p'?1:D[i]);
    // aider les foyers combattus : leurs abords non vus valent une part de la criticité annoncée par les camions
    if(o.aide)for(const b of ag)if(!b.drone&&b.cible>=0&&b.R){const g=b.R.find(g=>g.cases.includes(b.cible));if(!g)continue;const z=new Set();for(const i of g.cases)w.autour(i,o.ray,j=>{if(!a.vu[j])z.add(j);});for(const j of z)U[j]+=o.aide*b.crit/Math.max(1,z.size);}
    for(const b of ag)if(b!==a&&b.drone&&b.but>=0)w.autour(b.but,r,j=>U[j]=0); // zones annoncées comme bientôt vues
    for(let y=0;y<H;y++)for(let x=0;x<W;x++)I[(y+1)*(W+1)+x+1]=U[y*W+x]+I[y*(W+1)+x+1]+I[(y+1)*(W+1)+x]-I[y*(W+1)+x];
    let b=-1,bv=1e-9;a.crit=0;for(let y=0;y<H;y++)for(let x=0;x<W;x++){const y0=Math.max(0,y-r),y1=Math.min(H,y+r+1),x0=Math.max(0,x-r),x1=Math.min(W,x+r+1),s=I[y1*(W+1)+x1]-I[y0*(W+1)+x1]-I[y1*(W+1)+x0]+I[y0*(W+1)+x0];if(s<=0)continue;let v=s/(Math.ceil((Math.abs(y-d.y)+Math.abs(x-d.x))/w.c.elan)+o.tau);if(y*W+x===a.but)v*=o.garde;if(v>bv){bv=v;b=y*W+x;a.crit=s;}}
    a.but=b;return b<0?0:dirige([d.y,d.x],[b/W|0,b%W],w.c.elan);}
  const Pol=()=>{const m=masques();ag.forEach((a,q)=>{a.vu=m[q];if(!a.B)a.B=new Croyance(w,C,{...o,graine:q+1},m[q]);else a.B.avance(vent,m[q],jets());});vent=w.vent;
    const da=[],fa=[];for(const a of ag)if(!a.drone)fa[a.i]=camion(a);for(const a of ag)if(a.drone)da[a.i]=drone(a);return[da,fa];};Pol.ag=ag;return Pol;}
module.exports={classique,OPT};
