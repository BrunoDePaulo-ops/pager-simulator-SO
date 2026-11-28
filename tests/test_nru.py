"""Testes do NRU."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.nru import NRUAlgorithm
from src.core.simulator import run_simulation
from src.trace_parser import parse_trace


def faults_for(n_frames, trace_path):
    refs = parse_trace(trace_path)
    return run_simulation(NRUAlgorithm(), n_frames, refs).faults


def test_silberschatz_3_frames():
    assert faults_for(3, "traces/silberschatz2001.trace") == 10


def test_silberschatz_4_frames():
    assert faults_for(4, "traces/silberschatz2001.trace") == 9


def test_escritas_3_frames():
    refs = parse_trace("traces/escritas.trace")
    result = run_simulation(NRUAlgorithm(), 3, refs)
    assert result.faults == 9
    assert result.evictions == 6
    assert result.disk_writes == 2  # gabarito do PDF