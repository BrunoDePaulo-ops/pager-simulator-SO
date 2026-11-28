#!/usr/bin/env bash
# Roda os 7 algoritmos em todos os traços do enunciado, como pede o PDF:
#   silberschatz2001.trace e belady.trace com 3 e 4 frames;
#   escritas.trace com 3 frames.
#
# Uso (de qualquer diretório):
#   bash scripts/run_all.sh
#
# Variável opcional: PYTHON (padrão: python3, ou python se não houver python3).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-$(command -v python3 >/dev/null 2>&1 && echo python3 || echo python)}"
export PYTHONIOENCODING=utf-8

ALGOS="fifo lru opt clock nru lfu mfu"

run() {
    local trace="$1" frames="$2"
    echo "=================================================="
    echo "Traço: $trace | Frames: $frames"
    echo "=================================================="
    for algo in $ALGOS; do
        "$PYTHON" "$ROOT/pager.py" --algo "$algo" --frames "$frames" \
            --trace "$ROOT/traces/$trace.trace"
        echo
    done
}

for trace in silberschatz2001 belady; do
    for frames in 3 4; do
        run "$trace" "$frames"
    done
done
run escritas 3
