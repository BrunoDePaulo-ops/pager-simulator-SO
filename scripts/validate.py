#!/usr/bin/env python3
"""
validate.py — Valida a saída do simulador contra o gabarito do PDF.

Uso:
    python3 scripts/validate.py

Código de saída:
    0 = todos os testes passaram
    1 = alguma divergência foi encontrada
"""
from __future__ import annotations

import subprocess
import sys

# Gabarito do PDF (faltas de página)
# None = sem gabarito no PDF (testamos apenas para garantir que não crasha)
GABARITO = {
    "silberschatz2001": {
        3: {"fifo": 15, "lru": 12, "opt": 9, "clock": 14, "nru": 10, "lfu": 13, "mfu": 15},
        4: {"fifo": 10, "lru": 8, "opt": 8, "clock": 9, "nru": 9, "lfu": 9, "mfu": 12},
    },
    "belady": {
        3: {"fifo": 9, "lru": 10, "opt": 7, "clock": 9, "nru": 10, "lfu": 10, "mfu": 9},
        4: {"fifo": 10, "lru": 8, "opt": 6, "clock": 10, "nru": 6, "lfu": 8, "mfu": 10},
    },
    "escritas": {
        # Para o escritas.trace, vamos validar faltas e escritas (ignorando evicções no validate por simplicidade)
        3: {"fifo": 6, "lru": 9, "clock": 8, "nru": 9},
    },
}

def run_simulation(algo: str, frames: int, trace: str) -> int:
    """Roda o pager via subprocesso e extrai o número de faltas."""
    cmd = [
        sys.executable, "pager.py",
        "--algo", algo,
        "--frames", str(frames),
        "--trace", f"traces/{trace}.trace",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"Erro ao rodar {cmd}: {result.stderr}")
        sys.exit(1)

    for line in result.stdout.splitlines():
        if line.startswith("Faltas de página:"):
            return int(line.split(":")[1].strip())
            
    raise RuntimeError(f"Não achei 'Faltas de página' na saída:\n{result.stdout}")

def main() -> int:
    failures = 0
    total = 0

    print("Iniciando validação automática contra o gabarito...\n")

    for trace, por_frames in GABARITO.items():
        for frames, por_algo in por_frames.items():
            for algo, esperado in por_algo.items():
                total += 1
                obtido = run_simulation(algo, frames, trace)
                
                if obtido == esperado:
                    status = "✅ OK  "
                else:
                    status = "❌ FALHA"
                    failures += 1
                    
                print(f"{status} | Trace: {trace:16s} | Frames: {frames} | Algo: {algo:5s} | Esperado: {esperado:2d} | Obtido: {obtido:2d}")

    print("-" * 80)
    if failures == 0:
        print(f"🎉 Sucesso! Todos os {total} casos de teste bateram com o gabarito.")
        return 0
    else:
        print(f"⚠️  Atenção: {failures} de {total} casos divergiram do gabarito.")
        return 1

if __name__ == "__main__":
    sys.exit(main())