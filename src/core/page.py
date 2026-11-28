"""
Estrutura de uma página na memória virtual.

Uma Page guarda TODO o estado que qualquer algoritmo pode precisar:
bits de controle (R, M), tempos (carga, último acesso), contador
(LFU/MFU) e próximo uso (Ótimo). Cada algoritmo lê só os campos que
lhe interessam — os demais ficam inertes.

Campos:
    id          : número da página (vem do .trace)
    R           : bit de referência (Clock, NRU)
    M           : bit de modificação (NRU, escritas em disco)
    load_time   : índice da referência em que foi carregada (desempate universal)
    last_access : índice da última referência (LRU)
    counter     : acessos desde a carga (LFU/MFU)
    next_use    : próximo índice futuro de acesso (Ótimo); None = nunca mais
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Page:
    id: int
    R: bool = False
    M: bool = False
    load_time: int = -1
    last_access: int = -1
    counter: int = 0
    next_use: int | None = None

    def reset_for_load(self, idx: int) -> None:
        """Reinicia o estado quando a página é (re)carregada."""
        self.R = True          # toda carga seta R=1 (Clock e NRU)
        self.load_time = idx
        self.last_access = idx
        self.counter = 1       # conta a carga como primeiro acesso
        self.next_use = None   # será recalculado pelo Ótimo, se for o caso
        # M não é tocado aqui: base.on_access() sempre chama este método
        # numa Page recém-criada (M=0) e seta M=1 logo depois se o acesso
        # for W. Uma página recarregada volta limpa (DOCUMENTO_DECISOES 6.5).

    def touch(self, idx: int, access_type: str) -> None:
        """Registra um acesso (hit) à página."""
        self.R = True
        self.last_access = idx
        self.counter += 1
        if access_type == "W":
            self.M = True

    def __repr__(self) -> str:
        return f"Page(id={self.id}, R={int(self.R)}, M={int(self.M)})"