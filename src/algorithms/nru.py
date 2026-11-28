"""
NRU — Not Recently Used.

- R = 1 em todo acesso (garantido por Page.touch).
- M = 1 em acessos W (garantido por Page.touch e pelo base.on_access na carga).
- O bit R de TODAS as páginas residentes é zerado após cada 4 referências
  (após processar a 4ª, 8ª, 12ª...).
- Classe = 2*R + M; a vítima é a de MENOR classe.
- Empate → desempate universal (carga mais antiga).

Como o base.py só chama select_victim() na evicção, e o reset do R
precisa acontecer em TODA referência (não só em evicção), este
algoritmo sobrescreve on_access() para aplicar o reset após cada 4ª ref.
"""
from __future__ import annotations

from src.algorithms.base import AccessResult, PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.memory import Memory
from src.core.page import Page


class NRUAlgorithm(PageReplacementAlgorithm):
    name = "nru"

    def on_access(
        self,
        page_id: int,
        access_type: str,
        idx: int,
        memory: Memory,
    ) -> AccessResult:
        result = super().on_access(page_id, access_type, idx, memory)

        # Após processar a 4ª, 8ª, 12ª... referência (idx 3, 7, 11...),
        # zera o R de todas as páginas residentes.
        if (idx + 1) % 4 == 0:
            for frame in memory.frames:
                if frame.page is not None:
                    frame.page.R = False

        return result

    def select_victim(self, frames: list[Frame]) -> Page:
        residents = [f.page for f in frames if f.page is not None]

        def classe(p: Page) -> int:
            return 2 * int(p.R) + int(p.M)

        min_classe = min(classe(p) for p in residents)
        candidates = [p for p in residents if classe(p) == min_classe]
        return self._tie_break(candidates)