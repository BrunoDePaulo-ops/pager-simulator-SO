"""
Testes do LRU.

Rode com:  pytest tests/test_lru.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.lru import LRUAlgorithm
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
    """LRU com 3 frames no silberschatz2001.trace deve dar 12 faltas."""
    faults, _ = run(LRUAlgorithm(), 3, "traces/silberschatz2001.trace")
    assert faults == 12


def test_silberschatz_4_frames():
    """LRU com 4 frames no silberschatz2001.trace deve dar 8 faltas."""
    faults, _ = run(LRUAlgorithm(), 4, "traces/silberschatz2001.trace")
    assert faults == 8


def test_belady_3_frames():
    """LRU com 3 frames no belady.trace deve dar 10 faltas."""
    faults, _ = run(LRUAlgorithm(), 3, "traces/belady.trace")
    assert faults == 10


def test_belady_4_frames():
    """LRU com 4 frames no belady.trace deve dar 8 faltas."""
    faults, _ = run(LRUAlgorithm(), 4, "traces/belady.trace")
    assert faults == 8


# ---------------------------------------------------------------------------
# Testes unitários (controle do estado)
# ---------------------------------------------------------------------------

def test_vitima_e_a_menos_recente():
    """Com memória cheia, a vítima é a página com menor last_access."""
    algo = LRUAlgorithm()
    mem = Memory(2)

    # idx 0: p1
    algo.on_access(1, "R", 0, mem)
    # idx 1: p2
    algo.on_access(2, "R", 1, mem)
    # idx 2: p1 (hit → last_access de p1 vira 2)
    algo.on_access(1, "R", 2, mem)
    # idx 3: p3 → deve evictar p2 (último acesso em 1 < 2)
    result = algo.on_access(3, "R", 3, mem)

    assert result.hit is False
    assert result.victim is not None
    assert result.victim.id == 2
    assert [f.page.id for f in mem.frames] == [1, 3]


def test_hit_atualiza_last_access():
    """Hit em p1 deve atualizar last_access; hit em p2 também."""
    algo = LRUAlgorithm()
    mem = Memory(2)
    algo.on_access(1, "R", 0, mem)
    algo.on_access(2, "R", 1, mem)

    algo.on_access(1, "R", 2, mem)  # hit em p1
    assert mem.find_page(1).page.last_access == 2

    algo.on_access(2, "R", 3, mem)  # hit em p2
    assert mem.find_page(2).page.last_access == 3