const A=require('./atelier'),Sv=require('./solveur'),fs=require('fs');const F=JSON.parse(fs.readFileSync(__dirname+'/../familles.json'));const D=[{mu:1,exp:8},{mu:1,exp:8,ta:10},{mu:1,exp:16},{mu:0},{mu:1,exp:4},{mu:2,exp:16},{mu:1,exp:8,chemin:false},{mu:.3,exp:8}];
(async()=>{const s=Sv(),pool=require('./par')(8),o={};for(const[f,L]of Object.entries(F))for(const n of L){const I=A.lire(__dirname+'/../inst/'+n+'.txt');const E=A.residuel(I,{t:0,fait:I.jobs.map(()=>0),pret:I.jobs.map(()=>0),dispo:Array(I.m).fill(0),connu:I.jobs.map(()=>true),due:I.jobs.map(()=>0)});
 const ev=P=>A.propage(E,P,new A.Calc(E.N));const P0=A.regle(E,'EET','MWKR'),x={f};
 for(const sec of[1,5]){const r=await s.resout(E,sec,P0);x['cph'+sec]=Math.min(ev(P0),r.echec?Infinity:ev(r.P));x['sans'+sec]=!!r.echec;}
 if(f==='behnke'){for(const[m,c]of[['tabou divers',{separe:true,chemin:true,divers:D}],['amas uniforme',{chemin:true,oubli:2000,mu:1,exp:8}]])x[m]=ev((await pool.resout(E,P0,{...c,ms:5000,seed:5001})).P);}
 o[n]=x;fs.writeFileSync(__dirname+'/../temoins.json',JSON.stringify(o));}s.fin();pool.fin();})();
