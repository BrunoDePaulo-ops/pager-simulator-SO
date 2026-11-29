"""
Lógica da API da visualização, sem nada de HTTP.

O servidor (src/visual/server.py) só traduz requisições para estas
funções. Separar assim permite testar a API com pytest sem subir
servidor nenhum.

A simulação é a MESMA da linha de comando: run_simulation() com o
algoritmo da factory de src/cli.py. A visualização apenas registra, via
o callback on_step, o estado dos frames depois de cada referência.
"""
from __future__ import annotations

from pathlib import Path

from src.cli import ALGORITHMS
from src.core.simulator import run_simulation
from src.trace_parser import TraceParseError, parse_trace, parse_trace_text

ROOT = Path(__file__).resolve().parent.parent.parent
TRACES_DIR = ROOT / "traces"

ALGO_NAMES = {
    "fifo": "FIFO",
    "lru": "LRU",
    "opt": "Ótimo",
    "clock": "Clock",
    "nru": "NRU",
    "lfu": "LFU",
    "mfu": "MFU",
}

# Limites de proteção da visualização (a CLI não tem limite).
# Mais frames que isso não cabe numa tabela legível, e frames acima do
# número de páginas distintas do traço nunca são usados.
MAX_FRAMES = 1024
# Tamanho máximo do texto de um .trace enviado pelo navegador.
MAX_TRACE_CHARS = 2_000_000
# Teto de células (referências × frames) devolvidas numa resposta.
MAX_CELLS = 2_000_000


class ApiError(ValueError):
    """Entrada inválida; a mensagem vai direto para a tela."""


def list_traces() -> list[str]:
    """Nomes dos .trace da pasta traces/, em ordem alfabética."""
    return sorted(p.name for p in TRACES_DIR.glob("*.trace") if p.is_file())


def read_trace(name) -> str:
    """Texto de um .trace da pasta traces/ (para o editor da página).

    Só aceita nomes da lista: um caminho vindo do navegador nunca é aberto.
    """
    if name not in list_traces():
        raise ApiError("Traço desconhecido.")
    return (TRACES_DIR / name).read_text(encoding="utf-8-sig")


def algorithms() -> list[dict]:
    """Algoritmos disponíveis, na ordem do enunciado."""
    return [{"id": a, "name": ALGO_NAMES.get(a, a.upper())} for a in ALGORITHMS]


def _parse_frames(value) -> int:
    # bool é subclasse de int em Python: True não pode virar 1 frame.
    if isinstance(value, bool):
        raise ApiError("Número de frames inválido.")
    try:
        frames = int(value)
    except (TypeError, ValueError, OverflowError):
        # OverflowError: o JSON aceita 1e999, que vira infinito.
        raise ApiError("Número de frames deve ser um inteiro.") from None
    if isinstance(value, float) and value != frames:
        raise ApiError("Número de frames deve ser um inteiro.")
    if frames < 1:
        raise ApiError("Número de frames deve ser maior ou igual a 1.")
    if frames > MAX_FRAMES:
        raise ApiError(f"A visualização aceita até {MAX_FRAMES} frames.")
    return frames


def _load_references(payload: dict):
    """Devolve (nome do traço, lista de Reference)."""
    text = payload.get("trace_text")
    name = payload.get("trace_name")

    try:
        if text is not None:
            if not isinstance(text, str):
                raise ApiError("Conteúdo do traço inválido.")
            if len(text) > MAX_TRACE_CHARS:
                raise ApiError("Arquivo de traço grande demais para a visualização.")
            label = name if isinstance(name, str) and name else "arquivo enviado"
            return label, parse_trace_text(text, source=label)

        # Traço da pasta traces/: só nomes da lista, nunca um caminho
        # vindo do navegador (evita ler arquivos fora da pasta).
        if name not in list_traces():
            raise ApiError("Traço desconhecido.")
        return name, parse_trace(TRACES_DIR / name)
    except TraceParseError as e:
        raise ApiError(f"Erro no traço: {e}") from None


def simulate(payload: dict) -> dict:
    """
    Roda uma simulação e devolve todos os passos.

    payload: {"algo": "lru", "frames": 3,
              "trace_name": "belady.trace"}            (traço da pasta)
          ou {"algo": ..., "frames": ...,
              "trace_text": "<conteúdo>", "trace_name": "meu.trace"}

    Resposta: algoritmo, frames, nome do traço, as referências
    ([página, "R"|"W", linha no arquivo]), um item por passo com o conteúdo de cada frame
    depois da referência (id da página ou None) e o resumo final, com os
    mesmos números que `python pager.py` imprime.
    """
    if not isinstance(payload, dict):
        raise ApiError("Requisição inválida.")

    algo_id = payload.get("algo")
    if algo_id not in ALGORITHMS:
        raise ApiError("Algoritmo desconhecido.")
    frames = _parse_frames(payload.get("frames"))
    trace_name, refs = _load_references(payload)

    if len(refs) * frames > MAX_CELLS:
        raise ApiError(
            "Traço e número de frames grandes demais para exibir "
            f"({len(refs)} referências × {frames} frames)."
        )

    steps: list[dict] = []

    def record(step, ref, result, memory):
        steps.append({
            "frames": [f.page.id if f.page is not None else None
                       for f in memory.frames],
            "hit": result.hit,
            "frame": result.frame_id,
            "victim": result.victim.id if result.victim is not None else None,
            "wrote": result.wrote_disk,
        })

    result = run_simulation(ALGORITHMS[algo_id](), frames, refs, on_step=record)

    return {
        "algo": algo_id,
        "algo_name": ALGO_NAMES.get(algo_id, algo_id.upper()),
        "frames": frames,
        "trace_name": trace_name,
        # [página, "R"|"W", linha do arquivo]: a linha deixa a página
        # marcar no editor qual linha do traço é a referência atual.
        "refs": [[r.page_id, r.access_type, r.line_number] for r in refs],
        "steps": steps,
        "summary": {
            "references": result.total_refs,
            "faults": result.faults,
            "fault_rate": round(result.fault_rate, 2),
            "evictions": result.evictions,
            "disk_writes": result.disk_writes,
            "final_pages": [f.page.id if f.page is not None else None
                            for f in result.memory.frames],
        },
    }
