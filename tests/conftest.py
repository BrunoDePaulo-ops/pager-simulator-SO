"""
Configuração comum do pytest.

Os testes abrem os traços por caminho relativo ("traces/belady.trace").
Esta fixture muda o diretório de trabalho para a raiz do projeto em todo
teste, para que `pytest` funcione a partir de qualquer pasta.
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _rodar_na_raiz_do_projeto(monkeypatch):
    monkeypatch.chdir(ROOT)
