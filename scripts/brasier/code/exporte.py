# Cartes et épisodes de l'original, pour les rejouer en JavaScript. usage : exporte.py preset seed n dossier [traces]
import sys,json,base64,numpy as np,jax,jax.numpy as jnp
from brasier.env import make
from brasier.policies import ScriptedTeam,rollout,rollout_final
pre,seed,n,dest=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; tr=int(sys.argv[5]) if len(sys.argv)>5 else 0
env=make(pre); keys=jax.random.split(jax.random.PRNGKey(seed),n)
m=jax.jit(jax.vmap(lambda k: env._sample_map(jax.random.fold_in(jax.random.split(k)[0],1))[0]))(keys)
b=lambda a:base64.b64encode(np.asarray(a).tobytes()).decode()
out=[]
for i in range(n):
    out.append(dict(reg=pre,cle=[int(x) for x in np.asarray(keys[i])],ter=b(np.asarray(m['terrain'][i],np.uint8)),alt=b(np.asarray(m['elevation'][i],np.float32)),feux=[int(x) for x in np.flatnonzero(np.asarray(m['ignition'][i]))],base=int(m['base'][i][0])*env.w+int(m['base'][i][1])))
json.dump(out,open(f'{dest}/cartes-{pre}-{seed}.json','w'))
if tr:
    pol=ScriptedTeam(env); T,r=jax.jit(jax.vmap(lambda k: rollout(env,pol,k)))(keys[:tr])
    L=[]
    for i in range(tr):
        g=lambda x:np.asarray(getattr(T,x)[i])
        L.append(dict(feu=b(g('intensity').astype(np.uint8)),fuel=b(g('fuel').astype(np.float32)),mou=b(g('wet').astype(np.uint8)),al=b(g('poi_age').astype(np.int16)),dp=g('drone_pos').tolist(),de=g('drone_energy').tolist(),fp=g('ff_pos').tolist(),fw=g('ff_water').tolist(),cd=g('ff_cooldown').tolist(),vent=g('wind_dir').tolist(),pas=int(g('step').max()),ret=float(np.asarray(r[i]).sum()),deg=float(g('damage')[-1])))
    json.dump(L,open(f'{dest}/traces-{pre}-{seed}.json','w'))
