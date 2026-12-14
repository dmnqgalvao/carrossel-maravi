"""A tela com os três caminhos (escolher com "quero esse") e com o gostei / não gostei do card aberto."""

import json
import os

import pytest

from ajuda_tela import cards_de_exemplo, esperar
from motor import caminhos, gosto, projeto

pytestmark = pytest.mark.navegador


def _dois(cor, t):
    return [{"papel": "capa", "fundo": {"tipo": "cor", "cor": cor},
             "pecas": [{"tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 120, "papel": "titulo", "ideia": True,
                        "trechos": [{"t": t, "voz": "grita", "cor": "texto_claro"}]}]},
            {"papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
             "pecas": [{"tipo": "texto", "x": 108, "y": 300, "l": 864, "tam": 56, "papel": "corpo",
                        "trechos": [{"t": "o card 2 do " + t, "voz": "conversa", "cor": "texto_escuro"}]}]}]


def _com_caminhos(pagina, srv):
    caminhos.salvar(srv.pasta, "seguro", "o mais claro", "uma fila de cadeiras", _dois("fundo_escuro", "seguro"))
    caminhos.salvar(srv.pasta, "ousado", "mais contraste", "um cadeado gigante", _dois("acento", "ousado"))
    caminhos.salvar(srv.pasta, "fora", "o inesperado", "uma ampulheta de areia", _dois("texto_escuro", "fora"))


def test_caminhos_aparecem_e_quero_esse_escolhe(tela):
    t = tela(cards_de_exemplo()[:1], antes=_com_caminhos)
    p = t.pagina
    p.wait_for_function("() => document.documentElement.dataset.caminhos === '1'", timeout=15000)
    colunas = p.locator("#caminhos .caminho")
    assert colunas.count() == 3
    assert [c.get_attribute("data-caminho") for c in colunas.all()] == ["seguro", "ousado", "fora"]
    assert p.locator("#caminhos .caminho-rotulo").all_text_contents() == ["seguro", "ousado", "fora da caixa"]
    assert "um cadeado gigante" in colunas.nth(1).text_content()
    # capa e card 2 de cada um, desenhados pelo card.js
    assert p.locator("#caminhos .caminho-card section.card").count() == 6
    assert "o card 2 do fora" in colunas.nth(2).text_content()
    colunas.nth(1).locator(".caminho-quero").click()
    p.wait_for_function("() => document.documentElement.dataset.caminhos === '0'", timeout=15000)
    assert p.locator("#caminhos").is_hidden()
    assert "volte na conversa e diga 'segue'" in p.locator("#aviso").text_content()
    d = projeto.ler(t.pasta)
    assert d["caminho"] == "ousado" and d["ideia"] == "um cadeado gigante" and d["conceito"] == "mais contraste"
    assert os.path.isfile(os.path.join(t.pasta, caminhos.ARQUIVO_ESCOLHIDO))


def test_escolhido_pelo_claude_a_tela_volta_ao_normal(tela):
    t = tela(cards_de_exemplo()[:1], antes=_com_caminhos)
    t.pagina.wait_for_function("() => document.documentElement.dataset.caminhos === '1'", timeout=15000)
    caminhos.escolher(t.pasta, "seguro")
    t.pagina.wait_for_function("() => document.documentElement.dataset.caminhos === '0'", timeout=15000)
    # o Claude salva uma rodada nova: os caminhos voltam
    caminhos.salvar(t.pasta, "fora", "outra", "um dado", _dois("acento", "dado"))
    t.pagina.wait_for_function("() => document.documentElement.dataset.caminhos === '1'", timeout=15000)


def test_sem_caminhos_a_tela_e_a_de_sempre(tela):
    t = tela(cards_de_exemplo())
    assert t.pagina.evaluate("() => document.documentElement.dataset.caminhos") == "0"
    assert t.pagina.locator("#caminhos").count() == 0 or t.pagina.locator("#caminhos").is_hidden()


def test_quero_esse_com_o_projeto_mudado_por_fora_rele(tela):
    t = tela(cards_de_exemplo()[:1], antes=_com_caminhos)
    p = t.pagina
    p.wait_for_function("() => document.documentElement.dataset.caminhos === '1'", timeout=15000)
    # o pedido chega com uma versão que não é mais a do arquivo (o Claude gravou no meio)
    def versao_velha(rota):
        corpo = json.loads(rota.request.post_data)
        rota.continue_(post_data=json.dumps(dict(corpo, base="velha")))
    p.route("**/api/caminho", versao_velha)
    p.locator("#caminhos .caminho").nth(0).locator(".caminho-quero").click()
    p.wait_for_function("() => /mudou enquanto você escolhia/.test(document.getElementById('aviso').textContent)",
                        timeout=15000)
    assert projeto.ler(t.pasta)["caminho"] == ""
    assert p.evaluate("() => document.documentElement.dataset.caminhos") == "1"


# ---------------------------------------------------------------- gostei / não gostei

def _pressionado(p, id_):
    return p.locator("#" + id_).get_attribute("aria-pressed") == "true"


def test_gostei_grava_marca_e_desmarca(tela, dados):
    desenhos = []
    t = tela(cards_de_exemplo(), rodar_gosto=lambda pasta, card: desenhos.append(card) or 0)
    p = t.pagina
    assert p.locator("#gosto").is_visible()
    p.locator("#tira .miniatura[data-id=c2] .miniatura-abrir").click()
    p.wait_for_function("() => document.querySelector('#palco-card section.card').dataset.id === 'c2'")
    p.locator("#gosto-nota").fill("o destaque em rosa")
    p.locator("#gostei").click()
    esperar(lambda: gosto.do_projeto(t.pasta).get("c2") == {"voto": "gostei", "nota": "o destaque em rosa"})
    esperar(lambda: _pressionado(p, "gostei") and not _pressionado(p, "nao-gostei"))
    assert p.locator("#tira .miniatura[data-id=c2] .voto").is_visible()
    esperar(lambda: desenhos == ["c2"])
    # trocar pra não gostei, mudar a nota, e clicar de novo desmarca
    p.locator("#nao-gostei").click()
    esperar(lambda: (gosto.do_projeto(t.pasta).get("c2") or {}).get("voto") == "nao")
    p.locator("#gosto-nota").fill("pensando melhor, apagado")
    p.locator("#gosto-nota").press("Enter")
    esperar(lambda: (gosto.do_projeto(t.pasta).get("c2") or {}).get("nota") == "pensando melhor, apagado")
    # o clique que desmarca só desmarca se a tela já mostra o não gostei apertado (no CI lento, ela demora)
    esperar(lambda: _pressionado(p, "nao-gostei") and not _pressionado(p, "gostei"))
    p.locator("#nao-gostei").click()
    esperar(lambda: gosto.do_projeto(t.pasta) == {})
    esperar(lambda: not _pressionado(p, "nao-gostei"))
    assert p.locator("#tira .miniatura[data-id=c2] .voto").is_hidden()


def test_cada_card_mostra_o_proprio_gosto(tela):
    t = tela(cards_de_exemplo(), antes=lambda pagina, srv: gosto.marcar(srv.pasta, "c3", "nao", "fecho fraco",
                                                                         imagem=False),
             rodar_gosto=lambda pasta, card: 0)
    p = t.pagina
    assert not _pressionado(p, "gostei") and not _pressionado(p, "nao-gostei")
    assert p.locator("#gosto-nota").input_value() == ""
    p.locator("#tira .miniatura[data-id=c3] .miniatura-abrir").click()
    esperar(lambda: _pressionado(p, "nao-gostei"))
    assert p.locator("#gosto-nota").input_value() == "fecho fraco"
    assert p.locator("#tira .miniatura[data-id=c3] .voto").get_attribute("title") == "você não gostou: fecho fraco"


def test_misturar_compondo_direto_solta_a_tela(tela):
    t = tela(cards_de_exemplo()[:1], antes=_com_caminhos, rodar_gosto=lambda pasta, card: 0)
    p = t.pagina
    p.wait_for_function("() => document.documentElement.dataset.caminhos === '1'", timeout=15000)
    # ela pediu "a capa do ousado com o card 2 do seguro": o Claude compõe direto, sem escolher
    d = projeto.ler(t.pasta)
    projeto.definir_conceito(t.pasta, "misturado", ideia="um cadeado gigante")
    projeto.compor(t.pasta, [d["caminhos"]["ousado"]["cards"][0], d["caminhos"]["seguro"]["cards"][1]])
    p.wait_for_function("() => document.documentElement.dataset.caminhos === '0'", timeout=15000)
    p.wait_for_function("() => document.querySelectorAll('#tira .miniatura').length === 2", timeout=15000)
    assert p.locator("#gosto").is_visible()
    p.locator("#gostei").click()
    esperar(lambda: "c1" in gosto.do_projeto(t.pasta))


def test_gosto_marcado_pelo_chat_aparece_sem_recarregar(tela):
    t = tela(cards_de_exemplo(), rodar_gosto=lambda pasta, card: 0)
    p = t.pagina
    assert not _pressionado(p, "gostei")
    gosto.marcar(t.pasta, "c1", "gostei", "a capa", imagem=False)   # o Claude, pelo chat
    p.wait_for_function("() => document.getElementById('gostei').getAttribute('aria-pressed') === 'true'",
                        timeout=15000)
    assert p.locator("#tira .miniatura[data-id=c1] .voto").is_visible()
