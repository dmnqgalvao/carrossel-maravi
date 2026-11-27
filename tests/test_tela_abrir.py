"""A tela aberta no Chromium: mostra os cards de verdade, troca de card pela tira e acompanha o arquivo."""

import io

import pytest
from PIL import Image

from ajuda_tela import AZUL, cards_de_exemplo
from motor import projeto

pytestmark = pytest.mark.navegador


def _meio(pagina, seletor):
    """A cor do pixel do meio do elemento, na captura da página."""
    im = Image.open(io.BytesIO(pagina.locator(seletor).screenshot())).convert("RGB")
    return im.getpixel((im.width // 2, im.height // 2))


def _perto(cor, alvo, tol=16):
    return all(abs(a - b) <= tol for a, b in zip(cor, alvo))


def test_tela_mostra_os_cards(tela):
    t = tela(cards_de_exemplo())
    p = t.pagina
    assert p.locator("#tira .miniatura section.card").count() == 3
    assert p.locator("#palco-card section.card").count() == 1
    assert p.locator("#palco-card section.card").get_attribute("data-id") == "c1"
    assert _perto(_meio(p, "#palco-card section.card"), AZUL)
    assert p.locator("#nome-projeto").inner_text() == "teste"
    assert p.locator("#indicador").text_content() == "● salvo"
    assert [e.inner_text().lower() for e in p.locator("#tira .miniatura .etiqueta").all()] == \
        ["1 · capa", "2 · meio", "3 · fecho"]


def test_tela_redesenha_quando_o_arquivo_muda(tela):
    t = tela(cards_de_exemplo())
    projeto.mudar_card(t.pasta, "c2", {"fundo": {"tipo": "cor", "cor": "#00ff00"}})
    v = projeto.versao(t.pasta)
    t.pagina.wait_for_function("(v) => document.documentElement.dataset.versao === v", arg=v, timeout=3000)
    t.pagina.wait_for_function(
        "() => document.querySelector('#tira .miniatura[data-id=c2] section.card').style.backgroundColor"
        " === 'rgb(0, 255, 0)'", timeout=3000)
    assert _perto(_meio(t.pagina, "#tira .miniatura[data-id=c2] .miniatura-card"), (0, 255, 0))
    assert "o Claude mexeu no projeto" in t.pagina.locator("#aviso").inner_text()


def test_tela_abre_outro_card_pela_tira(tela):
    t = tela(cards_de_exemplo())
    t.pagina.locator("#tira .miniatura[data-id=c3]").click()
    t.pagina.wait_for_function(
        "() => document.querySelector('#palco-card section.card').dataset.id === 'c3'", timeout=3000)
    assert t.pagina.locator("#tira .miniatura.aberta").get_attribute("data-id") == "c3"
    assert t.pagina.locator("#palco-card section.card").count() == 1


def test_tela_nao_pede_nada_de_fora(tela):
    de_fora, pedidos = [], []

    def antes(pagina, srv):
        def contar(rota):
            pedidos.append(rota.request.url)
            if not rota.request.url.startswith("http://%s/" % srv.host):
                de_fora.append(rota.request.url)
                return rota.abort()
            return rota.continue_()
        pagina.route("**/*", contar)
        pagina.add_init_script(
            "window.__violacoes = []; document.addEventListener('securitypolicyviolation',"
            " (e) => window.__violacoes.push(e.violatedDirective + ' ' + e.blockedURI));")

    t = tela(cards_de_exemplo(), antes=antes)
    t.pagina.wait_for_timeout(1500)   # uma volta da vigia
    assert pedidos and de_fora == []
    assert t.pagina.evaluate("window.__violacoes") == []


def test_segredo_some_da_barra(tela):
    t = tela(cards_de_exemplo())
    assert t.pagina.evaluate("location.hash") == ""
    assert t.srv.segredo not in t.pagina.url


def test_fonte_faltando_mostra_aviso(tela):
    marca = {"fontes": {"grita": {"familia": "Fonte Que Nao Existe", "peso": 800}}}
    t = tela(cards_de_exemplo(), marca=marca)
    assert t.pagina.locator("#palco-card section.card").count() == 1
    assert "falta o arquivo da fonte" in t.pagina.locator("#aviso").inner_text()
    assert "Fonte Que Nao Existe" in t.pagina.locator("#aviso").inner_text()
