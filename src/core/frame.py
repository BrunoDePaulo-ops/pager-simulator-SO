"""
Um frame da memória física.

Um Frame está sempre presente (a memória tem N frames fixos).
Ou está vazio (page is None), ou contém uma Page.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.core.page import Page


@dataclass
class Frame:
    id: int
    page: Page | None = None

    @property
    def is_free(self) -> bool:
        return self.page is None

    def load(self, page: Page) -> None:
        """Coloca uma página neste frame (deve estar livre)."""
        assert self.page is None, f"frame {self.id} não está livre"
        self.page = page

    def evict(self) -> Page:
        """Remove e devolve a página residente (deve estar ocupado)."""
        assert self.page is not None, f"frame {self.id} está vazio"
        page = self.page
        self.page = None
        return page

    def __repr__(self) -> str:
        return f"Frame({self.id}: {self.page.id if self.page else '.'})"