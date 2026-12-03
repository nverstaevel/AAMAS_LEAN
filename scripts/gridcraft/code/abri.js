// Abri : zone Z de cases libres. Gardes = cases de Z qui touchent une case libre hors de Z. Croissance gloutonne depuis chaque case.
const VO=(i,W,H)=>{const x=i%W,y=i/W|0,L=[];if(y>0)L.push(i-W);if(y<H-1)L.push(i+W);if(x>0)L.push(i-1);if(x<W-1)L.push(i+1);return L;};
function voisins(W,H){const c=voisins.c||(voisins.c={});return c[W+'x'+H]||(c[W+'x'+H]=Array.from({length:W*H},(_,i)=>VO(i,W,H)));}
// rend, pour chaque graine, la meilleure zone : moins de gardes, puis moins de faces exposées
function abris(lib,W,H,n,plus=8,graines=null){const V=voisins(W,H),out=[];for(const g of graines||Array.from({length:W*H},(_,i)=>i)){if(!lib[g])continue;const Z=new Set([g]);let best=null;
  while(Z.size<n+plus){if(Z.size>=n){const G=[];let f=0;for(const i of Z){let k=0;for(const j of V[i])if(lib[j]&&!Z.has(j))k++;if(k){G.push(i);f+=k;}}const s=G.length*10+f;if(!best||s<best.s)best={s,G,f,Z:[...Z]};if(!G.length)break;}
    const B=new Set();for(const i of Z)for(const j of V[i])if(lib[j]&&!Z.has(j))B.add(j);if(!B.size)break;let b=-1,bv=1e9;for(const j of B){let nv=0,fe=0;for(const l of V[j]){if(!lib[l])continue;if(Z.has(l))fe++;else if(!B.has(l))nv++;}const v=nv*2-fe;if(v<bv){bv=v;b=j;}}Z.add(b);}
  if(best)out.push(best);}return out;}
module.exports={abris,voisins};
if(require.main===module){const{Monde}=require('./monde');for(const[n,W]of[[6,32],[4,32],[2,64]]){const h={},dist=[];for(let g=1;g<=60;g++){const w=new Monde({W,H:W,n},g),lib=new Uint8Array(W*W);for(let i=0;i<W*W;i++)lib[i]=!w.ter[i]&&!w.blo[i]?1:0;const L=abris(lib,W,W,n);L.sort((a,b)=>a.s-b.s);const b=L[0],k=b.G.length+' garde(s), '+b.f+' face(s)';h[k]=(h[k]||0)+1;}console.log(n,'agents',W,h);}}
