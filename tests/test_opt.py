"""Testes do Ótimo."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.opt import OptAlgorithm
from src.core.simulator import run_simulation
from src.trace_parser import parse_trace


def faults_for(n_frames, trace_path):
    refs = parse_trace(trace_path)
    return run_simulation(OptAlgorithm(), n_frames, refs).faults


def test_silberschatz_3_frames():
    assert faults_for(3, "traces/silberschatz2001.trace") == 9


def test_silberschatz_4_frames():
    assert faults_for(4, "traces/silberschatz2001.trace") == 8


def test_belady_3_frames():
    assert faults_for(3, "traces/belady.trace") == 7


def test_belady_4_frames():
    assert faults_for(4, "traces/belady.trace") == 6