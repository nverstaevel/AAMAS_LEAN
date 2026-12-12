"""Clôture, mesure unique (réglages figés de resultats/reglages2.json) :
  - jeux neufs (boston, vin, yacht, protéine) : toutes les méthodes, jamais lues sur leur test avant ;
  - les 5 jeux de la 1re mesure : seulement agents_noyau — RELECTURE déclarée du test (ces jeux ont déjà servi au jugement).
usage : ../series/venv/bin/python mesure2.py"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
ICI = os.path.dirname(os.path.abspath(__file__)); PY = os.path.join(ICI, '..', 'series', 'venv', 'bin', 'python')
R = json.load(open(os.path.join(ICI, 'resultats', 'reglages2.json')))
NEUFS = ('bostonHousing', 'wine-quality-red', 'yacht', 'protein-tertiary-structure')
CLES = [c for c in R if c.split('|')[0] in NEUFS or c.endswith('|agents_noyau')]
def lance(cle):
    jeu, m = cle.split('|'); reg = R[cle]['reglages']; meth = 'agents' if m.startswith('agents-') else m
    o = subprocess.run([PY, 'banc.py', 'mesure', jeu, meth] + [f'{k}={v}' for k, v in reg.items()], cwd=ICI, capture_output=True, text=True)
    return cle, o.stdout.strip().splitlines()[-1] if o.stdout.strip() else o.stderr[-300:]
# les plus longues d'abord (protéine)
with ThreadPoolExecutor(6) as ex:
    for cle, s in ex.map(lance, sorted(CLES, key=lambda c: (not c.startswith('protein'), c))): print(cle, s[:260], flush=True)
