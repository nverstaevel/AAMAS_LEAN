// Gridcraft (github.com/julien6/Gridcraft, MIT) porté en JavaScript. Vérifié contre l'original par verifie.py + verifie.js.
'use strict';
const ACTIONS=['stay','move_n','move_s','move_w','move_e','harvest','pickup','attack','eat','craft_plank','craft_stick','craft_wood_sword','craft_stone_sword','craft_wood_pickaxe','craft_stone_pickaxe','drop_n','drop_s','drop_w','drop_e'];
const BOIS=0,PLANCHE=1,BATON=2,PIERRE=3,EPEE_B=4,EPEE_P=5,PIOCHE_B=6,PIOCHE_P=7,POMME=8,HERBE=0,EAU=1,ARBRE=1,ROC=2;
const DX=[0,0,-1,1],DY=[-1,1,0,0]; // n s w e
const DEF={W:64,H:64,n:2,arbres:.08,rocs:.06,eau:.06,pv:20,faim:20,regen:5,decl:5,cMove:5,cHarv:3,cAtt:3,grace:50,rate:25,maxMobs:3,dm:2,mhp:10,rayon:6,pm:.8,vue:7,T:500,pDrop:.2,pPomme:.5};
const JAL=[0,1,2,4,8,16,32,64,128],REC={9:[[[0,1]],1,2,3,.04],10:[[[1,2]],2,4,4,.08],11:[[[2,1],[1,1]],4,1,5,.16],12:[[[2,1],[3,1]],5,1,7,.64],13:[[[2,1],[1,1]],6,1,5,.16],14:[[[2,1],[3,1]],7,1,7,.64]};
function mulberry(s){let a=s>>>0;return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
class Alea{constructor(s){this.f=mulberry(s*7919+13);}random(){return this.f();}integers(n){return this.f()*n|0;}perm4(){const L=[0,1,2,3];for(let i=3;i>0;i--){const j=this.f()*(i+1)|0;[L[i],L[j]]=[L[j],L[i]];}return L;}}
class Monde{
  constructor(cfg,seed,rng,init){const c=this.c={...DEF,...cfg};this.W=c.W;this.H=c.H;this.r=rng||new Alea(seed);this.t=0;this.mobs=[];this.items=[];this.agents=[];this.equipe=new Set();this.attente=new Set();this.nm=0;const N=c.W*c.H;this.ter=new Uint8Array(N);this.blo=new Uint8Array(N);
    if(init){this.ter.set(init.ter);this.blo.set(init.blo);for(const[x,y]of init.pos)this.ajoute(x,y);}else{this.genere();for(let i=0;i<c.n;i++){const[x,y]=this.ouverte();this.ajoute(x,y);}}}
  ajoute(x,y){this.agents.push({i:this.agents.length,x,y,hp:this.c.pv,faim:this.c.faim,inv:new Int16Array(9),ordre:[],eq:-1,vis:new Set([y*this.W+x]),km:0,kh:0,ka:0,last:-1,niv:0,cpt:{},vivant:true});}
  genere(){const{c,W,H,r}=this,cible=Math.floor(c.eau*W*H);let k=0;while(k<cible){const sx=r.integers(W),sy=r.integers(H);if(this.ter[sy*W+sx])continue;const L=4+r.integers(8),lac=[[sx,sy]];this.ter[sy*W+sx]=EAU;k++;let e=0;while(lac.length<L&&e<L*10){e++;const[bx,by]=lac[r.integers(lac.length)],d=r.integers(4),x=bx+[1,-1,0,0][d],y=by+[0,0,1,-1][d];if(x>=0&&y>=0&&x<W&&y<H&&!this.ter[y*W+x]){this.ter[y*W+x]=EAU;lac.push([x,y]);k++;if(k>=cible)break;}}}
    for(let i=0;i<W*H;i++){if(r.random()<c.arbres)this.blo[i]=ARBRE;}for(let i=0;i<W*H;i++){if(r.random()<c.rocs)this.blo[i]=ROC;if(this.ter[i]===EAU)this.blo[i]=0;}}
  ouverte(){for(let i=0;i<1000;i++){const x=this.r.integers(this.W),y=this.r.integers(this.H);if(this.libre(x,y)&&!this.agentEn(x,y)&&!this.mobEn(x,y))return[x,y];}throw Error('pas de place');}
  libre(x,y){return x>=0&&y>=0&&x<this.W&&y<this.H&&this.ter[y*this.W+x]!==EAU&&!this.blo[y*this.W+x];}
  agentEn(x,y){for(const a of this.agents)if(a.vivant&&a.x===x&&a.y===y)return a;return null;}
  mobEn(x,y){for(const m of this.mobs)if(m.vivant&&m.x===x&&m.y===y)return m;return null;}
  plusProche(m){let b=null,bd=1e9;for(const a of this.agents)if(a.vivant){const d=Math.abs(a.x-m.x)+Math.abs(a.y-m.y);if(d<bd){bd=d;b=a;}}return b;}
  apparait(){if(this.mobs.length>=this.c.maxMobs)return;for(let i=0;i<200;i++){const x=this.r.integers(this.W),y=this.r.integers(this.H);if(!this.libre(x,y)||this.agentEn(x,y)||this.mobEn(x,y))continue;const a=this.plusProche({x,y});if(a&&Math.abs(a.x-x)+Math.abs(a.y-y)<this.c.rayon)continue;this.mobs.push({id:++this.nm,x,y,hp:this.c.mhp,vivant:true});return;}}
  gain(a,k,v){const n=a.cpt[k]||0;if(n>=10)return;a.cpt[k]=n+1;this.R[a.i]+=v;}
  niveau(a,l){if(l>a.niv)a.niv=l;this.attente.add(l);}
  ajItem(a,it,n){if(!a.ordre.includes(it))a.ordre.push(it);a.inv[it]+=n;if(it>=4&&it<=7)a.eq=it;}
  coute(a,k,n){if(++a[k]>=n){a.faim=Math.max(0,a.faim-1);a[k]=0;}}
  agit(a,ac){const{c,W,H}=this;
    if(ac>=1&&ac<=4){const x=a.x+DX[ac-1],y=a.y+DY[ac-1];if(this.libre(x,y)&&!this.agentEn(x,y)&&!this.mobEn(x,y)){a.x=x;a.y=y;if(!a.vis.has(y*W+x)){a.vis.add(y*W+x);this.gain(a,'exp',.01);this.niveau(a,1);}this.coute(a,'km',c.cMove);}}
    else if(ac===5){for(const[dx,dy]of[[-1,0],[0,-1],[0,1],[1,0]]){const x=a.x+dx,y=a.y+dy;if(x<0||y<0||x>=W||y>=H)continue;const b=this.blo[y*W+x];
        if(b===ARBRE){this.blo[y*W+x]=0;this.ajItem(a,BOIS,1);this.gain(a,'bois',.02);this.niveau(a,2);if(this.r.random()<c.pPomme){this.ajItem(a,POMME,1);this.gain(a,'pomme',.02);}this.coute(a,'kh',c.cHarv);return;}
        if(b===ROC&&(a.eq===PIOCHE_B||a.eq===PIOCHE_P)){this.blo[y*W+x]=0;this.ajItem(a,PIERRE,1);this.gain(a,'roc',.32);this.niveau(a,6);this.coute(a,'kh',c.cHarv);return;}}}
    else if(ac===6){const L=this.items.filter(o=>Math.abs(o.x-a.x)+Math.abs(o.y-a.y)===1);for(const o of L){this.ajItem(a,o.it,o.n);this.gain(a,'ramasse',.02*o.n);this.niveau(a,o.it===PIERRE?6:2);}if(L.length)this.items=this.items.filter(o=>!L.includes(o));}
    else if(ac===7){if(a.eq!==EPEE_B&&a.eq!==EPEE_P)return;for(const m of this.mobs)if(m.vivant&&Math.abs(m.x-a.x)+Math.abs(m.y-a.y)===1){a.last=this.t;this.coute(a,'ka',c.cAtt);m.hp-=a.eq===EPEE_P?4:3;if(m.hp<=0){m.vivant=false;this.tues=(this.tues||0)+1;this.gain(a,'tue',1.28);this.niveau(a,8);if(this.r.random()<c.pDrop)this.items.push({it:POMME,n:1,x:m.x,y:m.y});}return;}}
    else if(ac===8){if(a.faim<c.faim&&a.inv[POMME]>0){a.inv[POMME]--;a.faim=Math.min(c.faim,a.faim+6);this.gain(a,'mange',.02);this.attente.add(2);}}
    else if(ac>=9&&ac<=14){const[inp,out,q,l,g]=REC[ac];for(const[it,n]of inp)if(a.inv[it]<n)return;for(const[it,n]of inp)a.inv[it]-=n;this.ajItem(a,out,q);this.gain(a,ac===9?'pl':ac===10?'ba':l===5?'ob':'op',g);this.niveau(a,l);}
    else if(ac>=15){const d=ac-15;let it=-1;if(a.eq>=0&&a.inv[a.eq]>0)it=a.eq;else for(const o of a.ordre)if(a.inv[o]>0){it=o;break;}if(it<0)return;const x=a.x+DX[d],y=a.y+DY[d];if(!this.libre(x,y)||this.agentEn(x,y)||this.mobEn(x,y))return;const o=this.items.find(o=>o.x===x&&o.y===y&&o.it===it);if(o)o.n++;else this.items.push({it,n:1,x,y});if(--a.inv[it]<=0){a.inv[it]=0;a.ordre=a.ordre.filter(z=>z!==it);if(a.eq===it)a.eq=-1;}}}
  pasMob(m,T){const rad=this.c.rayon,vu=new Set([m.y*this.W+m.x]),q=[[m.x,m.y,-1,-1,0]];let best=null,bd=Math.abs(T.x-m.x)+Math.abs(T.y-m.y);for(let h=0;h<q.length;h++){const[x,y,fx,fy,d]=q[h],D=Math.abs(T.x-x)+Math.abs(T.y-y);if(fx>=0&&D<bd){bd=D;best=[fx,fy];if(D===1)return best;}if(d>=rad)continue;for(const[dx,dy]of[[1,0],[-1,0],[0,1],[0,-1]]){const X=x+dx,Y=y+dy,k=Y*this.W+X;if(X<0||Y<0||X>=this.W||vu.has(k)||!this.peutMob(X,Y))continue;vu.add(k);q.push([X,Y,fx>=0?fx:X,fx>=0?fy:Y,d+1]);}}return best;}
  peutMob(x,y){return this.libre(x,y)&&!this.mobEn(x,y)&&!this.agentEn(x,y);}
  hasardMob(m){for(const i of this.r.perm4()){const x=m.x+[1,-1,0,0][i],y=m.y+[0,0,1,-1][i];if(this.peutMob(x,y)){m.x=x;m.y=y;return;}}}
  tour(act){const c=this.c;this.t++;this.R=this.agents.map(()=>0);const av=this.agents.map(a=>a.vivant);this.degats=this.degats||0;
    for(const a of this.agents)if(a.vivant)this.agit(a,act[a.i]);
    for(const m of this.mobs){if(!m.vivant)continue;if(this.r.random()>c.pm)continue;const T=this.plusProche(m);if(T&&Math.abs(T.x-m.x)+Math.abs(T.y-m.y)<=c.rayon){const p=this.pasMob(m,T);if(p){m.x=p[0];m.y=p[1];}else this.hasardMob(m);}else this.hasardMob(m);}
    for(const m of this.mobs)if(m.vivant)for(const a of this.agents)if(a.vivant&&Math.abs(a.x-m.x)+Math.abs(a.y-m.y)===1&&a.last!==this.t){a.hp-=c.dm;this.R[a.i]-=c.dm;this.degats+=c.dm;if(a.hp<=0)a.vivant=false;}
    if(this.t%c.regen===0)for(const a of this.agents)if(a.vivant&&a.faim===c.faim&&a.hp<c.pv)a.hp++;
    if(this.t%c.decl===0)for(const a of this.agents)if(a.vivant&&a.faim===0){const h=a.hp;a.hp=Math.max(1,h-1);this.R[a.i]-=h-a.hp;}
    this.mobs=this.mobs.filter(m=>m.vivant);
    for(const l of[...this.attente].sort((p,q)=>p-q))if(!this.equipe.has(l)){this.equipe.add(l);if(l===8)this.t8=this.t;for(const a of this.agents)this.R[a.i]+=JAL[l]/this.agents.length;}this.attente.clear();
    if(c.rate>0&&this.t>=c.grace&&(this.t-c.grace)%c.rate===0)this.apparait();
    this.agents.forEach((a,i)=>{if(av[i]&&!a.vivant)this.R[i]-=16;});this.ret=(this.ret||0)+this.R.reduce((s,x)=>s+x,0);this.fini=this.t>=c.T||!this.agents.some(a=>a.vivant);}
}
module.exports={Monde,Alea,ACTIONS,mulberry,DX,DY,BOIS,PLANCHE,BATON,PIERRE,EPEE_B,EPEE_P,PIOCHE_B,PIOCHE_P,POMME,EAU,ARBRE,ROC,DEF};
