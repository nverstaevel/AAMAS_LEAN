# Joue des parties au hasard (biaisé) avec le moteur d'origine, et note la carte, les actions, les tirages et les états.
import sys,json,numpy as np; sys.path.insert(0,'../depot'); from gridcraft import GridcraftConfig,GridcraftEnv; from gridcraft.constants import Item
class Esp:
    def __init__(s,r): s.r=r; s.L=[]
    def random(s,*a): v=s.r.random(*a); s.L.append(float(v)); return v
    def integers(s,a,b): v=int(s.r.integers(a,b)); s.L.append(v); return v
    def permutation(s,n): v=s.r.permutation(n); s.L.append([int(x) for x in v]); return v
out=[]
for g in range(60):
    c=dict(width=16,height=16,num_agents=4,max_mobs=6,mob_spawn_rate=5,mob_spawn_grace_steps=10,max_steps=400); env=GridcraftEnv(GridcraftConfig(**c)); env.reset(seed=g); w=env.world
    if g%2: 
        for a in w.agents.values():
            for it in (Item.STICK,Item.STONE,Item.APPLE,Item.WOOD): w._step_events={}; a.inventory[it]=6; a.inventory_order.append(it)
            a.hp=20
    P=dict(ter=(w.terrain==1).astype(int).ravel().tolist(),blo=w.blocks.ravel().astype(int).tolist(),pos=[[a.x,a.y] for a in w.agents.values()],dote=g%2,act=[],tir=[],etat=[]); E=Esp(w.rng); w.rng=E; r=np.random.default_rng(g); 
    p=np.array([1,3,3,3,3,6,3,9,2,2,2,1,2,1,2,.4,.4,.4,.4]); p/=p.sum()
    while True:
        act={a:int(r.choice(19,p=p)) for a in env.possible_agents}; E.L=[]; _,R,te,tr,_=env.step(act); P['act'].append(list(act.values())); P['tir'].append(E.L)
        P['etat'].append([[a.x,a.y,a.hp,a.hunger,int(a.alive),-1 if a.equipped is None else int(a.equipped)]+[a.inventory.get(i,0) for i in Item] for a in w.agents.values()]+[[m.x,m.y,m.hp] for m in w.mobs]+[[round(sum(R.values()),6)]])
        if all(te.values()) or all(tr.values()): break
    out.append(P)
json.dump(out,open('trace.json','w')); print(len(out),sum(len(p['act']) for p in out),'tours')
