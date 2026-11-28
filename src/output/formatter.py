"""
Formatação do resumo final da simulação.

Reproduz exatamente o formato do enunciado:

    Algoritmo: LRU
    Frames: 3
    Referências: 20
    Faltas de página: 12
    Taxa de faltas: 60.00%
    Evicções: 9
    Escritas em disco: 0
    Conjunto residente final:
    frame_ids: 0 1 2
    page_ids: 1 0 7
"""
from __future__ import annotations

from src.core.simulator import SimulationResult


def format_result(result: SimulationResult) -> str:
    """Devolve o resumo formatado como string (para stdout ou teste)."""
    lines: list[str] = []

    lines.append(f"Algoritmo: {result.algo_name.upper()}")
    lines.append(f"Frames: {result.n_frames}")
    lines.append(f"Referências: {result.total_refs}")
    lines.append(f"Faltas de página: {result.faults}")
    lines.append(f"Taxa de faltas: {result.fault_rate:.2f}%")
    lines.append(f"Evicções: {result.evictions}")
    lines.append(f"Escritas em disco: {result.disk_writes}")

    lines.append("Conjunto residente final:")
    frame_ids = " ".join(str(f.id) for f in result.memory.frames)
    page_ids = " ".join(
        str(f.page.id) if f.page is not None else "."
        for f in result.memory.frames
    )
    lines.append(f"frame_ids: {frame_ids}")
    lines.append(f"page_ids: {page_ids}")

    return "\n".join(lines)