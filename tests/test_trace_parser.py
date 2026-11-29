"""
Testes do parser de .trace.

Rode com:  pytest tests/ -v
"""
from __future__ import annotations

import sys
import textwrap
from pathlib import Path

# Bootstrap: garante que `src` seja importável mesmo rodando
# `python3 tests/test_trace_parser.py` direto.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.trace_parser import (
    Reference,
    TraceParseError,
    parse_trace,
)


def _write(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "x.trace"
    p.write_text(textwrap.dedent(content), encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# Casos felizes
# ---------------------------------------------------------------------------

def test_simples_so_numeros(tmp_path):
    p = _write(tmp_path, """\
        7
        0
        1
    """)
    refs = parse_trace(p)
    assert [r.page_id for r in refs] == [7, 0, 1]
    assert all(r.access_type == "R" for r in refs)


def test_com_letras_r_w(tmp_path):
    p = _write(tmp_path, """\
        1 W
        2 R
        3 W
    """)
    refs = parse_trace(p)
    assert [(r.page_id, r.access_type) for r in refs] == [
        (1, "W"), (2, "R"), (3, "W"),
    ]


def test_mistura_sem_letra_e_com_letra(tmp_path):
    p = _write(tmp_path, """\
        7
        0 R
        1 W
    """)
    refs = parse_trace(p)
    assert [(r.page_id, r.access_type) for r in refs] == [
        (7, "R"), (0, "R"), (1, "W"),
    ]


def test_ignora_comentarios_e_linhas_vazias(tmp_path):
    p = _write(tmp_path, """\
        # cabeçalho
        7

        0 R
        # meio
        1 W

    """)
    refs = parse_trace(p)
    assert [r.page_id for r in refs] == [7, 0, 1]


def test_line_number_preservado(tmp_path):
    p = _write(tmp_path, """\
        # comentário na linha 1
        7
        # comentário na linha 3
        0 W
    """)
    refs = parse_trace(p)
    assert refs[0].line_number == 2
    assert refs[1].line_number == 4


def test_minusculas_aceitas(tmp_path):
    p = _write(tmp_path, """\
        1 w
        2 r
    """)
    refs = parse_trace(p)
    assert [r.access_type for r in refs] == ["W", "R"]


# ---------------------------------------------------------------------------
# Casos de erro
# ---------------------------------------------------------------------------

def test_pagina_invalida(tmp_path):
    p = _write(tmp_path, "abc\n")
    with pytest.raises(TraceParseError, match="página inválida"):
        parse_trace(p)


def test_pagina_negativa(tmp_path):
    p = _write(tmp_path, "-1\n")
    with pytest.raises(TraceParseError, match="negativa"):
        parse_trace(p)


@pytest.mark.parametrize("token", ["+2", "1_0", "1.5"])
def test_pagina_formato_nao_decimal(tmp_path, token):
    # int() do Python aceitaria "+2" e "1_0"; o formato do trace não.
    p = _write(tmp_path, token + "\n")
    with pytest.raises(TraceParseError, match="Linha 1"):
        parse_trace(p)


def test_tipo_acesso_invalido(tmp_path):
    p = _write(tmp_path, "1 X\n")
    with pytest.raises(TraceParseError, match="tipo de acesso inválido"):
        parse_trace(p)


def test_tres_tokens(tmp_path):
    p = _write(tmp_path, "1 R W\n")
    with pytest.raises(TraceParseError, match="esperado"):
        parse_trace(p)


def test_arquivo_inexistente(tmp_path):
    with pytest.raises(TraceParseError, match="não encontrado"):
        parse_trace(tmp_path / "nao_existe.trace")


def test_trace_vazio(tmp_path):
    p = _write(tmp_path, "# só comentários\n\n")
    with pytest.raises(TraceParseError, match="vazio"):
        parse_trace(p)


# ---------------------------------------------------------------------------
# Integração com os traces reais do enunciado
# ---------------------------------------------------------------------------

def test_silberschatz_real():
    refs = parse_trace("traces/silberschatz2001.trace")
    assert len(refs) == 20
    assert [r.page_id for r in refs[:5]] == [7, 0, 1, 2, 0]


def test_belady_real():
    refs = parse_trace("traces/belady.trace")
    assert len(refs) == 12


def test_escritas_real():
    refs = parse_trace("traces/escritas.trace")
    assert len(refs) == 10
    assert refs[0].access_type == "W"
    assert refs[1].access_type == "R"

def test_aceita_bom_utf8(tmp_path):
    # Bloco de Notas pode salvar "UTF-8 com BOM"; a 1ª linha não pode falhar.
    p = tmp_path / "bom.trace"
    p.write_bytes(b"\xef\xbb\xbf7\r\n0 W\r\n")
    assert [(r.page_id, r.access_type) for r in parse_trace(p)] == [(7, "R"), (0, "W")]


def test_so_quebras_de_linha_reais_contam(tmp_path):
    # Form feed não é quebra de linha: "1<FF>2" é uma linha só, inválida.
    p = tmp_path / "ff.trace"
    p.write_bytes(b"1\x0c2\n3\n")
    with pytest.raises(TraceParseError, match="Linha 1"):
        parse_trace(p)
