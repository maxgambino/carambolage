#!/bin/bash
# cinq parties en parallèle
cd "$(dirname "$0")"; for i in 0 1 2 3 4; do node sweep.cjs $i 2>&1 | grep -v "warning\|état" & done; wait
