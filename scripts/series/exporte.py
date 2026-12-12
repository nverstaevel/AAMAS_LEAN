"""Exporte, avec le code du banc OnlineTSF tel quel, les prévisions du modèle de base figé (pré-entraîné, chargé depuis ses
points de contrôle) sur la validation et le test, dans l'ordre chronologique : dernière valeur de l'entrée x (1, C), marques de temps, vérité y (H, C),
prévision p (H, C), dans l'espace normalisé du banc (celui où il calcule MSE et MAE).

usage, depuis scripts/series : venv/bin/python exporte.py ETTh2 TCN 24
Écrit donnees/base-<jeu>-<modèle>-<H>-<graine>.npz ; vérifie que le MSE du test retombe sur celui du banc."""
import os, sys, runpy
import numpy as np, torch

jeu, modele, H = sys.argv[1], sys.argv[2], int(sys.argv[3])
ICI = os.path.dirname(os.path.abspath(__file__)); BANC = os.path.join(ICI, 'onlinetsf'); OUT = os.path.join(ICI, 'donnees')
os.makedirs(OUT, exist_ok=True); os.chdir(BANC); sys.path.insert(0, BANC)

import exp.exp_main as em
_test = em.Exp_Main.test


def test(self, setting, test_data=None, test_loader=None, test=0, target_variate=None):
    r = _test(self, setting, test_data, test_loader, test, target_variate)
    self.model.eval(); sortie = {}
    for flag in ('val', 'test'):
        _, loader = self._get_data(flag=flag)
        X, M, Y, P = [], [], [], []
        with torch.no_grad():
            for b in loader:
                p = self.forward(b); p = p[0] if isinstance(p, (tuple, list)) else p
                X.append(b[0][:, -1:].cpu().numpy()); Y.append(b[1].cpu().numpy()); P.append(p.cpu().numpy())   # de x, seule la dernière valeur sert
                M.append(b[2].cpu().numpy() if len(b) > 2 and isinstance(b[2], torch.Tensor) else np.zeros((len(b[0]), 1, 1)))
        for k, v in zip('xmyp', (X, M, Y, P)): sortie[f'{k}_{flag}'] = np.concatenate(v).astype(np.float32)
    d = sortie['p_test'] - sortie['y_test']
    print(f'export {setting[-1]} : MSE test {np.mean(d ** 2):.6f} (banc {r[0]:.6f}), val {len(sortie["y_val"])}, test {len(d)}')
    f = os.path.join(OUT, f'base-{jeu}-{modele}-{H}-{setting[-1]}.npz')   # écrit d'un coup : un fichier présent est complet
    with open(f + '.part', 'wb') as o: np.savez_compressed(o, **sortie)
    os.replace(f + '.part', f)
    return r


em.Exp_Main.test = test
# taux d'apprentissage du pré-entraînement, repris des scripts du banc (scripts/pretrain/TCN_RevIN/<jeu>.sh)
LR = {'ETTh2': '0.001', 'ETTm1': '0.0001', 'Weather': '0.001', 'ECL': '0.003', 'Traffic': '0.003'}
sys.argv = ['run.py', '--dataset', jeu, '--border_type', 'online', '--model', modele, '--normalization', 'RevIN', '--seq_len', '60',
            '--pred_len', str(H), '--itr', '3', '--only_test', '--pin_gpu', 'False', '--reduce_bs', 'False', '--save_opt',
            '--learning_rate', LR.get(jeu, '0.001')]
runpy.run_path('run.py', run_name='__main__')
