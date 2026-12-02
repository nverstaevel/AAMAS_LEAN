// Entraînement PPO. node ppo.js sortie.json graine pas cacheurs=(net|amas|fichier) chercheurs=(net|fichier) [initH] [bonus] [options jeu]
const fs=require('fs');const src=f=>fs.readFileSync(__dirname+'/'+f,'utf8');
const L=new Function(src('jeu.js')+src('amas.js')+src('reseau.js')+';return {alea,Partie,CacheursAMAS,Reseau,CampAppris,observer,manoeuvre,tirage,NOBS,NACH,NACS,GARDE,NH,NS,NJ}')();
const {alea,Partie,CacheursAMAS,Reseau,CampAppris,observer,manoeuvre,tirage,NOBS,NACH,NACS,GARDE,NH,NJ}=L;module.exports=L;
const lire=f=>{const j=JSON.parse(fs.readFileSync(f));const mk=(o,na)=>{if(!o)return null;const b=Buffer.from(o,'base64');const n=new Reseau(NOBS,na,j.nh);n.w.set(new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)));return n;};return {H:mk(j.H,NACH),S:mk(j.S,NACS),j};};L.lire=lire;
const enc=n=>n?Buffer.from(n.w.buffer.slice(0)).toString('base64'):null;
class Adam{constructor(n,lr){this.m=new Float32Array(n);this.v=new Float32Array(n);this.t=0;this.lr=lr;}pas(w,g){this.t++;let s=0;for(let i=0;i<g.length;i++)s+=g[i]*g[i];const c=Math.min(1,.5/Math.sqrt(s)),a=1-Math.pow(.9,this.t),b=1-Math.pow(.999,this.t);for(let i=0;i<g.length;i++){const x=g[i]*c;this.m[i]=.9*this.m[i]+.1*x;this.v[i]=.999*this.v[i]+.001*x*x;w[i]-=this.lr*(this.m[i]/a)/(Math.sqrt(this.v[i]/b)+1e-5);}}}
class Apprenti{
 constructor(net,rnd,lr,ent){this.net=net;this.rnd=rnd;this.opt=new Adam(net.n,lr);this.ent=ent;this.g=new Float32Array(net.n);this.vide();}
 vide(){this.O=[];this.A=[];this.P=[];this.V=[];this.Adv=[];this.Ret=[];}
 maj(ep,mb,clip){const N=this.A.length,net=this.net,{no,nh,na}=net,X=this.O,pr=new Float32Array(na),d2=new Float32Array(nh),d1=new Float32Array(nh),dz=new Float32Array(na+1);let mu=0,sd=0;for(const a of this.Adv)mu+=a;mu/=N;for(const a of this.Adv)sd+=(a-mu)**2;sd=Math.sqrt(sd/N)+1e-6;const id=[...Array(N).keys()];let Hs=0;
  for(let e=0;e<ep;e++){for(let i=N-1;i>0;i--){const j=this.rnd()*(i+1)|0;const t=id[i];id[i]=id[j];id[j]=t;}
   for(let s=0;s+mb<=N;s+=mb){const g=this.g;g.fill(0);for(let q=0;q<mb;q++){const i=id[s+q],x=X[i],a=this.A[i];net.passe(x);net.probas(pr);const ad=(this.Adv[i]-mu)/sd,r=pr[a]/this.P[i];let H=0;for(let b=0;b<na;b++)H-=pr[b]*Math.log(pr[b]+1e-9);Hs+=H;
     const actif=ad>=0?r<1+clip:r>1-clip;const c=actif?-ad*r:0;for(let b=0;b<na;b++)dz[b]=(c*((b===a?1:0)-pr[b])+this.ent*pr[b]*(Math.log(pr[b]+1e-9)+H))/mb;dz[na]=.5*(net.out[na]-this.Ret[i])/mb;
     let k=(no+1)*nh+(nh+1)*nh;d2.fill(0);for(let b=0;b<=na;b++){const z=dz[b];for(let h=0;h<nh;h++){g[k+h]+=z*net.h2[h];d2[h]+=z*net.w[k+h];}k+=nh;g[k++]+=z;}
     k=(no+1)*nh;d1.fill(0);for(let h=0;h<nh;h++){const z=d2[h]*(1-net.h2[h]*net.h2[h]);for(let b=0;b<nh;b++){g[k+b]+=z*net.h1[b];d1[b]+=z*net.w[k+b];}k+=nh;g[k++]+=z;}
     k=0;for(let h=0;h<nh;h++){const z=d1[h]*(1-net.h1[h]*net.h1[h]);for(let b=0;b<no;b++)g[k+b]+=z*x[b];k+=no;g[k++]+=z;}}
    this.opt.pas(net.w,g);}}
  const r={n:N,H:Hs/(N*ep)};this.vide();return r;}
}
if(require.main===module){
 const [,,out,graine,pasS,ch,cs,iH,bonusS,optS]=process.argv,LR=+(process.env.LR||4e-4),ENT=+(process.env.ENT||.012),pas=+pasS,bonus=+(bonusS||0),opt=optS?JSON.parse(optS):{},rnd=alea(+graine*7919+13),nh=64;
 const apH=ch==='net',apS=cs==='net';let H=null,S=null;
 if(apH)H=(iH&&iH!=='-')?lire(iH).H:new Reseau(NOBS,NACH,nh).init(rnd);const fixe=apH?null:require('./eval.js').camp(ch,rnd,'H');
 if(apS)S=(iH&&iH!=='-'&&lire(iH).S)?lire(iH).S:new Reseau(NOBS,NACS,nh).init(rnd);else if(cs!=='amas')S=lire(cs).S;
 const AH=apH?new Apprenti(H,rnd,LR,ENT):null,AS=apS?new Apprenti(S,rnd,LR,ENT):null,GA=.99,LA=.95,EPI=48,log=[];
 const passe=[];let vu=0,tot=0,frac=0,ferme=0,part=0,it=0,n=0;const pr=new Float32Array(24);const t0=Date.now();
 while(n<pas){it++;
  // ancien adversaire, parfois, pour ne pas oublier
  const eco=!!opt.chasse0;let Hj=H,Sj=S,trH=apH,trS=apS;if(apH&&apS&&passe.length&&rnd()<.3){const q=passe[rnd()*passe.length|0];if(rnd()<.5){Sj=q.S;trS=false;}else{Hj=q.H;trH=false;}}
  const tampH=[],tampS=[];
  for(let e=0;e<EPI;e++){const G=new Partie(rnd,opt.mix&&rnd()<.6?{...opt,ouvertures:3,caisses:4}:opt),am=fixe;if(am)am.debut(G);const cour=[null,null,null,null],traj=[[],[],[],[]],g=[0,0,0,0];let pot=0;
   while(!G.fini){const act=[0,0,0,0];for(let p=0;p<NJ;p++){if(p<NH&&am){act[p]=am.agir(G,p);continue;}if(p>=NH&&G.t<G.prepa)continue;const net=p<NH?Hj:Sj;let b=-1;if(cour[p]&&g[p]>0){b=manoeuvre(G,p,cour[p].a);g[p]--;if(b===0)b=-1;}
     if(b<0){const o=new Float32Array(NOBS);observer(G,p,o);net.passe(o);net.probas(pr);const a=tirage(pr,net.na,rnd());cour[p]={o,a,p:pr[a],v:net.out[net.na],r:0};traj[p].push(cour[p]);g[p]=GARDE-1;b=manoeuvre(G,p,a);}act[p]=b;}
    let r=G.tour(act)*.1;let rb=0;if(bonus){let f=G.rampeSure()?1:0;for(let j=0;j<G.no;j++)if(G.bouchee(j))f++;if(f===G.no+1&&G.dedans[G.pos[0]]&&G.dedans[G.pos[1]])f+=1;if(G.t<=G.prepa){const np=bonus*f;rb=np-pot;pot=np;}}
    for(let p=0;p<NJ;p++)if(cour[p])cour[p].r+=p<NH?r+rb:-r;if(G.t===G.prepa&&G.ferme())ferme++;}
   tot++;if(G.vu)vu++;frac+=G.chasse?G.vus/G.chasse:0;part+=(G.rampeSure()?1:0)+G.ouv.filter((_,j)=>G.bouchee(j)).length;
   for(let p=0;p<NJ;p++){const ap=p<NH?(trH?AH:null):(trS?AS:null);if(!ap)continue;n+=traj[p].length;let adv=0,nv=0;for(let i=traj[p].length-1;i>=0;i--){const x=traj[p][i],d=x.r+GA*nv-x.v;adv=d+GA*LA*adv;nv=x.v;ap.O.push(x.o);ap.A.push(x.a);ap.P.push(x.p);ap.V.push(x.v);ap.Adv.push(adv);ap.Ret.push(adv+x.v);}}}
  const f=n/pas;if(trH){AH.opt.lr=LR*(1-.8*f);AH.ent=ENT*(1-.7*f);AH.maj(3,256,.2);}if(trS){AS.opt.lr=LR*(1-.8*f);AS.ent=ENT*(1-.7*f);AS.maj(3,256,.2);}
  if(it%60===0){if(apH&&apS){const cp=x=>{const y=new Reseau(x.no,x.na,x.nh);y.w.set(x.w);return y;};passe.push({H:cp(H),S:cp(S)});if(passe.length>20)passe.splice(passe.length>>1,1);}
   log.push([n,+(vu/tot).toFixed(3),+(frac/tot).toFixed(3),+(ferme/tot).toFixed(3),+(part/tot).toFixed(2)]);if(it%240===0)console.log(out,n,'parties',tot,'vu',(100*vu/tot).toFixed(1),'temps vu',(100*frac/tot).toFixed(1),'fort fermé',(100*ferme/tot).toFixed(1),((Date.now()-t0)/1000|0)+'s');vu=tot=frac=ferme=part=0;fs.writeFileSync(out,JSON.stringify({nh,H:enc(H),S:enc(S),parties:it*EPI,log}));}
 }
 fs.writeFileSync(out,JSON.stringify({nh,H:enc(H),S:enc(S),parties:it*EPI,log}));console.log(out,'fini',it*EPI,'parties',((Date.now()-t0)/1000|0)+'s');
}
