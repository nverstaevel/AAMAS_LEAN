# entraine.py dossier heures [acteur.safetensors] : PPO à critique centralisé (MAPPO), sur le jeu d'origine. Réglages dans CFG.
# Parties jumelles : M parties partent du même état et subissent le même hasard du feu ; on ne note une équipe que par son écart à la moyenne de ses jumelles.
import sys,time,os,json,numpy as np,jax,jax.numpy as jnp,mlx.core as mx,mlx.nn as nn,mlx.optimizers as opt
from mlx.utils import tree_flatten;from functools import partial
from jeu import Jeu,epreuve,K,sait,champs;from reseau import Acteur,Critique,images
dest,heures=sys.argv[1],float(sys.argv[2]);dep=sys.argv[3] if len(sys.argv)>3 else None;os.makedirs(dest,exist_ok=True)
CFG=dict(B=2048,M=8,T=16,mini=1024,epoques=2,lr=3e-4,gamma=.99,lam=.97,clip=.2,ent=.01,entf=.001,ech=.1,chauffe=0,graine=70001);CFG.update(json.loads(os.environ.get('CFG','{}')));c=type('c',(),CFG);json.dump(dict(CFG,heures=heures,K=K),open(dest+'/reglages.json','w'))
J=Jeu();D=J.D;mx.random.seed(c.graine);rng=np.random.default_rng(c.graine);A,V=Acteur(),Critique()
if dep:A.load_weights(dep);[V.load_weights(f) for f in [os.path.dirname(dep)+'/critique.safetensors'] if os.path.exists(f)]
mx.eval(A.parameters(),V.parameters());print('poids : acteur',sum(v.size for _,v in tree_flatten(A.parameters())),'critique',sum(v.size for _,v in tree_flatten(V.parameters())),flush=True)
oa,ov=opt.Adam(c.lr,eps=1e-5),opt.Adam(c.lr,eps=1e-5);oa.init(A.trainable_parameters());ov.init(V.trainable_parameters());G=lambda o:{k:mx.array(v) for k,v in o.items()}
@partial(mx.compile,inputs=[A.state,V.state,mx.random.state],outputs=[mx.random.state])
def tire(o):X=images(o,True);l=A(o,X);a=mx.random.categorical(l);lp=l-mx.logsumexp(l,-1,keepdims=True);return a,mx.take_along_axis(lp,a[...,None],-1)[...,0],V(o,X)
@partial(mx.compile,inputs=[A.state])
def meilleur(o):return A(o,images(o)).argmax(-1)
def perteA(o,X,a,lp0,adv,ent):
    l=A(o,X);lp=l-mx.logsumexp(l,-1,keepdims=True);la=mx.take_along_axis(lp,a[...,None],-1)[...,0];r=mx.exp(la-lp0);g=adv[:,None]
    H=-(mx.exp(lp)*mx.maximum(lp,-50)).sum(-1).mean();return -mx.minimum(r*g,mx.clip(r,1-c.clip,1+c.clip)*g).mean()-ent*H,(H,(r-1-(la-lp0)).mean())
gA=nn.value_and_grad(A,perteA);gV=nn.value_and_grad(V,lambda o,X,R:(V(o,X)-R).square().mean());etat=[A.state,V.state,oa.state,ov.state]
@partial(mx.compile,inputs=etat,outputs=etat)
def pas(o,a,lp0,adv,R,ent):X=images(o,True);(l,(H,kl)),g=gA(o,X,a,lp0,adv,ent);oa.update(A,opt.clip_grad_norm(g,.5)[0]);lv,g=gV(o,X,R);ov.update(V,opt.clip_grad_norm(g,.5)[0]);return H,kl,lv
cle=jax.random.PRNGKey(c.graine)
def suiv(n):global cle;k=jax.random.split(cle,n+1);cle=k[0];return k[1:]
NG=c.B//c.M;rep=lambda x:np.repeat(x,c.M,0)
def neuves():ks=jnp.repeat(suiv(NG),c.M,0);return J.debut(ks,jax.tree.map(lambda x:jnp.repeat(x,c.M,0),J.cartes(suiv(NG))))[0]
copie=jax.jit(lambda e,n,i,m:jax.tree.map(lambda x,y:jnp.where(m.reshape((-1,)+(1,)*(x.ndim-1)),y,x[i]),e,n));voir=jax.jit(jax.vmap(J.vue))
e=neuves();fini=np.zeros(c.B,bool);t0=time.monotonic();it=tot=0;hist=[];best=-1e9;duree=heures*3600;prochain=0;rets=[]
while True:
    fr=min(1,(time.monotonic()-t0)/duree);l=c.lr*max(.03,1-fr);ov.learning_rate=l*min(1,(it+1)/10);oa.learning_rate=l*min(1,max(0,(it+1-c.chauffe)/20));ent=c.ent*(c.entf/c.ent)**fr
    # chaque famille repart de l'état d'une de ses parties encore en cours, ou d'une carte neuve
    vif=~fini.reshape(NG,c.M);src=np.where(vif,rng.random(vif.shape),-1).argmax(1)+np.arange(NG)*c.M;mort=~vif.any(1);e=copie(e,neuves(),jnp.asarray(rep(src)),jnp.asarray(rep(mort)));o=sait(jax.device_get(voir(e)));fini=np.zeros(c.B,bool)
    O,As,L,Vs,Rs,Ds,Fs=[],[],[],[],[],[],[]
    for t in range(c.T):
        a,lp,v=tire(G(o));mx.eval(a,lp,v);a=np.array(a).astype(np.int32);O.append(o);As.append(a);L.append(np.array(lp));Vs.append(np.array(v))
        ks=jnp.repeat(jax.vmap(lambda k:jax.random.split(k,K))(suiv(NG)),c.M,0);e,o,r,d=J.joue(ks,e,jnp.asarray(a),jnp.asarray(champs(o,a[:,D:])));o,r,d=jax.device_get((o,r,d));o=sait(o);Fs.append(fini);Rs.append(np.where(fini,0,r)*c.ech);Ds.append(d|fini)
        if (d&~fini).any():q=d&~fini;rets+=list(-np.asarray(e[0].damage)[q]*.1)
        fini=fini|d
    nv=np.array(tire(G(o))[2]);adv=np.zeros((c.T,c.B),np.float32);g=0;Vs=np.stack(Vs);R=np.zeros_like(adv);h=0
    for t in reversed(range(c.T)):
        nd=1-Ds[t].astype(np.float32);w=1-Fs[t].astype(np.float32);x=(Rs[t]+c.gamma*nv*nd-Vs[t])*w;h=x+c.gamma*.95*nd*h;R[t]=h+Vs[t];f=x.reshape(NG,c.M);m=w.reshape(NG,c.M);k=m.sum(1,keepdims=True);x=((f-(f.sum(1,keepdims=True)-f)/np.maximum(k-1,1)*(k>1))*m).reshape(-1);g=x+c.gamma*c.lam*nd*g;adv[t]=g;nv=Vs[t]
    bon=~np.concatenate(Fs);R=R.reshape(-1)[bon];vv=Vs.reshape(-1)[bon];ev=1-np.var(R-vv)/np.var(R);adv=adv.reshape(-1)[bon];sa=adv.std();adv=np.clip((adv-adv.mean())/(sa+1e-8),-5,5)
    Z={k:np.concatenate([x[k] for x in O])[bon] for k in O[0]};As=np.concatenate(As)[bon];L=np.concatenate(L)[bon];n=len(R);S=[]
    for ep in range(c.epoques):
        P=rng.permutation(n)
        for i in range(0,n-c.mini+1,c.mini):q=P[i:i+c.mini];s=pas({k:mx.array(v[q]) for k,v in Z.items()},mx.array(As[q]),mx.array(L[q]),mx.array(adv[q]),mx.array(R[q]),mx.array(ent));mx.eval(s,etat);S.append([float(x) for x in s])
    it+=1;tot+=n*K;S=np.mean(S,0)
    if it%10==1:print(f'{(time.monotonic()-t0)/60:7.1f} min {tot/1e6:7.2f} M tours  parties {np.mean(rets[-4000:]):7.2f}  entropie {S[0]:.3f} kl {S[1]:.4f} critique {S[2]:.4f} expliqué {ev:.3f} avantage {sa:.3f}',flush=True)
    if time.monotonic()-t0>prochain or fr>=1:
        prochain+=600;r,b=epreuve(J,101,150,lambda o:np.array(meilleur(G(o))));m=r.mean();r2=epreuve(J,101,150,lambda o:np.array(tire(G(o))[0]))[0].mean();hist.append([tot,float(m),float(r2)]);json.dump(hist,open(dest+'/courbe.json','w'))
        print(f'   >>> mise au point : {m:.2f}, au sort {r2:.2f}  maisons perdues {np.mean([x["houses_lost"] for x in b]):.2f} éteints {np.mean([x["extinguished"] for x in b]):.1f} chutes {np.mean([x["crashes"] for x in b]):.2f}',flush=True)
        A.save_weights(dest+'/acteur.safetensors');V.save_weights(dest+'/critique.safetensors')
        if m>best:best=m;A.save_weights(dest+'/meilleur.safetensors')
    if fr>=1:break
