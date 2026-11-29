#!/usr/bin/env python3
"""
Visualização passo a passo do simulador (bônus do enunciado).

Uso:
    python3 visual.py [--port 8000] [--no-browser]

Sobe um servidor local (só 127.0.0.1) e abre a página no navegador.
A página roda a MESMA simulação da linha de comando (src/), com qualquer
algoritmo, número de frames e arquivo .trace. Ctrl+C encerra.
"""
import argparse
import os
import sys
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.visual.server import make_server


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="visual",
        description="Visualização passo a passo do simulador de páginas.",
    )
    p.add_argument("--port", type=int, default=8000,
                   help="porta local (padrão 8000; 0 = qualquer livre)")
    p.add_argument("--no-browser", action="store_true",
                   help="não abre o navegador automaticamente")
    args = p.parse_args(argv)
    if not 0 <= args.port <= 65535:
        p.error("--port deve estar entre 0 e 65535")

    try:
        server = make_server(args.port)
    except OSError as e:
        print(f"erro: não foi possível usar a porta {args.port} ({e}). "
              f"Tente outra com --port.", file=sys.stderr)
        return 1

    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Visualização em {url}  (Ctrl+C para encerrar)")
    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
