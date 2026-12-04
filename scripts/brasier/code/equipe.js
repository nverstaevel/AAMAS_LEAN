// Deux rôles, une seule boucle : percevoir, recevoir, évaluer ses criticités (en perte attendue), choisir l'acte qui les baisse, annoncer.
// obs    : ce que les agents se disent de ce qu'ils voient. 'tout' ; 'feux' (seulement les cases qui brûlent, les cases critiques) ; 'jeu' (canal officiel : les camions seuls reçoivent ce que voit l'équipe) ; 'rien'
// autres : ce qu'un agent sait de ce que feront les autres. 'plans' (rôle, position, eau, plan de chacun) ; 'effets' (annonces anonymes : telle case arrosée au tour t, telle zone vue) ; 'rien'
'use strict';const M=require('./monde'),{Carte,Futur}=require('./futur'),{Croyance}=require('./croyance'),{dirige}=require('./scripted');const{scripted}=require('./scripted');const{FLAM,COUT}=M,f=Math.fround;
const OPT={S:48,P:48,essais:10,H:400,queue:0,hd:4,lnD:0,ecart:5,K:8,G:4,marge:.02,seuil:.4,tau:4,garde:1.2,retour:6,doute:0,obs:'tout',autres:'plans',Ha:120,rho:4,prevoit:true,drones:'crit'};
function equipe(w,o={}){o={...OPT,...o};const C=new Carte(w),F=new Futur(C,o),{W,H,N}=w,nh=f(f(w.c.cStat)+f(w.c.elan*f(w.c.cVol)));let vent=w.vent;const ref=o.drones==='ref'?scripted(w):null;
  const nD=w.dr.length,ag=[...w.dr.map((_,i)=>({drone:true,i,but:-1,arr:0,re:false})),...w.ca.map((_,i)=>({drone:false,i,plan:{k:0,c:-1,a:0},ann:null,doutes:[]}))];
  const perso=(a)=>{const m=new Uint8Array(N),d=a.drone?w.dr[a.i]:w.ca[a.i];if(!a.drone||d.ok)w.autour(d.y*W+d.x,a.drone?w.c.vueD:w.c.vueF,j=>m[j]=2);return m;};
  function masques(){const own=ag.map(perso);return own.map((m,q)=>{if(o.obs==='rien'||(o.obs==='jeu'&&ag[q].drone))return m;const r=m.slice();own.forEach((u,z)=>{if(z!==q)for(let i=0;i<N;i++)if(u[i]){if(o.obs==='tout')r[i]=2;else if(o.obs==='jeu'){if(!r[i])r[i]=1;}else if(w.feu[i]&&!r[i])r[i]=1;}});return r;});}
  // jets connus : le sien, ceux qu'on annonce, sinon aucun (l'humidité se voit sur les cases vues)
  const jets=a=>w.ca.filter((c,j)=>c.jet>=0&&(o.autres!=='rien'||(!a.drone&&a.i===j))).map(c=>c.jet);
  const etats=B=>B.P.slice(0,o.S).map(p=>({feu:p.feu,fuel:p.fuel,mou:B.mou}));
  // ce que je suppose des autres : [camions simulés, leurs plans, annonces d'effets]
  function autres(a){const T=ag.filter(b=>!b.drone);if(o.autres==='plans')return[T.filter(b=>b!==a).map(b=>w.ca[b.i]),T.filter(b=>b!==a).map(b=>b.plan),null];if(o.autres==='effets')return[[],[],T.filter(b=>b!==a&&b.ann).map(b=>b.ann)];return[[],[],null];}
  function cov(a,E,L,U){const S=E.length,m=L.reduce((x,y)=>x+y,0)/S;for(let i=0;i<N;i++){if(a.vu[i])continue;let p=0,c=0;for(let k=0;k<S;k++)if(E[k].feu[i]){p++;c+=L[k]-m;}if(p)U[i]+=Math.abs(c)/S;}}
  const I=new Float64Array((H+1)*(W+1));
  function drone(a){const d=w.dr[a.i],r=w.c.vueD;if(!d.ok){a.but=-1;return 0;}const by=w.base/W|0,bx=w.base%W,trip=Math.abs(d.y-by)+Math.abs(d.x-bx),need=f(f(f(trip/w.c.elan)+2)*nh)+o.retour,ab=d.y*W+d.x===w.base;a.re=(a.re||d.e<need)&&!(ab&&d.e>=.95*d.cap);if(a.re){a.but=-1;return ab?0:dirige([d.y,d.x],[by,bx],w.c.elan);}
    const E=etats(a.B),[ca,P,ann]=autres(a);F.prevoit(E,ca,P,o.S,o.H,w.vent,ann);const U=new Float64Array(N);cov(a,E,F.det,U); // criticité du drone : de combien la perte prévue dépend d'une case qu'il ne connaît pas
    if(o.doute)for(const b of ag)if(b!==a&&b.doutes)for(const[i,v]of b.doutes)if(!a.vu[i])U[i]+=o.doute*v;
    if(o.autres!=='rien')for(const b of ag)if(b!==a&&b.drone&&b.but>=0)w.autour(b.but,r,j=>U[j]=0); // zones annoncées comme bientôt vues
    for(let y=0;y<H;y++)for(let x=0;x<W;x++)I[(y+1)*(W+1)+x+1]=U[y*W+x]+I[y*(W+1)+x+1]+I[(y+1)*(W+1)+x]-I[y*(W+1)+x];
    let b=-1,bv=1e-9;a.crit=0;for(let y=0;y<H;y++)for(let x=0;x<W;x++){const y0=Math.max(0,y-r),y1=Math.min(H,y+r+1),x0=Math.max(0,x-r),x1=Math.min(W,x+r+1),s=I[y1*(W+1)+x1]-I[y0*(W+1)+x1]-I[y1*(W+1)+x0]+I[y0*(W+1)+x0];if(s<=0)continue;let v=s/(Math.ceil((Math.abs(y-d.y)+Math.abs(x-d.x))/w.c.elan)+o.tau);if(y*W+x===a.but)v*=o.garde;if(v>bv){bv=v;b=y*W+x;a.crit=s;}}
    a.but=b;return b<0?0:dirige([d.y,d.x],[b/W|0,b%W],w.c.elan);}
  function valeur(a,X,E){const S=E.length,L=[],m=(x,g)=>{let s=0;for(let k=0;k<S;k++)if(g(k))s+=x[k];return s;},best=g=>{let b=0,bv=1e18;X.forEach((x,q)=>{const s=m(x,g);if(s<bv){bv=s;b=q;}});return X[b];},g=[best(k=>k%2===0),best(k=>k%2===1)];
    for(let i=0;i<N;i++){if(a.vu[i])continue;let n=0;for(let k=0;k<S;k++)n+=E[k].feu[i]>0;if(n<3||n>S-3)continue;let s=0;for(const e of[true,false])for(const h of[0,1]){const x=best(k=>k%2===h&&E[k].feu[i]>0===e),T=k=>k%2!==h&&E[k].feu[i]>0===e;s+=m(g[h],T)-m(x,T);}if(s>0)L.push([i,s/S]);}return L;}
  function camion(a){const c=w.ca[a.i],B=a.B,E=etats(B),p=c.y*W+c.x,D=C.danger(w.vent),carte=new Uint8Array(N),pr=B.proba(false),pd=B.proba(true);for(let i=0;i<N;i++)carte[i]=a.vu[i]?w.feu[i]:pd[i]>=o.seuil?2:0;
    const feux=[];for(let i=0;i<N;i++)if(carte[i])feux.push(i);if(!feux.length){let b=-1,v=0;for(let i=0;i<N;i++)if(!a.vu[i]&&pr[i]>v){v=pr[i];b=i;}if(b>=0){carte[b]=2;feux.push(b);}}
    const[ca,P,ann]=autres(a),tous=[c,...ca];if(!o.prevoit||a.plan.k===4||(a.plan.k===1&&!carte[a.plan.c]))a.plan={k:0,c:-1,a:0};
    const X=[],ev=pl=>{const u=F.prevoit(E,tous,[pl,...P],o.S,o.H,w.vent,ann);if(o.doute)X.push(F.det);return u;};let v=ev(a.plan);const L=[];if(o.prevoit){L.push({k:0,c:-1,a:0});
    const ajoute=(T,g,k,kmax,ray)=>{const s=T.map(i=>[g(i),i]).sort((x,y)=>y[0]-x[0]),q=[];for(const[,i]of s){if(q.length>=kmax)break;if(q.some(j=>Math.abs((i/W|0)-(j/W|0))+Math.abs(i%W-j%W)<ray))continue;q.push(i);L.push({k,c:i,a:0});}};
    ajoute(feux,i=>6*Math.log(D[i]+.01)-C.vers(i)[p],1,o.K,2);const R=new Set();for(const i of feux)w.autour(i,4,j=>{if(w.ter[j]===M.MAISON&&!(a.vu[j]===2&&w.brule[j]))w.autour(j,1,q=>{if(COUT[w.ter[q]]&&!carte[q])R.add(q);});});ajoute([...R],i=>{let s=0;for(let z=0;z<5;z++){const j=C.n4[i*5+z];if(j>=0&&w.ter[j]===M.MAISON)s+=3;}return s-C.sur(i)[p]*.5;},2,o.G,3);
    if(c.eau<c.cap)L.push({k:3,c:-1,a:0});if(c.eau>0)for(let z=0;z<5;z++){const q=C.n4[p*5+z];if(q>=0&&FLAM[w.ter[q]]>0&&!w.brule[q]&&(w.feu[q]||w.mouille[q]<5))L.push({k:4,c:-1,a:5+z});}
    }let bv=v-o.marge*Math.max(1,v*.1);for(const x of L){const u=ev(x);if(u<bv){bv=u;a.plan=x;}}a.perte=a.crit=bv;
    if(o.doute)a.doutes=valeur(a,X,E);
    if(o.autres==='effets'){const n=E.map(()=>new Map());F.prevoit(E,tous,[a.plan,...P],o.S,o.H,w.vent,ann,n);a.ann=n.map(m=>{const r=new Map();for(const[t,z]of m)if(t<o.Ha)r.set(t,z);return r;});}
    const x={p,eau:c.eau,cap:c.cap,cd:c.cd,...a.plan};F.feu.set(carte);let n=0;for(const i of feux)F.L[n++]=i;F.n_=n;F.A=[x,...(o.autres==='plans'?P.map(q=>({k:q.k,c:q.c})):[])];const r=F.acte(x,0,D);if(r>=5){const z=C.n4[p*5+r-5];if(z<0||(!w.feu[z]&&a.plan.k!==4))return 0;}return r;}
  const Pol=()=>{const m=masques();ag.forEach((a,q)=>{a.vu=m[q];if(!a.B)a.B=new Croyance(w,C,{...o,graine:q+1},m[q]);else a.B.avance(vent,m[q],jets(a));if(a.ann)a.ann=a.ann.map(l=>{const r=new Map();for(const[t,z]of l)if(t>0)r.set(t-1,z);return r;});});vent=w.vent;
    const da=[],fa=[];for(const a of ag)if(!a.drone)fa[a.i]=camion(a);for(const a of ag)if(a.drone)da[a.i]=o.sansDrones?0:drone(a);if(ref){const r=ref()[0];for(const a of ag)if(a.drone)da[a.i]=r[a.i];}return[da,fa];};Pol.ag=ag;return Pol;}
module.exports={equipe,OPT};
