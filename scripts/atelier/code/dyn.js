// node dyn.js g0 nb quoi insts dispo out 'cfg'   (un scénario par cœur)
const{Worker,isMainThread,parentPort}=require('worker_threads');const A=require('./atelier'),B=require('./amas3').amas,fs=require('fs');
const meta=Object.fromEntries(JSON.parse(fs.readFileSync(__dirname+'/../inst/instances.json')).map(x=>[x.name,x]));
function suite(E,prec){if(!prec)return A.regle(E,'EET','MWKR');const P={mach:new Int32Array(E.N),p:new Float64Array(E.N),seq:Array.from({length:E.m},()=>[])},neuf=[];
 for(let v=0;v<E.N;v++){const k=prec.get(E.job[v]*1000+E.num[v]);if(k){P.mach[v]=k.k;P.p[v]=A.duree(E,v,k.k);P.seq[k.k].push([k.x,v]);}else neuf.push(v);}
 P.seq=P.seq.map(s=>s.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));for(const v of neuf){let b=null;for(const[k,p]of E.alt[v]){const c=P.seq[k].reduce((s,u)=>s+P.p[u],E.dispo[k])+p;if(!b||c<b[0])b=[c,k,p];}P.mach[v]=b[1];P.p[v]=b[2];P.seq[b[1]].push(v);}return P;}
// criticité globale : retards des pièces triés
function crit(E,P){const c=new A.Calc(E.N);A.propage(E,P,c);const f=[];for(let v=0;v<E.N;v++)if(E.js[v]<0)f.push(c.r[v]+P.p[v]+E.q0[v]);return f.sort((a,b)=>b-a);}
const mieux=(a,b)=>{for(let i=0;i<a.length;i++){if(a[i]<b[i]-1e-9)return true;if(a[i]>b[i]+1e-9)return false;}return false;};
// anticipation : échéance avancée de kappa × travail restant
function anticipe(E,kap){if(!kap)return E;const F={...E,q0:E.q0.slice()};const w={};for(let v=0;v<E.N;v++)w[E.job[v]]=(w[E.job[v]]||0)+E.alt[v].reduce((s,x)=>s+x[1],0)/E.alt[v].length;for(let v=0;v<E.N;v++)if(E.js[v]<0)F.q0[v]=E.q0[v]+kap*w[E.job[v]];return F;}
function plan(c,al){if(c.regle)return E=>A.regle(E,'EET',c.regle);return(E0,pr)=>{const E=anticipe(E0,c.kap||0);let P=suite(E,pr);if(c.depart){let f=crit(E,P);for(const r of c.depart){const Q=A.regle(E,'EET',r),g=crit(E,Q);if(mieux(g,f)){P=Q;f=g;}}}
  if(c.part!==0)P=B(E,P,{acc:'pieces',mu:1,exp:8,chemin:true,groupes:1,oubli:2000,alea:al,ms:c.ms*(c.part??.5),...(c.o||{})}).P;if(c.part!==1)P=A.auSuivant(E,P,{ms:c.ms*(1-(c.part??.5)),alea:al}).P;return P;};}
module.exports={suite,crit,mieux,anticipe,plan,meta};
if(require.main===module||!isMainThread){
if(!isMainThread)parentPort.on('message',async({nom,g,quoi,dispo,cfg})=>{const I=A.lire(__dirname+'/../inst/'+nom+'.txt'),UB=meta[nom].optimum??meta[nom].bounds.upper,sc=A.scenario(I,g,{dispo,arrivees:quoi==='tout',UB}),o={id:nom+'-'+g};for(const[n,c]of Object.entries(cfg)){const r=await A.execute(I,sc,plan(c,A.rng(g*7+1)));delete r.journal;o[n]=r;}parentPort.postMessage(o);});
else{const[,,g0,nb,quoi,insts,dispo,out,cf]=process.argv,cfg=JSON.parse(cf),Q=[],R=[];for(const n of insts.split(',').reverse())for(let g=+g0;g<+g0+ +nb;g++)Q.push({nom:n,g,quoi,dispo:+dispo,cfg});let viv=0;const n0=Q.length;
 for(let i=0;i<8;i++){const w=new Worker(__filename);viv++;const go=()=>{if(Q.length)w.postMessage(Q.shift());else{w.terminate();if(!--viv)fin();}};w.on('message',o=>{R.push(o);go();});w.on('error',e=>{console.error(e);process.exit(1);});go();}
 function fin(){fs.writeFileSync(out,JSON.stringify(R));const m=(n,k)=>R.reduce((s,o)=>s+o[n][k],0)/R.length,med=n=>R.map(o=>o[n].lmax).sort((a,b)=>a-b)[R.length>>1];console.log(R.length,'scénarios');console.log('méthode'.padEnd(34),'retard max (méd) | retard moyen | part en retard | fin | déplacées');for(const n of Object.keys(cfg))console.log(n.padEnd(34),m(n,'lmax').toFixed(1).padStart(7),('('+med(n).toFixed(0)+')').padEnd(7),m(n,'tmoy').toFixed(2).padStart(7),m(n,'tard').toFixed(3),m(n,'cmax').toFixed(1),m(n,'bouge').toFixed(0));}}}
