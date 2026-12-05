# Le jeu d'origine (JAX, processeur), en paquets de parties. L'équipe apprise choisit une destination par agent tous les K tours ;
# entre deux choix, les automatismes du contrôleur officiel (vol, retour à la batterie basse, trajet, arrosage du feu voisin) l'exécutent.
import jax,jax.numpy as jnp,numpy as np
from brasier.env import make,MOVES
from brasier import terrain as T
from brasier.mapgen import dilate
from brasier.policies import chebyshev_field
from trajets import sait,champs
K=4
class Jeu:
    def __init__(self,preset='default'):
        e=self.env=make(preset);e.get_obs=lambda s:0;self.noms=e.agents;self.D=e.config.n_drones;self.F=e.config.n_firefighters;self.L=e.h//4
        def carte(k):m=e._sample_map(k)[0];return dict(m,hd=chebyshev_field(m['terrain']==T.HOUSE,12).clip(0,13))
        self.cartes=jax.jit(jax.vmap(carte));self.debut=jax.jit(jax.vmap(self._debut));self.tours=jax.jit(jax.vmap(self._tours,(0,0,0,0,0,None)));self.joue=jax.jit(jax.vmap(self._joue))
    # ce que l'équipe sait : la carte, la dernière image vue de chaque case, l'eau qu'elle a versée, l'état et la destination de chaque agent
    def vue(self,e):
        s,bru,re,hd,but=e;u=jnp.uint8;c=self.env.config
        return dict(ter=s.terrain.astype(u),alt=s.elevation.astype(jnp.float16),rech=(dilate(s.terrain==T.WATER)|(s.terrain==T.BASE)),hd=hd.astype(u),vu=s.visible,cru=s.belief_int.astype(u),age=jnp.minimum(s.belief_age,50).astype(u),
            bru=bru,mou=s.wet.astype(u),base=s.base.astype(u),dp=s.drone_pos.astype(u),de=s.drone_energy/s.drone_capacity,dr=re,fp=s.ff_pos.astype(u),fe=s.ff_water/s.ff_capacity,but=but.astype(u),
            vent=s.wind_dir.astype(u),force=s.wind_strength/c.wind_strength_max,t=s.step/c.horizon,feu=s.intensity.astype(u),reste=(s.fuel/10).astype(jnp.float16))   # les deux derniers : pour le critique seul
    def _debut(self,k,m):
        m=dict(m);hd=m.pop('hd');_,s=self.env.reset_from_map(k,m);e=(s,s.burnt&s.visible,jnp.zeros(self.D,bool),hd,jnp.full(self.D+self.F,self.L**2));return e,self.vue(e)
    def _gestes(self,e,but,ch):
        s,_,re,hd,_=e;c=self.env.config;h=self.env.h;L=self.L;B=s.base;mv=jnp.asarray(MOVES)
        def drone(p,en,cap,r,b):
            trip=jnp.abs(B-p).sum();bas=en<(trip/c.drone_dash+2)*(c.drone_hover_cost+c.drone_dash*c.drone_move_cost)+6;ici=jnp.all(p==B);r=(r|bas)&~(ici&(en>=.95*cap))
            d=jnp.where(r|(b>=L*L),B,jnp.stack([b//L,b%L])*4+2)-p;v=jnp.abs(d[0])>=jnp.abs(d[1]);m=jnp.where(v,jnp.abs(d[0]),jnp.abs(d[1]));a=jnp.where(v,jnp.where(d[0]<0,1,2),jnp.where(d[1]<0,3,4));return jnp.where(m==0,0,jnp.where(m>=c.drone_dash,a+4,a)),r
        da,re=jax.vmap(drone)(s.drone_pos,s.drone_energy,s.drone_capacity,re,but[:self.D])
        cout=T.MOVE_COST[s.terrain]
        def camion(p,eau,cd,f):
            q=p+mv;ok=((q>=0)&(q<h)).all(-1);q=jnp.clip(q,0,h-1);I=jnp.where(ok,s.intensity[q[:,0],q[:,1]],0);z=jnp.argmax(jnp.where(I>0,I*10-hd[q[:,0],q[:,1]],-1e6))
            ici=f[p[0],p[1]].astype(jnp.int32);n=jnp.where(ok&(cout[q[:,0],q[:,1]]>0)&(I==0),f[q[:,0],q[:,1]].astype(jnp.int32)+cout[q[:,0],q[:,1]],999)[1:];a=jnp.where((ici>0)&(ici<250)&(n.min()<=ici+6)&(n.min()<250),jnp.argmin(n)+1,0)
            return jnp.where((I>0).any()&(eau>0),5+z,jnp.where(cd>0,0,a))
        return jnp.concatenate([da,jax.vmap(camion)(s.ff_pos,s.ff_water,s.ff_cooldown,ch)]),re
    def _joue(self,ks,e,but,ch):  # K tours avec les mêmes destinations ; une partie finie reste figée
        def un(x,k):
            e,fini,ret=x;a,re=self._gestes(e,but,ch);s,b=e[0],e[1];_,s2,r,d,_=self.env.step_env(k,s,{n:a[i] for i,n in enumerate(self.noms)});e2=(s2,b|(s2.burnt&s2.visible),re,e[3],but)
            return (jax.tree.map(lambda x,y:jnp.where(fini,x,y),e,e2),fini|d['__all__'],ret+jnp.where(fini,0.,r[self.noms[0]])),None
        (e,d,r),_=jax.lax.scan(un,(e,jnp.zeros((),bool),jnp.zeros(())),ks);return e,self.vue(e),r,d
    def _tours(self,k,e,but,ch,i,pool):  # en entraînement : une partie finie laisse place à une nouvelle, sur une carte neuve
        k1,k2=jax.random.split(k);e,_,r,d=self._joue(jax.random.split(k1,K),e,but,ch);ret=-e[0].damage*self.env.config.reward_scale-5*e[0].stats[3]
        e0,_=self._debut(k2,jax.tree.map(lambda x:x[i],pool));e=jax.tree.map(lambda x,y:jnp.where(d,x,y),e0,e);return e,self.vue(e),r,d,ret
# mêmes clés que rollout_final : mêmes cartes, mêmes feux que les autres équipes
def epreuve(jeu,graine,n,agit):
    ks=jax.vmap(jax.random.split)(jax.random.split(jax.random.PRNGKey(graine),n));k0,k1=ks[:,0],ks[:,1];m=jeu.cartes(jax.vmap(lambda k:jax.random.fold_in(k,1))(k0));e,o=jeu.debut(k0,m);H=jeu.env.config.horizon
    Ks=jax.vmap(lambda k:jax.vmap(jax.random.split)(jax.random.split(k,H)))(k1)[:,:,1];Ks=jnp.concatenate([Ks,Ks[:,:K]],1);ret=np.zeros(n);fini=np.zeros(n,bool);bil=[None]*n
    for t in range(0,H,K):
        o=sait(jax.device_get(o));a=np.asarray(agit(o)).astype(np.int32);e,o,r,d=jeu.joue(Ks[:,t:t+K],e,jnp.asarray(a),jnp.asarray(champs(o,a[:,jeu.D:])));ret+=np.where(fini,0,np.asarray(r));nf=np.asarray(d)&~fini
        if nf.any():
            mt=jax.device_get(jax.vmap(jeu.env.metrics)(e[0]))
            for i in np.flatnonzero(nf):bil[i]={k:float(v[i]) for k,v in mt.items()}
        fini|=nf
        if fini.all():break
    return ret,bil
