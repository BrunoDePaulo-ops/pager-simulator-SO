"""
Testes de integração — comparam a saída do simulador com as tabelas
do enunciado.

Rode com:  pytest tests/test_integration.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.algorithms.fifo import FIFOAlgorithm
from src.algorithms.lru import LRUAlgorithm
from src.core.simulator import run_simulation
from src.trace_parser import parse_trace


def faults_for(algo_cls, n_frames: int, trace_path: str) -> int:
    refs = parse_trace(trace_path)
    result = run_simulation(algo_cls(), n_frames, refs)
    return result.faults


# ---------------------------------------------------------------------------
# silberschatz2001.trace (gabarito do PDF)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("n_frames,esperado", [(3, 15), (4, 10)])
def test_fifo_silberschatz(n_frames, esperado):
    assert faults_for(FIFOAlgorithm, n_frames, "traces/silberschatz2001.trace") == esperado


@pytest.mark.parametrize("n_frames,esperado", [(3, 12), (4, 8)])
def test_lru_silberschatz(n_frames, esperado):
    assert faults_for(LRUAlgorithm, n_frames, "traces/silberschatz2001.trace") == esperado


# ---------------------------------------------------------------------------
# belady.trace (gabarito do PDF)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("n_frames,esperado", [(3, 9), (4, 10)])
def test_fifo_belady(n_frames, esperado):
    assert faults_for(FIFOAlgorithm, n_frames, "traces/belady.trace") == esperado


@pytest.mark.parametrize("n_frames,esperado", [(3, 10), (4, 8)])
def test_lru_belady(n_frames, esperado):
    assert faults_for(LRUAlgorithm, n_frames, "traces/belady.trace") == esperado


# ---------------------------------------------------------------------------
# escritas.trace (gabarito do PDF, 3 frames)
# ---------------------------------------------------------------------------

def test_fifo_escritas():
    refs = parse_trace("traces/escritas.trace")
    result = run_simulation(FIFOAlgorithm(), 3, refs)
    assert result.faults == 6
    assert result.evictions == 3
    assert result.disk_writes == 3


def test_lru_escritas():
    refs = parse_trace("traces/escritas.trace")
    result = run_simulation(LRUAlgorithm(), 3, refs)
    assert result.faults == 9
    assert result.evictions == 6
    assert result.disk_writes == 3


# ---------------------------------------------------------------------------
# Bit M: página suja que sai e volta chega limpa (DOCUMENTO_DECISOES 6.5)
# ---------------------------------------------------------------------------

def test_pagina_recarregada_volta_limpa(tmp_path):
    trace = tmp_path / "m.trace"
    trace.write_text("1 W\n2\n3\n4\n1\n2\n3\n4\n", encoding="utf-8")
    result = run_simulation(FIFOAlgorithm(), 3, parse_trace(trace))
    # 1 sai suja no passo 4 (escrita); volta limpa no 5 e sai no 8 sem escrita.
    assert result.evictions == 5
    assert result.disk_writes == 1
