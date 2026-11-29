#!/usr/bin/env python3
"""
validate.py — Valida a saída do simulador contra o gabarito do PDF.

Uso (de qualquer diretório):
    python3 scripts/validate.py

Roda o pager.py como subprocesso (exatamente como o professor faria) e
compara faltas, evicções e escritas em disco com os valores do enunciado.

Código de saída:
    0 = todos os casos bateram
    1 = alguma divergência foi encontrada
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGER = ROOT / "pager.py"
TRACES = ROOT / "traces"

# Gabarito do PDF. Cada valor é (faltas, evicções, escritas) ou só faltas.
# Somente valores que constam no enunciado: nada aqui foi tirado do próprio
# simulador (para belady, o PDF só traz FIFO, LRU e Ótimo).
GABARITO: dict[str, dict[int, dict[str, int | tuple[int, int, int]]]] = {
    "silberschatz2001": {
        3: {"fifo": 15, "lru": 12, "opt": 9, "clock": 14, "nru": 10, "lfu": 13, "mfu": 15},
        4: {"fifo": 10, "lru": 8, "opt": 8, "clock": 9, "nru": 9, "lfu": 9, "mfu": 12},
    },
    "belady": {
        3: {"fifo": 9, "lru": 10, "opt": 7},
        4: {"fifo": 10, "lru": 8, "opt": 6},
    },
    "escritas": {
        3: {"fifo": (6, 3, 3), "lru": (9, 6, 3), "clock": (8, 5, 3), "nru": (9, 6, 2)},
    },
}

CAMPOS = {
    "Faltas de página": 0,
    "Evicções": 1,
    "Escritas em disco": 2,
}


def run_pager(algo: str, frames: int, trace: str) -> tuple[int, int, int]:
    """Roda o pager e devolve (faltas, evicções, escritas)."""
    cmd = [
        sys.executable, str(PAGER),
        "--algo", algo,
        "--frames", str(frames),
        "--trace", str(TRACES / f"{trace}.trace"),
    ]
    # Força UTF-8 nos dois lados do pipe: sem isso, no Windows o filho
    # escreve em cp1252 e os acentos de "Faltas de página" não batem.
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(cmd, capture_output=True, env=env)
    stdout = result.stdout.decode("utf-8")

    if result.returncode != 0:
        raise RuntimeError(
            f"pager saiu com código {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')}"
        )

    valores = [None, None, None]
    for line in stdout.splitlines():
        rotulo, _, valor = line.partition(":")
        if rotulo in CAMPOS:
            valores[CAMPOS[rotulo]] = int(valor.strip())

    if None in valores:
        raise RuntimeError(f"saída incompleta do pager:\n{stdout}")
    return valores[0], valores[1], valores[2]


def main() -> int:
    # Garante que os acentos saiam corretamente em qualquer terminal.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    failures = 0
    total = 0
    print("Validação contra o gabarito do enunciado\n")

    for trace, por_frames in GABARITO.items():
        for frames, por_algo in por_frames.items():
            for algo, esperado in por_algo.items():
                total += 1
                try:
                    faltas, evic, escr = run_pager(algo, frames, trace)
                except RuntimeError as e:
                    # Um caso quebrado não esconde o resultado dos outros.
                    failures += 1
                    print(f"[ERRO ] {trace:16s} frames={frames} {algo:5s} {e}")
                    continue

                if isinstance(esperado, tuple):
                    obtido_txt = f"{faltas}/{evic}/{escr}"
                    esperado_txt = "/".join(map(str, esperado))
                    ok = (faltas, evic, escr) == esperado
                else:
                    obtido_txt = str(faltas)
                    esperado_txt = str(esperado)
                    ok = faltas == esperado

                status = "OK   " if ok else "FALHA"
                failures += not ok
                print(f"[{status}] {trace:16s} frames={frames} {algo:5s} "
                      f"esperado={esperado_txt:8s} obtido={obtido_txt}")

    print("-" * 70)
    print("(escritas.trace compara faltas/evicções/escritas)")
    if failures == 0:
        print(f"Todos os {total} casos bateram com o gabarito.")
        return 0
    print(f"{failures} de {total} casos divergiram do gabarito.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
