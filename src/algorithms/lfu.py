"""
LFU — Least Frequently Used.

Remove a página com menor contador de acessos desde a carga.
Empate → desempate universal (carga mais antiga).

O contador "volta a zero quando a página é removida" sem código extra:
cada carga cria uma Page nova (base.on_access), com counter = 1.
"""
from __future__ import annotations

from src.algorithms.base import PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.page import Page


class LFUAlgorithm(PageReplacementAlgorithm):
    name = "lfu"

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]
        min_counter = min(p.counter for p in residents)
        candidates = [p for p in residents if p.counter == min_counter]
        return self._tie_break(candidates)