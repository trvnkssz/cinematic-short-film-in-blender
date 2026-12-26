#!/bin/bash
# par.sh OUT W SPP spec... : renders specs over 4 processes
O=$1; W=$2; N=$3; shift 3; mkdir -p $O; printf '%s\n' "$@" | OMP_NUM_THREADS=2 xargs -P4 -I{} sh -c ".venv/bin/python src/shots.py $O $W $N {} > $O/log_{}.txt 2>&1"
grep -h -A9 Traceback $O/log_*.txt | tail -20
