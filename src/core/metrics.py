"""
Contadores de desempenho da simulação.

    page_faults  : total de faltas de página
    evictions    : total de páginas removidas
    disk_writes  : evicções de páginas com M=1
    total_refs   : total de referências processadas
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Metrics:
    total_refs: int = 0
    page_faults: int = 0
    evictions: int = 0
    disk_writes: int = 0

    @property
    def fault_rate(self) -> float:
        """Taxa de faltas em % (0..100). Retorna 0 se não houve refs."""
        if self.total_refs == 0:
            return 0.0
        return self.page_faults / self.total_refs * 100.0

    def register_ref(self) -> None:
        self.total_refs += 1

    def register_fault(self) -> None:
        self.page_faults += 1

    def register_eviction(self, victim) -> None:
        """Registra uma evicção; conta escrita se a vítima estava suja."""
        self.evictions += 1
        if victim.M:
            self.disk_writes += 1