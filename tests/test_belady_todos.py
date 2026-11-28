"""
Anomalia de Belady com os 7 algoritmos (belady.trace, 3 e 4 frames).

O PDF só traz gabarito para FIFO, LRU e Ótimo. Os valores dos demais
são os da tabela 8.1 do DOCUMENTO_DECISOES.md: este teste é de
REGRESSÃO, garante que a análise da anomalia continua valendo para o
código atual.

Rode com:  pytest tests/test_belady_todos.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.cli import ALGORITHMS
from src.core.simulator import run_simulation
from src.trace_parser import parse_trace

# algoritmo: (faltas com 3 frames, faltas com 4 frames)
BELADY = {
    "fifo": (9, 10),
    "lru": (10, 8),
    "opt": (7, 6),
    "clock": (9, 10),
    "nru": (10, 6),
    "lfu": (10, 8),
    "mfu": (9, 10),
}

# Algoritmos que apresentam a anomalia neste traço (seção 8.1)
COM_ANOMALIA = {"fifo", "clock", "mfu"}


def faults(algo: str, n_frames: int) -> int:
    refs = parse_trace("traces/belady.trace")
    return run_simulation(ALGORITHMS[algo](), n_frames, refs).faults


@pytest.mark.parametrize("algo", sorted(BELADY))
def test_faltas_belady(algo):
    assert (faults(algo, 3), faults(algo, 4)) == BELADY[algo]


@pytest.mark.parametrize("algo", sorted(BELADY))
def test_quem_apresenta_anomalia(algo):
    anomalia = faults(algo, 4) > faults(algo, 3)
    assert anomalia == (algo in COM_ANOMALIA)
