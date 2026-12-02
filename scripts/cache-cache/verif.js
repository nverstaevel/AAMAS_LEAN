const {L}=require('./eval.js');const {alea,Partie,CacheursAMAS,NH,NJ}=L;
let forts=0,perces=0,coups=0,reg=0,regKo=0,sansCaisses=0,surf=0;
for(let s=1;s<=1500;s++){const r=alea(s+5e6),G=new Partie(r,s%3?{}:{ouvertures:3,caisses:4}),A=new CacheursAMAS();A.debut(G);while(G.t<G.prepa)G.tour([A.agir(G,0),A.agir(G,1),0,0]);
 if(G.ferme()){forts++;const K=G.copie();for(let i=0;i<3000;i++){for(let p=NH;p<NJ;p++){coups++;G.jouer(p,r()*13|0);}if(!G.ferme()||G.vuNow()){perces++;break;}}
  // contre-épreuve : on déverrouille les caisses hors du fort quand la rampe est restée dehors
  if(K.opos[K.R]>=0&&!K.dedans[K.opos[K.R]]){let l=0;for(let k=0;k<K.nb;k++)if(!K.ouv.includes(K.opos[k])&&!K.dedans[K.opos[k]]&&K.verrou[k]===1){K.verrou[k]=0;l=1;}if(l){sansCaisses++;for(let i=0;i<400&&!K.dedans[K.pos[2]];i++)for(let p=NH;p<NJ;p++)K.jouer(p,L.parSurfT?0:require('./essai.js').parSurf(K,p));if(K.dedans[K.pos[2]]||K.dedans[K.pos[3]])surf++;}}}
 const D=new Int16Array(180);for(let i=0;i<200;i++){const a=r()*180|0,b=r()*180|0;if(G.opaque(a)||G.opaque(b))continue;if(G.voit(a,b)){reg++;G.dist(a,D);if(D[b]<0)regKo++;}if(G.voit(a,b)!==G.voit(b,a))regKo++;}}
console.log({forts,coups,perces,regards:reg,regardsSansChemin:regKo,fortsSansVerrouDeCaisses:sansCaisses,percesParSurf:surf});
