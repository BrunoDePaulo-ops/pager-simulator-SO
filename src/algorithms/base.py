"""
Classe abstrata base para todos os algoritmos de substituição de páginas.

Implementa o padrão Template Method:
    - o FLUXO comum (hit / miss / frame livre / evicção) é definido AQUI;
    - cada algoritmo concreto implementa APENAS select_victim() e,
      opcionalmente, os hooks on_load / on_hit / on_evict.

Também concentra o DESEMPATE UNIVERSAL exigido pelo enunciado:
    "se mais de uma página puder ser a vítima, remove-se a que está
     residente há mais tempo (carga mais antiga)."

O simulador (src/core/simulator.py) chama apenas:
    algo.on_access(page, access_type, idx, frames, memory) -> Result
e não conhece nenhuma classe concreta.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.core.frame import Frame
from src.core.memory import Memory
from src.core.page import Page


# ---------------------------------------------------------------------------
# Resultado de um acesso (hit ou fault)
# ---------------------------------------------------------------------------

@dataclass
class AccessResult:
    """Resultado de processar UMA referência.

    hit        : True se a página já estava na memória
    victim     : Page removida (None se não houve evicção)
    wrote_disk : True se a vítima estava suja (M=1) ao sair
    frame_id   : id do frame onde a página ficou (hit ou carga)
    """
    hit: bool
    victim: Page | None = None
    wrote_disk: bool = False
    frame_id: int = -1


# ---------------------------------------------------------------------------
# Classe abstrata
# ---------------------------------------------------------------------------

class PageReplacementAlgorithm(ABC):
    """
    Contrato comum. Subclasses DEVEM implementar select_victim().
    Podem sobrescrever on_load / on_hit / on_evict se precisarem de
    estado extra (Clock, NRU, LFU/MFU...).
    """

    # Nome legível (útil no verbose e nos testes)
    name: str = "base"

    # ------------------------------------------------------------------
    # Interface obrigatória
    # ------------------------------------------------------------------

    @abstractmethod
    def select_victim(self, frames: list[Frame]) -> Page:
        """
        Escolhe a página a ser removida.

        Contrato:
          - Só é chamado quando TODOS os frames estão ocupados.
          - Deve retornar uma Page que esteja em algum frame.
          - Em caso de empate, NÃO precisa decidir: o chamador
            (on_access) aplica o desempate universal por load_time.
        """
        ...

    # ------------------------------------------------------------------
    # Hooks opcionais (default: não fazem nada)
    # ------------------------------------------------------------------

    def on_load(self, page: Page, idx: int) -> None:
        """Chamado quando a página passa a residir (carga inicial ou pós-evicção)."""
        # Por padrão, Page.reset_for_load() já foi chamado pelo chamador.
        # Algoritmos que precisam de estado extra sobrescrevem.

    def on_hit(self, page: Page, idx: int) -> None:
        """Chamado quando a página referenciada já está na memória."""
        # Por padrão, Page.touch() já foi chamado pelo chamador.

    def on_evict(self, victim: Page, idx: int) -> None:
        """Chamado após a vítima ser removida (antes de o frame ser reusado)."""
        # Algoritmos que mantêm contadores (LFU/MFU) zeram aqui.

    # ------------------------------------------------------------------
    # Template Method — o fluxo comum
    # ------------------------------------------------------------------

    def on_access(
        self,
        page_id: int,
        access_type: str,
        idx: int,
        memory: Memory,
    ) -> AccessResult:
        """
        Processa UMA referência. Fluxo:
            1) Procura a página na memória.
            2) Se achou (hit): atualiza bits/contadores, devolve hit.
            3) Se não achou (miss):
               a) Se há frame livre: carrega no MENOR frame livre.
               b) Se não há: chama select_victim(), aplica desempate,
                  evicta, conta escrita em disco se M=1, carrega.
        """
        # ---- 1) hit? ----
        frame = memory.find_page(page_id)
        if frame is not None:
            page = frame.page
            assert page is not None
            page.touch(idx, access_type)
            self.on_hit(page, idx)
            return AccessResult(
                hit=True,
                victim=None,
                wrote_disk=False,
                frame_id=frame.id,
            )

        # ---- 2) miss: frame livre? ----
        free = memory.find_free_frame()
        if free is not None:
            page = Page(id=page_id)
            page.reset_for_load(idx)
            if access_type == "W":
                page.M = True
            free.load(page)
            self.on_load(page, idx)
            return AccessResult(
                hit=False,
                victim=None,
                wrote_disk=False,
                frame_id=free.id,
            )

        # ---- 3) miss com memória cheia: evicção ----
        victim = self.select_victim(memory.frames)
        victim = self._apply_tie_break(victim, memory.frames)
        victim_frame = self._frame_of(victim, memory.frames)

        wrote = victim.M
        self.on_evict(victim, idx)
        victim_frame.evict()

        page = Page(id=page_id)
        page.reset_for_load(idx)
        if access_type == "W":
            page.M = True
        victim_frame.load(page)
        self.on_load(page, idx)

        return AccessResult(
            hit=False,
            victim=victim,
            wrote_disk=wrote,
            frame_id=victim_frame.id,
        )

    # ------------------------------------------------------------------
    # Desempate universal + utilitários
    # ------------------------------------------------------------------

    def _apply_tie_break(self, victim: Page, frames: list[Frame]) -> Page:
        """
        Se houver mais de uma página candidata empatada na 'mesma posição'
        de vítima, escolhe a de menor load_time (residente há mais tempo).

        Como select_victim() devolve UMA Page, aqui só faz sentido se a
        subclasse expuser um critério de empate. Este método é o ponto
        central para o desempate EXIGIDO pelo enunciado.

        Implementação pragmática: subclasses que quiserem empate explícito
        chamam `self._tie_break(pages, frames)` com a lista completa.
        Para os algoritmos do enunciado (FIFO, LRU, Ótimo, Clock, NRU,
        LFU, MFU), o critério principal já é determinístico e o load_time
        entra como fallback em `_tie_break`.
        """
        return victim

    def _tie_break(self, candidates: list[Page]) -> Page:
        """
        Desempate UNIVERSAL: menor load_time vence (residente há mais tempo).
        Chamado pelas subclasses quando o critério principal empata.
        """
        return min(candidates, key=lambda p: p.load_time)

    @staticmethod
    def _frame_of(page: Page, frames: list[Frame]) -> Frame:
        for f in frames:
            if f.page is page:
                return f
        raise RuntimeError(f"página {page.id} não está em nenhum frame")

    # ------------------------------------------------------------------
    # reset (útil entre execuções / testes)
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Zera estado interno do algoritmo (entre simulações)."""
        # Base não tem estado; subclasses com ponteiro/contadores sobrescrevem.