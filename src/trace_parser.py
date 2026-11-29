"""
Parsing do arquivo .trace.

Formato (uma referência por linha):
    <pagina>              -> leitura (equivale a "R")
    <pagina> R            -> leitura
    <pagina> W            -> escrita (página passa a modificada)
    # comentário          -> ignorado
    <linha em branco>     -> ignorada

Retorno: lista de objetos Reference, cada um com:
    - page_id: int
    - access_type: "R" ou "W"
    - line_number: int (1-based, útil para mensagens de erro)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_INT_RE = re.compile(r"-?[0-9]+")
# Só quebras de linha reais (como ao ler o arquivo e no editor da página).
# str.splitlines() também quebraria em form feed, \x1c, \u2028 etc.
_LINE_BREAK_RE = re.compile(r"\r\n|\r|\n")


@dataclass(frozen=True)
class Reference:
    """Uma referência do trace: qual página e que tipo de acesso."""
    page_id: int
    access_type: str          # "R" ou "W"
    line_number: int          # 1-based, para diagnósticos


class TraceParseError(ValueError):
    """Erro de formato no arquivo .trace, com número de linha."""


def parse_trace(path: str | Path) -> list[Reference]:
    """
    Lê o arquivo e retorna a lista de Reference, na ordem do arquivo.

    Levanta TraceParseError se alguma linha não-comentário/não-vazia
    estiver malformada.
    """
    path = Path(path)
    if not path.is_file():
        raise TraceParseError(f"Arquivo não encontrado: {path}")

    # utf-8-sig: aceita arquivos salvos com BOM (ex.: Bloco de Notas).
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return parse_trace_text(f.read(), source=str(path))


def parse_trace_text(text: str, source: str = "<texto>") -> list[Reference]:
    """
    Mesmo formato de parse_trace(), mas a partir do conteúdo já lido.

    Usado pela visualização (visual.py), que recebe o .trace enviado pelo
    navegador sem gravá-lo em disco. `source` só aparece na mensagem de
    trace vazio.
    """
    references: list[Reference] = []

    if text.startswith("\ufeff"):  # BOM no início do texto enviado
        text = text[1:]
    lines = _LINE_BREAK_RE.split(text)
    if lines and lines[-1] == "":
        lines.pop()  # quebra de linha final não cria uma linha a mais

    for line_number, raw in enumerate(lines, start=1):
        line = raw.strip()

        # Ignora vazias e comentários
        if not line or line.startswith("#"):
            continue

        parts = line.split()
        if len(parts) > 2:
            raise TraceParseError(
                f"Linha {line_number}: esperado '<pagina> [R|W]', "
                f"recebido: {line!r}"
            )

        # --- página ---
        page_token = parts[0]
        # Só dígitos (com '-' opcional, para a mensagem de página
        # negativa). int() sozinho aceitaria "+5" e "1_0" (= 10).
        try:
            if not _INT_RE.fullmatch(page_token):
                raise ValueError
            page_id = int(page_token)
        except ValueError:
            raise TraceParseError(
                f"Linha {line_number}: página inválida {page_token!r} "
                f"(esperado inteiro decimal sem sinal, ex.: 7)"
            ) from None
        if page_id < 0:
            raise TraceParseError(
                f"Linha {line_number}: página negativa {page_id}"
            )

        # --- tipo de acesso ---
        if len(parts) == 2:
            access_type = parts[1].upper()
            if access_type not in ("R", "W"):
                raise TraceParseError(
                    f"Linha {line_number}: tipo de acesso inválido "
                    f"{parts[1]!r} (esperado 'R' ou 'W')"
                )
        else:
            access_type = "R"  # sem letra => leitura

        references.append(
            Reference(
                page_id=page_id,
                access_type=access_type,
                line_number=line_number,
            )
        )

    if not references:
        raise TraceParseError(f"Trace vazio (nenhuma referência válida): {source}")

    return references