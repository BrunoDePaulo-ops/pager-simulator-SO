"""
Memória física: lista de N frames.

Responsável por:
    - encontrar o MENOR frame livre (regra explícita do enunciado)
    - informar se está cheia
    - listar as páginas residentes (para os algoritmos escolherem vítima)

A política de substituição NÃO mora aqui — mora em algorithms/.
"""
from __future__ import annotations

from src.core.frame import Frame
from src.core.page import Page


class Memory:
    def __init__(self, n_frames: int):
        if n_frames < 1:
            raise ValueError("n_frames deve ser >= 1")
        self.frames: list[Frame] = [Frame(id=i) for i in range(n_frames)]

    @property
    def n_frames(self) -> int:
        return len(self.frames)

    def find_free_frame(self) -> Frame | None:
        """Retorna o MENOR frame livre, ou None se todos ocupados."""
        for frame in self.frames:          # percorre em ordem de id
            if frame.is_free:
                return frame
        return None

    def is_full(self) -> bool:
        return all(not f.is_free for f in self.frames)

    def residents(self) -> list[Page]:
        """Páginas atualmente na memória, na ordem dos frames."""
        return [f.page for f in self.frames if f.page is not None]

    def find_page(self, page_id: int) -> Frame | None:
        """Retorna o frame que contém a página, ou None (miss)."""
        for frame in self.frames:
            if frame.page is not None and frame.page.id == page_id:
                return frame
        return None

    def __repr__(self) -> str:
        return "[" + " ".join(
            str(f.page.id) if f.page else "." for f in self.frames
        ) + "]"