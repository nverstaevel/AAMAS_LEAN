// BRASIER (github.com/julien6/BRASIER, MIT) porté en JavaScript. Vérifié contre l'original par exporte.py et verifie.js.
'use strict';
const A=require('./alea'),f=Math.fround;
const PLAINE=0,FORET=1,COLLINE=2,MONT=3,MAISON=4,BLE=5,IRR=6,TERRE=7,EAU=8,ROUTE=9,SABLE=10,BASE=11;
const FLAM=[.55,.85,.45,0,.6,.95,0,.04,0,0,0,0].map(f),FUEL=[3,10,5,0,8,2,0,1,0,0,0,0],VAL=[1,2,1.5,0,30,4,0,.1,0,0,0,0],COUT=[2,3,3,0,2,2,2,2,0,1,3,1];
const VENT=[[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1],[1,0],[1,1]],PAS=[[0,0],[-1,0],[1,0],[0,-1],[0,1]];
const REG={small:{H:16,W:16,D:2,F:2,T:150},default:{H:32,W:32,D:4,F:3,T:250},large:{H:48,W:48,D:6,F:4,T:400}};
const DEF={vueD:3,vueF:1,elan:2,energie:160,cStat:.4,cVol:.8,charge:40,eau:8,jet:2,prop:.2,crois:.35,ventMax:1.3,vire:.03,pente:3,saut:.03,dSaut:3,mouille:15,ttl:60};
class Monde{
  constructor(carte,cle,cfg={}){const c=this.c={...DEF,...REG[carte.reg||'default'],...cfg},N=this.N=c.H*c.W;this.H=c.H;this.W=c.W;this.ter=carte.ter;this.alt=carte.alt;this.base=carte.base;
    const[kv,ks]=A.divise(cle);this.vent=A.entier(kv,8);this.force=f(f(f(.2)+f(A.unif(ks)*f(f(1)-f(.2))))*f(c.ventMax));
    this.fuel=new Float32Array(N);this.feu=new Uint8Array(N);this.brule=new Uint8Array(N);this.mouille=new Uint8Array(N);this.alerte=new Int16Array(N).fill(-1);this.cru=new Uint8Array(N);this.age=new Int16Array(N).fill(999);this.vu=new Uint8Array(N);
    for(let i=0;i<N;i++)this.fuel[i]=FUEL[this.ter[i]];for(const i of carte.feux)if(FLAM[this.ter[i]]>0)this.feu[i]=2;
    this.recharge=new Uint8Array(N);for(let i=0;i<N;i++)if(this.ter[i]===EAU)this.autour(i,1,j=>this.recharge[j]=1);else if(this.ter[i]===BASE)this.recharge[i]=1;
    const by=this.base/c.W|0,bx=this.base%c.W;this.dr=Array.from({length:c.D},()=>({y:by,x:bx,e:f(c.energie),cap:f(c.energie),ok:true}));this.ca=Array.from({length:c.F},()=>({y:by,x:bx,eau:c.eau,cap:c.eau,cd:0,jet:-1}));
    this.t=0;this.deg=0;this.ret=0;this.st={eteints:0,alertes:0,resolues:0,chutes:0};this.fini=false;this.u1=new Float64Array(N);this.u2=new Float64Array(N);this.regarde();}
  autour(i,r,g){const{H,W}=this,y=i/W|0,x=i%W;for(let Y=Math.max(0,y-r);Y<=Math.min(H-1,y+r);Y++)for(let X=Math.max(0,x-r);X<=Math.min(W-1,x+r);X++)g(Y*W+X);}
  regarde(){this.vu.fill(this.c.omni?1:0);for(const d of this.dr)if(d.ok)this.autour(d.y*this.W+d.x,this.c.vueD,j=>this.vu[j]=1);for(const a of this.ca)this.autour(a.y*this.W+a.x,this.c.vueF,j=>this.vu[j]=1);for(let i=0;i<this.N;i++)if(this.vu[i]){this.cru[i]=this.feu[i];this.age[i]=0;}else this.age[i]=Math.min(999,this.age[i]+1);}
  // probabilités d'allumage au prochain tour, d'après l'intensité I
  allumage(I,p){const{H,W,c,alt,ter,vent,force}=this,v=VENT[vent],nv=Math.hypot(v[0],v[1]),v0=f(v[0]/nv),v1=f(v[1]/nv);const G=VENT.map(([dy,dx])=>{const n=Math.hypot(dy,dx),al=f(f(f(dy*v0)+f(dx*v1))/f(n));return{dy,dx,n:f(n),al:f(force*al)};});const s0=f(f(f(c.saut)*force)/f(c.ventMax)),sy=v[0]*c.dSaut,sx=v[1]*c.dSaut;
    for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i++){const fl=FLAM[ter[i]];p[i]=0;if(!fl)continue;let L=0,any=false;for(const g of G){const Y=y-g.dy,X=x-g.dx;if(Y<0||X<0||Y>=H||X>=W)continue;const s=I[Y*W+X];if(!s)continue;any=true;const pe=Math.max(-.3,Math.min(.3,alt[i]-alt[Y*W+X]));L+=Math.log1p(-Math.min(.99,Math.max(0,c.prop*(s/3)*Math.exp(g.al+c.pente*pe)/g.n*fl)));}
      let q=any?1-Math.exp(L):0;const Y=y-sy,X=x-sx;if(Y>=0&&X>=0&&Y<H&&X<W&&I[Y*W+X]===3)q=1-(1-q)*(1-s0*fl);p[i]=q;}return p;}
  tour(da,fa,cle){const{c,H,W,N,ter}=this,k=A.divise(cle,5);let chutes=0,nal=0,ete=0;const pose=new Set();
    this.dr.forEach((d,i)=>{const a=da[i];if(!d.ok)return;const n=a===9?0:a>=5?c.elan:a>=1?1:0,m=PAS[a===9?0:a>=5?a-4:a],Y=Math.max(0,Math.min(H-1,d.y+m[0]*n)),X=Math.max(0,Math.min(W-1,d.x+m[1]*n)),vol=Math.abs(Y-d.y)+Math.abs(X-d.x);d.y=Y;d.x=X;d.e=f(d.e-f(f(c.cStat)+f(f(c.cVol)*vol)));if(Y*W+X===this.base)d.e=Math.min(d.cap,f(d.e+c.charge));if(d.e<=0){d.ok=false;d.e=0;chutes++;}else if(a===9)pose.add(Y*W+X);});
    for(const i of pose){if(this.alerte[i]<0)nal++;this.alerte[i]=0;}
    const jet=new Map(),cam=this.ca.map((a,j)=>{const x=fa[j];let y2=a.y,x2=a.x,cd=Math.max(0,a.cd-1);if(x>=1&&x<=4&&a.cd===0){const Y=a.y+PAS[x][0],X=a.x+PAS[x][1];if(Y>=0&&X>=0&&Y<H&&X<W){const k2=Y*W+X,co=COUT[ter[k2]];if(co>0&&!this.feu[k2]){y2=Y;x2=X;cd=co-1;}}}
      let eau=a.eau,z=-1;if(x>=5&&eau>0){const Y=a.y+PAS[x-5][0],X=a.x+PAS[x-5][1];if(Y>=0&&X>=0&&Y<H&&X<W){z=Y*W+X;jet.set(z,(jet.get(z)||0)+c.jet);eau--;}}if(this.recharge[y2*W+x2])eau=a.cap;return{...a,y:y2,x:x2,cd,eau,jet:z};});this.ca=cam;
    for(const[i,v]of jet){if(this.feu[i]&&this.feu[i]<=v)ete++;this.feu[i]=Math.max(0,this.feu[i]-v);this.mouille[i]=c.mouille;}
    const p=this.allumage(this.feu,this.p||(this.p=new Float64Array(N)));let dd=0;A.unifs(k[0],N,this.u1);A.unifs(k[1],N,this.u2);const nf=new Uint8Array(N);
    for(let i=0;i<N;i++){const I=this.feu[i],F0=this.fuel[i];if(I){const F=this.fuel[i]=Math.max(0,f(F0-f(I/3)));let J=this.u2[i]<c.crois?Math.min(3,I+1):I;if(F<=0){J=0;this.brule[i]=1;}nf[i]=J;dd+=VAL[ter[i]]*(F0-F)/FUEL[ter[i]];}else if(p[i]>0&&F0>0&&!this.mouille[i]&&this.u1[i]<p[i])nf[i]=1;if(this.mouille[i])this.mouille[i]--;}
    this.feu=nf;if(A.unif(k[3])<f(c.vire))this.vent=(this.vent+A.entier(k[4],2)*2-1+8)%8;
    for(let i=0;i<N;i++)if(this.alerte[i]>=0){this.alerte[i]++;let cam=false,fe=false;this.autour(i,1,j=>{if(nf[j])fe=true;for(const a of this.ca)if(a.y*W+a.x===j)cam=true;});const r=cam&&!fe;if(r)this.st.resolues++;if(r||this.alerte[i]>c.ttl)this.alerte[i]=-1;}
    this.deg+=dd;const r=-.1*dd-5*chutes;this.ret+=r;this.st.eteints+=ete;this.st.alertes+=nal;this.st.chutes+=chutes;this.t++;this.regarde();this.fini=this.t>=c.T||!nf.some(v=>v);return r;}
  bilan(){let m=0,pm=0,br=0,nb=0;for(let i=0;i<this.N;i++){const F0=FUEL[this.ter[i]];if(!F0)continue;nb++;const q=1-this.fuel[i]/F0;if(q>0)br++;if(this.ter[i]===MAISON){m+=30*q;pm+=this.brule[i];}}return{ret:this.ret,deg:this.deg,dm:m,maisons:pm,brule:br/nb,t:this.t,...this.st};}
}
// Un épisode, avec les mêmes clés que rollout_final
function episode(carte,cle,politique,cfg,vue){const[k0,k1]=A.divise(cle),w=new Monde(carte,k0,cfg),P=politique(w),K=A.divise(k1,w.c.T);for(let t=0;t<w.c.T&&!w.fini;t++){const[ka,ks]=A.divise(K[t]);const[da,fa]=P(w,ka);if(vue)vue(w,da,fa,P);w.tour(da,fa,ks);}return w;}
const rien=w=>()=>[w.dr.map(()=>0),w.ca.map(()=>0)];
module.exports={Monde,episode,rien,FLAM,FUEL,VAL,COUT,VENT,PAS,REG,DEF,PLAINE,FORET,COLLINE,MONT,MAISON,BLE,IRR,TERRE,EAU,ROUTE,SABLE,BASE};
