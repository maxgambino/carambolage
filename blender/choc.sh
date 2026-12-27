#!/bin/bash
# crash-tests simulés de tous les véhicules, puis transfert aux modèles du jeu (à relancer après tout.sh)
cd "$(dirname "$0")"; P=../.venv/bin/python; [ -x $P ] || P=python; export P
[ "$1" = transfert ] || for n in sedan taxi coupe hatch suv van bus truck tanker; do for s in av ar co to; do echo $n $s; done; done | xargs -P 4 -L1 sh -c '$P ecrase.py $0 $1 2>&1 | grep -E "^[a-z]+ (av|ar|co|to)|Error|line "'
$P froisse.py
