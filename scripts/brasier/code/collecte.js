// node collecte.js graine parties [politique] : données pour apprendre une criticité locale (graine 404 : ni réglage, ni mesure).
// Tous les 5 tours, pour chaque foyer que voit un camion de l'AMAS classique, on note :
//  - ce que l'équipe perçoit de ce foyer (traits locaux, sans rien de caché),
//  - la criticité écrite à la main (somme de exp(-distance aux maisons / 3)),
//  - la « vraie » criticité : la perte, en points de score, que causeraient les vraies cases en feu à moins de 2 cases du foyer,
//    si personne ne les combattait jusqu'à la fin de la partie (moyenne de S futurs simulés depuis le vrai état ; 0 pour une fausse alerte).
// Écrit ../donnees/criticite-<graine>.jsonl, une ligne par foyer.
'use strict';const{Worker,isMainThread,parentPort,workerData}=require('worker_threads'),fs=require('fs'),path=require('path');
const S=16,PAS_T=5,K=require('./criticite'),traits=K.TRAITS;
function etudie(c,nom,o,mode){const M=require('./monde'),{Carte,Futur}=require('./futur'),pol=require('./'+nom)[nom];const lignes=[];let snap=0;
  const vue=(w,da,fa,P)=>{if(w.t%PAS_T)return;if(mode==='gain')return vueG(w,P);const a=P.ag.find(b=>!b.drone);if(!a||!a.R||!a.R.length)return;
    const C=P.C||(P.C=new Carte(w)),F=P.F||(P.F=new Futur(C,{queue:0,hd:4,lnD:0,ecart:5})),{W,N}=w,D=C.danger(w.vent),pd=a.B.proba(true),reste=w.c.T-w.t,id=snap++;
    for(const g of a.R){const x=K.traits(w,C,D,g,a.vu,pd),pres=new Set();for(const i of g.cases)w.autour(i,2,j=>{if(w.feu[j])pres.add(j);});
      // la vraie criticité : seules les vraies cases en feu proches du foyer brûlent, sans camion
      let L=0,L2=0;if(pres.size){const E={feu:new Uint8Array(N),fuel:w.fuel,mou:w.mouille};for(const j of pres)E.feu[j]=w.feu[j];
        for(let k=0;k<S;k++){const v=.1*F.un(E,[],[],k+97*id,reste,w.vent);L+=v/S;L2+=v*v/S;}}
      // la même perte, simulée depuis ce que l'équipe perçoit du foyer : cases vues avec leur intensité, cases crues à intensité 1
      const Lp=K.simulee(w,F,g,a.vu,S,97*id+50000);
      lignes.push({c:c.i,t:w.t,s:id,x,L,Lp,sd:Math.sqrt(Math.max(0,L2-L*L)),vrai:pres.size});}};
  // le gain de la venue d'un camion sur un foyer : vraie perte (vraies cases en feu près du foyer) sans lui, moins avec lui, camions déjà là compris
  const vueG=(w,P)=>{const C=P.C||(P.C=new Carte(w)),F=P.F||(P.F=new Futur(C,{queue:0,hd:4,lnD:0,ecart:5})),{N}=w,D=C.danger(w.vent),Hg=Math.min(60,w.c.T-w.t),id0=snap++;
    for(const a of P.ag){if(a.drone||!a.R||!a.R.length)continue;const pd=a.B.proba(true),c=w.ca[a.i];
      a.R.forEach((g,q)=>{const moi=P.vise(a,g),eu=P.ag.filter(b=>!b.drone&&b!==a&&b.cible>=0&&a.id[b.cible]===q),eux=eu.map(b=>w.ca[b.i]),Pl=eu.map(b=>({k:1,c:b.cible}));
        const x=K.traitsG(w,C,D,g,a.vu,pd,c,moi,eux),pres=new Set();for(const i of g.cases)w.autour(i,2,j=>{if(w.feu[j])pres.add(j);});
        let G=0,G2=0;if(pres.size){const E={feu:new Uint8Array(N),fuel:w.fuel,mou:w.mouille};for(const j of pres)E.feu[j]=w.feu[j];
          for(let k=0;k<S;k++){const z=k+97*id0+13*q;const v=.1*(F.un(E,eux,Pl,z,Hg,w.vent)-F.un(E,[...eux,c],[...Pl,{k:1,c:moi}],z,Hg,w.vent));G+=v/S;G2+=v*v/S;}}
        const fen=Buffer.from(Uint8Array.from(K.fenetre(w,g,a.vu,pd,.4,c,moi,eux),v=>Math.round(v*255))).toString('base64');lignes.push({c:c0.i,t:w.t,s:id0*10+a.i,q,x,fen,v:w.vent,G,Gp:P.gainSim(a,g,q,a.id),sd:Math.sqrt(Math.max(0,G2-G*G)),vrai:pres.size,ici:a.cible>=0&&a.id[a.cible]===q?1:0});});}};
  const c0=c;const w=M.episode(c,c.cle,w=>{const P=pol(w,o);return P;},undefined,vue);return{lignes,ret:w.bilan().ret};}
if(!isMainThread){const{charge}=require('./cartes');let Kc={};parentPort.on('message',({seed,i,nom,o,mode})=>{Kc[seed]=Kc[seed]||charge('default',seed);const c={...Kc[seed][i],i};parentPort.postMessage(etudie(c,nom,o,mode));});}
else{const[,,seed='404',n='300',nom='classique',os='{}',mode='foyer']=process.argv,o=JSON.parse(os),nw=require('os').cpus().length-2;let k=0,fini=0,ret=0;
  const out=fs.createWriteStream(path.join(__dirname,`../donnees/${mode==='gain'?'gain':'criticite'}-${seed}.jsonl`));out.write(JSON.stringify({traits:mode==='gain'?K.TRAITS_G:traits,S,PAS_T,seed:+seed,nom,o,mode})+'\n');const t0=Date.now();
  for(let q=0;q<Math.min(nw,+n);q++){const wk=new Worker(__filename);const go=()=>{if(k>=+n){wk.terminate();return;}wk.postMessage({seed:+seed,i:k++,nom,o,mode});};
    wk.on('message',r=>{for(const l of r.lignes)out.write(JSON.stringify(l)+'\n');ret+=r.ret;fini++;if(fini%25===0)console.log(fini,'parties',((Date.now()-t0)/1000).toFixed(0)+' s, score moyen',(ret/fini).toFixed(2));if(fini===+n){out.end();console.log('fini');}go();});wk.on('error',e=>{console.error(e);process.exit(1);});go();}}
