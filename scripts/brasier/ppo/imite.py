# imite.py dossier itérations : point de départ de entraine.py. L'acteur apprend à choisir les destinations du contrôleur fourni avec le jeu
# (drones : secteurs en lignes, puis le front vu ; camions : le feu connu le plus proche et le plus près des maisons),
# y compris dans les situations où sa propre copie le mène (la moitié des parties sont jouées par l'élève).
import sys,os,time,numpy as np,jax,jax.numpy as jnp,mlx.core as mx,mlx.nn as nn,mlx.optimizers as opt
from functools import partial
from brasier import terrain as T;from brasier.mapgen import dilate;from brasier.policies import lawnmower
from jeu import Jeu,epreuve,K,sait,champs;from reseau import Acteur,images
J=Jeu();env=J.env;D,F,L,h=J.D,J.F,J.L,env.h;wp,nwp=lawnmower(h,h,env.n_sectors,env.config.drone_view);yy,xx=jnp.mgrid[0:h,0:h];b=lambda p:p[0]//4*L+p[1]//4
def maitre(e,iw):
    s,bru,_,hd,_=e;feu=s.belief_int>0;front=feu&dilate((T.FLAMMABILITY[s.terrain]>0)&~bru&~feu);vu=jnp.zeros((h,h),bool);A,W=[],[]
    for i in range(D):
        p=s.drone_pos[i];ch=jnp.maximum(jnp.abs(yy-p[0]),jnp.abs(xx-p[1]));z=jnp.where(front&(ch<=3)&~vu,-hd-.3*ch,-1e6);f=z.argmax();vu=vu|(ch<=3);w=iw[i];q=wp[i,w];w=jnp.where(b(q)==b(p),(w+1)%nwp[i],w);A.append(jnp.where(z.max()>-1e5,b((f//h,f%h)),b(wp[i,w])));W.append(w)
    pris=jnp.zeros((h,h),bool)
    for j in range(F):
        p=s.ff_pos[j];z=jnp.where(feu&~pris,2.*(jnp.abs(yy-p[0])+jnp.abs(xx-p[1]))+4*hd,1e6);f=z.argmin();t=(f//h,f%h);a=z.min()<1e5;sec=s.ff_water[j]==0;A.append(jnp.where(sec,L*L,jnp.where(a,b(t),b(p))));pris=pris|(((yy-t[0])**2+(xx-t[1])**2<=4)&a&~sec)
    return jnp.stack(A).astype(jnp.int32),jnp.stack(W)
maitres=jax.jit(jax.vmap(maitre));G=lambda o:{k:mx.array(v) for k,v in o.items()}
if __name__=='__main__':
    dest,IT=sys.argv[1],int(sys.argv[2]);os.makedirs(dest,exist_ok=True);B,TT=1024,16;mx.random.seed(5);rng=np.random.default_rng(5);A=Acteur();mx.eval(A.parameters());oa=opt.Adam(1e-3);oa.init(A.trainable_parameters());etat=[A.state,oa.state]
    def perte(o,X,a):l=A(o,X);l=l-mx.logsumexp(l,-1,keepdims=True);q=l.argmax(-1)==a;return -mx.maximum(mx.take_along_axis(l,a[...,None],-1)[...,0],-12).mean(),(q[:,:D].mean(),q[:,D:].mean())
    g=nn.value_and_grad(A,perte)
    @partial(mx.compile,inputs=etat,outputs=etat)
    def pas(o,a):(l,q),z=g(o,images(o),a);oa.update(A,opt.clip_grad_norm(z,.5)[0]);return l,q[0],q[1]
    @partial(mx.compile,inputs=[A.state])
    def meilleur(o):return A(o,images(o)).argmax(-1)
    cle=jax.random.PRNGKey(50005)
    def suiv(n):
        global cle
        k=jax.random.split(cle,n+1);cle=k[0];return k[1:]
    # le contrôleur lui-même, joué avec les automatismes
    ks=jax.vmap(jax.random.split)(jax.random.split(jax.random.PRNGKey(101),150));m=J.cartes(jax.vmap(lambda k:jax.random.fold_in(k,1))(ks[:,0]));e,o=J.debut(ks[:,0],m);iw=jnp.zeros((150,D),int);fini=np.zeros(150,bool);R=np.zeros(150)
    for t in range(0,250,K):o=jax.device_get(o);a,iw=maitres(e,iw);e,o,r,d=J.joue(jax.random.split(suiv(1)[0],(150,K)),e,a,jnp.asarray(champs(o,np.asarray(a)[:,D:])));R+=np.where(fini,0,np.asarray(r));fini|=np.asarray(d)
    print('contrôleur, joué par destinations :',R.mean().round(2),flush=True)
    pool=J.cartes(suiv(4096));e,o=J.debut(suiv(B),jax.tree.map(lambda x:x[:B],pool));o=sait(jax.device_get(o));iw=jnp.zeros((B,D),int);t0=time.monotonic()
    for it in range(IT):
        if it%8==7:pool=J.cartes(suiv(4096))
        eleve=np.arange(B)>=B/(2 if it>IT//10 else 1);O,As,S=[],[],[]
        for t in range(TT):
            a,iw=maitres(e,iw);a=np.asarray(a);x=np.where(eleve[:,None],np.array(meilleur(G(o))).astype(np.int32),a);O.append(o);As.append(a);e,o,r,d,_=J.tours(suiv(B),e,jnp.asarray(x),jnp.asarray(champs(o,x[:,D:])),jnp.asarray(rng.integers(0,4096,B)),pool);iw=jnp.where(d[:,None],0,iw);o=sait(jax.device_get(o))
        Z={k:np.concatenate([x[k] for x in O]) for k in O[0]};As=np.concatenate(As);n=len(As);P=rng.permutation(n);oa.learning_rate=1e-3*max(.03,1-it/IT)
        for i in range(0,n,512):q=P[i:i+512];s=pas({k:mx.array(v[q]) for k,v in Z.items()},mx.array(As[q]));mx.eval(s,etat);S.append([float(v) for v in s])
        if it%20==0:print(f'{(time.monotonic()-t0)/60:.1f} min, itération {it}, perte et accord (drones, camions)',np.mean(S,0).round(3),flush=True)
    A.save_weights(dest+'/acteur.safetensors');r,_=epreuve(J,101,150,lambda o:np.array(meilleur(G(o))));print('copie :',r.mean().round(2),flush=True)
