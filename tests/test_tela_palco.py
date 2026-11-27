"""O card aberto da tela: selecionar, arrastar, alças, setas e as guias de margem e da assinatura."""

import json
import os
import subprocess
import sys

import pytest
from PIL import Image

from ajuda_tela import cards_de_exemplo, esperar, esperar_salvo

pytestmark = pytest.mark.navegador

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")


def _cards_com_foto():
    """Um card com foto e o recorte dela (mesma caixa), um texto atrás do recorte e outro solto; e um card com
    uma forma girada 45 graus no meio."""
    return [
        {"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
            {"id": "f1", "tipo": "foto", "arquivo": "fotos/azul.jpg", "x": 108, "y": 108, "l": 400, "a": 500},
            {"id": "t2", "tipo": "texto", "x": 150, "y": 300, "l": 300, "tam": 60, "papel": "titulo",
             "trechos": [{"t": "atrás", "voz": "grita", "cor": "texto_claro"}]},
            {"id": "r1", "tipo": "recorte", "arquivo": "fotos/azul.jpg", "x": 108, "y": 108, "l": 400, "a": 500},
            {"id": "t1", "tipo": "texto", "x": 600, "y": 200, "l": 380, "tam": 60, "papel": "corpo",
             "trechos": [{"t": "solto", "voz": "conversa", "cor": "texto_escuro"}]}]},
        {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
            {"id": "g1", "tipo": "forma", "forma": "ret", "x": 340, "y": 625, "l": 400, "a": 100, "rot": 45,
             "cor": "acento"}]},
    ]


def _com_recorte(cards):
    def antes(pagina, srv):
        caminho = os.path.join(srv.pasta, "fotos", ".analise", "azul.jpg.recorte.png")
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        im = Image.new("RGBA", (1080, 1350), (0, 0, 0, 0))
        im.paste((250, 250, 250, 255), (300, 300, 780, 1350))   # a "pessoa": um bloco opaco no meio
        im.save(caminho)
    return antes


def _abrir(t, card):
    t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).click()
    t.pagina.wait_for_function("(c) => document.querySelector('#palco-card section.card').dataset.id === c",
                               arg=card, timeout=3000)
    t.pagina.wait_for_function("() => Tela.palco.card === document.querySelector('#palco-card section.card').dataset.id",
                               timeout=3000)


def _k(t):
    return t.pagina.evaluate("() => Tela.palco.escala")


def _na_tela(t, x, y):
    """O ponto da tela que cai em (x, y) do card aberto."""
    r = t.pagina.locator("#palco-card").bounding_box()
    k = _k(t)
    return r["x"] + x * k, r["y"] + y * k


def _clicar(t, x, y):
    t.pagina.mouse.click(*_na_tela(t, x, y))


def _selecao(t):
    return t.pagina.evaluate("() => Tela.palco.selecao")


def _arrastar_de(t, sx, sy, dx, dy, passos=8):
    m = t.pagina.mouse
    m.move(sx, sy)
    m.down()
    m.move(sx + dx, sy + dy, steps=passos)
    m.up()


def _centro(t, seletor):
    c = t.pagina.locator(seletor).bounding_box()
    return c["x"] + c["width"] / 2, c["y"] + c["height"] / 2


def _peca(t, card, peca):
    return next(p for c in t.cards() if c["id"] == card for p in c["pecas"] if p["id"] == peca)


def test_clicar_seleciona_a_peca(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    _clicar(t, 200, 320)
    assert _selecao(t) == "p1"
    contorno = t.pagina.locator("#palco-camada .selecao")
    assert contorno.is_visible()
    caixa = contorno.bounding_box()
    k = _k(t)
    x0, _ = _na_tela(t, 108, 300)
    assert abs(caixa["x"] - x0) <= 2 and abs(caixa["width"] - 864 * k) <= 2


def test_clicar_fora_seleciona_o_fundo(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    _clicar(t, 540, 1000)
    assert _selecao(t) == "fundo"
    assert t.pagina.locator("#palco-camada .alca").count() == 0
    t.pagina.keyboard.press("Escape")
    assert _selecao(t) is None


def test_texto_atras_do_recorte_e_clicavel(tela):
    t = tela(_cards_com_foto(), antes=_com_recorte(_cards_com_foto()))
    _clicar(t, 320, 340)      # o texto t2 está atrás do recorte, que cobre esse ponto
    assert _selecao(t) == "t2"
    _clicar(t, 320, 550)      # só foto e recorte aqui: quem recebe o clique é a foto
    assert _selecao(t) == "f1"


def test_arrastar_move_e_grava(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    k = _k(t)
    sx, sy = _na_tela(t, 200, 320)
    _arrastar_de(t, sx, sy, 100, 0)
    esperar(lambda: _peca(t, "c2", "p1")["x"] != 108)
    p = _peca(t, "c2", "p1")
    assert abs(p["x"] - (108 + round(100 / k))) <= 1 and p["y"] == 300
    assert isinstance(p["x"], int)
    esperar_salvo(t.pagina)


def test_arrastar_pouco_nao_move(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    sx, sy = _na_tela(t, 200, 320)
    _arrastar_de(t, sx, sy, 2, 0, passos=2)
    t.pagina.wait_for_timeout(600)
    assert _peca(t, "c2", "p1")["x"] == 108
    assert t.pagina.evaluate("() => Tela.principal.estado.pendentes.length") == 0


def test_arrastar_foto_leva_o_recorte(tela):
    t = tela(_cards_com_foto(), antes=_com_recorte(_cards_com_foto()))
    k = _k(t)
    sx, sy = _na_tela(t, 320, 550)
    _arrastar_de(t, sx, sy, 60, 40)
    esperar(lambda: _peca(t, "c1", "f1")["x"] != 108)
    f, r = _peca(t, "c1", "f1"), _peca(t, "c1", "r1")
    assert (f["x"], f["y"]) == (r["x"], r["y"])
    assert abs(f["x"] - (108 + round(60 / k))) <= 1 and abs(f["y"] - (108 + round(40 / k))) <= 1
    assert _peca(t, "c1", "t2")["x"] == 150
    # um passo só: desfazer volta as duas
    esperar_salvo(t.pagina)
    t.pagina.keyboard.press("Meta+z")
    esperar(lambda: (_peca(t, "c1", "f1")["x"], _peca(t, "c1", "r1")["x"]) == (108, 108))


def test_alca_da_foto_redimensiona(tela):
    t = tela(_cards_com_foto(), antes=_com_recorte(_cards_com_foto()))
    _clicar(t, 320, 550)
    assert t.pagina.locator("#palco-camada .alca").count() == 8
    sx, sy = _centro(t, "#palco-camada .alca[data-alca=se]")
    _arrastar_de(t, sx, sy, 40, 30)
    esperar(lambda: _peca(t, "c1", "f1")["l"] != 400)
    f, r = _peca(t, "c1", "f1"), _peca(t, "c1", "r1")
    assert (f["x"], f["y"]) == (108, 108)
    assert f["l"] > 400 and f["a"] > 500
    assert (r["x"], r["y"], r["l"], r["a"]) == (f["x"], f["y"], f["l"], f["a"])   # o recorte acompanha


def test_shift_mantem_a_proporcao(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c3")
    _clicar(t, 540, 550)
    assert _selecao(t) == "p1"
    sx, sy = _centro(t, "#palco-camada .alca[data-alca=se]")
    t.pagina.keyboard.down("Shift")
    _arrastar_de(t, sx, sy, -120, 10)
    t.pagina.keyboard.up("Shift")
    esperar(lambda: _peca(t, "c3", "p1")["l"] != 864)
    p = _peca(t, "c3", "p1")
    assert (p["x"], p["y"]) == (108, 400)
    assert p["l"] < 864
    assert p["l"] / p["a"] == pytest.approx(864 / 300, abs=0.02)


def test_alca_do_texto_muda_a_largura_e_grava_a_altura_medida(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    _clicar(t, 200, 320)
    assert sorted(e.get_attribute("data-alca") for e in t.pagina.locator("#palco-camada .alca").all()) == ["e", "w"]
    k = _k(t)
    antes = t.pagina.evaluate("() => CM.medidas(document.getElementById('palco-card'))[0].linhas")
    sx, sy = _centro(t, "#palco-camada .alca[data-alca=e]")
    _arrastar_de(t, sx, sy, -(864 - 300) * k, 0)
    esperar(lambda: _peca(t, "c2", "p1")["l"] != 864)
    esperar_salvo(t.pagina)
    p = _peca(t, "c2", "p1")
    assert abs(p["l"] - 300) <= 1 and p["x"] == 108
    depois = t.pagina.evaluate("() => CM.medidas(document.getElementById('palco-card'))[0].linhas")
    assert depois > antes
    gravada = p["a"]
    r = subprocess.run([sys.executable, CLI, "medir", t.pasta], capture_output=True, text=True, env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    medida = next(m for m in json.loads(r.stdout) if (m["card"], m["peca"]) == ("c2", "p1"))
    assert gravada > 0 and abs(gravada - medida["altura"]) <= 1


def test_setas_movem_um_pixel_e_juntam_no_desfazer(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    _clicar(t, 200, 320)
    for _ in range(5):
        t.pagina.keyboard.press("ArrowRight")
    t.pagina.keyboard.press("Shift+ArrowDown")
    esperar(lambda: (_peca(t, "c2", "p1")["x"], _peca(t, "c2", "p1")["y"]) == (113, 310))
    esperar_salvo(t.pagina)
    t.pagina.keyboard.press("Meta+z")
    esperar(lambda: (_peca(t, "c2", "p1")["x"], _peca(t, "c2", "p1")["y"]) == (108, 300))
    assert t.pagina.evaluate("() => Tela.principal.estado.passos.length") == 0


def test_peca_girada_seleciona_pela_area_girada(tela):
    t = tela(_cards_com_foto(), antes=_com_recorte(_cards_com_foto()))
    _abrir(t, "c2")
    # centro em (540, 675); girada 45 graus, a ponta de baixo à direita fica perto de (540 + 141, 675 + 141)
    _clicar(t, 540 + 120, 675 + 120)
    assert _selecao(t) == "g1"
    _clicar(t, 360, 640)      # dentro da caixa sem rotação, fora da peça girada
    assert _selecao(t) == "fundo"
    _clicar(t, 540, 675)
    contorno = t.pagina.locator("#palco-camada .selecao")
    assert "rotate(45deg)" in contorno.evaluate("e => e.style.transform")


def test_guias_no_lugar(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c3")
    k = _k(t)
    card = t.pagina.locator("#palco-card").bounding_box()
    linhas = {e.get_attribute("data-guia"): e.bounding_box() for e in t.pagina.locator("#palco-guias .guia").all()}
    assert abs(linhas["esq"]["x"] - (card["x"] + 108 * k)) <= 1
    assert abs(linhas["cima"]["y"] - (card["y"] + 108 * k)) <= 1
    assert abs(linhas["dir"]["x"] - (card["x"] + (1080 - 108) * k)) <= 1
    assert abs(linhas["baixo"]["y"] - (card["y"] + (1350 - 108) * k)) <= 1
    assert abs(linhas["assinatura"]["y"] - (card["y"] + (1200 - 64) * k)) <= 1
    assert "64 px da assinatura" in t.pagina.locator("#palco-guias").text_content()
    # card sem assinatura no pé: só as margens; o botão da margem esconde tudo
    _abrir(t, "c2")
    assert t.pagina.locator("#palco-guias .guia[data-guia=assinatura]").count() == 0
    t.pagina.locator("#guia-margem").click()
    assert t.pagina.locator("#palco-guias").is_hidden()
