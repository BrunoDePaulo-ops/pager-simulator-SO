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
    frame_ids:   0   1   2
    page_ids:    1   0   7

As duas últimas linhas são colunas alinhadas: rótulo com 10 caracteres
e cada id com largura 4, como no exemplo do PDF. Frame vazio aparece
como ".".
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
    frames = result.memory.frames
    lines.append(_columns("frame_ids:", (str(f.id) for f in frames)))
    lines.append(_columns("page_ids:", (
        str(f.page.id) if f.page is not None else "." for f in frames
    )))

    return "\n".join(lines)


def _columns(label: str, values) -> str:
    """Rótulo com 10 caracteres + valores alinhados à direita em largura 4.

    Ex.: _columns("page_ids:", ["1", "0", "7"]) -> "page_ids:    1   0   7"
    """
    return f"{label:<10}" + "".join(f"{v:>4}" for v in values)
