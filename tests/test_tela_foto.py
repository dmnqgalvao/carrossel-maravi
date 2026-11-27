"""Foto na tela: os ajustes do painel foto, enquadrar arrastando, zoom e trocar a foto (botão, soltando o
arquivo, no fundo, com e sem recorte)."""

import base64
import io
import os

import pytest
from PIL import Image

from ajuda_tela import cards_de_exemplo, esperar, esperar_salvo
from motor import foto

pytestmark = pytest.mark.navegador

VERMELHO = (230, 20, 20)


def _cards():
    """c1: capa com fundo de foto azul. c2: foto larga numa caixa estreita, com o recorte dela por cima.
    c3: foto cinza sem recorte."""
    cards = cards_de_exemplo()[:2]
    cards[1]["pecas"] = [
        {"id": "p1", "tipo": "foto", "x": 108, "y": 200, "l": 300, "a": 600, "arquivo": "fotos/larga.jpg"},
        {"id": "p2", "tipo": "recorte", "x": 108, "y": 200, "l": 300, "a": 600, "arquivo": "fotos/larga.jpg"},
    ]
    cards.append({"id": "c3", "papel": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "foto", "x": 108, "y": 108, "l": 864, "a": 864, "arquivo": "fotos/cinza.jpg"}]})
    return cards


def _antes(pagina, srv):
    """A foto larga (2000 x 500) e o recorte dela, no lugar das chapadas que o fixture fez."""
    fotos = os.path.join(srv.pasta, "fotos")
    Image.new("RGB", (2000, 500), (90, 160, 90)).save(os.path.join(fotos, "larga.jpg"))
    os.makedirs(os.path.join(fotos, ".analise"), exist_ok=True)
    Image.new("RGBA", (2000, 500), (0, 0, 0, 0)).save(os.path.join(fotos, ".analise", "larga.jpg.recorte.png"))


def _abrir_tela(tela):
    return tela(_cards(), antes=_antes)


def _abrir(t, card):
    t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).click()
    t.pagina.wait_for_function("(c) => Tela.palco.card === c", arg=card, timeout=3000)


def _esperar_peca_no_ponto(t, x, y, peca):
    sx, sy = _na_tela(t, x, y)
    t.pagina.wait_for_function("([x, y, p]) => Tela.palco.pecaNoPonto(x, y) === p", arg=[sx, sy, peca],
                               timeout=5000)


def _na_tela(t, x, y):
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    return r["x"] + x * k, r["y"] + y * k


def _clicar(t, x, y):
    t.pagina.mouse.click(*_na_tela(t, x, y))


def _selecionar(t, card, x, y, sel):
    _abrir(t, card)
    # o card aberto pode estar sendo desenhado de novo (as fotos chegando): clica até a seleção pegar
    sx, sy = _na_tela(t, x, y)
    t.pagina.wait_for_function("([x, y, s]) => (s === 'fundo' ? !Tela.palco.pecaNoPonto(x, y) : "
                               "Tela.palco.pecaNoPonto(x, y) === s)", arg=[sx, sy, sel], timeout=5000)
    _clicar(t, x, y)
    t.pagina.wait_for_function("(s) => Tela.palco.selecao === s", arg=sel, timeout=3000)
    t.pagina.wait_for_selector("#painel-foto:not([hidden]) #foto-saturacao", timeout=3000)


def _card(t, card):
    return next(c for c in t.cards() if c["id"] == card)


def _peca(t, card, peca):
    return next((p for p in _card(t, card)["pecas"] if p["id"] == peca), None)


def _pixel(t, x, y):
    """A cor do card aberto no ponto (px do card), tirada da tela de verdade."""
    sx, sy = _na_tela(t, x, y)
    png = t.pagina.screenshot(clip={"x": sx, "y": sy, "width": 1, "height": 1})
    with Image.open(io.BytesIO(png)) as img:
        return img.convert("RGB").getpixel((0, 0))


def _esperar_cor(t, x, y, teste, tempo=5.0):
    return esperar(lambda: teste(_pixel(t, x, y)), tempo)


def _png_vermelho(tmp_path, nome="vermelha.png"):
    caminho = str(tmp_path / nome)
    Image.new("RGB", (400, 400), VERMELHO).save(caminho)
    return caminho


def _vermelho(c):
    return c[0] > 180 and c[1] < 70 and c[2] < 70


def _dubla_recorte(monkeypatch, tem_pessoa):
    chamadas = []

    def recorte(pasta, arquivo):
        chamadas.append(arquivo)
        if not tem_pessoa:
            return None
        nome = os.path.basename(arquivo)
        with Image.open(os.path.join(pasta, "fotos", nome)) as img:
            tam = img.size
        rel = "fotos/.analise/%s.recorte.png" % nome
        Image.new("RGBA", tam, (0, 0, 0, 0)).save(os.path.join(pasta, rel))
        return rel
    monkeypatch.setattr(foto, "recorte", recorte)
    return chamadas


# ---------------------------------------------------------------- funções puras

def test_enq_arrastado_e_sem_ajustes(tela):
    t = _abrir_tela(tela)
    caixa = {"l": 300, "a": 600}
    # 2000 x 500 numa caixa 300 x 600: escala 1,2, janela de 250 px da foto; só o x tem sobra
    r = t.pagina.evaluate("(c) => Tela.foto.enqArrastado(2000, 500, c, {x: 0.5, y: 0.5, zoom: 1}, -120, 40)", caixa)
    assert r == {"x": 0.55, "y": 0.5, "zoom": 1}
    r = t.pagina.evaluate("(c) => Tela.foto.enqArrastado(2000, 500, c, {x: 0.5, y: 0.3, zoom: 1}, -99999, 99)", caixa)
    assert r == {"x": 0.9375, "y": 0.3, "zoom": 1}   # preso no limite; o y, sem sobra, não muda
    r = t.pagina.evaluate("(c) => Tela.foto.enqArrastado(2000, 500, c, {}, 99999, 0)", caixa)
    assert r["x"] == 0.0625
    trat = {"saturacao": 0, "contraste": 1.4, "brilho": 0.5, "realces": -1, "sombras": 1, "escurecer": 0.3,
            "degrade": 0.8, "degrade_de": "cima", "cor": "acento", "desfoque": 4}
    assert t.pagina.evaluate("(t) => Tela.foto.semAjustes(t)", trat) == {
        "saturacao": 1, "contraste": 1, "brilho": 1, "realces": 0, "sombras": 0, "escurecer": 0, "degrade": 0,
        "degrade_de": "baixo", "cor": "acento", "desfoque": 4}


# ---------------------------------------------------------------- ajustes

def test_saturacao_zero_grava_e_fica_cinza(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c1", 540, 1000, "fundo")
    antes = _pixel(t, 540, 1000)
    assert antes[2] > antes[0] + 100          # azul
    t.pagina.fill("#foto-saturacao", "0")
    esperar(lambda: _card(t, "c1")["fundo"]["trat"]["saturacao"] == 0)
    esperar_salvo(t.pagina)
    _esperar_cor(t, 540, 1000, lambda c: max(c) - min(c) < 8)
    assert t.pagina.locator("#foto-saturacao-n").text_content() == "0"


def test_deslizante_junta_num_passo_de_desfazer(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c1", 540, 1000, "fundo")
    t.pagina.focus("#foto-contraste")
    for _ in range(5):
        t.pagina.keyboard.press("ArrowRight")
    esperar(lambda: _card(t, "c1")["fundo"]["trat"]["contraste"] == 1.05)
    assert t.pagina.evaluate("() => Tela.principal.estado.passos.length") == 1
    t.pagina.click("#desfazer")
    esperar(lambda: _card(t, "c1")["fundo"]["trat"]["contraste"] == 1)


def test_voltar_ao_original(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c1", 540, 1000, "fundo")
    t.pagina.fill("#foto-saturacao", "0")
    t.pagina.fill("#foto-brilho", "1.5")
    t.pagina.fill("#foto-escurecer", "0.4")
    t.pagina.fill("#foto-zoom", "2")
    esperar(lambda: _card(t, "c1")["fundo"]["enq"]["zoom"] == 2)
    t.pagina.click("#foto-original")
    esperar(lambda: _card(t, "c1")["fundo"]["trat"]["saturacao"] == 1)
    fundo = _card(t, "c1")["fundo"]
    assert {k: fundo["trat"][k] for k in ("saturacao", "brilho", "escurecer")} == \
        {"saturacao": 1, "brilho": 1, "escurecer": 0}
    assert fundo["enq"]["zoom"] == 2             # o enquadramento fica
    _esperar_cor(t, 540, 1000, lambda c: c[2] > c[0] + 100)


def test_degrade_com_lado(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c1", 540, 1000, "fundo")
    t.pagina.fill("#foto-degrade", "0.9")
    t.pagina.click("#foto-lado [data-lado=cima]")
    esperar(lambda: _card(t, "c1")["fundo"]["trat"].get("degrade_de") == "cima")
    trat = _card(t, "c1")["fundo"]["trat"]
    assert trat["degrade"] == 0.9
    assert t.pagina.locator("#foto-lado [data-lado=cima]").get_attribute("aria-pressed") == "true"
    # o escuro vem de cima: o alto do card bem mais escuro que o pé
    _esperar_cor(t, 540, 20, lambda c: c[2] < _pixel(t, 540, 1330)[2] - 60)


# ---------------------------------------------------------------- enquadrar

def _arrastar(t, de, dx):
    x, y = _na_tela(t, *de)
    t.pagina.mouse.move(x, y)
    t.pagina.mouse.down()
    for i in range(1, 6):
        t.pagina.mouse.move(x + dx * i / 5, y)
    t.pagina.mouse.up()


def test_enquadrar_arrastando(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c2", 258, 500, "p1")
    t.pagina.click("#foto-enquadrar")
    assert t.pagina.evaluate("() => Tela.foto.enquadrando") is True
    _arrastar(t, (258, 500), -40)
    esperar(lambda: (_peca(t, "c2", "p1").get("enq") or {}).get("x", 0.5) > 0.5)
    p1 = _peca(t, "c2", "p1")
    assert (p1["x"], p1["y"]) == (108, 200)            # a peça não andou
    assert _peca(t, "c2", "p2")["enq"] == p1["enq"]    # o recorte acompanha
    _arrastar(t, (258, 500), -2000)
    esperar(lambda: _peca(t, "c2", "p1")["enq"]["x"] == 0.9375)
    esperar_salvo(t.pagina)
    _arrastar(t, (258, 500), -300)
    esperar_salvo(t.pagina)
    assert _peca(t, "c2", "p1")["enq"]["x"] == 0.9375   # nunca passa do limite
    assert _peca(t, "c2", "p1")["enq"]["y"] == 0.5


def test_zoom(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c2", 258, 500, "p1")
    t.pagina.fill("#foto-zoom", "2")
    esperar(lambda: _peca(t, "c2", "p1")["enq"]["zoom"] == 2)
    assert _peca(t, "c2", "p2")["enq"]["zoom"] == 2
    t.pagina.click("#foto-centralizar")
    esperar(lambda: _peca(t, "c2", "p1")["enq"] == {"x": 0.5, "y": 0.5, "zoom": 1})


# ---------------------------------------------------------------- trocar

def test_trocar_foto_pelo_botao(tela, tmp_path):
    t = _abrir_tela(tela)
    _selecionar(t, "c3", 540, 540, "p1")
    t.pagina.set_input_files("#foto-arquivo", _png_vermelho(tmp_path))
    esperar(lambda: _peca(t, "c3", "p1")["arquivo"] != "fotos/cinza.jpg")
    novo = _peca(t, "c3", "p1")["arquivo"]
    assert novo == "fotos/vermelha.jpg"
    assert os.path.isfile(os.path.join(t.pasta, novo))
    esperar_salvo(t.pagina)
    _esperar_cor(t, 540, 540, _vermelho)


def test_trocar_foto_soltando_o_arquivo(tela, tmp_path):
    t = _abrir_tela(tela)
    _abrir(t, "c3")
    _esperar_peca_no_ponto(t, 540, 540, "p1")
    with open(_png_vermelho(tmp_path), "rb") as f:
        dados = base64.b64encode(f.read()).decode("ascii")
    x, y = _na_tela(t, 540, 540)
    t.pagina.evaluate("""([dados, x, y]) => {
      const bytes = Uint8Array.from(atob(dados), (c) => c.charCodeAt(0));
      const dt = new DataTransfer();
      dt.items.add(new File([bytes], 'arrastada.png', {type: 'image/png'}));
      const alvo = document.elementFromPoint(x, y);
      for (const tipo of ['dragenter', 'dragover', 'drop']) {
        alvo.dispatchEvent(new DragEvent(tipo, {dataTransfer: dt, clientX: x, clientY: y, bubbles: true,
                                                 cancelable: true}));
      }
    }""", [dados, x, y])
    esperar(lambda: _peca(t, "c3", "p1")["arquivo"] == "fotos/arrastada.jpg")
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "p1"
    _esperar_cor(t, 540, 540, _vermelho)


def test_soltar_arquivo_que_nao_e_foto_avisa_e_nada_muda(tela):
    t = _abrir_tela(tela)
    _abrir(t, "c3")
    _esperar_peca_no_ponto(t, 540, 540, "p1")
    x, y = _na_tela(t, 540, 540)
    t.pagina.evaluate("""([x, y]) => {
      const dt = new DataTransfer();
      dt.items.add(new File(['<html></html>'], 'pagina.jpg', {type: 'image/jpeg'}));
      document.elementFromPoint(x, y).dispatchEvent(new DragEvent('drop', {dataTransfer: dt, clientX: x,
        clientY: y, bubbles: true, cancelable: true}));
    }""", [x, y])
    t.pagina.wait_for_function("() => /não é uma foto/.test(document.getElementById('aviso').textContent)",
                               timeout=5000)
    assert _peca(t, "c3", "p1")["arquivo"] == "fotos/cinza.jpg"
    assert sorted(os.listdir(os.path.join(t.pasta, "fotos"))) == [".analise", "azul.jpg", "cinza.jpg", "larga.jpg"]


def test_trocar_foto_do_fundo(tela, tmp_path):
    t = _abrir_tela(tela)
    _selecionar(t, "c1", 540, 1000, "fundo")
    t.pagina.set_input_files("#foto-arquivo", _png_vermelho(tmp_path, "praia.png"))
    esperar(lambda: _card(t, "c1")["fundo"]["arquivo"] == "fotos/praia.jpg")
    esperar_salvo(t.pagina)
    _esperar_cor(t, 540, 1000, _vermelho)


def test_trocar_foto_com_recorte_troca_o_recorte(tela, tmp_path, monkeypatch):
    chamadas = _dubla_recorte(monkeypatch, tem_pessoa=True)
    t = _abrir_tela(tela)
    _selecionar(t, "c2", 258, 500, "p1")
    t.pagina.set_input_files("#foto-arquivo", _png_vermelho(tmp_path))
    esperar(lambda: _peca(t, "c2", "p1")["arquivo"] == "fotos/vermelha.jpg")
    assert _peca(t, "c2", "p2")["arquivo"] == "fotos/vermelha.jpg"
    assert chamadas == ["fotos/vermelha.jpg"]
    esperar_salvo(t.pagina)
    t.pagina.click("#desfazer")                       # um passo só: foto e recorte voltam juntos
    esperar(lambda: _peca(t, "c2", "p1")["arquivo"] == "fotos/larga.jpg")
    assert _peca(t, "c2", "p2")["arquivo"] == "fotos/larga.jpg"


def test_trocar_foto_sem_pessoa_tira_o_recorte(tela, tmp_path, monkeypatch):
    _dubla_recorte(monkeypatch, tem_pessoa=False)
    t = _abrir_tela(tela)
    _selecionar(t, "c2", 258, 500, "p1")
    t.pagina.set_input_files("#foto-arquivo", _png_vermelho(tmp_path))
    esperar(lambda: _peca(t, "c2", "p1")["arquivo"] == "fotos/vermelha.jpg")
    assert _peca(t, "c2", "p2") is None
    t.pagina.wait_for_function(
        "() => document.getElementById('aviso').textContent.includes('a foto nova não tem pessoa')", timeout=5000)
