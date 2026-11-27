"""Exportar pela tela: a rota que roda o `cm exportar` (uma por vez), o mostrar na pasta e o painel exportar."""

import json
import os
import threading
import time

import pytest

from ajuda_tela import cards_de_exemplo, criar_fotos, esperar, esperar_salvo, pedido
from motor import canva, projeto, sistema
from motor.servidor import Servidor

PAINEL = "#painel-exportar"


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


def _segredo(srv):
    return {"X-Maravi-Segredo": srv.segredo}


def _esperar_tarefa(srv, tempo=10.0):
    def pronta():
        status, t = pedido(srv, "GET", "/api/tarefa")
        return t if status == 200 and t.get("estado") not in (None, "rodando") else None
    return esperar(pronta, tempo=tempo)


# ---------------------------------------------------------------- sem navegador

def test_exportar_sem_segredo_403(prj):
    chamadas = []
    srv = Servidor(prj, conferir=False, rodar_exportar=lambda p, f: chamadas.append(f) or (0, "[]", "")).iniciar()
    try:
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "png"})
        assert status == 403 and r["erro"] == "segredo"
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "png"},
                           dict(_segredo(srv), Origin="http://exemplo.com"))
        assert status == 403 and r["erro"] == "origem"
        assert chamadas == []
    finally:
        srv.parar()


def test_formato_que_nao_existe_400(prj):
    srv = Servidor(prj, conferir=False, rodar_exportar=lambda p, f: (0, "[]", "")).iniciar()
    try:
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "gif"}, _segredo(srv))
        assert status == 400 and r["erro"] == "invalido"
    finally:
        srv.parar()


def test_dois_exports_ao_mesmo_tempo_409(prj):
    solta = threading.Event()

    def lento(pasta, formato):
        solta.wait(10)
        return 0, json.dumps([os.path.join(pasta, "exportados", "01.png")]), ""

    srv = Servidor(prj, conferir=False, rodar_exportar=lento).iniciar()
    try:
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "png"}, _segredo(srv))
        assert status == 202 and r["tarefa"]
        primeira = r["tarefa"]
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "canva"}, _segredo(srv))
        assert status == 409 and r["erro"] == "ocupado" and r["msg"]
        status, t = pedido(srv, "GET", "/api/tarefa")
        assert t["id"] == primeira and t["estado"] == "rodando" and t["formato"] == "png"
        _, v = pedido(srv, "GET", "/api/versao")
        assert v["tarefa"] == {"id": primeira, "estado": "rodando"}
        solta.set()
        t = _esperar_tarefa(srv)
        assert t["estado"] == "pronto" and t["saida"]["arquivos"] == [os.path.join(prj, "exportados", "01.png")]
        assert t["saida"]["pasta"] == os.path.join(prj, "exportados")
        # depois de pronta, outra pode
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "png"}, _segredo(srv))
        assert status == 202 and r["tarefa"] != primeira
    finally:
        solta.set()
        srv.parar()


def test_tarefa_com_erro_traz_a_frase(prj):
    srv = Servidor(prj, conferir=False,
                   rodar_exportar=lambda p, f: (3, "", "falta o arquivo da fonte Fonte X\n")).iniciar()
    try:
        status, r = pedido(srv, "POST", "/api/exportar", {"formato": "canva"}, _segredo(srv))
        assert status == 202
        t = _esperar_tarefa(srv)
        assert t["estado"] == "erro" and t["msg"] == "falta o arquivo da fonte Fonte X" and t["saida"] is None
    finally:
        srv.parar()


def test_tarefa_sem_nada_ainda(prj):
    srv = Servidor(prj, conferir=False).iniciar()
    try:
        status, t = pedido(srv, "GET", "/api/tarefa")
        assert status == 200 and t["id"] is None and t["estado"] is None
    finally:
        srv.parar()


def test_mostrar_chama_o_sistema(prj, monkeypatch):
    vistos = []
    monkeypatch.setattr(canva, "mostrar_na_pasta", lambda c: vistos.append(("pasta", c)) or True)
    monkeypatch.setattr(canva, "abrir_no_canva", lambda c: vistos.append(("canva", c)) or False)
    pdf = os.path.join(prj, "exportados", "teste-canva.pdf")

    def gera(pasta, formato):
        os.makedirs(os.path.dirname(pdf), exist_ok=True)
        open(pdf, "wb").close()
        return 0, json.dumps({"pdf": pdf, "paginas": 3, "fontes": [], "avisos": []}), ""

    srv = Servidor(prj, conferir=False, rodar_exportar=gera).iniciar()
    try:
        # antes de exportar, não tem PDF pra mostrar
        status, r = pedido(srv, "POST", "/api/mostrar", {"o_que": "pdf"}, _segredo(srv))
        assert status == 400
        pedido(srv, "POST", "/api/exportar", {"formato": "canva"}, _segredo(srv))
        t = _esperar_tarefa(srv)
        assert "tem_app_do_canva" in t["saida"]
        assert pedido(srv, "POST", "/api/mostrar", {"o_que": "exportados"}, _segredo(srv)) == \
            (200, {"ok": True, "aberto": True})
        assert pedido(srv, "POST", "/api/mostrar", {"o_que": "pdf"}, _segredo(srv)) == (200, {"ok": True, "aberto": True})
        assert pedido(srv, "POST", "/api/mostrar", {"o_que": "canva"}, _segredo(srv)) == \
            (200, {"ok": True, "aberto": False})
        assert vistos == [("pasta", os.path.join(prj, "exportados")), ("pasta", pdf), ("canva", pdf)]
        # sem segredo, nada abre
        status, _ = pedido(srv, "POST", "/api/mostrar", {"o_que": "exportados"})
        assert status == 403 and len(vistos) == 3
    finally:
        srv.parar()


@pytest.mark.parametrize("corpo", [{"o_que": "../../etc"}, {"o_que": "/etc/hosts"}, {"o_que": None}, {}, []])
def test_mostrar_recusa_o_que_nao_conhece(prj, monkeypatch, corpo):
    vistos = []
    monkeypatch.setattr(canva, "mostrar_na_pasta", lambda c: vistos.append(c) or True)
    monkeypatch.setattr(canva, "abrir_no_canva", lambda c: vistos.append(c) or True)
    srv = Servidor(prj, conferir=False).iniciar()
    try:
        status, r = pedido(srv, "POST", "/api/mostrar", corpo, _segredo(srv))
        assert status == 400 and vistos == []
    finally:
        srv.parar()


def test_pdf_de_fora_do_projeto_nao_e_mostrado(prj, monkeypatch, tmp_path):
    vistos = []
    monkeypatch.setattr(canva, "mostrar_na_pasta", lambda c: vistos.append(c) or True)
    fora = str(tmp_path / "fora.pdf")
    open(fora, "wb").close()
    srv = Servidor(prj, conferir=False, rodar_exportar=lambda p, f: (0, json.dumps({"pdf": fora}), "")).iniciar()
    try:
        pedido(srv, "POST", "/api/exportar", {"formato": "canva"}, _segredo(srv))
        _esperar_tarefa(srv)
        status, _ = pedido(srv, "POST", "/api/mostrar", {"o_que": "pdf"}, _segredo(srv))
        assert status == 400 and vistos == []
    finally:
        srv.parar()


def test_parar_mata_a_exportacao(prj, monkeypatch):
    import subprocess
    import sys
    from motor import servidor
    abertos = []
    original = subprocess.Popen

    def popen(cmd, **kw):
        if cmd[:1] != [sys.executable]:   # o taskkill do parar (no Windows) passa direto
            return original(cmd, **kw)
        p = original([sys.executable, "-c", "import time; time.sleep(60)"], **kw)
        abertos.append((p, kw))
        return p

    monkeypatch.setattr(servidor.subprocess, "Popen", popen)
    srv = Servidor(prj, conferir=False).iniciar()
    pedido(srv, "POST", "/api/exportar", {"formato": "png"}, _segredo(srv))
    esperar(lambda: abertos, tempo=5)
    inicio = time.time()
    srv.parar()
    p, kw = abertos[0]
    assert p.wait(timeout=10) is not None and time.time() - inicio < 10
    assert sistema.grupo_proprio().items() <= kw.items()     # num grupo próprio, pra morrer com o que abriu


# ---------------------------------------------------------------- com navegador (exportação de verdade)

def _exportar(t, botao, tempo=120000):
    t.pagina.click("button.aba[data-aba='exportar']")
    t.pagina.click(botao)


def _esperar_fim(t, tempo=120000):
    t.pagina.wait_for_function(
        "(s) => ['pronto', 'erro'].includes(document.querySelector(s).dataset.estado)", arg=PAINEL, timeout=tempo)
    return t.pagina.eval_on_selector(PAINEL, "e => e.dataset.estado")


@pytest.mark.navegador
def test_exportar_png_pela_tela(tela):
    t = tela(cards_de_exemplo())
    _exportar(t, "#exportar-png")
    assert _esperar_fim(t) == "pronto", t.pagina.inner_text(PAINEL)
    pasta = os.path.join(t.pasta, "exportados")
    for n in ("01.png", "02.png", "03.png"):
        assert os.path.isfile(os.path.join(pasta, n))
    texto = t.pagina.inner_text(PAINEL)
    assert "pronto: 3 imagens em" in texto and pasta in texto
    assert t.pagina.is_visible("#exportar-mostrar")


@pytest.mark.navegador
def test_exportar_grava_antes(tela):
    from PIL import Image
    t = tela(cards_de_exemplo())
    t.pagina.evaluate("""() => Tela.principal.mudou({op: 'card', card: 'c2',
        campos: {fundo: {tipo: 'cor', cor: '#00ff00'}}})""")
    _exportar(t, "#exportar-png")        # sem esperar os 400 ms da gravação
    assert _esperar_fim(t) == "pronto"
    assert t.cards()[1]["fundo"]["cor"] == "#00ff00"
    with Image.open(os.path.join(t.pasta, "exportados", "02.png")) as im:
        assert im.convert("RGB").getpixel((540, 40)) == (0, 255, 0)


@pytest.mark.navegador
def test_abrir_no_canva_mostra_o_caminho_as_duas_linhas_e_as_fontes(tela):
    pytest.importorskip("fontTools")
    t = tela(cards_de_exemplo())
    _exportar(t, "#exportar-canva")
    assert _esperar_fim(t, 180000) == "pronto", t.pagina.inner_text(PAINEL)
    pdf = os.path.join(t.pasta, "exportados", "teste-canva.pdf")
    assert os.path.isfile(pdf)
    texto = t.pagina.inner_text(PAINEL)
    assert pdf in texto
    assert "1. No Canva, clique em Criar design → Importar arquivo e escolha este PDF" in texto
    assert "2. Ele vira um design editável de 1080 × 1350: confira os textos antes de mexer." in texto
    assert "o Canva já tem: " in texto
    assert "troque o alinhamento no Canva" in texto      # o aviso geral
    assert t.pagina.is_visible("#exportar-mostrar")


@pytest.mark.navegador
def test_exportar_com_erro_no_conferir_pergunta(tela):
    achados = [{"nivel": "erro", "regra": "E1", "card": "c1", "peca": "p1", "msg": "o título está em cima do rosto"},
               {"nivel": "erro", "regra": "E2", "card": "c2", "peca": "p1", "msg": "texto pequeno"},
               {"nivel": "aviso", "regra": "A1", "card": "c3", "peca": None, "msg": "um aviso"}]
    chamadas = []

    def exportar(pasta, formato):
        chamadas.append(formato)
        return 0, json.dumps([os.path.join(pasta, "exportados", "01.png")]), ""

    t = tela(cards_de_exemplo(), conferir=True, rodar_conferir=lambda p: (1, json.dumps(achados), ""),
             rodar_exportar=exportar)
    t.pagina.wait_for_function("() => document.querySelectorAll('.conferir-achado').length === 3",
                               timeout=10000)
    _exportar(t, "#exportar-png")
    t.pagina.wait_for_selector("#exportar-pergunta:not([hidden])")
    assert "tem erro no conferir (2). Exportar assim mesmo?" in t.pagina.inner_text("#exportar-pergunta")
    t.pagina.click("#exportar-pergunta [data-resposta='nao']")
    assert t.pagina.is_hidden("#exportar-pergunta")
    time.sleep(0.5)
    assert chamadas == []
    t.pagina.click("#exportar-png")
    t.pagina.click("#exportar-pergunta [data-resposta='sim']")
    assert _esperar_fim(t) == "pronto"
    assert chamadas == ["png"]
