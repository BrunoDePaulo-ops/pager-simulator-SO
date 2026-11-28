"""
Ótimo (OPT / MIN).

Remove a página cujo próximo acesso está mais distante no futuro.
Páginas que nunca mais serão acessadas têm prioridade (next_use = None).

Precisa do trace completo e do índice atual para calcular next_use.
O base.py NÃO passa o trace para select_victim — então este algoritmo
sobrescreve on_access() para pré-calcular next_use antes de delegar
ao fluxo comum.
"""
from __future__ import annotations

from src.algorithms.base import AccessResult, PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.memory import Memory
from src.core.page import Page
from src.trace_parser import Reference


class OptAlgorithm(PageReplacementAlgorithm):
    name = "opt"

    def __init__(self) -> None:
        self._trace: list[Reference] = []
        self._idx: int = 0

    def set_trace(self, trace: list[Reference]) -> None:
        """Chamado pelo simulator antes de começar."""
        self._trace = trace

    def on_access(
        self,
        page_id: int,
        access_type: str,
        idx: int,
        memory: Memory,
    ) -> AccessResult:
        self._idx = idx
        # Atualiza next_use de todas as páginas residentes antes de decidir
        for frame in memory.frames:
            if frame.page is not None:
                frame.page.next_use = self._next_use(frame.page.id, idx)
        return super().on_access(page_id, access_type, idx, memory)

    def _next_use(self, page_id: int, current_idx: int) -> int | None:
        """Próximo índice > current_idx em que page_id aparece, ou None."""
        for j in range(current_idx + 1, len(self._trace)):
            if self._trace[j].page_id == page_id:
                return j
        return None

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]

        # Páginas que nunca mais serão acessadas (next_use=None) têm prioridade.
        never_again = [p for p in residents if p.next_use is None]
        if never_again:
            return self._tie_break(never_again)

        # Senão, a de maior next_use (mais distante no futuro).
        max_next = max(p.next_use for p in residents)
        candidates = [p for p in residents if p.next_use == max_next]
        return self._tie_break(candidates)