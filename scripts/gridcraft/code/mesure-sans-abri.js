const{banc,fin,DUR}=require('./banc');const X={'8m':DUR,'16m':{...DUR,maxMobs:16,rate:5},'8m 2000':{...DUR,T:2000},'20m 1000':{...DUR,maxMobs:20,rate:3,T:1000}};
(async()=>{for(const[k,c]of Object.entries(X)){console.log('##',k);await banc('ensemble, sur place, sans abri',c,{tmax:60,marge:3,seuil:14,abri:'place'},6,2801,400);}fin();})();
