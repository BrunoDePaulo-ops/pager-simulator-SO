#!/usr/bin/env python3
"""
Entry point do simulador de substituição de páginas.

Uso:
    python3 pager.py --algo <ALGO> --frames <N> --trace <arquivo> [--verbose]

Este arquivo é intencionalmente mínimo: só delega para src.cli.main().
Toda a lógica vive em src/.
"""
import sys
import os

# Garante que a raiz do projeto esteja no sys.path, para que `src` seja
# importável mesmo quando o script é executado de outro diretório.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.cli import main

if __name__ == "__main__":
    sys.exit(main())