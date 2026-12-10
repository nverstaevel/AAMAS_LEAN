"""RMSE de test publiés sur le banc UCI (20 découpes 90/10 de Hernández-Lobato et Adams, mêmes fichiers d'indices), moyenne ± erreur type.
Sources, relues dans les PDF le 2026-12-10 :
  PBP 2015 (arXiv 1502.05336) Table 1 : VI, BP, PBP (1 couche cachée de 50 unités) ; annexe Table 1 : BP2–BP4, PBP2–PBP4 (2 à 4 couches) ;
  Gal & Ghahramani 2016 (arXiv 1506.02142) Table 1 : Dropout ; Lakshminarayanan et al. 2017 (arXiv 1612.01474) Table 1 : ensembles profonds."""
PUBLIES = {
 'power-plant': {'VI': 4.327, 'BP': 4.182, 'PBP': 4.124, 'Dropout': 4.02, 'Ensembles profonds': 4.11, 'BP 2 couches': 4.220, 'PBP 2 couches': 4.028},
 'kin8nm':      {'VI': 0.099, 'BP': 0.091, 'PBP': 0.098, 'Dropout': 0.10, 'Ensembles profonds': 0.09, 'BP 2 couches': 0.073, 'PBP 2 couches': 0.071},
 'concrete':    {'VI': 7.128, 'BP': 5.977, 'PBP': 5.667, 'Dropout': 5.23, 'Ensembles profonds': 6.03, 'BP 2 couches': 5.396, 'PBP 2 couches': 5.241},
 'energy':      {'VI': 2.646, 'BP': 1.098, 'PBP': 1.804, 'Dropout': 1.66, 'Ensembles profonds': 2.09, 'BP 2 couches': 0.676, 'PBP 2 couches': 0.903},
 'naval-propulsion-plant': {'VI': 0.005, 'BP': 0.001, 'PBP': 0.006, 'Dropout': 0.01, 'Ensembles profonds': 0.00, 'BP 2 couches': 0.001, 'PBP 2 couches': 0.003},
}
