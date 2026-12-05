# La courbe d'apprentissage, dessinée à partir de resultats/apprentissage.json. Appelé par assemble.py.
import json
def courbe(f='resultats/apprentissage.json'):
    d=json.load(open(f));W,H,g,dr,h,b=760,400,52,150,40,48;X0,X1,Y0,Y1=0,250,-35,-26
    x=lambda v:g+(v-X0)/(X1-X0)*(W-g-dr);y=lambda v:h+(Y1-v)/(Y1-Y0)*(H-h-b);n=lambda v:('%.1f'%v).rstrip('0').rstrip('.');fr=lambda v:('−%.1f'%-v).replace('.',',')
    t=lambda X,Y,s,c='--muted',a='start',p=400,z=13:f'<text x="{n(X)}" y="{n(Y)}" text-anchor="{a}" style="fill:var({c});font-size:{z}px;font-weight:{p}">{s}</text>'
    o=[]
    for v in range(-35,-25,2):o.append(f'<line x1="{g}" x2="{W-dr}" y1="{n(y(v))}" y2="{n(y(v))}" style="stroke:var(--line);stroke-width:1"/>'+t(g-8,y(v)+4,f'−{-v}',a='end'))
    for v in range(0,251,50):o.append(t(x(v),H-b+20,str(v),a='middle'))
    o.append(t(x(125),H-6,'Millions de tours joués par PPO, étapes retenues bout à bout',a='middle')+t(g-40,18,'Score de mise au point (zéro est parfait)'))
    for v,s in [(-27.66,'AMAS, rôles connus'),(-28.39,'AMAS, rôles inconnus'),(-35.18,'Référence officielle')]:
        o.append(f'<line x1="{g}" x2="{W-dr}" y1="{n(y(v))}" y2="{n(y(v))}" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:6 4"/>'+t(W-dr+8,y(v)+4,s,'--fg'))
    deb=0;P=[]
    for i,e in enumerate(d['etapes']):
        m=[(deb+q[0]/1e6,q[1]) for q in e['mesures']];P+=[m]
        if i==1:ab=[(deb+q[0]/1e6,q[1]) for q in d['abandonne']['mesures']]
        if i:o.append(f'<line x1="{n(x(deb))}" x2="{n(x(deb))}" y1="{h}" y2="{H-b}" style="stroke:var(--line);stroke-width:1.5"/>')
        deb=m[-1][0]
    def lisse(m):return [(q[0],sum(r[1] for r in m[max(0,i-2):i+3])/len(m[max(0,i-2):i+3])) for i,q in enumerate(m) if i<1 or i==len(m)-1 or m[i+1][0]-q[0]>1]
    L=lambda m,s:'<polyline points="'+' '.join(f'{n(x(a))},{n(y(c))}' for a,c in m)+f'" style="fill:none;stroke-linejoin:round;stroke-linecap:round;{s}"/>'
    o.append(L(lisse(ab),'stroke:var(--series-2);stroke-width:2'));q=lisse(ab)[-1];o.append(t(x(q[0])+8,y(q[1])+4,'prolongé sans jumelles : abandonné','--fg'))
    for m in P:o+=[f'<circle cx="{n(x(a))}" cy="{n(y(c))}" r="2.5" style="fill:var(--series-1);fill-opacity:.45"/>' for a,c in m]
    tout=[L(lisse(m),'stroke:var(--series-1);stroke-width:2.5') for m in P];o+=tout;o.append(t(W-dr+8,y(lisse(P[-1])[-1][1])+4,'PPO','--fg',p=600))
    for i,s in enumerate(['1','2','3']):
        a=P[i][0][0];o.append(t(x(a)+5,h+12,s,'--fg',p=600))
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Courbe d\'apprentissage : PPO part de −34,2, passe la référence officielle, gagne deux points avec les parties jumelles, puis progresse lentement jusqu\'à environ −29,8, sous les deux équipes de l\'AMAS." style="display:block;width:100%;min-width:560px;height:auto;font-family:var(--font-body)">'+''.join(o)+'</svg>'
if __name__=='__main__':print(courbe())
