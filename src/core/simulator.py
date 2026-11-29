"""
Orquestrador da simulação.

Responsabilidades:
    - percorrer a lista de Reference
    - delegar cada acesso ao algoritmo (algo.on_access)
    - atualizar Metrics a cada resultado
    - devolver o resultado final (memória, métricas)

NÃO conhece algoritmo concreto: recebe uma instância de
PageReplacementAlgorithm (Strategy).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from src.algorithms.base import AccessResult, PageReplacementAlgorithm
from src.core.memory import Memory
from src.core.metrics import Metrics
from src.trace_parser import Reference


@dataclass
class SimulationResult:
    """Resultado completo de uma simulação."""
    algo_name: str
    n_frames: int
    total_refs: int
    metrics: Metrics
    memory: Memory

    # Atalhos convenientes
    @property
    def faults(self) -> int:
        return self.metrics.page_faults

    @property
    def fault_rate(self) -> float:
        return self.metrics.fault_rate

    @property
    def evictions(self) -> int:
        return self.metrics.evictions

    @property
    def disk_writes(self) -> int:
        return self.metrics.disk_writes


def run_simulation(
    algo: PageReplacementAlgorithm,
    n_frames: int,
    references: list[Reference],
    verbose: bool = False,
    on_step: Callable[[int, Reference, AccessResult, Memory], None] | None = None,
) -> SimulationResult:
    """
    Executa a simulação. Se verbose=True, imprime uma linha por referência
    (delega para src.output.verbose).

    on_step, se informado, é chamado após cada referência com
    (passo 1-based, referência, resultado, memória). A visualização
    (src/visual) usa isso para registrar o estado dos frames passo a passo
    sem duplicar a lógica de simulação.
    """
    memory = Memory(n_frames)
    metrics = Metrics()

    if hasattr(algo, "set_trace"):
        algo.set_trace(references)

    # Import tardio para evitar ciclo (output depende de core)
    printer = None
    if verbose:
        from src.output.verbose import VerbosePrinter
        printer = VerbosePrinter(algo.name, n_frames, len(references))

    for idx, ref in enumerate(references):
        metrics.register_ref()
        result: AccessResult = algo.on_access(
            ref.page_id, ref.access_type, idx, memory
        )

        if not result.hit:
            metrics.register_fault()
            if result.victim is not None:
                metrics.register_eviction(result.victim)

        if printer is not None:
            printer.print_step(idx + 1, ref, result, memory)
        if on_step is not None:
            on_step(idx + 1, ref, result, memory)

    if printer is not None:
        printer.print_footer()

    return SimulationResult(
        algo_name=algo.name,
        n_frames=n_frames,
        total_refs=len(references),
        metrics=metrics,
        memory=memory,
    )