"""Testes do Clock."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.clock import ClockAlgorithm
from src.core.simulator import run_simulation
from src.trace_parser import parse_trace


def faults_for(n_frames, trace_path):
    refs = parse_trace(trace_path)
    return run_simulation(ClockAlgorithm(), n_frames, refs).faults


def test_silberschatz_3_frames():
    assert faults_for(3, "traces/silberschatz2001.trace") == 14


def test_silberschatz_4_frames():
    assert faults_for(4, "traces/silberschatz2001.trace") == 9