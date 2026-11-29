"""
Testes da visualização (bônus): a API devolve os mesmos números da CLI,
aceita qualquer número de frames e traços enviados pelo navegador, e o
servidor responde nas rotas esperadas.

Rode com:  pytest tests/test_visual.py -v
"""
from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.cli import ALGORITHMS
from src.core.simulator import run_simulation
from src.trace_parser import parse_trace
from src.visual import api
from src.visual.server import make_server


# ---------------------------------------------------------------------------
# API (sem HTTP)
# ---------------------------------------------------------------------------

def test_lista_os_tracos_da_pasta():
    nomes = api.list_traces()
    assert {"belady.trace", "escritas.trace", "silberschatz2001.trace"} <= set(nomes)
    assert nomes == sorted(nomes)


@pytest.mark.parametrize("algo", sorted(ALGORITHMS))
@pytest.mark.parametrize("trace", ["silberschatz2001.trace", "belady.trace", "escritas.trace"])
@pytest.mark.parametrize("frames", [1, 3, 4, 7])
def test_mesmos_numeros_da_cli(algo, trace, frames):
    """A visualização não tem simulação própria: bate com run_simulation."""
    out = api.simulate({"algo": algo, "frames": frames, "trace_name": trace})
    cli = run_simulation(ALGORITHMS[algo](), frames, parse_trace(f"traces/{trace}"))
    s = out["summary"]
    assert (s["faults"], s["evictions"], s["disk_writes"]) == (cli.faults, cli.evictions, cli.disk_writes)
    assert len(out["steps"]) == cli.total_refs
    # O último passo é o conjunto residente final.
    assert out["steps"][-1]["frames"] == [f.page.id if f.page else None for f in cli.memory.frames]
    assert s["final_pages"] == out["steps"][-1]["frames"]


def test_passos_do_lru_iguais_ao_verbose_do_pdf():
    out = api.simulate({"algo": "lru", "frames": 3, "trace_name": "silberschatz2001.trace"})
    passos = out["steps"]
    assert passos[0] == {"frames": [7, None, None], "hit": False, "frame": 0, "victim": None, "wrote": False}
    assert passos[3] == {"frames": [2, 0, 1], "hit": False, "frame": 0, "victim": 7, "wrote": False}
    assert passos[4] == {"frames": [2, 0, 1], "hit": True, "frame": 1, "victim": None, "wrote": False}
    assert passos[9]["frames"] == [4, 3, 2] and passos[9]["victim"] == 0


def test_escrita_em_disco_marcada_no_passo():
    out = api.simulate({"algo": "fifo", "frames": 3, "trace_name": "escritas.trace"})
    assert out["refs"][0] == [1, "W", 3]   # linhas 1 e 2 do arquivo: vazia e comentário
    escritas = [i + 1 for i, s in enumerate(out["steps"]) if s["wrote"]]
    assert escritas == [5, 7, 9]


def test_qualquer_numero_de_frames():
    out = api.simulate({"algo": "fifo", "frames": 50, "trace_name": "belady.trace"})
    assert out["frames"] == 50
    assert len(out["steps"][-1]["frames"]) == 50
    assert out["summary"]["faults"] == 5      # só as faltas obrigatórias
    assert out["summary"]["evictions"] == 0


def test_traco_enviado_pelo_navegador():
    out = api.simulate({
        "algo": "lru", "frames": 2,
        "trace_name": "meu.trace", "trace_text": "# teste\n1\n2 W\n1\n3\n",
    })
    assert out["trace_name"] == "meu.trace"
    # linha do arquivo junto: a página usa para marcar o editor
    assert out["refs"] == [[1, "R", 2], [2, "W", 3], [1, "R", 4], [3, "R", 5]]
    assert out["summary"]["faults"] == 3
    assert out["summary"]["disk_writes"] == 1   # 3 expulsa a 2, que estava suja


@pytest.mark.parametrize("payload,msg", [
    ({"algo": "xyz", "frames": 3, "trace_name": "belady.trace"}, "Algoritmo"),
    ({"algo": "lru", "frames": 0, "trace_name": "belady.trace"}, "maior ou igual a 1"),
    ({"algo": "lru", "frames": "três", "trace_name": "belady.trace"}, "inteiro"),
    ({"algo": "lru", "frames": 2.5, "trace_name": "belady.trace"}, "inteiro"),
    ({"algo": "lru", "frames": True, "trace_name": "belady.trace"}, "frames"),
    ({"algo": "lru", "frames": float("inf"), "trace_name": "belady.trace"}, "inteiro"),
    ({"algo": "lru", "frames": api.MAX_FRAMES + 1, "trace_name": "belady.trace"}, "até"),
    ({"algo": "lru", "frames": 3, "trace_name": "../pager.py"}, "desconhecido"),
    ({"algo": "lru", "frames": 3, "trace_name": "x", "trace_text": "1\nabc\n"}, "Linha 2"),
    ({"algo": "lru", "frames": 3, "trace_name": "x", "trace_text": "# vazio\n"}, "vazio"),
])
def test_entradas_invalidas(payload, msg):
    with pytest.raises(api.ApiError, match=msg):
        api.simulate(payload)


# ---------------------------------------------------------------------------
# Servidor HTTP
# ---------------------------------------------------------------------------

@pytest.fixture
def base_url():
    server = make_server(0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _post(url, data):
    req = urllib.request.Request(url, data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req)


def test_servidor_entrega_a_pagina(base_url):
    with urllib.request.urlopen(base_url + "/") as r:
        assert r.status == 200
        assert "Pager" in r.read().decode("utf-8")


def test_le_texto_do_traco():
    assert api.read_trace("belady.trace") == Path("traces/belady.trace").read_text(encoding="utf-8")
    with pytest.raises(api.ApiError, match="desconhecido"):
        api.read_trace("../pager.py")


def test_servidor_texto_do_traco(base_url):
    with urllib.request.urlopen(base_url + "/api/traco?nome=escritas.trace") as r:
        data = json.load(r)
    assert data["name"] == "escritas.trace"
    assert "1 W" in data["text"]
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base_url + "/api/traco?nome=..%2Fpager.py")
    assert e.value.code == 404


def test_servidor_opcoes(base_url):
    with urllib.request.urlopen(base_url + "/api/opcoes") as r:
        data = json.load(r)
    assert "belady.trace" in data["traces"]
    assert [a["id"] for a in data["algorithms"]] == list(ALGORITHMS)


def test_servidor_simula(base_url):
    with _post(base_url + "/api/simular",
               {"algo": "fifo", "frames": 4, "trace_name": "belady.trace"}) as r:
        assert json.load(r)["summary"]["faults"] == 10   # anomalia de Belady


def test_servidor_erro_vira_400_com_mensagem(base_url):
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(base_url + "/api/simular", {"algo": "lru", "frames": 0, "trace_name": "belady.trace"})
    assert e.value.code == 400
    assert "frames" in json.load(e.value)["error"]


def test_servidor_erro_inesperado_vira_500_com_mensagem(base_url, monkeypatch):
    def quebra(payload):
        raise RuntimeError("falha de teste")
    monkeypatch.setattr(api, "simulate", quebra)
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(base_url + "/api/simular", {"algo": "lru", "frames": 3, "trace_name": "belady.trace"})
    assert e.value.code == 500
    assert "falha de teste" in json.load(e.value)["error"]


def test_porta_fora_da_faixa():
    import visual
    with pytest.raises(SystemExit):
        visual.main(["--port", "70000", "--no-browser"])


def test_servidor_rota_desconhecida(base_url):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base_url + "/../pager.py")
    assert e.value.code == 404
