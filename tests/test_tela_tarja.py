"""Separar a caixa e o texto de uma tarja na tela (e "tirar o fundo")."""

import io

import pytest
from PIL import Image, ImageChops

from ajuda_tela import esperar, esperar_salvo

pytestmark = pytest.mark.navegador


def _tarja(**mais):
    t = {"id": "p2", "tipo": "tarja", "x": 540, "y": 500, "l": 0, "ancora": "centro", "cor": "acento", "raio": 18,
         "rot": -5, "pad": {"x": 30, "y": 14},
         "texto": {"tam": 64, "papel": "titulo", "alinhamento": "centro",
                   "trechos": [{"t": "uma frase\ncom caixa", "voz": "grita", "cor": "texto_claro"}]}}
    t.update(mais)
    return t


def _cards(**mais):
    return [{"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "forma", "forma": "ret", "x": 108, "y": 108, "l": 300, "a": 200, "cor": "texto_escuro"},
        _tarja(**mais),
        {"id": "p3", "tipo": "texto", "x": 108, "y": 1100, "l": 864, "tam": 40, "papel": "corpo",
         "trechos": [{"t": "por cima", "voz": "conversa", "cor": "texto_escuro"}]}]}]


def _na_tela(t, x, y):
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    return r["x"] + x * k, r["y"] + y * k


def _foto_do_card(t):
    # a seleção e as guias ficam fora do card: a captura é só da section
    t.pagina.evaluate("() => Tela.palco.selecionar(null)")
    t.pagina.wait_for_timeout(150)
    caixa = t.pagina.locator("#palco-card").bounding_box()
    return Image.open(io.BytesIO(t.pagina.screenshot(clip=caixa))).convert("RGB")


def _diferentes(a, b, limiar=60):
    d = ImageChops.difference(a, b).convert("L")
    fora = sum(1 for v in d.getdata() if v > limiar)
    return fora / (a.width * a.height)


def _pecas(t):
    return [p for c in t.cards() if c["id"] == "c1" for p in c["pecas"]]


def _selecionar_tarja(t):
    t.pagina.mouse.click(*_na_tela(t, 540, 560))
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "p2"
    t.pagina.locator('.aba[data-aba="texto"]').click()


@pytest.mark.parametrize("mais", [{}, {"l": 520, "ancora": "esq", "x": 200, "rot": 0}, {"ancora": "dir", "x": 900, "rot": 8}])
def test_separar_nao_muda_o_desenho_e_desfaz(tela, mais):
    t = tela(_cards(**mais))
    t.pagina.wait_for_timeout(300)
    antes = _foto_do_card(t)
    tarja = _pecas(t)[1]
    _selecionar_tarja(t)
    t.pagina.locator('#texto-tarja button[data-tarja="separar"]').click()
    esperar(lambda: [p["tipo"] for p in _pecas(t)] == ["forma", "forma", "texto", "texto"])
    esperar_salvo(t.pagina)
    pecas = _pecas(t)
    assert [p["id"] for p in pecas] == ["p1", "p4", "p2", "p3"]     # a caixa logo abaixo, o texto com o id da tarja
    caixa, texto = pecas[1], pecas[2]
    assert caixa["cor"] == "acento" and caixa["raio"] == 18 and caixa.get("rot", 0) == mais.get("rot", -5)
    assert texto["trechos"][0]["t"] == "uma frase\ncom caixa" and texto["tam"] == 64 and texto["papel"] == "titulo"
    t.pagina.wait_for_timeout(300)
    depois = _foto_do_card(t)
    assert _diferentes(antes, depois) < 0.002
    t.pagina.locator("#desfazer").click()
    esperar(lambda: [p["tipo"] for p in _pecas(t)] == ["forma", "tarja", "texto"])
    esperar_salvo(t.pagina)
    assert _pecas(t)[1] == tarja


def test_tirar_o_fundo_deixa_so_o_texto(tela):
    t = tela(_cards())
    _selecionar_tarja(t)
    t.pagina.locator('#texto-tarja button[data-tarja="tirar"]').click()
    esperar(lambda: [p["id"] for p in _pecas(t)] == ["p1", "p2", "p3"] and _pecas(t)[1]["tipo"] == "texto")
    esperar_salvo(t.pagina)
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "p2"
    t.pagina.keyboard.press("Meta+z")
    esperar(lambda: _pecas(t)[1]["tipo"] == "tarja")


def test_botoes_so_na_tarja(tela):
    t = tela(_cards())
    t.pagina.locator('.aba[data-aba="texto"]').click()
    t.pagina.mouse.click(*_na_tela(t, 300, 1115))
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "p3"
    assert t.pagina.locator("#texto-tarja").count() == 0
