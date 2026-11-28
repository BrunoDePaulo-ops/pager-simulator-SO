"""
CLI do simulador.

Uso:
    python3 pager.py --algo <ALGO> --frames <N> --trace <arq> [--verbose]
"""
from __future__ import annotations

import argparse
import sys

from src.algorithms.base import PageReplacementAlgorithm
from src.algorithms.fifo import FIFOAlgorithm
from src.algorithms.lru import LRUAlgorithm
from src.algorithms.opt import OptAlgorithm
from src.algorithms.clock import ClockAlgorithm
from src.algorithms.nru import NRUAlgorithm
from src.algorithms.lfu import LFUAlgorithm
from src.algorithms.mfu import MFUAlgorithm
from src.core.simulator import run_simulation
from src.output.formatter import format_result
from src.trace_parser import parse_trace, TraceParseError


# Mapa nome → classe (Factory)
ALGORITHMS: dict[str, type[PageReplacementAlgorithm]] = {
    "fifo": FIFOAlgorithm,
    "lru": LRUAlgorithm,
    "opt": OptAlgorithm,
    "clock": ClockAlgorithm,
    "nru": NRUAlgorithm,
    "lfu": LFUAlgorithm,
    "mfu": MFUAlgorithm,
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pager",
        description="Simulador de substituição de páginas.",
    )
    p.add_argument("--algo", required=True, choices=sorted(ALGORITHMS.keys()),
                   help="algoritmo de substituição")
    p.add_argument("--frames", required=True, type=int,
                   help="número de frames (>= 1)")
    p.add_argument("--trace", required=True,
                   help="caminho do arquivo .trace")
    p.add_argument("--verbose", action="store_true",
                   help="mostra o estado dos frames a cada referência")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.frames < 1:
        print(f"erro: --frames deve ser >= 1 (recebido {args.frames})",
              file=sys.stderr)
        return 2

    try:
        refs = parse_trace(args.trace)
    except TraceParseError as e:
        print(f"erro no trace: {e}", file=sys.stderr)
        return 3

    algo_cls = ALGORITHMS[args.algo]
    algo = algo_cls()

    result = run_simulation(algo, args.frames, refs, verbose=args.verbose)

    print(format_result(result))
    return 0