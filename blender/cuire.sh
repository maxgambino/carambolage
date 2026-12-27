#!/bin/bash
# lumière de la ville : ciel, reflets, sols puis murs (long : à lancer en tâche de fond)
cd "$(dirname "$0")"; P=../.venv/bin/python; f() { grep -E "^OK|Error|line "; }
{ $P city.py sky; $P city.py env; SPP=64 $P city.py bake-ground; } 2>&1 | f &
SPP=36 $P city.py bake-walls ville_c,ville_g,enseignes 2>&1 | f &
SPP=30 $P city.py bake-walls ville_e,ville_f 2>&1 | f &
SPP=30 $P city.py bake-walls ville_m,ville_n,ville_o,ville_s 2>&1 | f &
wait; $P export_world.py 2>&1 | f; echo FINI
