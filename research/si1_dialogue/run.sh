#!/usr/bin/env bash
set -euo pipefail
python fetch.py
gcc -std=c99 -O2 recall.c -lm -o recall
python -u check.py | tee multi.log
python -u dialogue.py base | tee direct.log
python -u dialogue.py epoch1 | tee ep1.log
python -u dialogue.py epoch2 | tee ep2.log
python audit.py
python summary.py base.direct epoch1.direct epoch2.direct
