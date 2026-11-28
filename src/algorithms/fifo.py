"""
FIFO — First-In, First-Out.

Remove a página residente há mais tempo (menor load_time).
O desempate universal (base.py) também usa load_time, então FIFO
já é naturalmente determinístico: não há empate possível.
"""
from __future__ import annotations

from src.algorithms.base import PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.page import Page


class FIFOAlgorithm(PageReplacementAlgorithm):
    name = "fifo"

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]
        # Menor load_time = residente há mais tempo.
        # Se houver empate (não deveria), _tie_break resolve.
        return self._tie_break(residents)