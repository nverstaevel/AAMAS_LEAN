import json,statistics as st,re
src=open('code/bilan.py').read().split("print(len(R)")[0];exec(src)
T=json.load(open('temoins.json'))
def duel(L,a,b):
    d=[a(n)-b(n) for n in L];return f'gagne {sum(x<0 for x in d)} égal {sum(x==0 for x in d)} perd {sum(x>0 for x in d)}'
am=lambda n:R[n]['amas5'][0];am1=lambda n:st.mean(R[n]['amas1'])
e=lambda L,f:round(sum(100*(f(n)/bks(n)[0]-1) for n in L)/len(L),2)
G={**F,'RESERVEES':[n for f in('behnke','barnes','edata','rdata','vdata') for n in F[f]]}
for f,L in G.items():
    print(f,len(L),'amas1',e(L,am1),'cp1+départ',e(L,lambda n:T[n]['cph1']),'| amas5',e(L,am),'cp5+départ',e(L,lambda n:T[n]['cph5']),'| 5s amas/cp:',duel(L,am,lambda n:T[n]['cph5']))
for J in(10,20,50,100,0):
    L=[n for n in F['behnke'] if J in(0,D[n]['jobs'])];print('behnke',J,{'amas divers':e(L,am),'amas uniforme':e(L,lambda n:T[n]['amas uniforme']),'tabou divers':e(L,lambda n:T[n]['tabou divers']),'tabou uniforme':e(L,lambda n:R[n]['tabou5'][0]),'cp':e(L,lambda n:T[n]['cph5'])})
L=F['behnke']
for a,b in(('amas','tabou divers'),('amas','amas uniforme'),('amas uniforme','tabou5')):
    g=lambda k:(am if k=='amas' else (lambda n:R[n]['tabou5'][0]) if k=='tabou5' else (lambda n:T[n][k]));print(a,'contre',b,duel(L,g(a),g(b)))
