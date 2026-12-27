#!/bin/bash
# simulations puis rendus du feu et des explosions (15 à 25 minutes sur 4 cœurs)
cd "$(dirname "$0")"; P=../.venv/bin/python; mkdir -p ../out/log
sim() { [ -n "$SANS_SIM" ] || NOM=$1 MODE=$2 SEED=$3 N=$4 END=$5 WK=2 $P explosion_solve.py > ../out/log/sim_$1.log 2>&1; }
sim a boule 5 112 64 & sim b rase 11 112 64 & sim f feu 3 72 72 & wait
for i in 0 1 2 3; do { NOM=a PX=384 SPP=14 $P explosion_render.py $i 4; NOM=b PX=384 SPP=14 $P explosion_render.py $i 4; NOM=f PX=256 SPP=14 $P explosion_render.py $i 4; } > ../out/log/rendu_$i.log 2>&1 & done; wait
$P sheet.py a 384 8 8 | grep -v bpy & $P sheet.py b 384 8 8 | grep -v bpy & $P sheet.py f 256 8 4 33 8 | grep -v bpy & wait; echo FINI
