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
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: (_peca(t, "c1", "f1")["x"], _peca(t, "c1", "r1")["x"]) == (108, 108))


def test_alca_da_foto_redimensiona(tela):
    t = tela(_cards_com_foto(), antes=_com_recorte(_cards_com_foto()))
    _clicar(t, 320, 550)
    assert t.pagina.locator("#palco-camada .alca:not(.alca-girar)").count() == 8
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
    assert sorted(e.get_attribute("data-alca") for e in t.pagina.locator("#palco-camada .alca").all()) == ["e", "girar", "w"]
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
    r = subprocess.run([sys.executable, CLI, "medir", t.pasta], capture_output=True, encoding="utf-8", env=dict(os.environ))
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
    t.pagina.keyboard.press("ControlOrMeta+z")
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


# ---------------------------------------------------------------- foto: canto escala, lado recorta (como no Canva)

def _cards_foto_zoom():
    return [{"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "f1", "tipo": "foto", "arquivo": "fotos/quadrantes.jpg", "x": 200, "y": 200, "l": 400, "a": 500,
         "enq": {"x": 0.4, "y": 0.45, "zoom": 1.6}},
        {"id": "r1", "tipo": "recorte", "arquivo": "fotos/quadrantes.jpg", "x": 200, "y": 200, "l": 400, "a": 500,
         "enq": {"x": 0.4, "y": 0.45, "zoom": 1.6}}]}]


def _quadrantes(pagina, srv):
    """Uma foto 1080 × 1350 em quatro cores (vermelho, verde / azul, amarelo) e o recorte dela."""
    im = Image.new("RGB", (1080, 1350), (220, 30, 30))
    im.paste((30, 200, 30), (540, 0, 1080, 675))
    im.paste((30, 30, 220), (0, 675, 540, 1350))
    im.paste((240, 220, 20), (540, 675, 1080, 1350))
    im.save(os.path.join(srv.pasta, "fotos", "quadrantes.jpg"))
    caminho = os.path.join(srv.pasta, "fotos", ".analise", "quadrantes.jpg.recorte.png")
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    Image.new("RGBA", (1080, 1350), (0, 0, 0, 0)).save(caminho)


_JANELA = "([p, img]) => CM.janela(img.l, img.a, p.l, p.a, p.enq)"


def test_conta_lado_recorta_sem_mexer_na_imagem(tela):
    t = tela(cards_de_exemplo())
    img = {"l": 1080, "a": 1350}
    p = {"x": 200, "y": 200, "l": 400, "a": 500, "enq": {"x": 0.4, "y": 0.45, "zoom": 1.6}}
    r = t.pagina.evaluate("""([p, img]) => {
      const antes = CM.janela(img.l, img.a, p.l, p.a, p.enq), k = p.l / antes.sl;
      const ondeImg = (q, j) => { const kk = q.l / j.sl; return [q.x - j.sx * kk, q.y - j.sy * kk, kk]; };
      // lado direito puxado 120 px pra dentro; lado esquerdo 50 px pra fora
      const q1 = {x: 200, y: 200, l: 280, a: 500};
      const q2 = {x: 150, y: 200, l: 450, a: 500};
      const out = [];
      for (const q of [q1, q2]) {
        const enq = Tela.palco.enqRecortado(p, img, q);
        out.push(ondeImg(q, CM.janela(img.l, img.a, q.l, q.a, enq)));
      }
      // puxar o lado esquerdo muito pra fora para na borda da foto
      const lim = Tela.palco.limiteDaFoto(p, img, {x: -400, y: 200, l: 1000, a: 500});
      return {antes: ondeImg(p, antes), depois: out, lim, bordaEsq: p.x - antes.sx * k};
    }""", [p, img])
    for depois in r["depois"]:
        assert depois == pytest.approx(r["antes"], abs=0.5)
    assert r["lim"]["x"] == pytest.approx(r["bordaEsq"], abs=0.01)
    assert r["lim"]["x"] + r["lim"]["l"] == pytest.approx(600)


def test_conta_canto_mantem_o_pedaco_visivel(tela):
    t = tela(cards_de_exemplo())
    img = {"l": 1080, "a": 1350}
    p = {"x": 200, "y": 200, "l": 400, "a": 500, "enq": {"x": 0.4, "y": 0.45, "zoom": 1.6}}
    n = t.pagina.evaluate("([p]) => Tela.palco.redimensionar(p, 'se', 120, 0, {proporcao: true})", [p])
    antes = t.pagina.evaluate(_JANELA, [p, img])
    depois = t.pagina.evaluate(_JANELA, [dict(p, l=n["l"], a=n["a"]), img])
    assert n["l"] / n["a"] == pytest.approx(400 / 500)
    for k in ("sx", "sy", "sl", "sa"):
        assert depois[k] == pytest.approx(antes[k], abs=0.01)


def _img_na_tela(t, peca="f1"):
    return t.pagina.evaluate("""(id) => {
      const d = document.querySelector('#palco-card .peca[data-id="' + id + '"]');
      const i = d.querySelector('img').getBoundingClientRect(), c = d.getBoundingClientRect();
      return {img: [i.x, i.y, i.width, i.height], caixa: [c.x, c.y, c.width, c.height]};
    }""", peca)


def _relativo(g):
    i, c = g["img"], g["caixa"]
    return [(i[0] - c[0]) / c[2], (i[1] - c[1]) / c[3], i[2] / c[2], i[3] / c[3]]


def test_canto_da_foto_escala_sem_cortar_e_ao_vivo(tela):
    t = tela(_cards_foto_zoom(), antes=_quadrantes)
    _clicar(t, 400, 450)
    assert _selecao(t) == "f1"
    antes = _relativo(_img_na_tela(t))
    sx, sy = _centro(t, "#palco-camada .alca[data-alca=se]")
    m = t.pagina.mouse
    m.move(sx, sy)
    m.down()
    m.move(sx + 60, sy + 10, steps=6)       # sem Shift: o canto da foto mantém a proporção
    # espera o quadro ao vivo (no Windows lento 200 ms fixos não bastavam)
    esperar(lambda: _img_na_tela(t)["caixa"][2] > 400 * _k(t) + 5)   # a caixa já cresceu
    no_meio = _img_na_tela(t)
    assert _relativo(no_meio) == pytest.approx(antes, abs=0.01)        # e a foto cresceu junto, ao vivo
    m.up()
    esperar(lambda: _peca(t, "c1", "f1")["l"] != 400)
    esperar_salvo(t.pagina)
    f, r = _peca(t, "c1", "f1"), _peca(t, "c1", "r1")
    assert f["l"] / f["a"] == pytest.approx(400 / 500, abs=0.01)
    assert f["enq"] == {"x": 0.4, "y": 0.45, "zoom": 1.6}
    assert (r["x"], r["y"], r["l"], r["a"], r["enq"]) == (f["x"], f["y"], f["l"], f["a"], f["enq"])
    t.pagina.wait_for_timeout(200)
    assert _relativo(_img_na_tela(t)) == pytest.approx(antes, abs=0.01)


def test_lado_da_foto_recorta_sem_mexer_na_imagem(tela):
    t = tela(_cards_foto_zoom(), antes=_quadrantes)
    _clicar(t, 400, 450)
    antes = _img_na_tela(t)["img"]
    sx, sy = _centro(t, "#palco-camada .alca[data-alca=e]")
    m = t.pagina.mouse
    m.move(sx, sy)
    m.down()
    m.move(sx - 50, sy, steps=6)
    t.pagina.wait_for_timeout(200)
    assert _img_na_tela(t)["img"] == pytest.approx(antes, abs=1.5)    # ao vivo: a imagem não anda
    m.up()
    esperar(lambda: _peca(t, "c1", "f1")["l"] != 400)
    esperar_salvo(t.pagina)
    f = _peca(t, "c1", "f1")
    assert f["l"] < 400 and (f["x"], f["y"], f["a"]) == (200, 200, 500)
    assert _peca(t, "c1", "r1")["enq"] == f["enq"]
    t.pagina.wait_for_timeout(200)
    assert _img_na_tela(t)["img"] == pytest.approx(antes, abs=1.5)
    # puxar o lado de cima bem pra fora: para na borda da foto
    sx, sy = _centro(t, "#palco-camada .alca[data-alca=n]")
    _arrastar_de(t, sx, sy, 0, -400)
    esperar(lambda: _peca(t, "c1", "f1")["a"] != 500)
    esperar_salvo(t.pagina)
    t.pagina.wait_for_timeout(200)
    g = _img_na_tela(t)
    assert g["img"] == pytest.approx(antes, abs=1.5)
    assert abs(g["caixa"][1] - g["img"][1]) <= 1.5                     # a caixa encosta no alto da foto


# ---------------------------------------------------------------- encaixe no centro e na margem

def _cards_forma_solta():
    return [{"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "g1", "tipo": "forma", "forma": "ret", "x": 100, "y": 100, "l": 200, "a": 100, "cor": "acento"}]}]


def test_conta_do_encaixe(tela):
    t = tela(cards_de_exemplo())
    enc = "([n, m, livre, girada]) => Tela.palco.encaixar(n, m, livre, girada)"
    r = t.pagina.evaluate(enc, [{"x": 437, "y": 622, "l": 200, "a": 100}, None, False, False])
    assert r["caixa"] == {"x": 440, "y": 625, "l": 200, "a": 100}
    assert sorted(l["nome"] for l in r["linhas"]) == ["centro-h", "centro-v"]
    r = t.pagina.evaluate(enc, [{"x": 437, "y": 622, "l": 200, "a": 100}, None, True, False])
    assert r["caixa"]["x"] == 437 and r["linhas"] == []
    r = t.pagina.evaluate(enc, [{"x": 104, "y": 300, "l": 200, "a": 100}, [108, 108, 108, 108], False, False])
    assert r["caixa"]["x"] == 108 and [l["nome"] for l in r["linhas"]] == ["esq"]
    r = t.pagina.evaluate(enc, [{"x": 104, "y": 300, "l": 200, "a": 100}, [108, 108, 108, 108], False, True])
    assert r["caixa"]["x"] == 104                       # girada: só o centro encaixa


def _arrastar_segurando(t, dx_card, dy_card, tecla=None):
    """Arrasta g1 (centro 200, 150) dx, dy px do card; devolve as linhas de encaixe vistas antes de soltar."""
    k = _k(t)
    sx, sy = _na_tela(t, 200, 150)
    m = t.pagina.mouse
    if tecla:
        t.pagina.keyboard.down(tecla)
    m.move(sx, sy)
    m.down()
    m.move(sx + dx_card * k, sy + dy_card * k, steps=8)
    linhas = t.pagina.evaluate(
        "() => [...document.querySelectorAll('#palco-encaixe .encaixe')].filter(d => d.offsetParent)"
        ".map(d => d.dataset.encaixe).sort()")
    m.up()
    if tecla:
        t.pagina.keyboard.up(tecla)
    return linhas


def test_arrastar_encaixa_no_centro_com_a_linha(tela):
    t = tela(_cards_forma_solta())
    linhas = _arrastar_segurando(t, 337, 522)
    assert linhas == ["centro-h", "centro-v"]
    esperar(lambda: _peca(t, "c1", "g1")["x"] != 100)
    p = _peca(t, "c1", "g1")
    assert (p["x"] + p["l"] / 2, p["y"] + p["a"] / 2) == (540, 675)
    assert t.pagina.locator("#palco-encaixe .encaixe").count() == 0     # some ao soltar


def test_arrastar_com_cmd_nao_encaixa(tela):
    t = tela(_cards_forma_solta())
    linhas = _arrastar_segurando(t, 337, 522, tecla="Meta")
    assert linhas == []
    esperar(lambda: _peca(t, "c1", "g1")["x"] != 100)
    p = _peca(t, "c1", "g1")
    assert p["x"] + p["l"] / 2 != 540 and p["y"] + p["a"] / 2 != 675


# ---------------------------------------------------------------- moldura: o clique atravessa o transparente

_MOLDURA_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1350">'
                '<path fill-rule="evenodd" fill="#cc3300" d="M0 0H1080V1350H0Z M120 120V1230H960V120Z"/></svg>')


def _cards_moldura(desenho):
    return [{"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "f1", "tipo": "foto", "arquivo": "fotos/azul.jpg", "x": 200, "y": 200, "l": 680, "a": 900},
        dict({"id": "m1", "tipo": "desenho", "x": 0, "y": 0, "l": 1080, "a": 1350}, **desenho)]}]


def _moldura_png(pagina, srv):
    im = Image.new("RGBA", (540, 675), (200, 50, 0, 255))
    im.paste((0, 0, 0, 0), (60, 60, 480, 615))   # o furo: 60 px de borda (120 px no card)
    im.save(os.path.join(srv.pasta, "fotos", "moldura.png"))


@pytest.mark.parametrize("desenho, antes", [
    ({"svg": _MOLDURA_SVG}, None),
    ({"arquivo": "fotos/moldura.png"}, _moldura_png),
], ids=["svg", "png"])
def test_clique_atravessa_o_furo_da_moldura(tela, desenho, antes):
    t = tela(_cards_moldura(desenho), antes=antes)
    esperar(lambda: t.pagina.evaluate("() => !!document.querySelector('#palco-card .peca-desenho')"))
    _clicar(t, 540, 675)       # no furo, em cima da foto: a foto
    assert _selecao(t) == "f1"
    _clicar(t, 40, 675)        # na borda pintada: a moldura
    assert _selecao(t) == "m1"
    _clicar(t, 150, 160)       # no furo, fora da foto: o fundo
    assert _selecao(t) == "fundo"


def test_clique_atravessa_o_furo_da_moldura_girada(tela):
    def antes(pagina, srv):
        _moldura_png(pagina, srv)
    cards = _cards_moldura({"arquivo": "fotos/moldura.png"})
    cards[0]["pecas"][1].update({"x": 140, "y": 175, "l": 800, "a": 1000, "rot": 90})
    t = tela(cards, antes=antes)
    # girada 90°: a borda de 89 px (60/540*800) fica em cima e embaixo da caixa girada, que vai de x 40 a 1040
    _clicar(t, 540, 675)
    assert _selecao(t) == "f1"
    _clicar(t, 80, 675)        # borda esquerda da moldura girada (era o topo da imagem)
    assert _selecao(t) == "m1"


def test_alca_de_girar_gira_e_grava_com_o_recorte_junto(tela):
    t = tela(_cards_com_foto(), antes=_com_recorte(_cards_com_foto()))
    _clicar(t, 320, 550)
    assert t.pagina.locator("#palco-camada .alca-girar").count() == 1
    gx, gy = _centro(t, "#palco-camada .alca-girar")
    caixa = t.pagina.locator("#palco-camada .selecao").bounding_box()
    cx, cy = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
    # leva a alça pra direita do centro, na mesma distância: um quarto de volta (90 graus)
    raio = cy - gy
    t.pagina.mouse.move(gx, gy)
    t.pagina.mouse.down()
    for i in range(1, 9):
        import math
        ang = math.radians(90 * i / 8.0)
        t.pagina.mouse.move(cx + raio * math.sin(ang), cy - raio * math.cos(ang))
    t.pagina.mouse.up()
    esperar(lambda: abs((_peca(t, "c1", "f1").get("rot") or 0) - 90) <= 2)
    f, r = _peca(t, "c1", "f1"), _peca(t, "c1", "r1")
    assert r["rot"] == f["rot"]
    esperar_salvo(t.pagina)
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: not _peca(t, "c1", "f1").get("rot"))
