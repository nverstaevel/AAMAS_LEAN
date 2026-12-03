const A=require('./atelier'),Sv=require('./solveur'),fs=require('fs');const F=JSON.parse(fs.readFileSync(__dirname+'/../familles.json'));const D=[{mu:1,exp:8},{mu:1,exp:8,ta:10},{mu:1,exp:16},{mu:0},{mu:1,exp:4},{mu:2,exp:16},{mu:1,exp:8,chemin:false},{mu:.3,exp:8}];
(async()=>{const s=Sv(),pool=require('./par')(8),o={};for(const[f,L]of Object.entries(F))for(const n of L){const I=A.lire(__dirname+'/../inst/'+n+'.txt');const E=A.residuel(I,{t:0,fait:I.jobs.map(()=>0),pret:I.jobs.map(()=>0),dispo:Array(I.m).fill(0),connu:I.jobs.map(()=>true),due:I.jobs.map(()=>0)});
 const ev=P=>{const v=A.propage(E,P,new A.Calc(E.N));if(v===null)throw Error('cycle');return v;};const x={f,N:E.N,regles:Object.fromEntries(['MWKR','MOPNR','FIFO','SPT'].map(p=>[p,ev(A.regle(E,'EET',p))]))};const P0=A.regle(E,'EET','MWKR');
 x.seul=ev(require('./amas2').amas(E,P0,{prof:1,ms:1000,alea:A.rng(5)}).P);
 for(const[ms,G]of[[1000,2],[5000,1]]){for(const[m,c]of[['amas',{chemin:true,oubli:2000,divers:D}],['tabou',{separe:true,mu:1,exp:8,chemin:true}]]){const v=[];for(let g=1;g<=G;g++)v.push(ev((await pool.resout(E,P0,{...c,ms,seed:5000+g})).P));x[m+ms/1000]=v;}
  const r=await s.resout(E,ms/1000,null);x['cp'+ms/1000]=r.echec?null:ev(r.P);x['cpopt'+ms/1000]=!!r.opt;x['cph'+ms/1000]=r.t;}
 o[n]=x;fs.writeFileSync(__dirname+'/../final.json',JSON.stringify(o));}s.fin();pool.fin();})();
