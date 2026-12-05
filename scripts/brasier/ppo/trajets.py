import ctypes,os,subprocess,tempfile,numpy as np
from concurrent.futures import ThreadPoolExecutor
D=os.path.dirname(os.path.abspath(__file__));_l=os.path.join(tempfile.gettempdir(),f'trajets-brasier-{os.getuid()}.dylib');subprocess.run(['clang','-O3','-mcpu=native','-shared','-fPIC','-o',_l,D+'/trajets.c'],check=True);_c=ctypes.CDLL(_l);_t=ThreadPoolExecutor(8)
u=lambda a:np.ascontiguousarray(a).astype(np.uint8);p=lambda a,i:a[i:].ctypes.data_as(ctypes.c_void_p)
def _par(f,E,n,reste,R):m=max(1,(n+31)//32);list(_t.map(lambda i:f(*[p(a,i) for a in E],min(m,n-i),*reste,p(R,i)),range(0,n,m)));return R
def sait(o):  # ajoute le temps de route de chaque camion vers chaque bloc
    n,H,_=o['ter'].shape;F=o['fp'].shape[1];o=dict(o);o['temps']=_par(_c.temps,[u(o[k]) for k in('ter','cru','fp')],n,(F,H),np.empty((n,F,(H//4)**2),np.uint8));return o
def champs(o,a):  # a : les choix des camions
    n,H,_=o['ter'].shape;F=a.shape[1];return _par(_c.champs,[u(o['ter']),u(o['cru']),u(o['rech']),u(o['hd']),u(o['fp']),u(o['fe']>0),u(a)],n,(F,H),np.empty((n,F,H,H),np.uint8))
