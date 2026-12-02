"""Conferir ao vivo na tela: o conferidor do servidor (sem navegador, com um `rodar` dublê) e, com o conferidor de
verdade, a lista de achados, a bolinha na tira e a zona do rosto no card aberto."""

import json
import os
import threading
import time

import pytest
from PIL import Image

from ajuda_tela import cards_de_exemplo, criar_fotos, esperar, esperar_salvo, pedido
from motor import foto, geometria, projeto
from motor.servidor import CABECALHO_SEGREDO, Conferidor, Servidor

ACHADO = {"nivel": "aviso", "regra": "A4", "card": "c2", "peca": "p1", "msg": "texto demais"}


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


class Dubla:
    """Um `rodar` de mentira: conta as rodadas, demora `demora` s e devolve `respostas` em ordem (a última se
    repete). `antes(n)` roda no começo da rodada n (1, 2…)."""

    def __init__(self, respostas, demora=0.0, antes=None):
        self.respostas, self.demora, self.antes = respostas, demora, antes
        self.rodadas = 0
        self.trava = threading.Lock()

    def __call__(self, pasta):
        with self.trava:
            self.rodadas += 1
            n = self.rodadas
        if self.antes:
            self.antes(n)
        time.sleep(self.demora)
        return self.respostas[min(n, len(self.respostas)) - 1]


def _ok(achados):
    return (1 if any(a["nivel"] == "erro" for a in achados) else 0, json.dumps(achados), "")


@pytest.fixture
def conferidores():
    abertos = []

    def abrir(pasta, rodar):
        c = Conferidor(pasta, rodar=rodar).iniciar()
        abertos.append(c)
        return c
    yield abrir
    for c in abertos:
        c.parar()


def _publicado(c, versao=None):
    r = c.resultado()
    return not r["rodando"] and r["versao"] is not None and (versao is None or r["versao"] == versao)


# ---------------------------------------------------------------- o conferidor, sem navegador

def test_conferidor_confere_no_comeco(prj, conferidores):
    c = conferidores(prj, Dubla([_ok([ACHADO])]))
    esperar(lambda: _publicado(c))
    r = c.resultado()
    assert r == {"versao": projeto.versao(prj), "achados": [ACHADO], "analises": {}, "rodando": False,
                 "erro": None}


def test_conferidor_junta_pedidos(prj, conferidores):
    dubla = Dubla([_ok([])], demora=0.6)
    c = conferidores(prj, dubla)
    esperar(lambda: dubla.rodadas == 1)          # a primeira rodada, lenta, começou
    for _ in range(3):
        c.pedir()
        time.sleep(0.05)
    esperar(lambda: dubla.rodadas == 2 and _publicado(c), tempo=5)
    time.sleep(1.5)                              # e não vem uma terceira
    assert dubla.rodadas == 2


def test_resultado_de_versao_velha_nao_e_publicado(prj, conferidores):
    velho = dict(ACHADO, msg="da versão velha")
    novo = dict(ACHADO, msg="da versão nova")
    vistos = []

    def antes(n):
        vistos.append(c.resultado()["achados"])
        if n == 1:   # o Claude muda o projeto no meio da primeira rodada
            projeto.mudar_peca(prj, "c2", "p1", {"x": 200})
    c = None
    dubla = Dubla([_ok([velho]), _ok([novo])], antes=antes)
    c = conferidores(prj, dubla)
    esperar(lambda: dubla.rodadas >= 2 and _publicado(c))
    r = c.resultado()
    assert r["achados"] == [novo] and r["versao"] == projeto.versao(prj)
    assert [velho] not in vistos


def test_erro_do_conferir_vira_frase(prj, conferidores):
    c = conferidores(prj, Dubla([(3, "", "falta o arquivo da fonte Inventada: suba o arquivo\n")]))
    esperar(lambda: _publicado(c))
    r = c.resultado()
    assert r["erro"] == "falta o arquivo da fonte Inventada: suba o arquivo" and r["achados"] == []
    c2 = conferidores(prj, Dubla([(1, "isso não é json", "")]))
    esperar(lambda: _publicado(c2))
    assert c2.resultado()["erro"] and c2.resultado()["achados"] == []


def test_mudanca_por_fora_pede_conferir(prj, conferidores):
    dubla = Dubla([_ok([])])
    c = conferidores(prj, dubla)
    esperar(lambda: _publicado(c))
    projeto.mudar_peca(prj, "c2", "p1", {"x": 222})
    esperar(lambda: _publicado(c, projeto.versao(prj)), tempo=5)
    assert dubla.rodadas == 2


def test_analises_guardadas_vao_junto(prj, conferidores, monkeypatch):
    analise = {"l": 1080, "a": 1350, "pessoa": None, "rosto": None, "calma": [], "lum_media": 0.3}
    monkeypatch.setattr(foto, "analise_guardada", lambda pasta, arquivo: analise if arquivo == "fotos/azul.jpg"
                        else None)
    c = conferidores(prj, Dubla([_ok([])]))
    esperar(lambda: _publicado(c))
    assert c.resultado()["analises"] == {"fotos/azul.jpg": analise}


def test_put_pede_conferir(prj):
    dubla = Dubla([_ok([])])
    srv = Servidor(prj, rodar_conferir=dubla).iniciar()
    try:
        esperar(lambda: pedido(srv, "GET", "/api/conferir")[1].get("versao") == projeto.versao(prj))
        assert pedido(srv, "GET", "/api/versao")[1]["conferir"] == {"versao": projeto.versao(prj), "rodando": False}
        cards = projeto.ler(prj)["cards"]
        cards[1]["pecas"][0]["x"] = 300
        status, dados = pedido(srv, "PUT", "/api/projeto", {"cards": cards, "base": projeto.versao(prj)},
                               {CABECALHO_SEGREDO: srv.segredo})
        assert status == 200
        esperar(lambda: pedido(srv, "GET", "/api/conferir")[1].get("versao") == dados["versao"])
        assert dubla.rodadas == 2
    finally:
        srv.parar()


def test_sem_conferidor_a_rota_responde_vazio(prj):
    srv = Servidor(prj, conferir=False).iniciar()
    try:
        assert pedido(srv, "GET", "/api/conferir") == (200, {"versao": None, "achados": [], "analises": {},
                                                               "rodando": False, "erro": None})
        assert pedido(srv, "GET", "/api/versao")[1]["conferir"] == {"versao": None, "rodando": False}
    finally:
        srv.parar()


# ---------------------------------------------------------------- com navegador

def _cards_com_rosto():
    """c1: capa com fundo de foto (rosto marcado à mão no alto) e o título embaixo, longe do rosto."""
    cards = cards_de_exemplo()
    cards[0]["pecas"][0].update({"y": 1000, "tam": 72})
    return cards


ROSTO = {"x": 0.35, "y": 0.1, "l": 0.3, "a": 0.2}


def _sem_modelo(monkeypatch):
    import numpy as np
    monkeypatch.setattr(foto, "_mascara", lambda img: np.zeros((img.height // 8, img.width // 8), np.float32))


def _marcar_rosto(tmp_path, cards):
    """Antes de ligar o servidor (o conferidor já confere no começo, num processo à parte, que rodaria o modelo
    de verdade): a foto do fundo na pasta que o fixture `tela` vai usar, com o rosto marcado por `foto.corrigir`."""
    pasta = os.path.join(str(tmp_path), "prj0")
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    criar_fotos(pasta, cards)
    foto.corrigir(pasta, "fotos/azul.jpg", {"x": 0.2, "y": 0.05, "l": 0.6, "a": 0.95}, ROSTO)


def _na_tela(t, x, y):
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    return r["x"] + x * k, r["y"] + y * k


def _esperar_conferido(t, tempo=30000):
    """A lista mostra o conferir da versão que a tela tem."""
    t.pagina.wait_for_function("() => document.getElementById('painel-conferir').dataset.versao === "
                               "document.documentElement.dataset.versao", timeout=tempo)


@pytest.mark.navegador
def test_mover_texto_pro_rosto_mostra_o_erro(tela, tmp_path, monkeypatch):
    _sem_modelo(monkeypatch)
    cards = _cards_com_rosto()
    _marcar_rosto(tmp_path, cards)
    t = tela(cards, conferir=True)
    t.pagina.click(".aba[data-aba=conferir]")
    _esperar_conferido(t)
    assert t.pagina.locator("#painel-conferir [data-regra=E1]").count() == 0
    assert t.pagina.locator("#tira .miniatura[data-id=c1] .bolinha:not([hidden])").count() == 0
    # arrasta o título pra cima do rosto (de y 1000 pra y 200)
    x, y = _na_tela(t, 400, 1040)
    t.pagina.wait_for_function("([x, y]) => Tela.palco.pecaNoPonto(x, y) === 'p1'", arg=[x, y], timeout=20000)
    t.pagina.mouse.move(x, y)
    t.pagina.mouse.down()
    _, y2 = _na_tela(t, 400, 240)
    for i in range(1, 6):
        t.pagina.mouse.move(x, y + (y2 - y) * i / 5)
    t.pagina.mouse.up()
    esperar_salvo(t.pagina)
    # (o painel aberto agora é o texto: arrastar o título seleciona ele)
    t.pagina.wait_for_selector("#painel-conferir [data-regra=E1][data-card=c1][data-peca=p1]", state="attached",
                               timeout=20000)
    assert t.pagina.locator("#tira .miniatura[data-id=c1] .bolinha.bolinha-erro").count() == 1
    assert "rosto" in t.pagina.locator("#painel-conferir [data-regra=E1]").text_content()


@pytest.mark.navegador
def test_clicar_no_achado_leva_a_peca(tela):
    achados = [{"nivel": "aviso", "regra": "A4", "card": "c2", "peca": "p1", "msg": "O texto do card 2 tem palavras demais."},
               {"nivel": "erro", "regra": "E3", "card": "c3", "peca": "p2", "msg": "A assinatura do card 3 tem pouco contraste."}]

    def antes(pagina, srv):
        pagina.route("**/api/conferir", lambda rota: rota.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"versao": projeto.versao(srv.pasta), "achados": achados, "analises": {},
                             "rodando": False, "erro": None})))
    t = tela(cards_de_exemplo(), antes=antes)
    t.pagina.click(".aba[data-aba=conferir]")
    _esperar_conferido(t, 5000)
    grupos = t.pagina.locator("#painel-conferir .conferir-grupo")
    assert grupos.count() == 2
    assert grupos.nth(0).locator(".conferir-card").text_content() == "card 2 (meio)"
    assert t.pagina.locator("#tira .miniatura[data-id=c2] .bolinha.bolinha-aviso").count() == 1
    assert t.pagina.locator("#tira .miniatura[data-id=c3] .bolinha.bolinha-erro").count() == 1
    t.pagina.click("#painel-conferir [data-regra=E3]")
    t.pagina.wait_for_function("() => Tela.palco.card === 'c3' && Tela.palco.selecao === 'p2'", timeout=3000)


@pytest.mark.navegador
def test_conferir_com_erro_mostra_a_frase(tela):
    def antes(pagina, srv):
        pagina.route("**/api/conferir", lambda rota: rota.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"versao": projeto.versao(srv.pasta), "achados": [], "analises": {},
                             "rodando": False, "erro": "falta o arquivo da fonte Inventada"})))
    t = tela(cards_de_exemplo(), antes=antes)
    t.pagina.click(".aba[data-aba=conferir]")
    t.pagina.wait_for_function("() => document.getElementById('painel-conferir').textContent"
                               ".includes('falta o arquivo da fonte Inventada')", timeout=5000)


@pytest.mark.navegador
def test_conferindo_enquanto_a_versao_nao_bate(tela):
    def antes(pagina, srv):
        pagina.route("**/api/conferir", lambda rota: rota.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"versao": "0000000000000000", "achados": [], "analises": {}, "rodando": True,
                             "erro": None})))
    t = tela(cards_de_exemplo(), antes=antes)
    t.pagina.click(".aba[data-aba=conferir]")
    t.pagina.wait_for_function("() => document.getElementById('painel-conferir').textContent.includes('conferindo')",
                               timeout=5000)


def _analise(l, a, rosto):
    return {"l": l, "a": a, "pessoa": None, "rosto": rosto, "calma": [], "lum_media": 0.5}


ENQUADRAMENTOS = [
    {"x": 0.5, "y": 0.5, "zoom": 1},
    {"x": 0.1, "y": 0.9, "zoom": 1.6},
    {"x": 0.8, "y": 0.2, "zoom": 2.5},
]


@pytest.mark.navegador
def test_rosto_da_tela_bate_com_o_python(tela):
    t = tela(cards_de_exemplo())
    a = _analise(2000, 1000, {"x": 0.55, "y": 0.2, "l": 0.15, "a": 0.3})
    for enq in ENQUADRAMENTOS:
        for peca in ({"tipo": "foto", "x": 100, "y": 150, "l": 700, "a": 500, "enq": enq},
                     {"tipo": "foto", "arquivo": "fotos/x.jpg", "enq": enq}):   # o fundo vale o card inteiro
            js = t.pagina.evaluate("([a, p]) => Tela.palco.rostoNoCard(a, p)", [a, peca])
            caixa = geometria.img_para_card(a["rosto"], a["l"], a["a"], dict(peca, rot=0))
            if caixa is None:
                assert js is None
                continue
            x, y, l, h = caixa
            esperado = (x - l * 0.06, y - h * 0.06, l * 1.12, h * 1.12)
            assert js["x"] == pytest.approx(esperado[0], abs=1e-6)
            assert js["y"] == pytest.approx(esperado[1], abs=1e-6)
            assert js["l"] == pytest.approx(esperado[2], abs=1e-6)
            assert js["a"] == pytest.approx(esperado[3], abs=1e-6)
    assert t.pagina.evaluate("([a, p]) => Tela.palco.rostoNoCard(a, p)",
                             [_analise(2000, 1000, None), {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10}]) is None


@pytest.mark.navegador
def test_zona_do_rosto_no_lugar(tela):
    rosto = {"x": 0.3, "y": 0.15, "l": 0.25, "a": 0.2}
    cards = cards_de_exemplo()
    cards[0]["fundo"]["enq"] = {"x": 0.4, "y": 0.5, "zoom": 1.3}
    a = _analise(1080, 1350, rosto)

    def antes(pagina, srv):
        pagina.route("**/api/conferir", lambda rota: rota.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"versao": projeto.versao(srv.pasta), "achados": [],
                             "analises": {"fotos/azul.jpg": a}, "rodando": False, "erro": None})))
    t = tela(cards, antes=antes)
    t.pagina.click("#guia-rosto")
    t.pagina.wait_for_selector("#palco-rosto .zona-rosto", timeout=5000)
    caixa = geometria.img_para_card(rosto, 1080, 1350, dict(projeto.ler(t.pasta)["cards"][0]["fundo"], rot=0))
    x, y, l, h = caixa
    k = t.pagina.evaluate("() => Tela.palco.escala")
    r0 = t.pagina.locator("#palco-card").bounding_box()
    z = t.pagina.locator("#palco-rosto .zona-rosto").bounding_box()
    assert z["x"] - r0["x"] == pytest.approx((x - l * 0.06) * k, abs=2)
    assert z["y"] - r0["y"] == pytest.approx((y - h * 0.06) * k, abs=2)
    assert z["width"] == pytest.approx(l * 1.12 * k, abs=2)
    assert z["height"] == pytest.approx(h * 1.12 * k, abs=2)
    t.pagina.click("#guia-rosto")                       # desliga
    t.pagina.wait_for_selector("#palco-rosto .zona-rosto", state="detached", timeout=3000)


@pytest.mark.skipif(os.name != "posix", reason="grupo de processos é do Unix")
def test_parar_mata_o_grupo_inteiro(prj, monkeypatch, tmp_path):
    """O `cm conferir` abre um Chromium: parar a tela mata o grupo inteiro, não só o Python do conferir."""
    import subprocess
    from motor import servidor
    neto = str(tmp_path / "neto.pid")
    vistos = {}
    Popen = subprocess.Popen

    def popen(argv, **kw):
        vistos.update(kw)
        return Popen(["sh", "-c", "sleep 60 & echo $! > %s; wait" % neto], **kw)

    monkeypatch.setattr(servidor.subprocess, "Popen", popen)
    c = Conferidor(prj).iniciar()
    try:
        esperar(lambda: os.path.exists(neto) and open(neto).read().strip(), tempo=10)
        pid = int(open(neto).read())
    finally:
        c.parar()
    assert vistos.get("start_new_session") is True

    def morto():
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        return False
    esperar(morto, tempo=5)
