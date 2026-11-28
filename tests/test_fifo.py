"""
Testes do FIFO.

Rode com:  pytest tests/test_fifo.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.fifo import FIFOAlgorithm
from src.core.memory import Memory
from src.trace_parser import parse_trace


def run(algo, n_frames, trace_path):
    """Helper: roda o algoritmo sobre um trace e devolve (faltas, memória)."""
    refs = parse_trace(trace_path)
    mem = Memory(n_frames)
    faults = 0
    for idx, ref in enumerate(refs):
        result = algo.on_access(ref.page_id, ref.access_type, idx, mem)
        if not result.hit:
            faults += 1
    return faults, mem


# ---------------------------------------------------------------------------
# Testes com o trace oficial (gabarito do PDF)
# ---------------------------------------------------------------------------

def test_silberschatz_3_frames():
    """FIFO com 3 frames no silberschatz2001.trace deve dar 15 faltas."""
    faults, _ = run(FIFOAlgorithm(), 3, "traces/silberschatz2001.trace")
    assert faults == 15


def test_silberschatz_4_frames():
    """FIFO com 4 frames no silberschatz2001.trace deve dar 10 faltas."""
    faults, _ = run(FIFOAlgorithm(), 4, "traces/silberschatz2001.trace")
    assert faults == 10


def test_belady_3_frames():
    """FIFO com 3 frames no belady.trace deve dar 9 faltas."""
    faults, _ = run(FIFOAlgorithm(), 3, "traces/belady.trace")
    assert faults == 9


def test_belady_4_frames():
    """FIFO com 4 frames no belady.trace deve dar 10 faltas (anomalia de Belady)."""
    faults, _ = run(FIFOAlgorithm(), 4, "traces/belady.trace")
    assert faults == 10


# ---------------------------------------------------------------------------
# Testes unitários (controle do estado)
# ---------------------------------------------------------------------------

def test_vitima_e_a_mais_antiga():
    """Com memória cheia, a vítima é a página de menor load_time."""
    algo = FIFOAlgorithm()
    mem = Memory(2)

    # idx 0: carrega p1
    algo.on_access(1, "R", 0, mem)
    # idx 1: carrega p2
    algo.on_access(2, "R", 1, mem)
    # idx 2: carrega p3 → deve evictar p1 (mais antiga)
    result = algo.on_access(3, "R", 2, mem)

    assert result.hit is False
    assert result.victim is not None
    assert result.victim.id == 1
    assert [f.page.id for f in mem.frames] == [3, 2]


def test_hit_nao_evicta():
    """Hit não altera a memória nem escolhe vítima."""
    algo = FIFOAlgorithm()
    mem = Memory(2)
    algo.on_access(1, "R", 0, mem)
    algo.on_access(2, "R", 1, mem)

    result = algo.on_access(1, "R", 2, mem)  # hit
    assert result.hit is True
    assert result.victim is None
    assert [f.page.id for f in mem.frames] == [1, 2]