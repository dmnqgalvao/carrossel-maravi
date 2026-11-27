"""Vídeo na tela: o card desenha o quadro parado com o vídeo tocando por cima (só no palco), o painel foto ganha os
controles do vídeo (tocar, cortar, capa, som), as alças funcionam como na foto e trocar por um vídeo transforma a
foto em vídeo."""

import os

import pytest

from ajuda_tela import cards_de_exemplo, criar_video, esperar, esperar_salvo
from motor import video

pytestmark = [pytest.mark.navegador, pytest.mark.skipif(not video.ffmpeg(), reason="sem ffmpeg nesta máquina")]


def _cards():
    """c1: capa com foto de fundo. c2: vídeo (webm, que o Chromium dos testes toca) com um texto por cima.
    c3: foto cinza."""
    cards = cards_de_exemplo()[:2]
    cards[1]["pecas"] = [
        {"id": "v1", "tipo": "video", "arquivo": "fotos/clip.webm", "x": 108, "y": 400, "l": 864, "a": 486,
         "quadro": 1},
        cards[1]["pecas"][0]]
    cards.append({"id": "c3", "papel": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "foto", "x": 108, "y": 108, "l": 864, "a": 864, "arquivo": "fotos/cinza.jpg"}]})
    return cards


def _antes(pagina, srv):
    criar_video(os.path.join(srv.pasta, "fotos", "clip.webm"), formato="webm", som=True)


def _abrir(t, card):
    t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).click()
    t.pagina.wait_for_function("(c) => Tela.palco.card === c", arg=card, timeout=3000)


def _na_tela(t, x, y):
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    return r["x"] + x * k, r["y"] + y * k


def _selecionar(t, card, x, y, sel):
    _abrir(t, card)
    sx, sy = _na_tela(t, x, y)
    t.pagina.wait_for_function("([x, y, s]) => Tela.palco.pecaNoPonto(x, y) === s", arg=[sx, sy, sel],
                               timeout=8000)
    t.pagina.mouse.click(sx, sy)
    t.pagina.wait_for_function("(s) => Tela.palco.selecao === s", arg=sel, timeout=3000)


def _peca(t, card, peca):
    return next(p for c in t.cards() if c["id"] == card for p in c["pecas"] if p["id"] == peca)


def _abrir_tela(tela):
    return tela(_cards(), antes=_antes)


def test_video_no_palco_toca_por_cima_do_quadro(tela):
    t = _abrir_tela(tela)
    _abrir(t, "c2")
    div = "#palco-card .peca-video[data-id=v1]"
    t.pagina.wait_for_selector(div + " img", timeout=8000)
    src = t.pagina.get_attribute(div + " img", "src")
    assert src.endswith("/fotos/.analise/clip.webm.quadro-1000.jpg")
    assert os.path.isfile(os.path.join(t.pasta, "fotos", ".analise", "clip.webm.quadro-1000.jpg"))
    # o vídeo toca (mudo) por cima, com o mesmo enquadramento da imagem
    t.pagina.wait_for_function("(d) => { const v = document.querySelector(d + ' video');"
                               " return v && v.muted && !v.paused && v.currentTime > 0; }", arg=div, timeout=15000)
    caixas = t.pagina.evaluate("""(d) => ['img', 'video'].map((s) => {
      const r = document.querySelector(d + ' ' + s).getBoundingClientRect();
      return [r.left, r.top, r.width, r.height].map(Math.round); })""", div)
    assert caixas[0] == caixas[1]
    # a miniatura da tira mostra só o quadro parado
    assert t.pagina.locator("#tira video").count() == 0


def _deslizar(t, seletor, valor):
    """Põe o valor no deslizante como a pessoa soltando ele ali (input e change), sem o `fill` do Playwright, que
    recusa valor fora do `max`/`step` de um range de jeitos diferentes em cada sistema."""
    t.pagina.evaluate("""([s, v]) => { const e = document.querySelector(s); e.value = String(v);
      e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }""",
                      [seletor, valor])


def test_painel_do_video_corta_capa_som_e_pausa(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c2", 540, 800, "v1")
    t.pagina.wait_for_selector("#painel-foto:not([hidden]) #painel-video", timeout=5000)
    # a duração vem do servidor, que lê o vídeo em segundo plano ("lendo" até ter: a tela pergunta de novo)
    t.pagina.wait_for_function("() => typeof Tela.principal.estado.videos['fotos/clip.webm'] === 'object'",
                               timeout=30000)
    t.pagina.wait_for_function("() => /vídeo de/.test(document.getElementById('video-info').textContent)",
                               timeout=10000)
    info = t.pagina.locator("#video-info").text_content()
    assert "vídeo de 2 s" in info and "sem som" in info and "MP4" in info
    assert t.pagina.locator("#foto-saturacao").count() == 1        # os ajustes da foto valem pro vídeo
    _deslizar(t, "#video-inicio", 0.5)
    esperar(lambda: _peca(t, "c2", "v1").get("inicio") == 0.5)
    _deslizar(t, "#video-fim", 1.5)
    esperar(lambda: _peca(t, "c2", "v1").get("fim") == 1.5)
    t.pagina.wait_for_function("() => /cortado: 1 s/.test(document.getElementById('video-info').textContent)",
                               timeout=5000)
    _deslizar(t, "#video-quadro", 1.2)
    esperar(lambda: _peca(t, "c2", "v1").get("quadro") == 1.2)
    assert t.pagina.evaluate("() => Tela.video.tocando") is False      # mexer na capa pausa no quadro
    t.pagina.click("#video-som")
    esperar(lambda: _peca(t, "c2", "v1").get("som") is True)
    t.pagina.click("#video-tocar")
    assert t.pagina.evaluate("() => Tela.video.tocando") is True
    esperar_salvo(t.pagina)
    t.pagina.wait_for_function("() => document.querySelector('#palco-card .peca-video img').src"
                               ".endsWith('clip.webm.quadro-1200.jpg')", timeout=8000)


def test_alca_do_canto_escala_o_video(tela):
    t = _abrir_tela(tela)
    _selecionar(t, "c2", 540, 800, "v1")
    alca = t.pagina.locator("#palco-camada .alca-se").bounding_box()
    x, y = alca["x"] + alca["width"] / 2, alca["y"] + alca["height"] / 2
    m = t.pagina.mouse
    m.move(x, y)
    m.down()
    m.move(x - 60, y - 20, steps=6)
    m.up()
    esperar(lambda: _peca(t, "c2", "v1")["l"] < 864)
    p = _peca(t, "c2", "v1")
    assert abs(p["l"] / p["a"] - 864 / 486) < 0.02       # o canto mantém a proporção, como na foto


def test_trocar_foto_por_video_vira_video(tela, tmp_path):
    t = _abrir_tela(tela)
    _selecionar(t, "c3", 540, 540, "p1")
    t.pagina.wait_for_selector("#painel-foto:not([hidden]) #foto-arquivo", state="attached", timeout=5000)
    t.pagina.set_input_files("#foto-arquivo", criar_video(str(tmp_path / "novo.webm"), formato="webm"))
    esperar(lambda: _peca(t, "c3", "p1")["tipo"] == "video", tempo=30)
    assert _peca(t, "c3", "p1")["arquivo"] == "fotos/novo.webm"
    t.pagina.wait_for_selector("#painel-video", timeout=5000)


def test_exportar_diz_imagens_e_videos(tela):
    import json

    def exportar(pasta, formato):
        nomes = ["01.png", "02.mp4", "03.png"]
        return 0, json.dumps([os.path.join(pasta, "exportados", n) for n in nomes]), ""
    t = tela(_cards(), antes=_antes, rodar_exportar=exportar)
    t.pagina.click(".aba[data-aba=exportar]")
    botao = t.pagina.locator("#painel-exportar button", has_text="imagens e vídeos (PNG/MP4)")
    botao.click()
    t.pagina.wait_for_function("() => document.getElementById('painel-exportar').dataset.estado === 'pronto'",
                               timeout=15000)
    assert "pronto: 2 imagens e 1 vídeo em" in t.pagina.locator("#painel-exportar").text_content()
