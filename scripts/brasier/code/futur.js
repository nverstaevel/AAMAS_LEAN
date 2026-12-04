// Prévoir : tirer quelques futurs du feu (mêmes règles que le jeu) avec les actes annoncés par les camions, et compter les pertes.
'use strict';const M=require('./monde'),{FLAM,FUEL,VAL,COUT,VENT,PAS}=M;
const NU=1<<20,U=new Float32Array(NU);{let a=12345;for(let i=0;i<NU;i++){a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;U[i]=((t^t>>>14)>>>0)/4294967296;}}
class Carte{ // tout ce qui se déduit de la carte, connue de tous
  constructor(w){const{H,W,N,ter,alt,c}=this.w=w;this.N=N;this.W=W;this.H=H;this.nb=new Int16Array(N*8).fill(-1);this.n4=new Int16Array(N*5).fill(-1);
    for(let i=0;i<N;i++){const y=i/W|0,x=i%W;VENT.forEach(([dy,dx],d)=>{const Y=y+dy,X=x+dx;if(Y>=0&&X>=0&&Y<H&&X<W&&FLAM[ter[Y*W+X]]>0)this.nb[i*8+d]=Y*W+X;});PAS.forEach(([dy,dx],d)=>{const Y=y+dy,X=x+dx;if(Y>=0&&X>=0&&Y<H&&X<W)this.n4[i*5+d]=Y*W+X;});}
    this.cout=Int16Array.from(ter,t=>COUT[t]);this.hd=require('./scripted').distMaison(w).map(v=>Math.min(v,16));this.dist=new Map();this.eau=this.champ([...Array(N).keys()].filter(i=>w.recharge[i]&&COUT[ter[i]]>0));this.taux=VENT.map(()=>null);this.danger_=VENT.map(()=>null);}
  // coût de trajet d'un camion, de chaque case jusqu'au but (feu ignoré)
  champ(buts){const d=new Int16Array(this.N).fill(9999),Q=[];for(const b of buts){d[b]=0;(Q[0]=Q[0]||[]).push(b);}for(let k=0;k<Q.length;k++){if(!Q[k])continue;for(const i of Q[k]){if(d[i]!==k)continue;const e=k+this.cout[i];if(!this.cout[i])continue;for(let z=1;z<5;z++){const j=this.n4[i*5+z];if(j>=0&&this.cout[j]&&e<d[j]){d[j]=e;(Q[e]=Q[e]||[]).push(j);}}}}return d;}
  vers(b){let d=this.dist.get(b);if(!d){const L=[];for(let z=0;z<5;z++){const j=this.n4[b*5+z];if(j>=0&&this.cout[j])L.push(j);}this.dist.set(b,d=this.champ(L));}return d;} // jusqu'à portée de jet de b
  sur(b){let d=this.dist.get(-1-b);if(!d)this.dist.set(-1-b,d=this.champ([b]));return d;}
  T(v){if(this.taux[v])return this.taux[v];const{w,N,nb}=this,R=new Float32Array(N*8),V=VENT[v],nv=Math.hypot(...V);for(let i=0;i<N;i++)for(let d=0;d<8;d++){const j=nb[i*8+d];if(j<0)continue;const[dy,dx]=VENT[d],n=Math.hypot(dy,dx),al=(dy*V[0]+dx*V[1])/n/nv,pe=Math.max(-.3,Math.min(.3,w.alt[j]-w.alt[i]));R[i*8+d]=w.c.prop/3*Math.exp(w.force*al+w.c.pente*pe)/n*FLAM[w.ter[j]];}
    const sa=new Int16Array(N).fill(-1),ps=new Float32Array(N),dy=V[0]*w.c.dSaut,dx=V[1]*w.c.dSaut;for(let i=0;i<N;i++){const Y=(i/this.W|0)+dy,X=i%this.W+dx;if(Y>=0&&X>=0&&Y<this.H&&X<this.W){const j=Y*this.W+X;if(FLAM[w.ter[j]]>0){sa[i]=j;ps[i]=w.c.saut*w.force/w.c.ventMax*FLAM[w.ter[j]];}}}return this.taux[v]={R,sa,ps};}
  // danger d'une case : ce qu'un feu pris ici coûterait, elle et celles qu'il gagnerait (amorti)
  danger(v){if(this.danger_[v])return this.danger_[v];const{w,N,nb}=this,{R}=this.T(v);let D=Float64Array.from(w.ter,t=>VAL[t]);for(let k=0;k<25;k++){const E=new Float64Array(N);for(let i=0;i<N;i++){const t=w.ter[i];if(!FLAM[t])continue;let s=VAL[t];const du=FUEL[t]+2;for(let d=0;d<8;d++){const j=nb[i*8+d];if(j>=0)s+=.35*(1-Math.exp(-R[i*8+d]*2.5*du))*D[j];}E[i]=s;}D=E;}return this.danger_[v]=D;}
}
class Futur{
  constructor(C,o){this.C=C;this.o=o;const N=C.N;this.feu=new Uint8Array(N);this.fuel=new Float32Array(N);this.mou=new Int16Array(N);this.L=new Int32Array(N);this.surv=new Float32Array(N);this.q=new Int32Array(N);this.vu=new Uint8Array(N);}
  // P : plans des camions. Rend les pertes moyennes prévues.
  prevoit(E,ca,P,S,H,vent,ann=null,note=null){H=Math.min(H,this.C.w.c.T-this.C.w.t);this.ann=ann;this.note=note;let s=0;const d=this.det=new Float64Array(S);for(let k=0;k<S;k++)s+=d[k]=this.un(E[k%E.length],ca,P,k,H,vent);this.n=(this.n||0)+S;return s/S;}
  un(E,ca,P,k,H,vent){const{C,o,feu,fuel,mou,L,surv,q}=this,{nb,N}=C,w=C.w,ter=w.ter,{R,sa,ps}=C.T(vent),D=C.danger(vent);feu.set(E.feu);fuel.set(E.fuel);for(let i=0;i<N;i++)mou[i]=E.mou?E.mou[i]:w.mouille[i];let n=0;for(let i=0;i<N;i++)if(feu[i])L[n++]=i;const A=ca.map((a,j)=>({p:a.y*C.W+a.x,eau:a.eau,cap:a.cap,cd:a.cd,k:P[j]?P[j].k:0,c:P[j]?P[j].c:-1,a:P[j]?P[j].a:0,fini:false}));this.A=A;this.n_=n;let per=0;
    for(let t=0;t<H;t++){this.t=t;let off=(Math.imul(k+1,7919*31)+Math.imul(t,2*N))&(NU-1);
      if(this.ann)for(const u of this.ann){const l=u[k%u.length].get(t);if(l===undefined)continue;let z=l;if(!feu[z]){const y=l/C.W|0,x=l%C.W;let bd=(o.rho||1)+1;for(let i=0;i<n;i++){const j=L[i];if(!feu[j])continue;const e=Math.max(Math.abs((j/C.W|0)-y),Math.abs(j%C.W-x));if(e<bd){bd=e;z=j;}}}if(feu[z])feu[z]=feu[z]>2?feu[z]-2:0;mou[z]=15+t;}
      for(const a of A){const x=this.acte(a,t,D);if(this.note&&x>=5&&a.eau>0&&C.n4[a.p*5+x-5]>=0)this.note[k].set(t,C.n4[a.p*5+x-5]);if(x>=5){const z=C.n4[a.p*5+x-5];if(z>=0&&a.eau>0){if(feu[z])feu[z]=feu[z]>2?feu[z]-2:0;mou[z]=15+t;a.eau--;}if(a.cd)a.cd--;}else if(x>0&&!a.cd){const z=C.n4[a.p*5+x];if(z>=0&&C.cout[z]&&!feu[z]){a.p=z;a.cd=C.cout[z]-1;}}else if(a.cd)a.cd--;if(w.recharge[a.p])a.eau=a.cap;}
      let m=0,nq=0;for(let z=0;z<n;z++){const i=L[z];if(feu[i])L[m++]=i;}n=m;if(!n)break;
      for(let z=0;z<n;z++){const i=L[z],I=feu[i],b=i*8;for(let d=0;d<8;d++){const j=nb[b+d];if(j<0||feu[j]||fuel[j]<=0||mou[j]>t)continue;if(surv[j]===0){surv[j]=1;q[nq++]=j;}surv[j]*=1-Math.min(.99,R[b+d]*I);}if(I===3){const j=sa[i];if(j>=0&&!feu[j]&&fuel[j]>0&&mou[j]<=t){if(surv[j]===0){surv[j]=1;q[nq++]=j;}surv[j]*=1-ps[i];}}}
      m=0;for(let z=0;z<n;z++){const i=L[z],I=feu[i],f=fuel[i],g=Math.max(0,f-I/3),T=ter[i];per+=VAL[T]*(f-g)/FUEL[T];fuel[i]=g;if(g<=1e-6){feu[i]=0;continue;}if(I<3&&U[(off+N+i)&(NU-1)]<.35)feu[i]=I+1;L[m++]=i;}
      for(let z=0;z<nq;z++){const j=q[z];if(U[(off+j)&(NU-1)]<1-surv[j]){feu[j]=1;L[m++]=j;}surv[j]=0;}n=m;this.n_=n;}
    for(let z=0;z<n;z++){const i=L[z];per+=o.queue*D[i]*fuel[i]/FUEL[ter[i]];}return per;}
  // acte d'un camion d'après son plan. k : 0 au mieux, 1 éteindre c, 2 garder près de c, 3 remplir, 4 acte a puis au mieux
  acte(a,t,D){const{C,feu,o}=this,n4=C.n4,p=a.p;if(a.k===4){a.k=0;return a.a;}
    if(a.eau>0){let b=-1,bv=0;for(let z=0;z<5;z++){const j=n4[p*5+z];if(j>=0&&feu[j]){const v=o.hd?100+feu[j]*10-C.hd[j]:D[j]*(feu[j]<=2?1:.6);if(v>bv){bv=v;b=z;}}}if(b>=0&&!(a.k===2&&a.presse))return 5+b;}
    if(a.k===3&&a.eau===a.cap)a.k=0;
    if(a.cd)return 0;
    let d;if(a.eau===0||a.k===3)d=C.eau;else if(a.k===2)d=C.sur(a.c);else{if(a.k===1&&!feu[a.c]){a.k=0;a.c=-1;}if(a.k===0&&(a.c<0||!feu[a.c]||(t&3)===0))a.c=this.cible(a,D);if(a.c<0)return 0;d=C.vers(a.c);}
    if(d[p]===0||d[p]>=9999)return 0;let b=0,bv=1e9;for(let z=1;z<5;z++){const j=n4[p*5+z];if(j<0||!C.cout[j]||feu[j])continue;const v=d[j]+C.cout[j];if(v<bv){bv=v;b=z;}}return bv<=d[p]+6?b:0;}
  cible(a,D){const{C,L,feu,A}=this,o=this.o;let b=-1,bv=-1e9;for(let z=0;z<this.n_;z++){const i=L[z];if(!feu[i])continue;const y=i/C.W|0,x=i%C.W,d=Math.abs(y-(a.p/C.W|0))+Math.abs(x-a.p%C.W);let v=(o.hd?-o.hd*C.hd[i]:0)+o.lnD*Math.log(D[i]+.01)-d*2;for(const u of A)if(u!==a&&u.c>=0&&u.k<2){const dd=Math.abs(y-(u.c/C.W|0))+Math.abs(x-u.c%C.W);if(dd<3)v-=o.ecart*(3-dd);}if(v>bv){bv=v;b=i;}}return b;}
}
module.exports={Carte,Futur};
