# Images du rendu d'origine, pour les comparer au portage. usage : exporte-rendu.py preset seed n dossier
import sys,json,base64,numpy as np,jax
from brasier.env import make
from brasier.policies import ScriptedTeam,rollout
from brasier.render import Renderer
pre,seed,n,dest=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
env=make(pre); pol=ScriptedTeam(env); b=lambda a:base64.b64encode(np.asarray(a).tobytes()).decode(); L=[]
for k in jax.random.split(jax.random.PRNGKey(seed),n):
    T,_=jax.jit(lambda k: rollout(env,pol,k))(k); d=np.asarray(T.done); fin=int(np.argmax(d)) if d.any() else len(d)-1; R=Renderer(env,scale=1,hud=False); R0=Renderer(env,scale=1,hud=False,fog=False)
    for t in sorted({0,3,10,fin//4,fin//3,fin//2,2*fin//3,fin}):
        c,p=(jax.tree.map(lambda x:np.asarray(x[j]),T) for j in (t,max(t-1,0)))
        for a,fr,r in ((.5,2*t,R),(1.0,2*t+1,R0)):
            g=lambda s:dict(feu=b(s.intensity.astype(np.uint8)),fuel=b(s.fuel.astype(np.float32)),brule=b(s.burnt.astype(np.uint8)),mou=b(np.minimum(s.wet,255).astype(np.uint8)),vu=b(s.visible.astype(np.uint8)),al=np.flatnonzero(s.poi_age>=0).tolist(),vent=int(s.wind_dir),
                dr=[dict(y=int(q[0]),x=int(q[1]),e=float(e),cap=float(m),ok=bool(o)) for q,e,m,o in zip(s.drone_pos,s.drone_energy,s.drone_capacity,s.drone_alive)],
                ca=[dict(y=int(q[0]),x=int(q[1]),eau=int(e),cap=int(m),droite=int(h)!=3,jet=int(z[0])*env.w+int(z[1]) if z[0]>=0 else -1) for q,e,m,h,z in zip(s.ff_pos,s.ff_water,s.ff_capacity,s.ff_heading,s.ff_spray)])
            L.append(dict(W=env.w,H=env.h,ter=b(c.terrain.astype(np.uint8)),e=g(c),p=g(p),a=a,fr=fr,brume=r.fog,img=b(r.render(c,p,alpha=a,frame=fr))))
json.dump(L,open(f'{dest}/rendu-{pre}-{seed}.json','w'))
