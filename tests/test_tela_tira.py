"""A tira de cards da tela: reordenar arrastando, duplicar, apagar (e desfazer), acrescentar, e redesenhar só a
miniatura que mudou."""

import pytest

from ajuda_tela import cards_de_exemplo, esperar, esperar_salvo
from motor import projeto

pytestmark = pytest.mark.navegador


def _ids(t):
    return [c["id"] for c in t.cards()]


def _caixa(t, card):
    return t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).bounding_box()


def _aberto(t):
    return t.pagina.evaluate("() => document.querySelector('#palco-card section.card').dataset.id")


def _arrastar(t, card, x, y, passos=8):
    c = _caixa(t, card)
    m = t.pagina.mouse
    m.move(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2)
    m.down()
    m.move(x, y, steps=passos)
    m.up()


def test_arrastar_reordena_e_grava(tela):
    t = tela(cards_de_exemplo())
    c1 = _caixa(t, "c1")
    _arrastar(t, "c3", c1["x"] + 8, c1["y"] + c1["height"] / 2)
    esperar(lambda: _ids(t) == ["c3", "c1", "c2"])
    esperar_salvo(t.pagina)
    assert [e.text_content() for e in t.pagina.locator("#tira .miniatura .etiqueta").all()] == \
        ["1 · fecho", "2 · capa", "3 · meio"]
    assert t.pagina.locator("#tira-marca").is_hidden()


def test_arrastar_pouco_nao_reordena(tela):
    t = tela(cards_de_exemplo())
    c3 = _caixa(t, "c3")
    _arrastar(t, "c3", c3["x"] + c3["width"] / 2 + 2, c3["y"] + c3["height"] / 2, passos=2)
    t.pagina.wait_for_function("() => document.querySelector('#palco-card section.card').dataset.id === 'c3'",
                               timeout=3000)
    t.pagina.wait_for_timeout(600)
    assert _ids(t) == ["c1", "c2", "c3"]
    assert t.pagina.evaluate("() => Tela.principal.estado.pendentes.length") == 0


def test_duplicar_poe_a_copia_depois(tela):
    t = tela(cards_de_exemplo())
    t.pagina.locator("#tira .miniatura[data-id=c1]").hover()
    t.pagina.locator("#tira .miniatura[data-id=c1] .duplicar").click()
    esperar(lambda: _ids(t) == ["c1", "c4", "c2", "c3"])
    cards = {c["id"]: c for c in t.cards()}
    assert cards["c4"]["pecas"] == cards["c1"]["pecas"] and cards["c4"]["fundo"] == cards["c1"]["fundo"]
    t.pagina.wait_for_function("() => document.querySelector('#palco-card section.card').dataset.id === 'c4'",
                               timeout=3000)


def test_apagar_e_desfazer(tela):
    t = tela(cards_de_exemplo())
    antes = t.cards()
    t.pagina.locator("#tira .miniatura[data-id=c2]").hover()
    t.pagina.locator("#tira .miniatura[data-id=c2] .apagar").click()
    esperar(lambda: _ids(t) == ["c1", "c3"])
    assert t.pagina.locator("#recado").is_visible()
    assert "card apagado" in t.pagina.locator("#recado").text_content()
    esperar_salvo(t.pagina)
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: _ids(t) == ["c1", "c2", "c3"])
    assert t.cards() == antes
    esperar_salvo(t.pagina)


def test_apagar_o_aberto_abre_o_vizinho(tela):
    t = tela(cards_de_exemplo())
    t.pagina.locator("#tira .miniatura[data-id=c2]").click()
    t.pagina.locator("#tira .miniatura[data-id=c2] .apagar").click()
    t.pagina.wait_for_function("() => document.querySelector('#palco-card section.card').dataset.id === 'c3'",
                               timeout=3000)
    t.pagina.locator("#recado-desfazer").click()
    esperar(lambda: _ids(t) == ["c1", "c2", "c3"])
    assert t.pagina.locator("#recado").is_hidden()


def test_nao_apaga_o_ultimo(tela):
    t = tela(cards_de_exemplo()[:2])
    t.pagina.locator("#tira .miniatura[data-id=c1] .apagar").click()
    esperar(lambda: _ids(t) == ["c2"])
    t.pagina.wait_for_function("() => document.querySelectorAll('#tira .miniatura').length === 1", timeout=3000)
    assert t.pagina.locator("#tira .miniatura[data-id=c2] .apagar").is_hidden()
    assert _aberto(t) == "c2"


def test_adicionar_card_vazio(tela):
    t = tela(cards_de_exemplo())
    t.pagina.locator("#tira .miniatura[data-id=c2]").click()
    t.pagina.locator("#tira-mais").click()
    assert t.pagina.locator("#tira-menu").is_visible()
    t.pagina.locator("#menu-vazio").click()
    esperar(lambda: _ids(t) == ["c1", "c2", "c4", "c3"])
    novo = t.cards()[2]
    assert (novo["papel"], novo["tipo"], novo["fundo"], novo["pecas"]) == \
        ("meio", "", {"tipo": "cor", "cor": "fundo_claro"}, [])
    assert t.pagina.locator("#tira-menu").is_hidden()
    t.pagina.wait_for_function("() => document.querySelector('#palco-card section.card').dataset.id === 'c4'",
                               timeout=3000)


def test_duplicar_este_pelo_mais(tela):
    t = tela(cards_de_exemplo())
    t.pagina.locator("#tira .miniatura[data-id=c3]").click()
    t.pagina.locator("#tira-mais").click()
    t.pagina.locator("#menu-duplicar").click()
    esperar(lambda: _ids(t) == ["c1", "c2", "c3", "c4"])
    assert t.cards()[3]["pecas"] == t.cards()[2]["pecas"]


def test_miniatura_atualiza_quando_o_claude_muda(tela):
    t = tela(cards_de_exemplo())
    t.pagina.evaluate("""() => {
      window.__desenhos = [];
      const original = CM.desenhar;
      CM.desenhar = function (projeto, opcoes) {
        if (opcoes && opcoes.alvo && opcoes.alvo.closest('#tira')) window.__desenhos.push(projeto.cards[0].id);
        return original.apply(this, arguments);
      };
    }""")
    projeto.mudar_card(t.pasta, "c2", {"fundo": {"tipo": "cor", "cor": "#00ff00"}})
    t.pagina.wait_for_function("(v) => document.documentElement.dataset.versao === v",
                               arg=projeto.versao(t.pasta), timeout=3000)
    t.pagina.wait_for_function(
        "() => document.querySelector('#tira .miniatura[data-id=c2] section.card').style.backgroundColor"
        " === 'rgb(0, 255, 0)'", timeout=3000)
    assert t.pagina.evaluate("window.__desenhos") == ["c2"]
    # reordenar só move as miniaturas: nenhuma é desenhada de novo
    t.pagina.evaluate("() => Tela.principal.mudou({op: 'ordem', ids: ['c2', 'c3', 'c1']})")
    esperar(lambda: _ids(t) == ["c2", "c3", "c1"])
    assert t.pagina.evaluate("window.__desenhos") == ["c2"]


def test_recado_de_apagar_some_no_gesto_seguinte(tela):
    t = tela(cards_de_exemplo())
    t.pagina.locator("#tira .miniatura[data-id=c2]").hover()
    t.pagina.locator("#tira .miniatura[data-id=c2] .apagar").click()
    assert t.pagina.locator("#recado").is_visible()
    t.pagina.locator("#tira .miniatura[data-id=c1]").hover()
    t.pagina.locator("#tira .miniatura[data-id=c1] .duplicar").click()
    assert t.pagina.locator("#recado").is_hidden()      # o desfazer do recado já não desfaria o apagar
