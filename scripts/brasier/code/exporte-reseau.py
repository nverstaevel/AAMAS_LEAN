# exporte-reseau.py acteur.safetensors sortie.json : les poids en 16 bits, pour appris.js
import sys,json,base64,numpy as np,mlx.core as mx
W=mx.load(sys.argv[1]);o={k:[list(v.shape),base64.b64encode(np.array(v).astype(np.float16).tobytes()).decode()] for k,v in W.items()};json.dump(o,open(sys.argv[2],'w'));print(sum(v.size for v in W.values()),'poids')
