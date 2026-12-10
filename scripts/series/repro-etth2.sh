#!/bin/zsh
# Reproduction OnlineTSF, TCN sur ETTh2, horizon 24, 3 graines : figé, descente de gradient en ligne (GD), PROCEED.
# Arguments repris des scripts du dépôt (scripts/pretrain et scripts/online/TCN_RevIN), --pin_gpu False (pas de CUDA ici).
cd "$(dirname "$0")/onlinetsf"; P=../venv/bin/python; mkdir -p logs
$P -u run.py --dataset ETTh2 --border_type online --model TCN --normalization RevIN --seq_len 60 --pred_len 24 --itr 3 --only_test --pin_gpu False --reduce_bs False --save_opt --learning_rate 0.001 > logs/fige-24.log 2>&1
$P -u run.py --dataset ETTh2 --border_type online --model TCN --normalization RevIN --seq_len 60 --pred_len 24 --itr 3 --online_method Online --pretrain --pin_gpu False --reduce_bs False --save_opt --only_test --online_learning_rate 0.00001 > logs/gd-24.log 2>&1
$P -u run.py --dataset ETTh2 --border_type online --batch_size 16 --model TCN --normalization RevIN --seq_len 60 --pred_len 24 --tune_mode down_up --val_online_lr --diff_online_lr --itr 3 --pretrain --save_opt --online_method Proceed --bottleneck_dim 32 --concept_dim 50 --online_learning_rate 0.00003 --learning_rate 0.003 --lradj type3 --pin_gpu False > logs/proceed-24.log 2>&1
for f in fige gd proceed; do echo "$f : $(grep -A2 "^{'mae'" logs/$f-24.log | tr -d '\n ' )"; done
