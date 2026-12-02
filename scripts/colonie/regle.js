// réglage sur les mondes 1 à 24, charges 0,7 à 0,95
const L=require('./essai.js');const {alea,Colonie,Seuils,REGLE}=L;const [,,qui,graine,sec]=process.argv,r=alea(+graine*77+1);
const B={fixes:{quitte:.01,th:.5,ec:.3,essais:3},renf:{quitte:.01,th:.5,ec:.3,essais:3,appr:.003,oubli:.0008},amas:{...REGLE}}[qui];
const bor={quitte:[.001,.2],th:[.05,1],ec:[0,.5],essais:[1,6],appr:[.0002,.02],oubli:[0,.005],plafond:[100,100],attente:[.02,.02],horizon:[15,200],inertie:[0,40],duree:[4,60],doue:[0,2],foule:[0,.6],libre:[88,88]};
const ev=o=>{let s=0;for(let g=1;g<=24;g++)s+=L.joue(M=>qui==='amas'?new Colonie(M,o):new Seuils(M,o),g,3000,{charge:[.7,.8,.88,.95][g&3]})[0];return s/24;};
let b=B,bv=ev(b);console.log(qui,bv.toFixed(2));const t0=Date.now();while(Date.now()-t0<sec*1000){const c={...b};for(const k in c)if(r()<.4){const [lo,hi]=bor[k];c[k]=Math.min(hi,Math.max(lo,c[k]*Math.exp((r()-.5)*1.2)+(r()-.5)*.04*(hi-lo)));if(k==='essais')c[k]=Math.round(c[k]);}const v=ev(c);if(v<bv){bv=v;b=c;}}
console.log(qui,graine,bv.toFixed(2),JSON.stringify(b,(k,v)=>typeof v==='number'?+v.toPrecision(3):v));
