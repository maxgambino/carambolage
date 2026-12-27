#!/bin/bash
# les quatre épreuves, trois styles de jeu, quatre à la fois
cd "$(dirname "$0")"; for n in 0 1 2 3; do for s in ${1:-0 1 2}; do echo "$n $s"; done; done | xargs -P4 -L1 node sweep.cjs 2>&1 | grep -v "warning\|état" | sort
