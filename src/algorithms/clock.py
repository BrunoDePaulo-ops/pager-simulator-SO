"""
Segunda Chance / Clock.

Fila circular com ponteiro iniciando no frame 0.
- Bit R = 1 ao carregar e a cada acesso (já garantido por Page.reset_for_load / Page.touch).
- Para escolher vítima: o ponteiro percorre os frames; se R=1, zera e avança;
  se R=0, essa é a vítima.
- O ponteiro SÓ se move durante evicções (não em hit nem em carga em frame livre).
- Após inserir a nova página, o ponteiro avança uma posição.

O enunciado diz: "a página nova ocupa esse frame e o ponteiro avança uma posição".
"""
from __future__ import annotations

from src.algorithms.base import PageReplacementAlgorithm
from src.core.frame import Frame
from src.core.page import Page


class ClockAlgorithm(PageReplacementAlgorithm):
    name = "clock"

    def __init__(self) -> None:
        self.pointer: int = 0  # índice do frame onde o ponteiro está

    def reset(self) -> None:
        self.pointer = 0

    def select_victim(self, frames: list[Frame]) -> Page:
        n = len(frames)
        # Percorre a fila circular até achar R=0
        while True:
            frame = frames[self.pointer]
            page = frame.page
            assert page is not None, "clock só é chamado com memória cheia"

            if not page.R:
                # Vítima encontrada; ponteiro avança uma posição
                self.pointer = (self.pointer + 1) % n
                return page

            # R=1: zera e avança
            page.R = False
            self.pointer = (self.pointer + 1) % n