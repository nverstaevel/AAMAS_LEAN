import json,statistics as st,re
R=json.load(open('final.json'));B={x['instance']:x for x in json.load(open('bks.json'))};D={x['name']:x for x in json.load(open('depot/instances.json'))}
F=json.load(open('familles.json'));ib={n:'behnke%d'%(i+1) for i,n in enumerate(F['behnke'])}
def bks(n):
    h=re.match(r'^([erv])-(.*)$',n);k=h[2].replace('mt','ft')+'_'+h[1]+'data' if h else n+'a' if n.startswith('dpp') else ib.get(n,n);return B[k]['upper_bound'],B[k]['size']
def vieux(n):x=D[n];return x['optimum'] or x['bounds']['upper']
print(len(R),'instances sur',sum(map(len,F.values())))
for n in list(F['behnke'])[:60:15]:
    if n in R:print(n,D[n]['jobs'],D[n]['machines'],bks(n),vieux(n),R[n]['amas5'],R[n]['cp5'])
meth=[('meilleure règle',lambda x:min(x['regles'].values())),('agents seuls',lambda x:x['seul'])]+[(m,lambda x,m=m:(st.mean(x[m]) if isinstance(x[m],list) else x[m])) for m in('amas1','tabou1','cp1','amas5','tabou5','cp5')]
def tab(nom,L,ref):
    if not L:return
    print('\n'+nom,len(L))
    for m,f in meth:
        v=[(f(R[n]),ref(n)) for n in L];ok=[(a,b) for a,b in v if a is not None] or [(9,1)];print(f'  {m:16}',round(sum(100*(a/b-1) for a,b in ok)/len(ok),2),'' if len(ok)==len(v) else f'({len(v)-len(ok)} sans solution)')
    for a,b in(('amas5','tabou5'),('amas5','cp5'),('amas1','cp5'),('amas1','tabou1')):
        g=lambda n,k:st.mean(R[n][k]) if isinstance(R[n][k],list) else (R[n][k] or 1e9);d=[g(n,a)-g(n,b) for n in L];print(f'  {a} contre {b}: gagne {sum(x<0 for x in d)} égal {sum(x==0 for x in d)} perd {sum(x>0 for x in d)}')
for f,L in F.items():
    L=[n for n in L if n in R];tab(f+' / valeurs à jour',L,lambda n:bks(n)[0])
    if L and f!='behnke':print('  réf. 2012 (articles) amas1',round(sum(100*(st.mean(R[n]['amas1'])/vieux(n)-1) for n in L)/len(L),2),'amas5',round(sum(100*(R[n]['amas5'][0]/vieux(n)-1) for n in L)/len(L),2))
res=[n for f in('behnke','barnes','edata','rdata','vdata') for n in F[f] if n in R];tab('TOUTES RESERVEES',res,lambda n:bks(n)[0])
for J in(10,20,50,100):tab(f'behnke {J} pièces',[n for n in F['behnke'] if n in R and D[n]['jobs']==J],lambda n:bks(n)[0])
