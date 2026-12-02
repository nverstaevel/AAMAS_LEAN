# Rejoue des suites d'actions dans l'implémentation d'origine et écrit l'état après chaque tour.
import sys, json, types
sys.path.insert(0, 'orig/src')
from overcooked_ai_py.mdp.overcooked_mdp import OvercookedGridworld
NOMS = {'counter_circuit': 'counter_circuit_o_1order'}
A = [(0,-1),(0,1),(1,0),(-1,0),(0,0),'interact']; OR = {a:i for i,a in enumerate(A[:4])}; H = {'onion':1,'dish':2,'soup':3}
out = []
for ep in json.load(open(sys.argv[1])):
    m = OvercookedGridworld.from_layout_name(NOMS.get(ep['carte'], ep['carte']), old_dynamics=True); W = m.width
    s = m.get_standard_start_state(); score = 0; cl = []
    idx = lambda p: p[1]*W+p[0]
    X = [idx(p) for p in m.get_counter_locations()]; P = [idx(p) for p in m.get_pot_locations()]; X.sort(); P.sort()
    for a in ep['actions']:
        s, info = m.get_state_transition(s, (A[a[0]], A[a[1]])); score += sum(info['sparse_reward_by_agent'])
        o = {idx(k): v for k, v in s.objects.items()}
        pot = lambda f: '%d:%d' % (len(o[f].ingredients), o[f]._cooking_tick) if f in o else '0:-1'
        cl.append(','.join(str(idx(p.position)) for p in s.players)+'|'+','.join(str(OR[p.orientation]) for p in s.players)+'|'+','.join(str(H[p.held_object.name]) if p.held_object else '0' for p in s.players)+'|'+''.join(str(H[o[f].name]) if f in o else '0' for f in X)+'|'+','.join(pot(f) for f in P)+'|'+str(score))
    out.append(cl)
json.dump(out, open(sys.argv[2], 'w'))
