"""
LFU — Least Frequently Used.

Remove a página com menor contador de acessos desde a carga.
Empate → desempate universal (carga mais antiga).
"""
from __future__ import annotations

from src.algorithms.base import PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.page import Page


class LFUAlgorithm(PageReplacementAlgorithm):
    name = "lfu"

    def on_evict(self, victim: Page, idx: int) -> None:
        # Contador zera ao sair (regra do enunciado)
        victim.counter = 0

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]
        min_counter = min(p.counter for p in residents)
        candidates = [p for p in residents if p.counter == min_counter]
        return self._tie_break(candidates)