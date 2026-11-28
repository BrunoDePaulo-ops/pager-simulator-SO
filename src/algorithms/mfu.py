"""
MFU — Most Frequently Used.

Remove a página com MAIOR contador de acessos desde a carga.
Empate → desempate universal (carga mais antiga).
"""
from __future__ import annotations

from src.algorithms.base import PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.page import Page


class MFUAlgorithm(PageReplacementAlgorithm):
    name = "mfu"

    def on_evict(self, victim: Page, idx: int) -> None:
        victim.counter = 0

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]
        max_counter = max(p.counter for p in residents)
        candidates = [p for p in residents if p.counter == max_counter]
        return self._tie_break(candidates)