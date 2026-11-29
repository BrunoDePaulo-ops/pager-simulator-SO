"""
Formato da saída: resumo final e modo --verbose, comparados com os
exemplos do enunciado.

Rode com:  pytest tests/test_output.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.algorithms.lru import LRUAlgorithm
from src.core.simulator import run_simulation
from src.output.formatter import format_result
from src.trace_parser import parse_trace

SILBERSCHATZ = "traces/silberschatz2001.trace"


def test_resumo_lru_igual_ao_pdf():
    result = run_simulation(LRUAlgorithm(), 3, parse_trace(SILBERSCHATZ))
    assert format_result(result).splitlines() == [
        "Algoritmo: LRU",
        "Frames: 3",
        "Referências: 20",
        "Faltas de página: 12",
        "Taxa de faltas: 60.00%",
        "Evicções: 9",
        "Escritas em disco: 0",
        "Conjunto residente final:",
        "frame_ids:   0   1   2",
        "page_ids:    1   0   7",
    ]


def test_resumo_com_frame_vazio(tmp_path):
    trace = tmp_path / "curto.trace"
    trace.write_text("5\n", encoding="utf-8")
    result = run_simulation(LRUAlgorithm(), 3, parse_trace(trace))
    assert format_result(result).splitlines()[-1] == "page_ids:    5   .   ."


def test_verbose_lru_igual_ao_pdf(capsys):
    run_simulation(LRUAlgorithm(), 3, parse_trace(SILBERSCHATZ), verbose=True)
    linhas = capsys.readouterr().out.splitlines()
    assert linhas[:10] == [
        " 1  ref=7  [7 . .]  falta",
        " 2  ref=0  [7 0 .]  falta",
        " 3  ref=1  [7 0 1]  falta",
        " 4  ref=2  [2 0 1]  falta (remove 7)",
        " 5  ref=0  [2 0 1]  acerto",
        " 6  ref=3  [2 0 3]  falta (remove 1)",
        " 7  ref=0  [2 0 3]  acerto",
        " 8  ref=4  [4 0 3]  falta (remove 2)",
        " 9  ref=2  [4 0 2]  falta (remove 3)",
        "10  ref=3  [4 3 2]  falta (remove 0)",
    ]


def test_verbose_marca_escrita(capsys):
    run_simulation(LRUAlgorithm(), 3, parse_trace("traces/escritas.trace"),
                   verbose=True)
    linhas = capsys.readouterr().out.splitlines()
    # Passo 5: página 4 entra e expulsa a 2 (limpa)...
    assert linhas[4] == " 5  ref=4  [1 4 3]  falta (remove 2)"
    # ...passo 6: 2 W volta e expulsa a 3, que estava suja.
    assert linhas[5] == " 6  ref=2  [1 4 2]  falta (remove 3) (escrita)"
