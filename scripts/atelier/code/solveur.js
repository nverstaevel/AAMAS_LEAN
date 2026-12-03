const{spawn}=require('child_process'),rl=require('readline'),{duree,propage,Calc}=require('./atelier');
module.exports=()=>{const p=spawn(__dirname+'/../venv/bin/python',['-I',__dirname+'/solveur.py'],{stdio:['pipe','pipe','inherit']}),w=[];rl.createInterface(p.stdout).on('line',l=>w.shift()(JSON.parse(l)));
 return{fin:()=>p.stdin.end(),resout:(E,sec,hint,nw=8,lex=false)=>new Promise(ok=>{let h=null;if(hint){const c=new Calc(E.N);propage(E,hint,c);h={r:[...c.r],mach:[...hint.mach]};}
  w.push(R=>{if(!R){ok({P:hint,echec:true});return;}const P={mach:Int32Array.from(R.mach),p:new Float64Array(E.N),seq:Array.from({length:E.m},()=>[])};for(let v=0;v<E.N;v++){P.p[v]=duree(E,v,R.mach[v]);P.seq[R.mach[v]].push(v);}P.seq.forEach(s=>s.sort((a,b)=>R.s[a]-R.s[b]));ok({P,...R});});
  p.stdin.write(JSON.stringify({N:E.N,m:E.m,alt:E.alt,jp:E.jp,js:E.js,tete:E.tete,q0:E.q0.map(x=>Math.max(x,-1e6)),dispo:E.dispo,sec,hint:h,w:nw,lex})+'\n');})};};
