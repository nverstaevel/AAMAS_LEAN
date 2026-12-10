"""Mesure unique sur le test des 20 découpes, réglages figés de resultats/reglages.json. usage : ../series/venv/bin/python mesure.py"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
ICI = os.path.dirname(os.path.abspath(__file__)); PY = os.path.join(ICI, '..', 'series', 'venv', 'bin', 'python')
R = json.load(open(os.path.join(ICI, 'resultats', 'reglages.json')))
def lance(cle):
    jeu, m = cle.split('|'); reg = R[cle]['reglages']; meth = 'agents' if m.startswith('agents') else m
    o = subprocess.run([PY, 'banc.py', 'mesure', jeu, meth] + [f'{k}={v}' for k, v in reg.items()], cwd=ICI, capture_output=True, text=True)
    return cle, o.stdout.strip().splitlines()[-1] if o.stdout.strip() else o.stderr[-300:]
with ThreadPoolExecutor(6) as ex:
    for cle, s in ex.map(lance, sorted(R)): print(cle, s[:200], flush=True)
