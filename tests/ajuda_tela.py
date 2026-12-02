"""Ajudantes dos testes da tela: cards de exemplo sintéticos, fotos chapadas, esperas e pedidos HTTP crus."""

import http.client
import json
import os
import sys
import time

from PIL import Image

AZUL = (30, 60, 220)
# cor de cada foto chapada que `criar_fotos` desenha, pelo nome do arquivo (sem extensão)
CORES_DAS_FOTOS = {"azul": AZUL}
CINZA = (128, 128, 128)


def cards_de_exemplo():
    """Três cards: capa com foto chapada azul de fundo, meio com texto de dois trechos sobre cor, e fecho
    com forma e a assinatura @suamarca."""
    return [
        {"id": "c1", "papel": "capa", "fundo": {"tipo": "foto", "arquivo": "fotos/azul.jpg"},
         "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 160, "l": 864, "tam": 96, "papel": "titulo",
                    "trechos": [{"t": "Um título\nde capa", "voz": "grita", "cor": "texto_claro"}]}]},
        {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
         "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 300, "l": 864, "tam": 56, "papel": "corpo",
                    "trechos": [{"t": "Uma frase ", "voz": "conversa", "cor": "texto_escuro"},
                                {"t": "com destaque", "voz": "conversa", "cor": "acento"}]}]},
        {"id": "c3", "papel": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
         "pecas": [{"id": "p1", "tipo": "forma", "forma": "ret", "x": 108, "y": 400, "l": 864, "a": 300,
                    "cor": "acento"},
                   {"id": "p2", "tipo": "texto", "x": 108, "y": 1200, "l": 864, "tam": 32, "papel": "assinatura",
                    "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}]},
    ]


def _arquivos(cards):
    for card in cards:
        fundo = card.get("fundo") or {}
        if fundo.get("tipo") == "foto":
            yield fundo["arquivo"]
        for p in card.get("pecas", []):
            if p.get("tipo") in ("foto", "recorte") and p.get("arquivo"):
                yield p["arquivo"]


def criar_fotos(pasta, cards, tam=(1080, 1350)):
    """Desenha uma foto chapada pra cada arquivo de foto dos cards que ainda não existe (cor pelo nome)."""
    for arquivo in _arquivos(cards):
        caminho = os.path.join(pasta, arquivo)
        if os.path.exists(caminho):
            continue
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        nome = os.path.splitext(os.path.basename(arquivo))[0]
        Image.new("RGB", tam, CORES_DAS_FOTOS.get(nome, CINZA)).save(caminho)


def esperar(condicao, tempo=20.0, passo=0.05):
    """Repete `condicao()` até dar verdadeiro; AssertionError se passar do tempo (folgado: o computador do CI
    é bem mais lento que o de casa)."""
    fim = time.time() + tempo
    while True:
        r = condicao()
        if r:
            return r
        if time.time() > fim:
            quem = sys._getframe(1)
            raise AssertionError("passou de %.1f s esperando (%s:%d)" % (
                tempo, os.path.basename(quem.f_code.co_filename), quem.f_lineno))
        time.sleep(passo)


def esperar_salvo(pagina, tempo=20000):
    pagina.wait_for_function("() => document.documentElement.dataset.salvo === '1'", timeout=tempo)


def esperar_versao(pagina, versao, tempo=20000):
    pagina.wait_for_function("(v) => document.documentElement.dataset.versao === v", arg=versao, timeout=tempo)


def pedido(srv, metodo, rota, corpo=None, cabecalhos=None):
    """(status, dict) de um pedido cru ao servidor da tela. `corpo` dict vira JSON; bytes vão como estão.
    O Host é o certo, a não ser que `cabecalhos` traga outro."""
    con = http.client.HTTPConnection("127.0.0.1", srv.porta, timeout=10)
    try:
        if isinstance(corpo, (dict, list)):
            corpo = json.dumps(corpo).encode("utf-8")
            cabecalhos = dict({"Content-Type": "application/json"}, **(cabecalhos or {}))
        cab = dict(cabecalhos or {})
        con.putrequest(metodo, rota, skip_host=True, skip_accept_encoding=True)
        con.putheader("Host", cab.pop("Host", srv.host))
        if corpo is not None:
            cab.setdefault("Content-Length", str(len(corpo)))
        for k, v in cab.items():
            con.putheader(k, v)
        con.endheaders(corpo)
        r = con.getresponse()
        bruto = r.read()
        try:
            dados = json.loads(bruto.decode("utf-8")) if bruto else {}
        except ValueError:
            dados = {}
        return r.status, dados
    finally:
        con.close()


def resposta(srv, rota, cabecalhos=None, metodo="GET"):
    """A resposta crua (status, cabeçalhos em dict minúsculo, bytes) de um GET ao servidor da tela."""
    con = http.client.HTTPConnection("127.0.0.1", srv.porta, timeout=10)
    try:
        cab = dict(cabecalhos or {})
        con.putrequest(metodo, rota, skip_host=True, skip_accept_encoding=True)
        con.putheader("Host", cab.pop("Host", srv.host))
        for k, v in cab.items():
            con.putheader(k, v)
        con.endheaders()
        r = con.getresponse()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read()
    finally:
        con.close()


def criar_video(caminho, segundos=2, tam="640x360", som=False, formato="mp4"):
    """Um vídeo sintético de barras coloridas (com o tempo escrito) feito com o ffmpeg do plugin; mp4 (H.264) ou
    webm (VP8, que o Chromium dos testes toca). Com `som`, um apito de 440 Hz."""
    from motor import video
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    args = ["-y", "-f", "lavfi", "-i", "testsrc2=size=%s:rate=30:duration=%g" % (tam, segundos)]
    if som:
        args += ["-f", "lavfi", "-i", "sine=frequency=440:duration=%g" % segundos]
    if formato == "webm":
        args += ["-c:v", "libvpx", "-b:v", "1M", "-pix_fmt", "yuv420p"] + (["-c:a", "libopus"] if som else [])
    else:
        args += ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"] + (["-c:a", "aac"] if som else [])
    codigo, texto = video.rodar(args + ["-shortest", caminho], 120)
    assert codigo == 0, texto
    return caminho
