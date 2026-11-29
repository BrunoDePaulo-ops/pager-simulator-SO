"""
Servidor HTTP local da visualização (só biblioteca padrão).

Rotas:
    GET  /                 -> a página (static/index.html)
    GET  /api/opcoes       -> traços da pasta traces/ e algoritmos
    GET  /api/traco?nome=X -> texto de um traço da pasta (para o editor)
    POST /api/simular      -> roda a simulação (JSON, ver api.simulate)

Escuta apenas em 127.0.0.1: a página não fica acessível para outras
máquinas da rede.
"""
from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from src.visual import api

STATIC_DIR = Path(__file__).resolve().parent / "static"
# Corpo máximo de uma requisição (o .trace vai dentro dele, em JSON).
# Pior caso do JSON: cada caractere vira um escape \uXXXX (6 bytes).
MAX_BODY = api.MAX_TRACE_CHARS * 6 + 4096


class Handler(BaseHTTPRequestHandler):
    server_version = "PagerVisual/1.0"

    # ------------------------------------------------------------------
    # respostas
    # ------------------------------------------------------------------

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"error": message})

    # ------------------------------------------------------------------
    # rotas
    # ------------------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 (nome exigido pelo http.server)
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            body = (STATIC_DIR / "index.html").read_bytes()
            self._send(HTTPStatus.OK, body, "text/html; charset=utf-8")
        elif path == "/api/traco":
            query = parse_qs(urlsplit(self.path).query)
            name = query.get("nome", [""])[0]
            try:
                self._json(HTTPStatus.OK, {"name": name, "text": api.read_trace(name)})
            except api.ApiError as e:
                self._error(HTTPStatus.NOT_FOUND, str(e))
        elif path == "/api/opcoes":
            self._json(HTTPStatus.OK, {
                "traces": api.list_traces(),
                "algorithms": api.algorithms(),
                "max_frames": api.MAX_FRAMES,
            })
        else:
            self._error(HTTPStatus.NOT_FOUND, "Não encontrado.")

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?", 1)[0] != "/api/simular":
            self._error(HTTPStatus.NOT_FOUND, "Não encontrado.")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                        "Requisição grande demais.")
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error(HTTPStatus.BAD_REQUEST, "JSON inválido.")
            return

        try:
            self._json(HTTPStatus.OK, api.simulate(payload))
        except api.ApiError as e:
            self._error(HTTPStatus.BAD_REQUEST, str(e))
        except Exception as e:  # noqa: BLE001
            # Sem isto a conexão cai sem resposta e a página culpa a rede.
            self._error(HTTPStatus.INTERNAL_SERVER_ERROR,
                        f"Erro interno na simulação: {type(e).__name__}: {e}")

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Silencia o log de cada requisição no terminal.
        pass


def make_server(port: int = 8000) -> ThreadingHTTPServer:
    """Cria o servidor em 127.0.0.1:port (port=0 escolhe uma porta livre)."""
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
