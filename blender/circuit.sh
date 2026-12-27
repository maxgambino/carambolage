#!/bin/bash
# circuit : construction, lumière (long, en tâche de fond), export
cd "$(dirname "$0")"; P=../.venv/bin/python; f() { grep -E "^OK|Error|line "; }
[ "$1" = lumiere ] || $P circuit.py build 2>&1 | f
SPP=64 $P circuit.py bake sol_,marques,taches,ens_ 2>&1 | f &
for i in 0 1 2; do SPP=26 $P circuit.py bake ville_ $i/3 2>&1 | f & done
wait; $P export_circuit.py 2>&1 | f; echo FINI
