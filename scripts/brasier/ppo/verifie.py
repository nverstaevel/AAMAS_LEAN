# verifie.py acteur.safetensors graine n : rejoue dans le jeu d'origine, en pleine précision, et affiche le score de chaque partie. À comparer à code/verifie-ppo.js
import sys,json,numpy as np,mlx.core as mx;from mlx.utils import tree_map;import reseau;reseau.DEMI=mx.float32
from jeu import Jeu,epreuve;from reseau import Acteur,images
A=Acteur();A.load_weights(sys.argv[1]);A.update(tree_map(lambda x:mx.array(np.array(x).astype(np.float16).astype(np.float32)),A.parameters()))
def agit(o):q={k:mx.array(v) for k,v in o.items()};return np.array(A(q,images(q)).argmax(-1))
r,b=epreuve(Jeu(),int(sys.argv[2]),int(sys.argv[3]),agit);print(json.dumps([round(float(x),3) for x in r]));print(r.mean().round(3),{k:round(float(np.mean([x[k] for x in b])),2) for k in b[0]},file=sys.stderr)
