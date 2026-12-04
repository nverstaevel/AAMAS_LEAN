// Contrôleur de référence de BRASIER (ScriptedTeam), porté à l'identique.
'use strict';
const M=require('./monde'),{FLAM,COUT,PAS}=M,f=Math.fround,INF=1e6;
function secteurs(h,w,n){let r=Math.max(1,Math.floor(Math.sqrt(n)));while(n%r)r--;let c=n/r|0;if(w<h)[r,c]=[c,r];const S=new Uint8Array(h*w);for(let y=0;y<h;y++)for(let x=0;x<w;x++)S[y*w+x]=Math.min(r-1,y*r/h|0)*c+Math.min(c-1,x*c/w|0);return S;}
function tondeuse(h,w,n,v){const S=secteurs(h,w,n),P=[];for(let s=0;s<n;s++){let y0=h,y1=-1,x0=w,x1=-1;for(let i=0;i<h*w;i++)if(S[i]===s){const y=i/w|0,x=i%w;y0=Math.min(y0,y);y1=Math.max(y1,y);x0=Math.min(x0,x);x1=Math.max(x1,x);}const lo=Math.min(x0+v,x1),hi=Math.max(x1-v,x0);const R=[];for(let y=Math.min(y0+v,y1);y<=y1;y+=2*v+1)R.push(y);if(R[R.length-1]<y1-v)R.push(Math.max(y1-v,y0));const L=[];R.forEach((r,k)=>k%2?L.push([r,hi],[r,lo]):L.push([r,lo],[r,hi]));P.push(L);}return P;}
function distMaison(w){const d=new Float64Array(w.N).fill(INF);let q=[];for(let i=0;i<w.N;i++)if(w.ter[i]===M.MAISON){d[i]=0;q.push(i);}for(let k=1;k<=12;k++){const n=[];for(const i of q)w.autour(i,1,j=>{if(d[j]===INF){d[j]=k;n.push(j);}});q=n;}return d;}
function dirige(p,q,elan){const a=q[0]-p[0],b=q[1]-p[1],v=Math.abs(a)>=Math.abs(b),m=v?Math.abs(a):Math.abs(b);if(!m)return 0;const d=v?(a<0?1:2):(b<0?3:4);return m>=elan?d+4:d;}
function champ(w,but,cout,it){const{H,W,N}=w;let d=new Float64Array(N).fill(INF);for(let i=0;i<N;i++)if(but[i])d[i]=0;for(let k=0;k<it;k++){const n=d.slice();let ch=false;for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i++){if(but[i])continue;let b=d[i];const t=j=>{const e=Math.min(INF,d[j]+cout[j]);if(e<b)b=e;};if(y)t(i-W);if(y<H-1)t(i+W);if(x)t(i-1);if(x<W-1)t(i+1);if(b<d[i]){n[i]=b;ch=true;}}d=n;if(!ch)break;}return d;}
// corrige : l'original envoie un drone vers la case (0,0) si le feu vu est à plus de 12 cases de toute maison (score sous celui des cases vides).
function scripted(w,{corrige=false}={}){const{H,W,N,c,ter}=w,S=secteurs(H,W,c.D),wp=tondeuse(H,W,c.D,c.vueD),hd=distMaison(w),it=3*(H+W)>>1,iw=w.dr.map(()=>0),re=w.dr.map(()=>false),nh=f(f(c.cStat)+f(c.elan*f(c.cVol)));
  return()=>{const da=w.dr.map((d,i)=>{const p=d.y*W+d.x,trip=Math.abs(d.y-(w.base/W|0))+Math.abs(d.x-w.base%W),need=f(f(f(f(trip/c.elan)+2)*nh)+6),ab=p===w.base;re[i]=(re[i]||d.e<need)&&!(ab&&d.e>=f(f(.95)*d.cap));
      let ici=false;w.autour(p,1,j=>{if(w.vu[j]&&w.cru[j])ici=true;});const prox=j=>{let r=false;w.autour(j,2,k=>{if(w.alerte[k]>=0)r=true;});return r;};const mk=ici&&!prox(p);
      let b=-1,bs=corrige?-9*INF:-INF;w.autour(p,c.vueD,j=>{if(!w.vu[j]||!w.cru[j])return;let fr=false;w.autour(j,1,k=>{if(FLAM[ter[k]]>0&&!w.brule[k]&&!w.cru[k])fr=true;});if(!fr||prox(j))return;const ch=Math.max(Math.abs((j/W|0)-d.y),Math.abs(j%W-d.x)),s=f(-hd[j]-f(f(.3)*ch));if(b<0)b=0;if(s>bs){bs=s;b=j;}});
      const L=wp[i];if(L[iw[i]][0]===d.y&&L[iw[i]][1]===d.x)iw[i]=(iw[i]+1)%L.length;const q=re[i]?[w.base/W|0,w.base%W]:b>=0?[b/W|0,b%W]:L[iw[i]];let a=dirige([d.y,d.x],q,c.elan);if(!re[i]&&mk)a=9;if(re[i]&&ab)a=0;return d.ok?a:0;});
    const cout=new Float64Array(N);for(let i=0;i<N;i++){const k=COUT[ter[i]];cout[i]=k>0&&!(w.vu[i]&&w.feu[i])?k:INF;}const pris=new Uint8Array(N);
    const fa=w.ca.map(a=>{const p=a.y*W+a.x;let sb=-1,sv=-INF;for(let k=0;k<5;k++){const Y=a.y+PAS[k][0],X=a.x+PAS[k][1];if(Y<0||X<0||Y>=H||X>=W)continue;const j=Y*W+X;if(w.feu[j]){const v=w.feu[j]*10-hd[j];if(v>sv){sv=v;sb=k;}}}
      let t=-1,ts=INF;for(let i=0;i<N;i++)if((w.alerte[i]>=0||(w.vu[i]&&w.feu[i]))&&!pris[i]){const s=2*(Math.abs((i/W|0)-a.y)+Math.abs(i%W-a.x))+4*hd[i];if(s<ts){ts=s;t=i;}}const has=ts<INF/2,vide=a.eau===0,tt=t<0?0:t;
      let act=0;if(vide||has){const but=new Uint8Array(N);if(vide){for(let i=0;i<N;i++)but[i]=w.recharge[i]&&COUT[ter[i]]>0?1:0;}else for(let k=0;k<5;k++){const Y=(tt/W|0)+PAS[k][0],X=tt%W+PAS[k][1];if(Y>=0&&X>=0&&Y<H&&X<W&&cout[Y*W+X]<INF)but[Y*W+X]=1;}
        const d=champ(w,but,cout,it);let m=INF*9,mk=0;for(let k=1;k<5;k++){const Y=a.y+PAS[k][0],X=a.x+PAS[k][1],v=Y<0||X<0||Y>=H||X>=W?INF:d[Y*W+X]+cout[Y*W+X];if(v<m){m=v;mk=k;}}if(d[p]>0&&m<INF/2)act=mk;}
      if(sb>=0&&a.eau>0)act=5+sb;if(has&&!vide)for(let i=0;i<N;i++)if(((i/W|0)-(tt/W|0))**2+(i%W-tt%W)**2<=4)pris[i]=1;return act;});
    return[da,fa];};}
module.exports={scripted,secteurs,tondeuse,distMaison,dirige,champ,INF};
