"""
LRU — Least Recently Used.

Remove a página com o acesso mais antigo (menor last_access).
Em caso de empate (não deveria ocorrer em trace determinístico),
o desempate universal por load_time decide.
"""
from __future__ import annotations

from src.algorithms.base import PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.page import Page


class LRUAlgorithm(PageReplacementAlgorithm):
    name = "lru"

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]
        # Menor last_access = acesso mais antigo.
        min_access = min(p.last_access for p in residents)
        candidates = [p for p in residents if p.last_access == min_access]
        # Desempate universal (carga mais antiga)
        return self._tie_break(candidates)