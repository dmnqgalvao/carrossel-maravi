"""O PUT /api/projeto, sem navegador: grava só os cards, com segredo, origem, tipo, tamanho e a versão base."""

import json
import os

import pytest

from ajuda_tela import cards_de_exemplo, criar_fotos, pedido
from motor import projeto
from motor.servidor import CABECALHO_SEGREDO, LIMITE_JSON, Servidor


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "conceito": "um conceito", "cards": cards})
    return pasta


@pytest.fixture
def srv(prj):
    s = Servidor(prj, conferir=False).iniciar()
    yield s
    s.parar()


def _bytes(prj):
    with open(os.path.join(prj, projeto.ARQUIVO), "rb") as f:
        return f.read()


def _cards_com_x(prj, x):
    cards = projeto.ler(prj)["cards"]
    cards[1]["pecas"][0]["x"] = x
    return cards


def _put(srv, corpo, **cab):
    cabecalhos = {CABECALHO_SEGREDO: srv.segredo}
    cabecalhos.update(cab)
    return pedido(srv, "PUT", "/api/projeto", corpo, cabecalhos)


def test_put_grava_e_devolve_versao(srv, prj):
    base = projeto.versao(prj)
    status, dados = _put(srv, {"cards": _cards_com_x(prj, 300), "base": base},
                         Origin="http://%s" % srv.host)
    assert status == 200
    assert dados["versao"] == projeto.versao(prj) != base
    assert projeto.ler(prj)["cards"][1]["pecas"][0]["x"] == 300
    assert dados["projeto"]["cards"] == projeto.ler(prj)["cards"]
    assert "cores" in dados["projeto"]["marca"]   # a marca completa, como no GET
    assert dados["guias"]["c3"] == {"margens": [108] * 4, "assinatura": 1136}   # as guias do que ficou gravado


def test_put_sem_segredo_403_e_nada_gravado(srv, prj):
    antes = _bytes(prj)
    corpo = {"cards": _cards_com_x(prj, 300), "base": projeto.versao(prj)}
    status, dados = pedido(srv, "PUT", "/api/projeto", corpo)
    assert (status, dados["erro"]) == (403, "segredo")
    assert _bytes(prj) == antes


def test_put_com_segredo_errado_403(srv, prj):
    antes = _bytes(prj)
    status, dados = _put(srv, {"cards": _cards_com_x(prj, 300), "base": projeto.versao(prj)},
                         **{CABECALHO_SEGREDO: srv.segredo[:-1] + "x"})
    assert (status, dados["erro"]) == (403, "segredo")
    assert _bytes(prj) == antes


@pytest.mark.parametrize("origem", ["https://exemplo.com", "http://localhost:{porta}", "http://127.0.0.1:1", "null"])
def test_put_com_origin_de_fora_403(srv, prj, origem):
    antes = _bytes(prj)
    status, dados = _put(srv, {"cards": _cards_com_x(prj, 300), "base": projeto.versao(prj)},
                         Origin=origem.format(porta=srv.porta))
    assert (status, dados["erro"]) == (403, "origem")
    assert _bytes(prj) == antes


def test_put_com_host_trocado_403(srv, prj):
    antes = _bytes(prj)
    status, dados = _put(srv, {"cards": _cards_com_x(prj, 300), "base": projeto.versao(prj)},
                         Host="exemplo.com")
    assert (status, dados["erro"]) == (403, "host")
    assert _bytes(prj) == antes


def test_put_sem_json_415(srv, prj):
    antes = _bytes(prj)
    corpo = json.dumps({"cards": _cards_com_x(prj, 300), "base": projeto.versao(prj)}).encode("utf-8")
    status, dados = _put(srv, corpo, **{"Content-Type": "text/plain"})
    assert (status, dados["erro"]) == (415, "tipo")
    assert _bytes(prj) == antes


def test_put_sem_tamanho_411(srv, prj):
    status, dados = pedido(srv, "PUT", "/api/projeto", None,
                           {CABECALHO_SEGREDO: srv.segredo, "Content-Type": "application/json"})
    assert (status, dados["erro"]) == (411, "tamanho")


def test_put_grande_demais_413_sem_ler_o_corpo(srv, prj):
    """O servidor responde só pelo Content-Length: o corpo (que nem foi mandado) não é esperado."""
    antes = _bytes(prj)
    status, dados = pedido(srv, "PUT", "/api/projeto", None,
                           {CABECALHO_SEGREDO: srv.segredo, "Content-Type": "application/json",
                            "Content-Length": str(LIMITE_JSON + 1)})
    assert (status, dados["erro"]) == (413, "grande")
    assert _bytes(prj) == antes


def test_put_base_velha_409_com_o_projeto_atual(srv, prj):
    velha = projeto.versao(prj)
    cards = _cards_com_x(prj, 300)
    projeto.mudar_peca(prj, "c2", "p1", {"y": 500})
    antes = _bytes(prj)
    status, dados = _put(srv, {"cards": cards, "base": velha})
    assert (status, dados["erro"]) == (409, "conflito")
    assert dados["versao"] == projeto.versao(prj)
    assert dados["projeto"]["cards"] == projeto.ler(prj)["cards"]
    assert _bytes(prj) == antes


def test_put_invalido_400_com_os_campos(srv, prj):
    antes = _bytes(prj)
    cards = projeto.ler(prj)["cards"]
    cards[0]["pecas"][0]["tam"] = "grande"
    status, dados = _put(srv, {"cards": cards, "base": projeto.versao(prj)})
    assert (status, dados["erro"]) == (400, "invalido")
    assert dados["campos"] == ["cards[0].pecas[0].tam: precisa ser número"]
    assert _bytes(prj) == antes


@pytest.mark.parametrize("corpo", [[], {"cards": {}}, {"cards": []}, {"base": "x"}])
def test_put_sem_cards_e_base_400(srv, prj, corpo):
    antes = _bytes(prj)
    status, dados = _put(srv, corpo)
    assert (status, dados["erro"]) == (400, "invalido")
    assert _bytes(prj) == antes


@pytest.mark.parametrize("arquivo", ["../x.jpg", "/etc/hosts", "atalho", "fotos/nao-existe.jpg"])
def test_put_com_arquivo_fora_do_projeto_400(srv, prj, tmp_path, arquivo):
    if arquivo == "atalho":
        fora = tmp_path / "fora.jpg"
        fora.write_bytes(b"x")
        os.symlink(str(fora), os.path.join(prj, "fotos", "atalho.jpg"))
        arquivo = "fotos/atalho.jpg"
    antes = _bytes(prj)
    cards = projeto.ler(prj)["cards"]
    cards[0]["fundo"]["arquivo"] = arquivo
    status, dados = _put(srv, {"cards": cards, "base": projeto.versao(prj)})
    assert status == 400 and dados["erro"] in ("invalido", "arquivo") and dados["msg"]
    assert _bytes(prj) == antes


def test_put_nao_muda_a_marca(srv, prj):
    base = projeto.versao(prj)
    status, _ = _put(srv, {"cards": _cards_com_x(prj, 300), "base": base,
                           "marca": {"cores": {"acento": "#ff0000"}}, "conceito": "outro", "nome": "outro"})
    assert status == 200
    d = projeto.ler(prj)
    assert d["marca"] == {} and d["conceito"] == "um conceito" and d["nome"] == "teste"
    assert d["cards"][1]["pecas"][0]["x"] == 300


def test_put_em_outra_rota_404(srv, prj):
    antes = _bytes(prj)
    status, _ = pedido(srv, "PUT", "/api/outra", {"cards": [], "base": "x"}, {CABECALHO_SEGREDO: srv.segredo})
    assert status == 404
    assert _bytes(prj) == antes


def _put_cru(srv, corpo):
    return pedido(srv, "PUT", "/api/projeto", corpo,
                  {CABECALHO_SEGREDO: srv.segredo, "Content-Type": "application/json"})


@pytest.mark.parametrize("numero", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_put_com_numero_que_nao_e_finito_400_e_nada_gravado(srv, prj, numero):
    antes = _bytes(prj)
    corpo = json.dumps({"cards": _cards_com_x(prj, "@@"), "base": projeto.versao(prj)}).replace('"@@"', numero)
    status, dados = _put_cru(srv, corpo.encode("utf-8"))
    assert status == 400 and dados["erro"] == "invalido"
    assert _bytes(prj) == antes
    assert pedido(srv, "GET", "/api/projeto")[0] == 200     # o arquivo continua legível


def test_put_aninhado_fundo_demais_400(srv, prj):
    antes = _bytes(prj)
    status, dados = _put_cru(srv, b"[" * 200000)
    assert status == 400 and dados["erro"] == "invalido"
    assert _bytes(prj) == antes


def test_put_sem_nenhum_card_400(srv, prj):
    antes = _bytes(prj)
    status, dados = _put(srv, {"cards": [], "base": projeto.versao(prj)})
    assert status == 400 and dados["erro"] == "invalido" and dados["campos"]
    assert _bytes(prj) == antes


def test_put_aninhado_fundo_demais_400_e_nada_gravado(srv, prj):
    antes = _bytes(prj)
    cards = projeto.ler(prj)["cards"]
    cards[0]["fundo"]["extra"] = "FUNDO"
    corpo = json.dumps({"cards": cards, "base": projeto.versao(prj)})
    corpo = corpo.replace('"FUNDO"', "[" * 900 + "]" * 900).encode("utf-8")
    status, dados = pedido(srv, "PUT", "/api/projeto", corpo,
                           {CABECALHO_SEGREDO: srv.segredo, "Content-Type": "application/json"})
    assert status == 400
    assert dados["erro"] == "invalido"
    assert _bytes(prj) == antes
