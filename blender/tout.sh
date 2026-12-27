#!/bin/bash
# fabrique tous les véhicules, trois à la fois
cd "$(dirname "$0")"; printf '%s\n' ${@:-sedan taxi coupe hatch suv van bus truck tanker} | xargs -P 4 -I{} sh -c '../.venv/bin/python cars.py {} 2>&1 | grep -E "^OK|^all|Error|Traceback|line "'
