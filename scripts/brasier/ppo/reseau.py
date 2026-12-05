# Le réseau (MLX, processeur graphique). L'acteur ne voit que ce que l'équipe sait ; le critique voit tout, et ne sert qu'à l'entraînement.
import mlx.core as mx,mlx.nn as nn,numpy as np
VENT=mx.array([[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1],[1,0],[1,1]],mx.float32);ID=mx.eye(12)
DEMI=mx.bfloat16  # les images et les convolutions en demi-précision, les poids et le reste en 32 bits
C=24;BLOC=4
def images(o,tout=False):  # 24 images de la carte ; 2 de plus pour le critique
    B,H,W=o['ter'].shape;f=lambda x:x.astype(DEMI);b=o['base'].astype(mx.int32);P=lambda x:mx.broadcast_to(f(x)[:,None,None],(B,H,W));v=VENT[o['vent'].astype(mx.int32)]*o['force'][:,None];y=mx.arange(H)
    L=[f(o['alt']),f(o['rech']),f((y==b[:,:1])[:,:,None]&(y==b[:,1:])[:,None]),f(o['hd'])/13,f(o['vu']),f(o['cru'])/3,f(o['age'])/50,f(o['bru']),f(o['mou'])/15,P(v[:,0]),P(v[:,1]),P(o['t'])]
    if tout:L+=[f(o['feu'])/3,f(o['reste'])]
    return mx.concatenate([ID.astype(DEMI)[o['ter'].astype(mx.int32)],mx.stack(L,-1)],-1)
def plie(x,k=BLOC):B,H,W,c=x.shape;return x.reshape(B,H//k,k,W//k,k,c).transpose(0,1,3,2,4,5).reshape(B,H//k,W//k,k*k*c)
def double(x):return mx.repeat(mx.repeat(x,2,1),2,2)
# où sont les agents, et où ils vont : 4 images de 8x8 blocs
def agents(o,D=4):
    p=mx.concatenate([o['dp'],o['fp']],1).astype(mx.int32)//BLOC;L=o['ter'].shape[1]//BLOC;E=mx.eye(L*L+1);q=E[p[...,0]*L+p[...,1]];t=E[o['but'].astype(mx.int32)];z=mx.stack([q[:,:D].sum(1),q[:,D:].sum(1),t[:,:D].sum(1),t[:,D:].sum(1)],-1)[:,:-1];return z.reshape(-1,L,L,4)/2
class Conv(nn.Module):
    def __init__(s,a,b,k,pas=1):super().__init__();c=nn.Conv2d(a,b,k);s.weight,s.bias=c.weight,c.bias;s._p=(pas,k//2)
    def __call__(s,x):return mx.conv2d(x,s.weight.astype(DEMI),s._p[0],s._p[1])+s.bias.astype(DEMI)
class Bloc(nn.Module):
    def __init__(s,n):super().__init__();s.a=Conv(n,n,3);s.b=Conv(n,n,3)
    def __call__(s,x):return x+s.b(nn.relu(s.a(nn.relu(x))))
# 32x32 cases -> 8x8 blocs -> 4x4, puis retour à 8x8 : chaque bloc sait ce qui se passe au loin
class Carte(nn.Module):
    def __init__(s,c,n):super().__init__();s.e=Conv(BLOC**2*c+4,n,1);s.b1=Bloc(n);s.d=Conv(n,n,3,2);s.b2=Bloc(n);s.u=Conv(n,n,1);s.f=Conv(n,n,3)
    def __call__(s,X,o):
        a=s.b1(s.e(mx.concatenate([plie(X),agents(o).astype(DEMI)],-1)));b=nn.relu(s.b2(s.d(nn.relu(a))));g=mx.concatenate([b.mean((1,2)),b.max((1,2))],-1).astype(mx.float32);return nn.relu(s.f(nn.relu(a+s.u(double(b))))).astype(mx.float32),g
def vecteurs(o):  # chaque agent : son numéro, sa place, la caserne, sa réserve, le vent, le temps ; puis place relative et réserve de tous
    H=o['ter'].shape[1];P=mx.concatenate([o['dp'],o['fp']],1).astype(mx.float32)/H;B,n,_=P.shape;E=mx.concatenate([o['de'],o['fe']],1);r=mx.concatenate([o['dr'].astype(mx.float32),mx.zeros(o['fe'].shape)],1);b=o['base'].astype(mx.float32)[:,None]/H;v=(VENT[o['vent'].astype(mx.int32)]*o['force'][:,None])[:,None]
    return mx.concatenate([mx.broadcast_to(mx.eye(n)[None],(B,n,n)),P,b-P,E[...,None],r[...,None],mx.broadcast_to(v,(B,n,2)),mx.broadcast_to(o['t'].astype(mx.float32)[:,None,None],(B,n,1)),(P[:,None]-P[:,:,None]).reshape(B,n,2*n),mx.broadcast_to(E[:,None],(B,n,n))],-1)
def duos(o,D=4):  # chaque agent et chaque bloc : écart, temps de trajet, est-ce ma destination, combien d'autres de mon rôle y vont ; et le bloc : feu connu, maisons, distance aux maisons, ancienneté de la dernière vue
    p=mx.concatenate([o['dp'],o['fp']],1).astype(mx.float32);B,n,_=p.shape;L=o['ter'].shape[1]//BLOC;i=mx.arange(L*L);c=mx.stack([i//L,i%L],-1)*BLOC+1.5;d=(c-p[:,:,None])/16;t=mx.concatenate([mx.abs(d[:,:D]).sum(-1)*8/20,mx.minimum(o['temps'].astype(mx.float32)/60,2)],1)
    m=mx.eye(L*L+1)[o['but'].astype(mx.int32)][...,:-1];a=mx.concatenate([m[:,:D].sum(1,keepdims=True)-m[:,:D],m[:,D:].sum(1,keepdims=True)-m[:,D:]],1);h=lambda x:x.reshape(B,L,BLOC,L,BLOC).astype(mx.float32);k=mx.stack([mx.minimum(h(o['cru']>0).sum((2,4))/4,1),h(o['ter']==4).sum((2,4))/4,h(o['hd']).min((2,4))/13,h(o['age']).mean((2,4))/50],-1).reshape(B,1,L*L,4)
    return mx.concatenate([d,mx.stack([t,m,a],-1),mx.broadcast_to(k,(B,n,L*L,4))],-1)
def demi(l,x):return x.astype(DEMI)@l.weight.T.astype(DEMI)+l.bias.astype(DEMI)
class Tete(nn.Module):  # une par rôle : note chaque bloc, plus « caserne » (drone) ou « remplir » (camion)
    def __init__(s,nv,n,h=64):super().__init__();s.q1=nn.Linear(nv+3*n,128);s.q2=nn.Linear(128,h);s.k=nn.Linear(n,h);s.d=nn.Linear(9,h);s.m=nn.Linear(h,32);s.o=nn.Linear(32,1);s.r=nn.Linear(h,1);s.o.weight=s.o.weight*.05;s.r.weight=s.r.weight*.05;s.garde=mx.array([3.])
    def __call__(s,G,g,v,d,ici,rem):
        B,n,_=v.shape;F=G.reshape(B,-1,G.shape[-1]);x=mx.concatenate([v,mx.broadcast_to(g[:,None],(B,n,g.shape[1])),F[mx.arange(B)[:,None],ici]],-1);q=s.q2(nn.relu(s.q1(x)));h=nn.relu(q[:,:,None].astype(DEMI)+demi(s.k,F)[:,None]+demi(s.d,d))
        return mx.concatenate([s.o(nn.relu(demi(s.m,h)).astype(mx.float32))[...,0]+s.garde*d[...,3],s.r(nn.relu(q))+s.garde*rem],-1)
class Acteur(nn.Module):
    def __init__(s,D=4,F=3,n=64):super().__init__();k=D+F;nv=k+9+3*k;s.carte=Carte(C,n);s.drone=Tete(nv,n);s.camion=Tete(nv,n)
    def __call__(s,o,X):
        D=4;X=X[...,:C];G,g=s.carte(X,o);v=vecteurs(o);d=duos(o);p=mx.concatenate([o['dp'],o['fp']],1).astype(mx.int32)//BLOC;L=G.shape[1];i=p[...,0]*L+p[...,1];r=(o['but']==L*L).astype(mx.float32)[...,None]
        c=s.camion(G,g,v[:,D:],d[:,D:],i[:,D:],r[:,D:]);c=mx.concatenate([mx.where(o['temps']<250,c[...,:-1],-1e9),c[...,-1:]],-1);return mx.concatenate([s.drone(G,g,v[:,:D],d[:,:D],i[:,:D],r[:,:D]),c],1)
class Critique(nn.Module):
    def __init__(s,k=7,n=48):super().__init__();s.carte=Carte(C+2,n);s.a=nn.Linear(4*n+3*k,128);s.b=nn.Linear(128,1)
    def __call__(s,o,X):G,g=s.carte(X,o);k=o['but'].shape[1];P=mx.concatenate([o['dp'],o['fp']],1).astype(mx.float32).reshape(-1,2*k)/32;return s.b(nn.relu(s.a(mx.concatenate([g,G.mean((1,2)),G.max((1,2)),P,o['de'],o['fe']],-1))))[:,0]
