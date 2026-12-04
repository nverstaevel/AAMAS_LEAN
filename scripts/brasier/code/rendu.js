// Le rendu pixel art de BRASIER (render/renderer.py, sprites.py, font.py ; MIT), porté en JavaScript.
// Mêmes dessins, mêmes tirages : le générateur de NumPy est porté aussi. Comparé à l'original, pixel par pixel, par verifie-rendu.js.
'use strict';
const f=Math.fround,TS=16,M128=(1n<<128n)-1n,M64=(1n<<64n)-1n,MUL=0x2360ED051FC65DA44385DF649FCCF645n;
/* Le générateur numpy.random.default_rng(graine) : SeedSequence puis PCG64 */
class Alea{
  constructor(g){const p=[0,0,0,0];let h=0x43b0d7e5;const hm=v=>{v=(v^h)>>>0;h=Math.imul(h,0x931e8875)>>>0;v=Math.imul(v,h)>>>0;return(v^v>>>16)>>>0;},mix=(x,y)=>{const r=(Math.imul(0xca01f9dd,x)-Math.imul(0x4973f715,y))>>>0;return(r^r>>>16)>>>0;};
    for(let i=0;i<4;i++)p[i]=hm(i?0:g>>>0);for(let s=0;s<4;s++)for(let d=0;d<4;d++)if(s!==d)p[d]=mix(p[d],hm(p[s]));
    h=0x8b51f9dd;const w=[];for(let i=0;i<8;i++){let v=(p[i%4]^h)>>>0;h=Math.imul(h,0x58f38ded)>>>0;v=Math.imul(v,h)>>>0;w.push(BigInt((v^v>>>16)>>>0));}
    const q=i=>w[2*i+1]<<32n|w[2*i];this.inc=((q(2)<<64n|q(3))<<1n|1n)&M128;this.s=((this.inc+(q(0)<<64n|q(1)))*MUL+this.inc)&M128;this.r=-1;}
  b64(){const s=this.s=(this.s*MUL+this.inc)&M128,x=(s>>64n^s)&M64,r=s>>122n;return r?(x>>r|x<<(64n-r))&M64:x;}
  u(){return Number(this.b64()>>11n)/9007199254740992;}
  b32(){if(this.r>=0){const v=this.r;this.r=-1;return v;}const b=this.b64();this.r=Number(b>>32n);return Number(b&0xffffffffn);}
  n(a,b){const k=b-a;if(k<=1)return a;let m=this.b32()*k,l=m%4294967296;if(l<k){const t=(4294967296-k)%k;while(l<t){m=this.b32()*k;l=m%4294967296;}}return a+Math.floor(m/4294967296);}
  v(a,b){return a+(b-a)*this.u();}
}
/* Images : {w,h,d} en RGBA */
const C=(h,a=255)=>[parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16),a];
const toile=(w=TS,h=TS)=>({w,h,d:new Uint8Array(w*h*4)}),copie=s=>({w:s.w,h:s.h,d:s.d.slice()});
function px(m,x,y,c){if(x>=0&&y>=0&&x<m.w&&y<m.h)m.d.set(c,(y*m.w+x)*4);}
function rect(m,a,b,c,e,k){for(let y=Math.max(b,0);y<=Math.min(e,m.h-1);y++)for(let x=Math.max(a,0);x<=Math.min(c,m.w-1);x++)m.d.set(k,(y*m.w+x)*4);}
const plein=c=>{const m=toile();rect(m,0,0,15,15,c);return m;};
function grain(m,r,L){for(let i=0;i<m.w*m.h;i++){const v=r.u();let a=0;for(const[c,p]of L){if(v>=a&&v<a+p)m.d.set(c,i*4);a+=p;}}return m;}
function pose(D,s,x,y){for(let Y=Math.max(0,-y);Y<s.h&&Y+y<D.h;Y++)for(let X=Math.max(0,-x);X<s.w&&X+x<D.w;X++){const i=(Y*s.w+X)*4,a=s.d[i+3];if(!a)continue;const j=((Y+y)*D.w+X+x)*4;if(a===255){D.d[j]=s.d[i];D.d[j+1]=s.d[i+1];D.d[j+2]=s.d[i+2];D.d[j+3]=255;continue;}const A=f(a/255),B=f(1-A);for(let k=0;k<3;k++)D.d[j+k]=f(f(s.d[i+k]*A)+f(D.d[j+k]*B));D.d[j+3]=Math.max(D.d[j+3],a);}return D;}
function art(L,P){const m=toile(Math.max(...L.map(r=>r.length)),L.length);L.forEach((r,y)=>[...r].forEach((c,x)=>{if(P[c])px(m,x,y,P[c]);}));return m;}
function miroir(s){const m=toile(s.w,s.h);for(let y=0;y<s.h;y++)for(let x=0;x<s.w;x++)m.d.set(s.d.subarray((y*s.w+x)*4,(y*s.w+x)*4+4),(y*s.w+s.w-1-x)*4);return m;}
/* Le terrain */
const HERBE=['#5c9d3b','#68ab45','#4f8c33','#3e7a2a','#7cc257'].map(c=>C(c)),FLEURS=['#f2d94e','#f6f1e6','#e86fa6','#9fc3ff'].map(c=>C(c)),CHARB=['#2d2825','#38322e','#231f1c','#6b6560','#4a433e'].map(c=>C(c));
const FEUILLU=art(['..xxxx...','.xMMMMxx.','xMLLMMMMx','xLHLMMMDx','xMLMMMMDx','xMMMMMDDx','.xMMDDDx.','..xxtxx..','....t....','....t....'],{x:C('#1b4020'),D:C('#24582a'),M:C('#2f7a34'),L:C('#49a046'),H:C('#6cc35a'),t:C('#5a3a22')});
const PIN=art(['...x...','..xLx..','..xMx..','.xLMMx.','.xLMDx.','xLMMMDx','.xxMDx.','.xLMDx.','xLMMMDx','xxxxxxx','...t...','...t...'],{x:C('#173a22'),D:C('#1f5530'),M:C('#2a6e3b'),L:C('#3f8f4a'),t:C('#5a3a22')});
const MORT=art(['x...x','.x.x.','..x.x','x.x..','.xx..','..x..','..x..','..x..','.xxx.'],{x:C('#16110e')});
function herbe(r,base){const m=grain(plein(base||HERBE[0]),r,[[HERBE[1],.16],[HERBE[2],.12]]);for(let n=r.n(2,5);n--;){const x=r.n(1,14),y=r.n(2,15);px(m,x,y,HERBE[3]);px(m,x+2,y,HERBE[3]);px(m,x+1,y-1,HERBE[4]);}
  if(r.u()<.35){const c=FLEURS[r.n(0,4)];for(let n=r.n(1,3);n--;){const x=r.n(1,15),y=r.n(1,15);px(m,x,y,c);}}return m;}
function foret(r){const m=grain(plein(C('#3a6c2b')),r,[[C('#335f25'),.2],[C('#447a33'),.15]]),L=[[[0,0],[7,1],[3,6]],[[1,1],[8,0],[5,6]],[[0,4],[6,0],[8,6]],[[2,0],[0,6],[8,5]]][r.n(0,4)].slice().sort((a,b)=>a[1]-b[1]);
  for(let[x,y]of L){x+=r.n(-1,2);let s=r.u()<.45?PIN:FEUILLU;if(r.u()<.5)s=miroir(s);const o=toile(s.w,3);rect(o,1,1,s.w-2,2,C('#1e3d17',140));pose(m,o,x+1,y+s.h-2);pose(m,s,x,y);}return m;}
function colline(r){const m=herbe(r,C('#84a344'));grain(m,r,[[C('#91ad4c'),.15],[C('#76933c'),.1]]);const cx=7.5+r.n(-1,2),cy=10,rx=7.2,ry=5.6,[out,dark,mid,light,top]=['#4f6a2b','#6c8a38','#8eac4a','#a9c45c','#c3d872'].map(c=>C(c));
  for(let y=0;y<TS;y++)for(let x=0;x<TS;x++){const d=((x-cx)/rx)**2+((y-cy)/ry)**2;if(d<=1){const s=(x-cx)/rx*.6+(y-cy)/ry*.8;px(m,x,y,d>.82&&(y>cy-1||x>cx)?out:s<-.6?top:s<-.15?light:s<.35?mid:dark);}}
  for(let n=r.n(1,3);n--;){const x=r.n(3,12),y=r.n(8,13);rect(m,x,y,x+1,y,C('#3f6326'));px(m,x,y-1,C('#5f8a32'));}return m;}
function roche(r){const m=grain(plein(C('#7f7a70')),r,[[C('#736e65'),.2],[C('#8d877c'),.15]]);for(let k=0;k<3;k++){const x=r.n(1,14),y=r.n(1,15);px(m,x,y,C('#4f4b44'));px(m,x+1,y,C('#a29c90'));}return m;}
function pic(r,w=26,h=24){const m=toile(w,h),ax=r.n((w>>1)-3,(w>>1)+3),ay=r.n(0,5),[out,lit,lit2,sh,sh2,ne,ne2]=['#3e3a34','#b8b1a5','#a19a8e','#6a645a','#5a554c','#f5f7fb','#bfcadb'].map(c=>C(c)),nl=ay+r.n(5,8);
  for(let y=ay;y<h;y++){const t=(y-ay)/(h-1-ay),a=ax-t*(ax+.5),b=ax+t*(w-.5-ax);for(let x=0;x<w;x++)if(a<=x&&x<=b){const j=(x*5+y*3)%4===0,s=y<nl+(j?1:0)-Math.floor(Math.abs(x-ax)/4);px(m,x,y,x-a<1||b-x<1?out:x<ax?(s?ne:j?lit2:lit):x===ax?(s?ne2:sh2):s?ne2:j?sh2:sh);}}
  for(let k=0;k<3;k++){const y=r.n(nl+1,h-3),x=Math.trunc(ax-(y-ay)/(h-1-ay)*ax*r.v(.2,.7));px(m,x,y,sh2);px(m,x+1,y+1,sh2);}return m;}
const TOITS=[['#c0392b','#e0574a','#8a2318'],['#2f6f9f','#4a8fc0','#1f4a6a'],['#c96a22','#e48a43','#8a4614'],['#6d4c8f','#8d6db0','#46305e']].map(L=>L.map(c=>C(c)));
function maison(r){const m=herbe(r),[mid,light,dark]=TOITS[r.n(0,4)],mur=C('#eddcb8');rect(m,3,15,14,15,C('#2e4d1f',150));rect(m,2,7,13,14,C('#5b4430'));rect(m,3,8,12,14,mur);rect(m,10,8,12,14,C('#cbb489'));
  for(const x of[4,10]){rect(m,x,9,x+1,10,C('#9fd8f0'));px(m,x,9,C('#e8f8ff'));rect(m,x-1,11,x+2,11,C('#3a2a1a'));}rect(m,7,11,8,14,C('#7a4a26'));px(m,8,12,C('#e2b04a'));
  for(let y=2;y<8;y++){const i=Math.max(0,3-(y-2));rect(m,1+i,y,14-i,y,y%2?mid:light);}rect(m,1,7,14,7,dark);rect(m,4,2,11,2,light);rect(m,11,0,12,2,C('#8a4a3a'));px(m,11,0,C('#a85c48'));return r.u()<.5?miroir(m):m;}
function bord(m,v,c){if(!v[0])rect(m,0,0,15,0,c);if(!v[2])rect(m,0,0,0,15,c);}
function ble(r,v){const m=plein(C('#d9b94a')),o=r.n(0,3);for(let x=0;x<TS;x++)if((x+o)%3===0)rect(m,x,0,x,15,C('#b8952e'));grain(m,r,[[C('#f2d878'),.18]]);bord(m,v,C('#a07e24'));return m;}
function irrigue(r,v){const m=grain(plein(C('#6a4c2c')),r,[[C('#5e4226'),.2]]),o=r.n(0,2);for(let y=1+o;y<15;y+=4)for(let x=1;x<15;x+=4){rect(m,x,y,x+1,y+1,C('#4caf50'));px(m,x,y,C('#8bd16a'));px(m,x+1,y+1,C('#2e7d32'));px(m,x+2,y+1,C('#2e7d32'));}
  if(r.u()<.5){rect(m,0,7+o,15,7+o,C('#3d9ae0'));for(let x=0;x<TS;x+=3)px(m,x,7+o,C('#a6e0ff'));}bord(m,v,C('#4a3420'));return m;}
function terre(r){const m=grain(plein(C('#9a7448')),r,[[C('#8a6640'),.18],[C('#a8825a'),.14]]);for(let n=r.n(2,5);n--;){const x=r.n(1,14),y=r.n(1,14);px(m,x,y,C('#c7a77c'));px(m,x+1,y+1,C('#6e5232'));}if(r.u()<.5){const x=r.n(2,10),y=r.n(3,12);for(let k=0;k<4;k++)px(m,x+k,y+k%2,C('#6e5232'));}return m;}
function sable(r){const m=grain(plein(C('#e6cf94')),r,[[C('#d9bf80'),.15],[C('#f0dcaa'),.15]]);for(let i=0;i<2;i++){const x=r.n(0,10),y=r.n(2,14);for(let k=0;k<5;k++)px(m,x+k,y-(k>0&&k<4?1:0),C('#cdb070'));}if(r.u()<.3){const x=r.n(2,14),y=r.n(2,14);px(m,x,y,C('#fbf4e6'));}return m;}
const EAU=['#2e6fc0','#2a64ae','#3479cc','#7cc4ff','#d4eeff'].map(c=>C(c));
function eau(r,v,ph=0){const m=grain(plein(EAU[0]),r,[[EAU[1],.15],[EAU[2],.12]]),g=[];for(let i=0;i<6;i++)g.push(r.n(0,TS));for(let i=0;i<6;i+=2){const x=(g[i]+ph)%TS,y=g[i+1];px(m,x,y,EAU[3]);px(m,(x+1)%TS,y?y-1:y,EAU[3]);px(m,(x+2)%TS,y,EAU[3]);}
  if(!v[0]){rect(m,0,0,15,0,EAU[4]);rect(m,0,1,15,1,EAU[3]);}if(!v[1])rect(m,0,15,15,15,EAU[4]);if(!v[2])rect(m,0,0,0,15,EAU[4]);if(!v[3])rect(m,15,0,15,15,EAU[4]);return m;}
const OUI=[true,true,true,true];
function route(r,[n,s,w,e],pont,ph=0){let m;if(pont){m=eau(r,OUI,ph);const rail=C('#d8d8d8'),po=C('#6a6a6a'),v=pont==='v',t=toile();if(v)rect(t,2,0,13,15,C('#4b4d55'));else rect(t,0,2,15,13,C('#4b4d55'));for(let k=0;k<TS;k++)for(const q of[2,13])v?px(t,q,k,k%4?rail:po):px(t,k,q,k%4?rail:po);n=s=v;w=e=!v;pose(m,t,0,0);}
  else{m=grain(plein(C('#4b4d55')),r,[[C('#45474e'),.15],[C('#53555d'),.12]]);const b=C('#8d8f96');if(!n)rect(m,0,0,15,0,b);if(!s)rect(m,0,15,15,15,b);if(!w)rect(m,0,0,0,15,b);if(!e)rect(m,15,0,15,15,b);}
  const l=C('#f2d24b');if(pont||n+s+w+e<=2)for(let k=0;k<8;k++)if(k%4<2){if(n)rect(m,7,k,8,k,l);if(s)rect(m,7,15-k,8,15-k,l);if(w)rect(m,k,7,k,8,l);if(e)rect(m,15-k,7,15-k,8,l);}return m;}
function station(r){const m=grain(plein(C('#a7abb0')),r,[[C('#9da1a6'),.2]]),R=C('#d33a2c'),W=C('#f4f4f4'),B=C('#f6f6f6');rect(m,0,0,15,0,R);rect(m,0,15,15,15,R);rect(m,0,0,0,15,R);rect(m,15,0,15,15,R);for(let k=0;k<16;k+=4){rect(m,k,0,k+1,0,W);rect(m,k+2,15,k+3,15,W);}
  for(let y=0;y<TS;y++)for(let x=0;x<TS;x++){const d=Math.hypot(x-7.5,y-7.5);if(d>=5.3&&d<=6.5)px(m,x,y,C('#f2c230'));}rect(m,5,4,6,11,B);rect(m,9,4,10,11,B);rect(m,7,7,8,8,B);return m;}
/* Ce qui a brûlé */
const charbon=r=>grain(plein(CHARB[0]),r,[[CHARB[1],.2],[CHARB[2],.15],[CHARB[3],.05]]);
function noirci(s,r){const m=copie(s);for(let i=0;i<256;i++){const v=((s.d[i*4]*.3+s.d[i*4+1]*.55+s.d[i*4+2]*.15)/255)**1.2;m.d[i*4]=26+v*70;m.d[i*4+1]=22+v*60;m.d[i*4+2]=20+v*52;}return grain(m,r,[[CHARB[3],.06]]);}
function foretBrulee(r){const m=charbon(r),X=[r.n(0,4),r.n(6,9),r.n(10,12)];for(const x of X)pose(m,MORT,x,r.n(3,7));return m;}
function maisonBrulee(r){const m=charbon(r),N=C('#141110');rect(m,2,7,13,14,C('#3c3633'));rect(m,3,9,12,14,C('#241f1c'));for(let x=2;x<14;x++)rect(m,x,7-x*5%3,x,8,C('#57504a'));for(const x of[4,10])rect(m,x,9,x+1,10,N);for(let k=0;k<5;k++){px(m,3+2*k,5+k%2,N);px(m,4+2*k,6-k%2,N);}return m;}
/* Feu, fumée, alertes, agents */
const FEU=['#fff6b0','#ffd23f','#ff8c1a','#e8361c','#9b1d12'].map(c=>C(c));
function flamme(I,fr,g){const m=toile(TS,28),r=new Alea(g*7919+fr),n=[0,2,3,5][I],hm=[0,7,12,20][I],w0=[0,3,4,5][I],pas=9/(n-1),xs=[];for(let i=0;i<n;i++)xs.push((i===n-1?12:3+i*pas)+r.v(-1.2,1.2));const t0=xs.map((_,i)=>[r.u(),i]).sort((a,b)=>a[0]-b[0]);
  for(const[,i]of t0){const H=hm*r.v(.65,1),by=26-r.n(0,I>1?4:6);for(let k=0;k<Math.trunc(H);k++){const t=k/H,d=w0/2*(1-t**1.4)+.4,cx=xs[i]+Math.sin(k*.6+fr*1.9+g+i)*t*1.6,y=by-k;for(let x=Math.floor(cx-d);x<=Math.ceil(cx+d);x++){if(x<0||x>=TS||y<0||y>=28)continue;const q=Math.abs(x-cx)/Math.max(d,.5);if(q>1.05)continue;px(m,x,y,q>.85&&t>.3?FEU[3]:q<.35&&t<.45?FEU[0]:q<.6&&t<.7?FEU[1]:t<.85?FEU[2]:FEU[3]);}}}
  for(let k=0;k<=I;k++){const x=r.n(1,15),y=r.n(Math.max(0,26-hm-6),26-(hm>>1));px(m,x,y,r.u()<.5?FEU[1]:FEU[2]);}for(let x=1;x<15;x++)if(r.u()<.5+.15*I)px(m,x,27,r.u()<.6?FEU[2]:FEU[1]);return m;}
function bouffee(r,c,a){const d=2*r+1,m=toile(d,d);for(let y=0;y<d;y++)for(let x=0;x<d;x++){const q=Math.hypot(x-r,y-r);if(q<=r+.2){const h=x<r&&y<r&&q>r*.35?30:0;px(m,x,y,[Math.min(255,c[0]+h),Math.min(255,c[1]+h),Math.min(255,c[2]+h),a]);}}return m;}
const EPINGLE=art(['..xxxxx..','.xRRRRRx.','xRRRWRRRx','xRRWWWRRx','xRRRWRRRx','.xRRRRRx.','..xRRRx..','...xRx...','...xRx...','....x....'],{x:C('#2a0610'),R:C('#ff2d55'),W:C('#ffffff')});
const COUL=['#3de0ff','#b4ff3d','#ff5cf0','#ffe23d','#ff9f3d','#ffffff','#8a96ff','#3dffb0'];
function drone(c,fr,mort){const m=toile(15,15),[bras,corps,clair]=(mort?['#3a3a3a','#4e4e4e','#6a6a6a']:['#263238','#455a64','#78909c']).map(x=>C(x)),out=C('#11171b');for(let k=0;k<5;k++)for(const[x,y]of[[2+k,2+k],[12-k,2+k],[2+k,12-k],[12-k,12-k]])if(!(mort&&x>9&&y<5))px(m,x,y,bras);
  for(const[a,b]of[[2,2],[12,2],[2,12],[12,12]]){if(mort&&a===12&&b===2)continue;for(let y=b-2;y<b+3;y++)for(let x=a-2;x<a+3;x++)if((x-a)**2+(y-b)**2<=5)px(m,x,y,C('#cfd8dc',110));if(mort)px(m,a,b,C('#8a8a8a'));else for(const d of[-2,-1,1,2])fr%2?px(m,a,b+d,C('#f5f7f8')):px(m,a+d,b,C('#f5f7f8'));px(m,a,b,out);}
  rect(m,5,5,9,9,out);rect(m,6,6,8,8,corps);px(m,6,6,clair);const l=mort?C(fr%2?'#ff3b30':'#5a1a16'):C(c);for(const[x,y]of[[7,7],[7,5],[7,9],[5,7],[9,7]])px(m,x,y,l);return m;}
function ombre(s,a=80){const m=toile(s.w,s.h);for(let i=0;i<s.w*s.h;i++)if(s.d[i*4+3])m.d.set([10,20,10,a],i*4);return m;}
const CAMION=['.......bR.......','..lklklklkl.....','.RRRRRRRRRRccc..','.RRRRRRRRRRcwwc.','.RDRRRDRRRRcwwwc','.WWWWWWWWWWWWWWc','.RRRRRRRRRRRRRRR','.RgRRRRgRRRRRRgR','.ddddddddddddddd','..kKk......kKk..','...k........k...'];
function camion(fr,droite=true){const L=[C('#2f7bff'),C('#ff2d2d')];if(fr%2===0)L.reverse();const m=art(CAMION,{R:C('#d32f2f'),D:C('#a61f1f'),W:C('#f4f4f4'),c:C('#7a1414'),w:C('#a8e0ff'),l:C('#b9c0c7'),k:C('#1a1a1a'),K:C('#9a9a9a'),g:C('#ffd23f'),d:C('#6e1212'),b:L[0]});px(m,8,0,L[1]);return droite?m:miroir(m);}
const arrondi=v=>{const a=Math.floor(v),d=v-a;return d>.5||(d===.5&&a%2)?a+1:a;};
function jauge(w,q,c){const m=toile(w+2,4);rect(m,0,0,w+1,3,C('#05070a'));rect(m,1,1,w,2,C('#151a24'));const n=arrondi(Math.max(0,Math.min(1,q))*w);if(n){rect(m,1,1,n,2,c);rect(m,1,1,n,1,c.map(v=>Math.min(255,v+50)));}return m;}
const CHIFFRES=['.###. #...# #..## #.#.# ##..# #...# .###.','..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.','.###. #...# ....# ...#. ..#.. .#... #####','####. ....# ....# .###. ....# ....# ####.','...#. ..##. .#.#. #..#. ##### ...#. ...#.','##### #.... ####. ....# ....# #...# .###.','..##. .#... #.... ####. #...# #...# .###.','##### ....# ...#. ..#.. .#... .#... .#...','.###. #...# #...# .###. #...# #...# .###.','.###. #...# #...# .#### ....# ...#. .##..'].map(g=>g.split(' '));
function numero(n,c){const m=toile(8,9);CHIFFRES[n].forEach((r,y)=>[...r].forEach((b,x)=>{if(b==='#')px(m,x+1,y+1,c);}));return m;}
function coins(m,a,b,c,e,k){const q=[k[0],k[1],k[2],230];for(const[x,y,sx,sy]of[[a,b,1,1],[c,b,-1,1],[a,e,1,-1],[c,e,-1,-1]])for(let i=0;i<5;i++){px(m,x+sx*i,y,q);px(m,x,y+sy*i,q);}}
const couleurBatterie=q=>C(q>.5?'#5be35b':q>.25?'#ffd23f':'#ff4040');
const VENT=[[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1],[1,0],[1,1]],FUEL=[3,10,5,0,8,2,0,1,0,0,0,0];
/* Le terrain d'une carte, dessiné une fois ; puis une image par état */
class Rendu{
  constructor(ter,W,H){Object.assign(this,{ter,W,H});let s=0;for(let i=0;i<W*H;i++)s+=ter[i]*i;this.g=s%100003;const est=(...t)=>i=>t.includes(ter[i]),v=(q,y,x)=>[[y-1,x],[y+1,x],[y,x-1],[y,x+1]].map(([Y,X])=>Y<0||X<0||Y>=H||X>=W||q(Y*W+X)),dans=(y,x)=>y>=0&&x>=0&&y<H&&x<W;
    const ponts=this.ponts=new Map();for(let i=0;i<W*H;i++)if(ter[i]===9){const y=i/W|0,x=i%W,[n,b,o,e]=v(est(8),y,x);if(o&&e&&dans(y,x-1)&&dans(y,x+1))ponts.set(i,'v');else if(n&&b&&dans(y-1,x)&&dans(y+1,x))ponts.set(i,'h');}
    const eaux=i=>ter[i]===8||ponts.has(i),rt=est(9,11);this.tuiles=[];this.brulees=[];this.phases=[0,1,2,3].map(ph=>{const m=toile(W*TS,H*TS);for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i++){const t=ter[i];let u=this.tuiles[i];if(!ph||t===8||ponts.has(i)){const r=this.alea(i);u=t===0?herbe(r):t===1?foret(r):t===2?colline(r):t===3?roche(r):t===4?maison(r):t===5?ble(r,v(est(5),y,x)):t===6?irrigue(r,v(est(6),y,x)):t===7?terre(r):t===8?eau(r,v(eaux,y,x),ph*2):t===9?route(r,v(rt,y,x),ponts.get(i),ph*2):t===10?sable(r):station(r);if(!ph)this.tuiles[i]=u;}for(let Y=0;Y<TS;Y++)m.d.set(u.d.subarray(Y*64,Y*64+64),((y*TS+Y)*m.w+x*TS)*4);}return m;});
    const c=toile(W*TS,H*TS);for(let i=0;i<W*H;i++)if(ter[i]===3)pose(c,pic(this.alea(i,9)),i%W*TS-5,(i/W|0)*TS-8);for(let y=0;y<c.h;y++)for(let x=0;x<c.w;x++){const i=(y>>4)*W+(x>>4);if(ter[i]!==3&&!(i+W<W*H&&ter[i+W]===3))c.d[(y*c.w+x)*4+3]=0;}this.phases.forEach(m=>pose(m,c,0,0));this.flammes=new Map();}
  alea(i,s=0){return new Alea((((i/this.W|0)*7919+i%this.W)*104729+s*31+this.g)%4294967296);}
  brulee(i){return this.brulees[i]||(this.brulees[i]=(r=>this.ter[i]===1?foretBrulee(r):this.ter[i]===4?maisonBrulee(r):noirci(this.tuiles[i],r))(this.alea(i,5)));}
  // e : {feu,fuel,brule,mou,vu,al,vent,dr:[{x,y,e,cap,ok}],ca:[{x,y,eau,cap,droite,jet}]} ; p : l'état d'avant ; al : l'avancée entre les deux
  image(e,p=e,al=1,fr=0,o={}){const{W,H,ter}=this,w=W*TS,h=H*TS,brume=o.brume!==false,m=copie(this.phases[(fr>>1)%4]),D=m.d,N=W*H;
    let max=false;for(let i=0;i<N;i++)if(e.feu[i])max=true;const lum=new Float64Array(N);if(max)for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i++){let s=0;for(let a=-1;a<2;a++)for(let b=-1;b<2;b++){const Y=y+a,X=x+b;if(Y>=0&&X>=0&&Y<H&&X<W)s+=e.feu[Y*W+X]/3*(a||b?.45:1);}lum[i]=Math.min(2.2,s);}
    const fl=.9+.1*Math.sin(fr*1.3),Q=new Float32Array(768);
    for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i++){const F0=FUEL[ter[i]],u=F0>0?f(1-f(e.fuel[i]/F0)):0,L=lum[i];if(!(u>0||e.brule[i]||e.mou[i]||L))continue;const org=(y*TS*w+x*TS)*4;
      for(let Y=0,q=0;Y<TS;Y++)for(let X=0;X<TS;X++)for(let k=0;k<3;k++)Q[q++]=D[org+(Y*w+X)*4+k];
      if(u>0||e.brule[i]){const k=e.brule[i]?1:Math.min(1,f(u*f(1.3))),n=f(1-k),b=this.brulee(i).d;for(let q=0;q<256;q++)for(let c=0;c<3;c++)Q[q*3+c]=f(f(Q[q*3+c]*n)+f(b[q*4+c]*k));if(e.brule[i]&&(y*13+x*7+Math.floor(fr/3))%9===0)Q.set([255,90,30],((9+x%4)*16+4+y%7)*3);}
      if(e.mou[i]){for(let q=0;q<256;q++){Q[q*3]=f(Q[q*3]*f(.72))+60*.28;Q[q*3+1]=f(Q[q*3+1]*f(.72))+140*.28;Q[q*3+2]=f(Q[q*3+2]*f(.72))+230*.28;}const r=new Alea(y*31+x+fr);for(let n=0;n<3;n++){const Y=r.n(1,15),X=r.n(1,15);Q.set([200,235,255],(Y*16+X)*3);}}
      for(let Y=0,q=0;Y<TS;Y++)for(let X=0;X<TS;X++)for(let k=0;k<3;k++,q++)D[org+(Y*w+X)*4+k]=Math.max(0,Math.min(255,f(Q[q]+L*[70,30,5][k]*fl)));}
    for(let i=0;i<N;i++)if(e.feu[i]){const y=i/W|0,x=i%W;pose(m,flamme(e.feu[i],fr,y*131+x),x*TS,y*TS-12);}
    const v=VENT[e.vent],wx=v[1],wy=v[0];for(let i=0;i<N;i++)if(e.feu[i]>=2){const y=i/W|0,x=i%W;for(let k=0;k<2;k++){const t=(fr+k*7+y*5+x*3)%14/14,r=3+Math.trunc(t*5),cx=x*TS+8+wx*t*26+Math.sin(t*6+k)*2,cy=y*TS-6+wy*t*26-t*12;pose(m,bouffee(r,C(k?'#a7a29c':'#7f7a75'),Math.trunc(170*(1-t)**.7)),Math.trunc(cx)-r,Math.trunc(cy)-r);}}
    if(brume)for(let y=0,j=0;y<h;y++)for(let x=0;x<w;x++,j+=4)if(!e.vu[(y>>4)*W+(x>>4)]){const z=(x+y)%6===0;for(let k=0;k<3;k++){let q=f(f(D[j+k]*f(.55))+[24,30,60][k]*.3);if(z)q=f(q*f(.8));D[j+k]=q;}}
    for(const i of e.al){const y=i/W|0,x=i%W,r=3+fr%4,a=toile(4*r+3,2*r+3);for(let Y=0;Y<a.h;Y++)for(let X=0;X<a.w;X++){const d=((X-r*2-1)/(2*r))**2+((Y-r-1)/(r*.6))**2;if(d>.75&&d<1.15)px(a,X,Y,[255,45,85,200-30*(fr%4)]);}pose(m,a,x*TS+8-r*2-1,y*TS+13-r-1);pose(m,EPINGLE,x*TS+4,y*TS-2-(fr>>1)%2);}
    if(o.dessous)o.dessous(m);
    const ent=(a,b)=>a+(b-a)*al;
    e.ca.forEach((a,j)=>{const q=p.ca[j],X=Math.trunc(ent(q.x,a.x)*TS),Y=Math.trunc(ent(q.y,a.y)*TS)+4,s=camion(fr+j,a.droite);pose(m,ombre(s,90),X+1,Y+2);pose(m,s,X,Y);pose(m,jauge(12,a.eau/a.cap,C('#3da5ff')),X+1,Y-5);pose(m,numero(j+1,C('#ffffff')),X-3,Y-2);if(a.jet>=0)jet(m,X+8,Y+2,a.jet%W*TS+8,(a.jet/W|0)*TS+9,fr);});
    e.dr.forEach((d,i)=>{const q=p.dr[i],k=C(COUL[i%8]),X=Math.trunc(ent(q.x,d.x)*TS),Y=Math.trunc(ent(q.y,d.y)*TS),r=3;if(d.ok)coins(m,X-r*TS,Y-r*TS,X+(r+1)*TS-1,Y+(r+1)*TS-1,k);const s=drone(COUL[i%8],fr+i,!d.ok);
      if(d.ok){const b=arrondi(Math.sin(fr*.8+i*1.7)),n=d.e/d.cap;pose(m,ombre(s,70),X+3,Y+6);pose(m,s,X,Y-6+b);pose(m,jauge(11,n,couleurBatterie(n)),X+1,Y-11+b);pose(m,numero(i+1,k),X+13,Y-8+b);}else{pose(m,s,X,Y+1);const t=fr%10/10;pose(m,bouffee(2+Math.trunc(3*t),C('#555555'),Math.trunc(170*(1-t))),X+5,Math.trunc(Y-t*12));}});
    return m;}
}
function jet(m,a,b,c,e,fr){const n=Math.max(4,Math.trunc(Math.hypot(c-a,e-b))),l=6+n*.15;for(let k=0;k<=n;k++){const t=k/n,x=Math.trunc(a+(c-a)*t),y=Math.trunc(b+(e-b)*t-l*4*t*(1-t));px(m,x,y,(k+fr)%3?[200,238,255,255]:[90,180,255,255]);px(m,x,y+1,[60,150,240,255]);}const r=new Alea(fr);for(let i=0;i<9;i++){const x=Math.trunc(c+r.n(-5,6)),y=Math.trunc(e+r.n(-5,4));px(m,x,y,[235,248,255,255]);}}
/* Les vignettes de la légende d'origine */
function legende(){const g=n=>new Alea(n),feu=herbe(g(1)),fl=flamme(2,3,5);pose(feu,fl,0,-12);const nv=herbe(g(2));for(let i=0;i<256;i++)for(let k=0;k<3;k++){let q=nv.d[i*4+k]*.55+[24,30,60][k]*.3;if((i%16+(i>>4))%6===0)q*=.8;nv.d[i*4+k]=q;}const mt=roche(g(7));pose(mt,pic(g(17),16,16),0,0);const al=herbe(g(3));pose(al,EPINGLE,4,3);
  return{prairie:herbe(g(4)),foret:foret(g(5)),colline:colline(g(6)),montagne:mt,maison:maison(g(8)),ble:ble(g(9),OUI),irrigue:irrigue(g(10),OUI),terre:terre(g(11)),eau:eau(g(12),OUI),route:route(g(13),[false,false,true,true]),sable:sable(g(14)),station:station(g(15)),feu,brule:foretBrulee(g(16)),alerte:al,nonvu:nv};}
module.exports={Alea,Rendu,legende,drone,camion,COUL,TS,px,rect,pose};
