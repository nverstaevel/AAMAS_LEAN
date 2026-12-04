// Ce que l'équipe croit du feu : P mondes possibles, avancés avec les règles publiques du feu, corrigés par ce qui est vu.
// Croyance d'UN agent. Lit de w : carte, vent (donné à tous) et, pour les cases du masque vu, l'intensité (1) ou l'intensité, le brûlé et l'humidité (2).
// Les jets des autres ne sont connus que s'ils sont passés en paramètre.
'use strict';const M=require('./monde'),{FLAM,FUEL,MAISON}=M;
const DEPARTS={small:1,default:2,large:3}; // nombre de départs : configuration publique
function hasard(s){let a=s>>>0;return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
class Croyance{
  constructor(w,C,o,vu){this.w=w;this.vu=vu;this.touche=new Uint8Array(w.N);this.C=C;this.o=o;this.r=hasard(o.graine||1);const N=this.N=w.N,d=Math.min(9,Math.max(2,Math.min(w.H,w.W)/3|0)),by=w.base/w.W|0,bx=w.base%w.W;this.dep=[];for(let i=0;i<N;i++)if(FLAM[w.ter[i]]>.3&&w.ter[i]!==MAISON&&Math.max(Math.abs((i/w.W|0)-by),Math.abs(i%w.W-bx))>=d)this.dep.push(i);
    this.K=DEPARTS[w.H===16?'small':w.H===48?'large':'default'];this.f0=Float32Array.from(w.ter,t=>FUEL[t]);this.vents=[];this.mou=new Int16Array(N);this.surv=new Float32Array(N);this.src=new Uint8Array(N);this.q=[];this.sain=new Int16Array(N).fill(-1); // dernier tour où la case a été vue intacte
    for(let i=0;i<N;i++)if(vu[i]&&!w.feu[i])this.sain[i]=0;
    this.P=Array.from({length:o.P},()=>({feu:new Uint8Array(N),fuel:this.f0.slice(),lab:new Uint8Array(N),dec:new Uint8Array(this.K+1)}));for(const p of this.P)for(let k=1;k<=this.K;k++)this.seme(p,k);this.corrige();}
  // une case allumée au moins une fois : lab>0
  pas(p,vent,mou,tb,t){const{C,N,surv,src,q,r}=this,{nb}=C,{R,sa,ps}=C.T(vent),feu=p.feu,fuel=p.fuel;q.length=0;const L=[];for(let i=0;i<N;i++)if(feu[i])L.push(i);if(!L.length)return false;
    for(const i of L){const I=feu[i],b=i*8;for(let d=0;d<8;d++){const j=nb[b+d];if(j<0||feu[j]||fuel[j]<=0||(mou&&mou[j]))continue;if(surv[j]===0){surv[j]=1;q.push(j);src[j]=p.lab[i];}surv[j]*=1-Math.min(.99,R[b+d]*I);}if(I===3){const j=sa[i];if(j>=0&&!feu[j]&&fuel[j]>0&&!(mou&&mou[j])){if(surv[j]===0){surv[j]=1;q.push(j);src[j]=p.lab[i];}surv[j]*=1-ps[i];}}}
    for(const i of L){const I=feu[i],g=Math.max(0,fuel[i]-I/3);fuel[i]=g;if(g<=1e-6)feu[i]=0;else if(I<3&&r()<.35)feu[i]=I+1;}
    for(const j of q){if(r()<1-surv[j]){feu[j]=1;if(!p.lab[j])p.lab[j]=src[j];if(tb&&tb[j]<0)tb[j]=t;}surv[j]=0;}return true;}
  avance(vent,vu,jets){const w=this.w;this.vu=vu;this.vents.push(vent);for(const z of jets){this.mou[z]=w.c.mouille;for(const p of this.P)p.feu[z]=Math.max(0,p.feu[z]-2);}for(const p of this.P)this.pas(p,vent,this.mou);for(let i=0;i<this.N;i++)if(vu[i]===2)this.mou[i]=w.mouille[i];else if(this.mou[i])this.mou[i]--;this.corrige();}
  oublie(p,k){for(let i=0;i<this.N;i++)if(p.lab[i]===k){p.lab[i]=0;p.feu[i]=0;p.fuel[i]=this.f0[i];}}
  // simule un foyer né en s au tour 0 ; rend null s'il contredit une case vue intacte après qu'il l'aurait prise
  foyer(s,strict){const N=this.N,T=this.vents.length,z={feu:new Uint8Array(N),fuel:this.f0.slice(),lab:new Uint8Array(N)},tb=new Int16Array(N).fill(-1);z.feu[s]=2;z.lab[s]=1;tb[s]=0;if(strict&&this.sain[s]>=0)return null;for(let t=0;t<T;t++)if(!this.pas(z,this.vents[t],null,tb,t+1))break;if(strict)for(let i=0;i<N;i++)if(tb[i]>=0&&this.sain[i]>=tb[i])return null;return z;}
  pose(p,z,k){for(let i=0;i<this.N;i++)if(z.lab[i]&&!p.lab[i]){p.lab[i]=k;p.feu[i]=z.feu[i];p.fuel[i]=z.fuel[i];}}
  seme(p,k){for(let e=0;e<this.o.essais;e++){const z=this.foyer(this.dep[this.r()*this.dep.length|0],true);if(z&&z.feu.some(v=>v)){this.pose(p,z,k);return;}}}
  corrige(){const{w,N,K,vu}=this,V=[],F=[],brule=this.brule=new Uint8Array(N);for(let i=0;i<N;i++)if(vu[i]){V.push(i);if(w.feu[i]){F.push(i);this.touche[i]=1;}else if(vu[i]===2&&w.brule[i]){brule[i]=1;this.touche[i]=1;}}
    for(const i of V)if(!w.feu[i]&&!brule[i]&&!this.mou[i]&&!this.touche[i]){let ok=true;if(vu[i]===1)w.autour(i,4,j=>{if(vu[j]&&w.feu[j])ok=false;});if(ok)this.sain[i]=w.t;}
    const att=[];for(const i of F){att.push(i);}for(const i of V)if(brule[i])att.push(i);
    for(const p of this.P){const refaire=[];
      // foyers supposés contredits par une case vue intacte
      for(const i of V){const k=p.lab[i];if(k&&!p.dec[k]&&!w.feu[i]&&!brule[i]&&this.sain[i]===w.t){this.oublie(p,k);refaire.push(k);}}
      // feu vu : quel foyer ?
      for(const i of att){let k=p.lab[i];if(!k)w.autour(i,2,j=>{if(p.lab[j]&&(!k||p.dec[p.lab[j]]))k=p.lab[j];});
        if(!k&&w.feu[i]){k=0;for(const q of refaire)if(!p.dec[q]){k=q;break;}if(!k)for(let q=1;q<=K;q++)if(!p.dec[q]){k=q;this.oublie(p,q);break;}if(k)refaire.splice(refaire.indexOf(k)>>>0,refaire.includes(k)?1:0);else k=1;this.imagine(p,i,k);}
        if(k)p.dec[k]=1;if(k&&!p.lab[i])p.lab[i]=k;}
      for(const i of V){const I=w.feu[i];if(brule[i]){p.fuel[i]=0;p.feu[i]=0;}else if(I){if(!p.feu[i]&&p.fuel[i]>=this.f0[i]-.01)p.fuel[i]=Math.max(.3,this.f0[i]-(I===1?.3:I===2?1.2:2.8));if(p.fuel[i]<=0)p.fuel[i]=.4;p.feu[i]=I;}else if(p.feu[i]||p.lab[i]){p.feu[i]=0;if(this.sain[i]===w.t){p.lab[i]=0;p.fuel[i]=this.f0[i];}}}
      for(const k of refaire)if(!p.dec[k])this.seme(p,k);
      if(w.t>0&&!p.feu.some(v=>v)){let k=1;for(let q=1;q<=K;q++)if(!p.dec[q])k=q;if(!p.dec[k])this.seme(p,k);}}}
  imagine(p,i,k){const{w,N}=this,T=this.vents.length,ray=2+Math.ceil(T*.6),C=[];w.autour(i,Math.min(ray,12),j=>{if(FLAM[w.ter[j]]>.3&&w.ter[j]!==MAISON&&this.sain[j]<0)C.push(j);});if(!C.length)return;let b=null,bv=1e9;
    for(let e=0;e<this.o.essais;e++){const z=this.foyer(C[this.r()*C.length|0],false);let s=0;w.autour(i,6,j=>{if(!this.vu[j])return;const a=w.feu[j]>0||this.brule[j],c=z.lab[j]>0;if(a&&!c)s+=1;else if(c&&!a)s+=1.2;});if(!z.lab[i])s+=.5;if(s<bv){bv=s;b=z;}}
    this.pose(p,b,k);}
  proba(sur,out=new Float32Array(this.N)){out.fill(0);for(const p of this.P)for(let i=0;i<this.N;i++)if(p.feu[i]&&(!sur||p.dec[p.lab[i]]))out[i]+=1/this.P.length;return out;}
  etats(S,tous){return Array.from({length:S},(_,k)=>{const p=this.P[k*(this.P.length/S)|0];if(tous)return p;const feu=p.feu.slice();for(let i=0;i<this.N;i++)if(feu[i]&&!p.dec[p.lab[i]])feu[i]=0;return{feu,fuel:p.fuel};});}
}
module.exports={Croyance};
