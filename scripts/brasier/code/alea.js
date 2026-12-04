// Générateur aléatoire de JAX (threefry2x32, compteurs « partitionable ») : mêmes graines, mêmes tirages que l'original.
'use strict';
const O=new Uint32Array(2),R=[13,15,26,6,17,29,16,24];
function tf(k0,k1,x0,x1){const K=[k0,k1,(k0^k1^0x1BD11BDA)>>>0];x0=(x0+k0)|0;x1=(x1+k1)|0;for(let d=0;d<5;d++){for(let r=0;r<4;r++){const s=R[(d&1)*4+r];x0=(x0+x1)|0;x1=((x1<<s)|(x1>>>(32-s)))^x0;}x0=(x0+K[(d+1)%3])|0;x1=(x1+K[(d+2)%3]+d+1)|0;}O[0]=x0;O[1]=x1;return O;}
const cle=s=>[0,s>>>0],divise=(k,n=2)=>{const L=[];for(let i=0;i<n;i++){const o=tf(k[0],k[1],0,i);L.push([o[0],o[1]]);}return L;};
const plie=(k,d)=>{const o=tf(k[0],k[1],0,d);return[o[0],o[1]];};
const bits=(k,i=0)=>{const o=tf(k[0],k[1],0,i);return(o[0]^o[1])>>>0;};
const unif=(k,i=0)=>(bits(k,i)>>>9)/8388608;
const unifs=(k,n,out)=>{for(let i=0;i<n;i++)out[i]=unif(k,i);return out;};
const entier=(k,n)=>{const[a,b]=divise(k);const m=(65536%n)**2%n;return((bits(a)%n)*m+bits(b)%n)%n;}; // n petit
module.exports={cle,divise,plie,bits,unif,unifs,entier};
