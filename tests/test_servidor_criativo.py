"""As rotas da tela pros três caminhos (escolher) e pro gostei / não gostei, sem navegador."""

import os

import pytest

from ajuda_tela import cards_de_exemplo, criar_fotos, esperar, pedido
from motor import caminhos, gosto, projeto
from motor.servidor import CABECALHO_SEGREDO, Servidor


def _dois(cor):
    return [{"papel": "capa", "fundo": {"tipo": "cor", "cor": cor},
             "pecas": [{"tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 80, "papel": "titulo", "ideia": True,
                        "trechos": [{"t": "capa", "voz": "grita"}]}]},
            {"papel": "meio", "pecas": []}]


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {"nome": "Marca Inventada"}, "cards": cards})
    caminhos.salvar(pasta, "seguro", "o claro", "uma fila", _dois("fundo_claro"))
    caminhos.salvar(pasta, "ousado", "o forte", "um cadeado", _dois("acento"))
    return pasta


@pytest.fixture
def desenhos():
    return []


@pytest.fixture
def srv(prj, desenhos):
    s = Servidor(prj, conferir=False, rodar_gosto=lambda pasta, card: desenhos.append(card) or 0).iniciar()
    yield s
    s.parar()


def _seg(srv):
    return {CABECALHO_SEGREDO: srv.segredo}


def test_o_projeto_vem_com_os_caminhos_e_o_gosto(srv):
    status, d = pedido(srv, "GET", "/api/projeto")
    assert status == 200
    assert set(d["projeto"]["caminhos"]) == {"seguro", "ousado"} and d["projeto"]["caminho"] == ""
    assert d["rotulos_caminhos"]["fora"] == "fora da caixa"
    assert d["gosto"] == {}


def test_escolher_pela_tela(srv, prj):
    base = pedido(srv, "GET", "/api/projeto")[1]["versao"]
    status, d = pedido(srv, "POST", "/api/caminho", {"nome": "ousado", "base": base}, _seg(srv))
    assert status == 200, d
    assert d["projeto"]["caminho"] == "ousado" and d["projeto"]["ideia"] == "um cadeado" and d["versao"] != base
    assert projeto.ler(prj)["conceito"] == "o forte"
    assert os.path.isfile(os.path.join(prj, caminhos.ARQUIVO_ESCOLHIDO))


def test_escolher_recusa_sem_segredo_versao_velha_e_nome_errado(srv, prj):
    base = pedido(srv, "GET", "/api/projeto")[1]["versao"]
    assert pedido(srv, "POST", "/api/caminho", {"nome": "ousado", "base": base})[0] == 403
    assert pedido(srv, "POST", "/api/caminho", {"nome": "ousado", "base": base},
                  dict(_seg(srv), Origin="http://exemplo.com"))[0] == 403
    projeto.definir_conceito(prj, "o Claude mexeu")
    status, d = pedido(srv, "POST", "/api/caminho", {"nome": "ousado", "base": base}, _seg(srv))
    assert status == 409 and d["erro"] == "conflito" and d["projeto"]["conceito"] == "o Claude mexeu"
    assert projeto.ler(prj)["caminho"] == ""
    base = pedido(srv, "GET", "/api/projeto")[1]["versao"]
    status, d = pedido(srv, "POST", "/api/caminho", {"nome": "fora", "base": base}, _seg(srv))
    assert status == 400 and "fora" in d["msg"]
    assert pedido(srv, "POST", "/api/caminho", {"nome": 3}, _seg(srv))[0] == 400


def test_gosto_pela_tela(srv, prj, desenhos, dados):
    status, d = pedido(srv, "POST", "/api/gosto", {"card": "c2", "voto": "gostei", "nota": "o destaque"}, _seg(srv))
    assert status == 200, d
    assert d["gosto"] == {"c2": {"voto": "gostei", "nota": "o destaque"}}
    esperar(lambda: desenhos == ["c2"])
    assert os.path.isdir(os.path.join(dados, "gosto", "marca-inventada"))
    assert pedido(srv, "GET", "/api/projeto")[1]["gosto"] == d["gosto"]
    status, d = pedido(srv, "POST", "/api/gosto", {"card": "c2", "voto": None}, _seg(srv))
    assert status == 200 and d["gosto"] == {}
    assert gosto.do_projeto(prj) == {}


def test_gosto_recusa(srv):
    assert pedido(srv, "POST", "/api/gosto", {"card": "c2", "voto": "gostei"})[0] == 403
    assert pedido(srv, "POST", "/api/gosto", {"card": "c2", "voto": "amei"}, _seg(srv))[0] == 400
    assert pedido(srv, "POST", "/api/gosto", {"card": ["c2"], "voto": "gostei"}, _seg(srv))[0] == 400
    status, d = pedido(srv, "POST", "/api/gosto", {"card": "c9", "voto": "gostei"}, _seg(srv))
    assert status == 400 and "c9" in d["msg"]
    assert pedido(srv, "POST", "/api/gosto", {"card": "c2", "voto": "gostei", "nota": 3}, _seg(srv))[0] == 400


@pytest.mark.navegador
def test_o_png_do_gosto_sai_pelo_cm_de_verdade(prj, dados):
    s = Servidor(prj, conferir=False).iniciar()
    try:
        status, _ = pedido(s, "POST", "/api/gosto", {"card": "c1", "voto": "nao"}, _seg(s))
        assert status == 200
        base = os.path.join(dados, "gosto", "marca-inventada")
        esperar(lambda: any(n.endswith("-c1.png") for n in os.listdir(base)), tempo=180)
        esperar(lambda: not s.desenhista.ocupado(), tempo=60)
    finally:
        s.parar()
