import ast, pickle, sys, json, collections
P={'pandas','numpy','_codecs','copyreg','collections','builtins'}; BAD={'eval','exec','compile','open','__import__','getattr','setattr','input','breakpoint'}
class U(pickle.Unpickler):
    def find_class(self,m,n):
        if m.split('.')[0] not in P or (m=='builtins' and n in BAD): raise pickle.UnpicklingError('refusé '+m+'.'+n)
        if m=='pandas.core.indexes.numeric': import pandas as pd; return pd.Index
        return super().find_class(m,n)
import pandas as pd
try:
    d=U(open('orig/src/human_aware_rl/static/human_data/cleaned/2019_hh_trials_all.pickle','rb')).load()
except Exception as e: print('échec',e); sys.exit()

N={'cramped_room':'cramped_room','asymmetric_advantages':'asymmetric_advantages','coordination_ring':'coordination_ring','random0':'forced_coordination','random3':'counter_circuit'}
A={'[0, -1]':0,'[0, 1]':1,'[1, 0]':2,'[-1, 0]':3,'[0, 0]':4}; H={'onion':1,'dish':2,'soup':3}
import statistics as st
out={}
for (lay,tr),g in d.groupby(['layout_name','trial_id']):
    g=g.sort_values('cur_gameloop'); rows=[]; W=len(ast.literal_eval(g.iloc[0].layout)[0]); lg=ast.literal_eval(g.iloc[0].layout)
    pots=sorted(y*W+x for y,l in enumerate(lg) for x,c in enumerate(l) if c=='P')
    for r in g.itertuples():
        z=json.loads(r.state); ja=ast.literal_eval(r.joint_action); a=[5 if isinstance(q,str) else A[str(q)] for q in ja]
        P=[]
        for p in z['players']:
            o=p['held_object']; P+= [p['position'][1]*W+p['position'][0], A[str(p['orientation'])], H[o['name']] if o else 0]
        ob=[]
        for o in z['objects']:
            i=o['position'][1]*W+o['position'][0]
            if i in pots: ob.append([i,len(o.get('_ingredients',[])),o.get('cooking_tick',-1)])
            else: ob.append([i,H[o['name']]])
        rows.append([P,ob,a,r.reward])
    out.setdefault(N[lay],[]).append({'rows':rows,'grille':lg,'score':float(g.score_total.iloc[0]),'n':len(g),'h':bool(g.player_0_is_human.iloc[0] and g.player_1_is_human.iloc[0])})
json.dump(out,open('humains.json','w'))
for k,v in out.items():
    s400=[sum(r[3] for r in t['rows'][:400]) for t in v]; m=[sum(r[3] for r in t['rows'][800:1200]) for t in v]; tot=[sum(r[3] for r in t['rows'])*400/max(1,t['n']) for t in v]
    print(k,len(v),'tours',st.mean(t['n'] for t in v),'grille',v[0]['grille'],'moy/400',round(st.mean(tot),0),'meilleure',round(max(tot),0),'dernier tiers',round(st.mean(m)),max(m), 'humains',all(t['h'] for t in v))
print(out['cramped_room'][0]['rows'][60])
