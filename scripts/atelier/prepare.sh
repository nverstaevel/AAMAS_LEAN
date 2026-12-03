#!/usr/bin/env bash
# Télécharge les instances (SchedulingLab, MIT), les meilleures valeurs connues
# (ScheduleOpt, CC BY-SA 4.0) et OR-Tools. Rien de tout cela n'est versé au dépôt.
set -euo pipefail
cd "$(dirname "$0")"
[ -d depot ] || git clone -q --depth 1 https://github.com/SchedulingLab/fjsp-instances depot
mkdir -p inst
cp depot/instances.json inst/
python3 -I -c "
import json, shutil
for x in json.load(open('depot/instances.json')):
    shutil.copy('depot/' + x['path'], 'inst/' + x['name'] + '.txt')"
[ -f bks.json ] || curl -fsSL -o bks.json https://raw.githubusercontent.com/ScheduleOpt/benchmarks/main/flexible-jobshop/solutions/bks.json
[ -d venv ] || python3 -m venv venv
./venv/bin/pip -q install ortools==9.15.6755
echo "Prêt."
