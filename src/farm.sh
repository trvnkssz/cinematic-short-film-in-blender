#!/bin/bash
cd "$(dirname "$0")/.."; mkdir -p logs; rm -rf render/lock
for i in 0 1 2 3; do OMP_NUM_THREADS=1 .venv/bin/python src/queue_.py work $i > logs/w$i.txt 2>&1 & done; wait
