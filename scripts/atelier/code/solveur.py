# lit un état résiduel par ligne (JSON), rend un plan par ligne.
import sys,json
from ortools.sat.python import cp_model
def resout(E):
    m=cp_model.CpModel();N=E["N"];H=int(max(E["dispo"]+E["tete"])+sum(max(a[1] for a in x) for x in E["alt"]))+1
    S=[];F=[];X=[];M=[[] for _ in range(E["m"])]
    for v in range(N):
        s=m.NewIntVar(int(E["tete"][v]),H,"");f=m.NewIntVar(0,H,"");S.append(s);F.append(f);L=[]
        for k,p in E["alt"][v]:
            b=m.NewBoolVar("");M[k].append(m.NewOptionalIntervalVar(s,p,f,b,""));m.Add(s>=int(E["dispo"][k])).OnlyEnforceIf(b);L.append((k,b))
        m.AddExactlyOne(b for _,b in L);X.append(L)
        if E["jp"][v]>=0:m.Add(s>=F[E["jp"][v]])
    for k in range(E["m"]):m.AddNoOverlap(M[k])
    C=m.NewIntVar(-10**7,10**7,"")
    for v in range(N):
        if E["js"][v]<0:m.Add(C>=F[v]+int(E["q0"][v]))
    fins=[F[v]+int(E["q0"][v]) for v in range(N) if E["js"][v]<0]
    m.Minimize(C*(len(fins)*H if E.get("lex") else 1)+(sum(fins) if E.get("lex") else 0))
    if E.get("hint"):
        for v in range(N):
            m.AddHint(S[v],int(E["hint"]["r"][v]))
            for k,b in X[v]:m.AddHint(b,k==E["hint"]["mach"][v])
    s=cp_model.CpSolver();s.parameters.max_time_in_seconds=E["sec"];s.parameters.num_workers=E.get("w",8);st=s.Solve(m)
    if st not in(cp_model.OPTIMAL,cp_model.FEASIBLE):return None
    return dict(s=[s.Value(x) for x in S],mach=[next(k for k,b in L if s.Value(b)) for L in X],C=s.ObjectiveValue(),lb=s.BestObjectiveBound(),opt=st==cp_model.OPTIMAL,t=s.WallTime())
for l in sys.stdin:
    if l.strip():print(json.dumps(resout(json.loads(l))),flush=True)
