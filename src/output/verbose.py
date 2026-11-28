"""
Impressão passo a passo do modo --verbose.

Formato (uma linha por referência, igual ao exemplo do PDF):

    1 ref=7 [7 . .] falta
    2 ref=0 [7 0 .] falta
    ...

Regras:
    - frames vazios aparecem como "."
    - hit: "acerto"
    - fault sem evicção: "falta"
    - fault com evicção: "falta (remove X)" e, se X.M, " (escrita)"
"""
from __future__ import annotations

from src.algorithms.base import AccessResult
from src.core.memory import Memory
from src.trace_parser import Reference


class VerbosePrinter:
    def __init__(self, algo_name: str, n_frames: int):
        self.algo_name = algo_name
        self.n_frames = n_frames

    def print_step(
        self,
        step: int,
        ref: Reference,
        result: AccessResult,
        memory: Memory,
    ) -> None:
        # Estado dos frames, com "." para vazios
        frames_repr = " ".join(
            str(f.page.id) if f.page is not None else "."
            for f in memory.frames
        )

        # Sufixo: acerto / falta / falta (remove X) [(escrita)]
        if result.hit:
            suffix = "acerto"
        else:
            if result.victim is None:
                suffix = "falta"
            else:
                suffix = f"falta (remove {result.victim.id})"
                if result.wrote_disk:
                    suffix += " (escrita)"

        print(f"{step} ref={ref.page_id} [{frames_repr}] {suffix}")

    def print_footer(self) -> None:
        print()