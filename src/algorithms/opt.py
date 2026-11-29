"""
Ótimo (OPT / MIN).

Remove a página cujo próximo acesso está mais distante no futuro.
Páginas que nunca mais serão acessadas têm prioridade (next_use = None).

Precisa do trace completo. O simulator entrega o trace em set_trace(),
que pré-calcula, para cada posição i, a próxima posição em que a mesma
página aparece (ou None). Com isso, o next_use de uma página só muda
quando ela é acessada: em cada referência basta atualizar a página
acessada, em vez de varrer o resto do trace para todas as residentes
(que custava O(referências² × frames) e travava traços grandes).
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
        # _next[i] = próximo índice j > i com a mesma página de i, ou None
        self._next: list[int | None] = []

    def set_trace(self, trace: list[Reference]) -> None:
        """Chamado pelo simulator antes de começar. O(referências)."""
        self._next = [None] * len(trace)
        seen: dict[int, int] = {}
        for i in range(len(trace) - 1, -1, -1):  # de trás para frente
            page_id = trace[i].page_id
            self._next[i] = seen.get(page_id)
            seen[page_id] = i

    def on_access(
        self,
        page_id: int,
        access_type: str,
        idx: int,
        memory: Memory,
    ) -> AccessResult:
        # As residentes já têm o next_use certo: o de cada uma foi
        # calculado no último acesso a ela, e ela não apareceu desde então
        # (senão teria sido acessada). A página da referência atual não
        # está entre elas numa falta, então select_victim decide certo.
        result = super().on_access(page_id, access_type, idx, memory)

        # A página acessada (acerto ou recém-carregada) passa a ter como
        # próximo uso a próxima ocorrência depois de idx.
        frame = memory.frames[result.frame_id]
        frame.page.next_use = self._next[idx] if idx < len(self._next) else None
        return result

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
