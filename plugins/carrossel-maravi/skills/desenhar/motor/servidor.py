"""A tela de ajuste: um servidor só em 127.0.0.1 que entrega a página, os arquivos do projeto e uma API JSON.

Quem desenha é o mesmo `app/card.js` da prévia e do PNG; aqui só se entrega o que a página pede, sem sair da
pasta do projeto (fotos), da pasta `app/` (a página) e da tabela de fontes da marca (as fontes).

Segurança (o protocolo inteiro está no plano da etapa 2): o `Host` de todo pedido é conferido (DNS rebinding),
a página vai com uma CSP que não deixa nada da internet entrar, e nenhuma resposta tem cabeçalho de CORS.
"""

import email.utils
import hmac
import html
import json
import mimetypes
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import unicodedata
import warnings
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from PIL import Image

from motor import caminhos, canva, conferir, dentro, fontes, foto, gosto, marca, projeto, sistema, trocar, video
from motor.foto import ErroFoto
from motor.marca import ErroMarca
from motor.projeto import ErroProjeto

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(SKILL, "app")
PAGINA = os.path.join(APP, "tela.html")

LIMITE_JSON = 2 * 1024 * 1024
LIMITE_FOTO = 40 * 1024 * 1024
LIMITE_VIDEO = video.LIMITE_BYTES
CABECALHO_SEGREDO = "X-Maravi-Segredo"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self' data:; media-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; "
       "frame-ancestors 'none'")
CSP_SVG = "default-src 'none'; style-src 'unsafe-inline'; sandbox"

EXTENSOES_APP = (".js", ".css", ".ttf", ".txt", ".svg")
EXTENSOES_PROJETO = (".jpg", ".jpeg", ".png", ".webp", ".svg") + video.EXTENSOES
TIPOS = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".ttf": "font/ttf",
         ".otf": "font/otf", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml",
         ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
         ".html": "text/html; charset=utf-8", ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime",
         ".webm": "video/webm"}
# os únicos arquivos de pasta escondida que a página pode ler: o PNG do recorte de uma foto de fotos/ e o quadro
# parado de um vídeo de fotos/ (tirado na hora, se ainda não tem)
_RECORTE = re.compile(r"\Afotos/\.analise/[^/.][^/]*\.recorte\.png\Z", re.I)
_QUADRO = re.compile(r"\Afotos/\.analise/[^/.][^/]*\.quadro-\d{1,9}\.jpg\Z", re.I)
_FAIXA = re.compile(r"\Abytes=(\d*)-(\d*)\Z")
NAVEGADORES_MAC = ("Google Chrome", "Chromium", "Brave Browser", "Microsoft Edge", "Arc")
BLOCO_ENVIO = 64 * 1024
MARCAS_HEIC = (b"heic", b"heix", b"mif1", b"msf1")
TAMANHO_NOME = 60   # letras do nome da foto que a página manda (o resto é cortado)


def _segmentos(caminho):
    """Os pedaços de um caminho de URL já decodificados, ou None se algum sai do lugar
    (vazio, `.`, `..`, barra ou contrabarra escondida em %2f, byte nulo, ou `:`, que no Windows é letra de
    disco ou fluxo escondido do arquivo)."""
    partes = []
    for bruto in caminho.split("/"):
        parte = unquote(bruto)
        if parte in ("", ".", "..") or "/" in parte or "\\" in parte or "\x00" in parte or ":" in parte:
            return None
        partes.append(parte)
    return partes


def _imagem_que_se_mostra(partes):
    """Os pedaços (relativos ao projeto) são de uma imagem que a página pode ver: extensão de imagem, e
    nenhuma pasta ou arquivo escondido, salvo o PNG do recorte em fotos/.analise/."""
    relativo = "/".join(partes)
    if any(p.startswith(".") for p in partes) and not (_RECORTE.match(relativo) or _QUADRO.match(relativo)):
        return False
    return relativo.lower().endswith(EXTENSOES_PROJETO)


def tipo_da_imagem(primeiros):
    """A extensão (".jpg", ".png", ".webp", ".heic") pelos primeiros bytes do arquivo, ou None se não é foto.
    O nome e o tipo que a página diz não contam: só o conteúdo."""
    if primeiros[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if primeiros[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if primeiros[:4] == b"RIFF" and primeiros[8:12] == b"WEBP":
        return ".webp"
    if primeiros[4:8] == b"ftyp" and primeiros[8:12] in MARCAS_HEIC:
        return ".heic"
    return None


def nome_limpo(nome):
    """O nome da foto que a página mandou, só como sugestão: sem pastas nem extensão, sem acento, só letras,
    números, `-`, `_` e `.` (o resto vira `-`), sem ponto no começo (arquivo escondido) e curto. Vazio: "foto"."""
    nome = (nome or "").replace("\\", "/").rsplit("/", 1)[-1]
    nome = os.path.splitext(nome)[0]
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
    nome = re.sub(r"[^A-Za-z0-9._-]+", "-", nome)
    nome = re.sub(r"-{2,}", "-", nome).lstrip(".-")[:TAMANHO_NOME].rstrip(".-")
    return sistema.fora_do_reservado(nome) or "foto"


def _grande_demais(caminho):
    """A imagem passa do limite de pixels do Pillow (uma "bomba": arquivo pequeno que abre gigante na memória)?
    Só lê o cabeçalho. Imagem que nem abre não é daqui: quem diz que ela está quebrada é o importar."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            with Image.open(caminho) as img:
                largura, altura = img.size
        except (Image.DecompressionBombWarning, Image.DecompressionBombError):
            return True
        except (OSError, ValueError, SyntaxError):
            return False
    return largura * altura > (Image.MAX_IMAGE_PIXELS or largura * altura)


def _sem_constante(nome):
    """NaN, Infinity e -Infinity não são JSON: o pedido que os traz é recusado."""
    raise ValueError("%s não é JSON" % nome)


def _faixas_das_vozes(m):
    """{voz: {"familia", "peso_min", "peso_max", "italico"}} das vozes da marca: os pesos que a família tem nos
    arquivos (o painel texto só oferece esses). Família só do sistema, ou sem arquivo, vai de 100 a 900."""
    saida = {}
    for voz, f in (m.get("fontes") or {}).items():
        if not f:
            continue
        faces = [x for x in fontes.achar(f["familia"]) if not x["sistema"]]
        if faces:
            faixa = (min(x["peso_min"] for x in faces), max(x["peso_max"] for x in faces))
        else:
            faixa = (100, 900)
        saida[voz] = {"familia": f["familia"], "peso_min": faixa[0], "peso_max": faixa[1],
                      "italico": any(x["italico"] for x in faces)}
    return saida


class _Http(ThreadingHTTPServer):
    daemon_threads = True
    # a página pede vários arquivos de uma vez (scripts, fontes, fotos); com a fila padrão de 5, numa máquina
    # carregada um pedido era recusado e a página abria sem um dos scripts
    request_queue_size = 64

    def handle_error(self, *a):
        pass   # a página fechou a conexão no meio: nada a fazer


CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cli.py")
VIGIA_CONFERIR = 1.0      # de quanto em quanto tempo (s) o conferidor olha se o projeto mudou por fora
TEMPO_CONFERIR = 600      # uma rodada do `cm conferir` que passa disto é dada como falha
TEMPO_LEITURA = 30        # s sem chegar nada numa conexão: ela é fechada (um corpo menor que o prometido não prende
                          # a thread pra sempre)
MSG_DEMOROU = "o pedido parou de chegar no meio: tente de novo"


def _matar_grupo(processo):
    """Mata o processo e tudo que ele abriu (o `cm conferir` abre um Chromium): o grupo inteiro no Unix, a
    árvore no Windows."""
    sistema.matar_arvore(processo)


class Conferidor:
    """Roda o `cm conferir <prj> --json` numa thread, sempre na última versão do projeto.

        c = Conferidor(pasta).iniciar()   # já confere a versão de agora
        c.pedir()                         # o projeto mudou: confere de novo (pedidos no meio de uma rodada viram
                                          # uma rodada só, depois)
        c.resultado() -> {"versao", "achados", "analises", "rodando", "erro"}
        c.parar()

    A thread também olha a versão do projeto a cada segundo e pede sozinha quando ela muda por fora (o Claude
    rodou um `cm`). Se a versão mudou no meio de uma rodada, o resultado é jogado fora e roda de novo: o que se
    publica é sempre o conferir da versão que diz. `rodar(pasta) -> (codigo, saida, erro)` troca o subprocesso
    (nos testes)."""

    def __init__(self, pasta, rodar=None):
        self.pasta = pasta
        self._rodar = rodar or self._rodar_cm
        self._cond = threading.Condition()
        self._pedido = False
        self._parado = False
        self._rodando = False
        self._vista = None        # a versão que a última rodada (ou pedido) já cobriu
        self._processo = None
        self._resultado = {"versao": None, "achados": [], "analises": {}, "rodando": False, "erro": None}
        self._linha = threading.Thread(target=self._laco, daemon=True)

    def iniciar(self):
        self._linha.start()
        return self

    def pedir(self):
        with self._cond:
            self._pedido = True
            self._cond.notify()

    def parar(self):
        with self._cond:
            self._parado = True
            processo = self._processo
            self._cond.notify()
        if processo is not None:
            _matar_grupo(processo)
        self._linha.join(timeout=10)

    def resultado(self):
        with self._cond:
            r = dict(self._resultado)
            r["rodando"] = self._rodando or self._pedido
            return r

    def _versao(self):
        try:
            return projeto.versao(self.pasta)
        except ErroProjeto:
            return None

    def _rodar_cm(self, pasta):
        """(codigo, saida, erro) do `cm conferir --json` num processo à parte (que o `parar` pode matar)."""
        with self._cond:
            if self._parado:
                return 70, "", "a tela fechou"
            # numa sessão própria: parar mata o grupo inteiro, com o Chromium que o conferir abriu
            self._processo = subprocess.Popen([sys.executable, CLI, "conferir", pasta, "--json"],
                                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                              **sistema.grupo_proprio())
        try:
            saida, erro = self._processo.communicate(timeout=TEMPO_CONFERIR)
        except subprocess.TimeoutExpired:
            _matar_grupo(self._processo)
            self._processo.communicate()
            return 70, "", "o conferir demorou demais e foi interrompido"
        finally:
            with self._cond:
                codigo, self._processo = self._processo.returncode, None
        return codigo, saida.decode("utf-8", "replace"), erro.decode("utf-8", "replace")

    def _analises(self):
        """{arquivo: análise guardada} das fotos que os cards usam (só lê o que o conferir guardou)."""
        try:
            dados = projeto.ler(self.pasta)
        except ErroProjeto:
            return {}
        saida = {}
        for arquivo in conferir._fotos_usadas(dados):
            a = foto.analise_guardada(self.pasta, arquivo)
            if a is not None:
                saida[arquivo] = a
        return saida

    def _publicar(self, versao, codigo, saida, erro):
        achados, frase = [], None
        if codigo in (0, 1):
            try:
                achados = json.loads(saida)
            except ValueError:
                frase = "o conferir respondeu algo que a tela não entendeu"
            else:
                if not isinstance(achados, list):
                    achados, frase = [], "o conferir respondeu algo que a tela não entendeu"
        else:
            frase = (erro or "").strip() or "o conferir falhou (código %s)" % codigo
        analises = self._analises()
        with self._cond:
            self._resultado = {"versao": versao, "achados": achados, "analises": analises, "rodando": False,
                               "erro": frase}

    def _esperar_pedido(self):
        """Espera um pedido (ou a versão mudar por fora); False se é pra parar."""
        with self._cond:
            while True:
                if self._parado:
                    return False
                if self._pedido:
                    self._pedido = False
                    self._rodando = True
                    return True
                self._cond.wait(VIGIA_CONFERIR)
                if not self._pedido and not self._parado and self._versao() != self._vista:
                    self._pedido = True

    def _laco(self):
        with self._cond:
            self._pedido = True       # o começo: confere a versão de agora
        while self._esperar_pedido():
            try:
                antes = self._versao()
                codigo, saida, erro = self._rodar(self.pasta)
                depois = self._versao()
                with self._cond:
                    self._vista = depois
                    if antes != depois:
                        self._pedido = True    # mudou no meio: este resultado já nasceu velho
                        continue
                self._publicar(depois, codigo, saida, erro)
            except Exception as e:     # a thread não pode morrer: o erro vira a frase da lista
                with self._cond:
                    self._resultado = dict(self._resultado, erro="o conferir deu um erro: %s" % e)
            finally:
                with self._cond:
                    self._rodando = False


TEMPO_EXPORTAR = 900      # uma exportação que passa disto é dada como falha
FORMATOS = ("png", "canva")
SEM_TAREFA = {"id": None, "formato": None, "estado": None, "saida": None, "msg": None}


class Exportador:
    """Uma exportação por vez: `cm exportar <prj> png|canva --json` num processo à parte, numa thread.

        e = Exportador(pasta)
        e.comecar("png") -> id da tarefa, ou None se já tem uma rodando
        e.tarefa() -> {"id", "formato", "estado": "rodando"|"pronto"|"erro", "saida", "msg"} | None
        e.ultimo_pdf() -> o caminho do último PDF pro Canva que saiu pronto, ou None
        e.parar()   (mata a exportação no meio, com o Chromium que ela abriu)

    `rodar(pasta, formato) -> (codigo, saida, erro)` troca o subprocesso (nos testes)."""

    def __init__(self, pasta, rodar=None):
        self.pasta = pasta
        self._rodar = rodar or self._rodar_cm
        self._trava = threading.Lock()
        self._tarefa = None
        self._pdf = None
        self._processo = None
        self._parado = False
        self._contador = 0
        self._linha = None

    def comecar(self, formato):
        with self._trava:
            if self._parado or (self._tarefa is not None and self._tarefa["estado"] == "rodando"):
                return None
            self._contador += 1
            self._tarefa = {"id": "t%d" % self._contador, "formato": formato, "estado": "rodando",
                            "saida": None, "msg": None}
            tarefa = self._tarefa
        self._linha = threading.Thread(target=self._trabalhar, args=(tarefa,), daemon=True)
        self._linha.start()
        return tarefa["id"]

    def tarefa(self):
        with self._trava:
            return dict(self._tarefa) if self._tarefa is not None else None

    def ultimo_pdf(self):
        with self._trava:
            return self._pdf

    def parar(self):
        with self._trava:
            self._parado = True
            processo = self._processo
        if processo is not None:
            _matar_grupo(processo)
        if self._linha is not None:
            self._linha.join(timeout=10)

    def _rodar_cm(self, pasta, formato):
        with self._trava:
            if self._parado:
                return 70, "", "a tela fechou"
            # numa sessão própria: parar mata o grupo inteiro, com o Chromium que a exportação abriu
            self._processo = subprocess.Popen([sys.executable, CLI, "exportar", pasta, formato, "--json"],
                                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                              **sistema.grupo_proprio())
        try:
            saida, erro = self._processo.communicate(timeout=TEMPO_EXPORTAR)
        except subprocess.TimeoutExpired:
            _matar_grupo(self._processo)
            self._processo.communicate()
            return 70, "", "a exportação demorou demais e foi interrompida"
        finally:
            with self._trava:
                codigo, self._processo = self._processo.returncode, None
        return codigo, saida.decode("utf-8", "replace"), erro.decode("utf-8", "replace")

    def _saida(self, formato, saida):
        """O que a página mostra, do JSON que o `cm exportar --json` imprimiu (ValueError se não é o esperado)."""
        dados = json.loads(saida)
        if formato == "png":
            if not isinstance(dados, list) or not all(isinstance(c, str) for c in dados):
                raise ValueError("lista")
            pasta = os.path.dirname(dados[0]) if dados else os.path.join(self.pasta, "exportados")
            return {"arquivos": dados, "pasta": pasta}
        if not isinstance(dados, dict) or not isinstance(dados.get("pdf"), str):
            raise ValueError("pdf")
        dados["tem_app_do_canva"] = sistema.mac() and os.path.isdir(canva.APP_DO_CANVA)
        return dados

    def _trabalhar(self, tarefa):
        formato = tarefa["formato"]
        try:
            codigo, saida, erro = self._rodar(self.pasta, formato)
            if codigo == 0:
                try:
                    pronta = {"estado": "pronto", "saida": self._saida(formato, saida), "msg": None}
                except ValueError:
                    pronta = {"estado": "erro", "saida": None,
                              "msg": "a exportação respondeu algo que a tela não entendeu"}
            else:
                pronta = {"estado": "erro", "saida": None,
                          "msg": (erro or "").strip() or "a exportação falhou (código %s)" % codigo}
        except Exception as e:     # a thread não pode morrer calada: o erro vira a frase do painel
            pronta = {"estado": "erro", "saida": None, "msg": "a exportação deu um erro: %s" % e}
        with self._trava:
            tarefa.update(pronta)
            if pronta["estado"] == "pronto" and formato == "canva":
                self._pdf = pronta["saida"]["pdf"]


TEMPO_GOSTO = 300   # s que o desenho do PNG de uma marcação do gosto pode levar


class DesenhistaDoGosto:
    """Desenha, um por vez e fora da resposta, o PNG das marcações de gostei / não gostei que a tela fez:
    `cm gosto imagem <prj> <card>` num processo à parte (abre o navegador invisível). Pedir de novo o mesmo card
    enquanto ele espera não desenha duas vezes. `rodar(pasta, card) -> codigo` troca o subprocesso (nos testes)."""

    def __init__(self, pasta, rodar=None):
        self.pasta = pasta
        self._rodar = rodar or self._rodar_cm
        self._trava = threading.Lock()
        self._fila = []
        self._linha = None
        self._processo = None
        self._parado = False

    def pedir(self, card):
        with self._trava:
            if self._parado:
                return
            if card not in self._fila:
                self._fila.append(card)
            if self._linha is None or not self._linha.is_alive():
                self._linha = threading.Thread(target=self._trabalhar, daemon=True)
                self._linha.start()

    def ocupado(self):
        with self._trava:
            return bool(self._fila) or (self._linha is not None and self._linha.is_alive())

    def parar(self):
        with self._trava:
            self._parado = True
            self._fila = []
            processo = self._processo
        if processo is not None:
            _matar_grupo(processo)
        if self._linha is not None:
            self._linha.join(timeout=10)

    def _rodar_cm(self, pasta, card):
        with self._trava:
            if self._parado:
                return 70
            self._processo = subprocess.Popen([sys.executable, CLI, "gosto", "imagem", pasta, card],
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                              **sistema.grupo_proprio())
        try:
            self._processo.wait(timeout=TEMPO_GOSTO)
        except subprocess.TimeoutExpired:
            _matar_grupo(self._processo)
            self._processo.wait()
        finally:
            with self._trava:
                codigo, self._processo = self._processo.returncode, None
        return codigo

    def _trabalhar(self):
        while True:
            with self._trava:
                if self._parado or not self._fila:
                    return
                card = self._fila.pop(0)
            try:
                self._rodar(self.pasta, card)
            except Exception:   # a imagem é um extra: a marcação já está gravada, e `cm gosto imagem` refaz
                pass


class Servidor:
    """O servidor da tela de um projeto, numa thread.

        srv = Servidor(pasta).iniciar()   # srv.endereco é o que se abre no navegador
        srv.parar()

    Com `conferir=True` (o padrão) um `Conferidor` confere o projeto no começo, depois de cada gravação da tela e
    quando ele muda por fora; `rodar_conferir` troca o subprocesso dele (nos testes). As exportações (uma por
    vez) passam por um `Exportador`; `rodar_exportar` troca o subprocesso dele."""

    def __init__(self, pasta_prj, porta=0, segredo=None, conferir=True, rodar_conferir=None, rodar_exportar=None,
                 rodar_gosto=None):
        self.pasta = os.path.realpath(pasta_prj)
        self.segredo = segredo or secrets.token_urlsafe(32)
        self.conferidor = Conferidor(self.pasta, rodar=rodar_conferir) if conferir else None
        self.exportador = Exportador(self.pasta, rodar=rodar_exportar)
        self.desenhista = DesenhistaDoGosto(self.pasta, rodar=rodar_gosto)
        self._fontes = []   # caminhos dos arquivos de fonte que /fontes/<n>/<nome> serve (refeita a cada projeto)
        self._linha = None
        # uma foto entra por vez (o nome livre é escolhido e gravado sem outra no meio) e um recorte por vez
        # (o modelo pesa na memória)
        self._importando = threading.Lock()
        self._recortando = threading.Lock()
        self._quadros = threading.Lock()   # um quadro de vídeo tirado por vez
        self._videos = {}                  # arquivo -> ((mtime, tamanho), info) dos vídeos já lidos
        self._lendo = set()                # vídeos com a leitura do info em andamento
        self._lendo_trava = threading.Lock()
        self.http = _Http(("127.0.0.1", porta), self._atendente())
        self.porta = self.http.server_address[1]
        self.host = "127.0.0.1:%d" % self.porta
        self.url = "http://%s/" % self.host
        self.endereco = self.url + "#s=" + self.segredo

    def iniciar(self):
        self._linha = threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self._linha.start()
        if self.conferidor is not None:
            self.conferidor.iniciar()
        return self

    def parar(self):
        if self._linha is not None:
            self.http.shutdown()
            self._linha.join()
            self._linha = None
            if self.conferidor is not None:
                self.conferidor.parar()
        self.exportador.parar()
        self.desenhista.parar()
        self.http.server_close()

    # ------------------------------------------------------------ o que a API devolve

    def _url_da_fonte(self, tabela):
        def url_de(caminho):
            if caminho not in tabela:
                tabela.append(caminho)
            return "/fontes/%d/%s" % (tabela.index(caminho), quote(os.path.basename(caminho), safe=""))
        return url_de

    def dados_do_projeto(self):
        """O que `GET /api/projeto` devolve. A versão é a dos mesmos bytes que foram lidos."""
        for _ in range(5):
            antes = projeto.versao(self.pasta)
            dados = projeto.ler(self.pasta)
            if projeto.versao(self.pasta) == antes:
                break
        m = marca.conferir_do_projeto(dados["marca"])
        dados["marca"] = m
        tabela = []
        css = fontes.css(m, url_de=self._url_da_fonte(tabela))
        self._fontes = tabela
        return {"projeto": dados, "versao": antes, "css_fontes": css, "fontes": _faixas_das_vozes(m),
                "falta_fonte": fontes.faltando(m), "guias": conferir.guias(dados), "videos": self.videos(dados),
                "tem_ffmpeg": bool(video.ffmpeg()), "gosto": self._gosto_do_projeto(dados),
                "gosto_carimbo": self._carimbo_do_gosto(), "rotulos_caminhos": caminhos.ROTULOS}

    def _gosto_do_projeto(self, dados=None):
        try:
            return gosto.do_projeto(self.pasta, dados)
        except ErroProjeto:   # a gaveta do gosto com problema não impede a tela de abrir
            return {}

    def _carimbo_do_gosto(self):
        try:
            return gosto.carimbo()
        except (ErroProjeto, OSError):
            return ""

    # ------------------------------------------------------------ três caminhos e gosto

    def escolher_caminho(self, nome, base):
        """(status, resposta) do `POST /api/caminho`: o mesmo do `cm caminhos escolher`, se o projeto ainda está na
        `base` (a versão que a tela mostrou)."""
        if not isinstance(nome, str) or not isinstance(base, str):
            return 400, {"erro": "invalido", "msg": 'o pedido precisa de "nome" (o caminho) e "base" (a versão)'}
        try:
            caminhos.escolher(self.pasta, nome, base=base)
            dados = self._com_marca(projeto.ler(self.pasta))
            v = projeto.versao(self.pasta)
        except projeto.ErroConflito as e:
            try:
                atual = self._com_marca(e.dados)
            except ErroMarca as em:
                return 500, {"erro": "projeto", "msg": str(em)}
            return 409, {"erro": "conflito", "msg": "o projeto mudou enquanto a tela escolhia: olhe de novo",
                         "projeto": atual, "versao": e.versao, "guias": conferir.guias(atual)}
        except ErroMarca as e:
            return 500, {"erro": "projeto", "msg": str(e)}
        except ErroProjeto as e:
            return 400, {"erro": "invalido", "msg": str(e)}
        if self.conferidor is not None:
            self.conferidor.pedir()
        return 200, {"versao": v, "projeto": dados, "guias": conferir.guias(dados)}

    def marcar_gosto(self, card, voto, nota):
        """(status, resposta) do `POST /api/gosto`: grava (ou tira, com voto null) o gostei / não gostei do card e
        pede o PNG dele em segundo plano. A resposta traz as marcações do projeto inteiro."""
        if not isinstance(card, str) or not card or voto not in gosto.VOTOS + (None,) \
                or not isinstance(nota, (str, type(None))):
            return 400, {"erro": "invalido", "msg": 'o pedido precisa de "card", "voto" ("gostei", "nao" ou null) '
                                                    'e, se quiser, "nota" (texto)'}
        try:
            if voto is None:
                gosto.desmarcar(self.pasta, card)
            else:
                gosto.marcar(self.pasta, card, voto, nota or "", imagem=False)
                self.desenhista.pedir(card)
        except ErroProjeto as e:
            return 400, {"erro": "invalido", "msg": str(e)}
        except (ValueError, TypeError):   # um card que nem número nem id é: o pedido está errado, não o servidor
            return 400, {"erro": "invalido", "msg": "o card %r não existe neste projeto" % card}
        return 200, {"gosto": self._gosto_do_projeto()}

    def videos(self, dados):
        """{arquivo: {l, a, duracao, som} | "lendo" | None} dos vídeos que os cards usam. O GET não espera o ffmpeg:
        o que ainda não foi lido (ou mudou) vai pra uma leitura em segundo plano e sai "lendo" até ela acabar.
        None: não deu pra ler, ou falta o ffmpeg. Guardado pelo tamanho e pela data do arquivo."""
        saida, faltam = {}, []
        for card in dados.get("cards") or []:
            for v in video.videos_do_card(card):
                arquivo = v.get("arquivo")
                if not isinstance(arquivo, str) or arquivo in saida:
                    continue
                caminho = os.path.join(self.pasta, *arquivo.split("/"))
                try:
                    st = os.stat(caminho)
                except OSError:
                    saida[arquivo] = None
                    continue
                guardado = self._videos.get(arquivo)
                if guardado is not None and guardado[0] == (st.st_mtime_ns, st.st_size):
                    saida[arquivo] = guardado[1]
                else:
                    saida[arquivo] = "lendo"
                    faltam.append(arquivo)
        if faltam:
            self._ler_videos(faltam)
        return saida

    def _ler_videos(self, arquivos):
        """Lê o info dos vídeos numa thread (uma leitura por vez; pedido repetido no meio não abre outra)."""
        with self._lendo_trava:
            novos = [a for a in arquivos if a not in self._lendo]
            self._lendo.update(novos)
        if not novos:
            return

        def ler():
            try:
                for a in novos:
                    with self._quadros:
                        self._info_agora(a)
            finally:
                with self._lendo_trava:
                    self._lendo.difference_update(novos)
        threading.Thread(target=ler, daemon=True).start()

    def _com_marca(self, dados):
        dados["marca"] = marca.conferir_do_projeto(dados["marca"])
        return dados

    def gravar_cards(self, cards, base):
        """(status, resposta) do `PUT /api/projeto`: grava os cards se o arquivo ainda está na `base`.
        Só os cards: marca, conceito e nome do projeto a tela nunca muda."""
        try:
            dados, v = projeto.gravar_cards_se(self.pasta, cards, base)
            if self.conferidor is not None:
                self.conferidor.pedir()
            dados = self._com_marca(dados)
            # o card que mudou na tela não mostra mais a marcação de antes
            return 200, {"versao": v, "projeto": dados, "guias": conferir.guias(dados),
                         "gosto": self._gosto_do_projeto(dados)}
        except RecursionError:
            # aninhado fundo demais pra copiar ou gravar: nada foi gravado (a gravação é por troca)
            return 400, {"erro": "invalido", "msg": "a tela mandou uma mudança que o projeto não aceita",
                         "campos": ["cards: aninhamento fundo demais"]}
        except projeto.ErroConflito as e:
            try:
                atual = self._com_marca(e.dados)
            except ErroMarca as em:
                return 500, {"erro": "projeto", "msg": str(em)}
            return 409, {"erro": "conflito", "msg": "o projeto mudou enquanto a tela gravava",
                         "projeto": atual, "versao": e.versao, "guias": conferir.guias(atual)}
        except ErroMarca as e:
            return 500, {"erro": "projeto", "msg": str(e)}
        except ErroProjeto as e:
            if getattr(e, "campos", None):
                return 400, {"erro": "invalido", "msg": "a tela mandou uma mudança que o projeto não aceita",
                             "campos": e.campos}
            # arquivo que falta ou sai do projeto (e.arquivos), ou o projeto.json quebrado ou sumido
            return 400, {"erro": "arquivo", "msg": str(e)}

    def dados_da_versao(self):
        try:
            v = projeto.versao(self.pasta)
        except ErroProjeto:
            v = None
        c = self.dados_do_conferir()
        t = self.exportador.tarefa()
        return {"versao": v, "conferir": {"versao": c["versao"], "rodando": c["rodando"]},
                "tarefa": {"id": t["id"], "estado": t["estado"]} if t else None,
                "gosto": self._carimbo_do_gosto()}

    # ------------------------------------------------------------ exportar e mostrar

    def exportar(self, formato):
        """(status, resposta) do `POST /api/exportar`."""
        if formato not in FORMATOS:
            return 400, {"erro": "invalido", "msg": 'o formato é "png" ou "canva"'}
        tarefa = self.exportador.comecar(formato)
        if tarefa is None:
            return 409, {"erro": "ocupado", "msg": "já tem uma exportação rodando: espere ela terminar"}
        return 202, {"tarefa": tarefa}

    def dados_da_tarefa(self):
        return self.exportador.tarefa() or dict(SEM_TAREFA)

    def _pdf_do_projeto(self):
        """O último PDF pro Canva, se ele existe e está dentro do projeto; None se não."""
        pdf = self.exportador.ultimo_pdf()
        if not pdf:
            return None
        real = os.path.realpath(pdf)
        return real if dentro(real, self.pasta) and os.path.isfile(real) else None

    def mostrar(self, o_que):
        """(status, resposta) do `POST /api/mostrar`: a pasta exportados/, o PDF na pasta dele, ou o PDF no app do
        Canva. Só esses três, sempre dentro do projeto."""
        if o_que == "exportados":
            pasta = os.path.realpath(os.path.join(self.pasta, "exportados"))
            if not dentro(pasta, self.pasta) or not os.path.isdir(pasta):
                return 400, {"erro": "arquivo", "msg": "ainda não tem nada exportado"}
            return 200, {"ok": True, "aberto": bool(canva.mostrar_na_pasta(pasta))}
        if o_que in ("pdf", "canva"):
            pdf = self._pdf_do_projeto()
            if pdf is None:
                return 400, {"erro": "arquivo", "msg": "ainda não tem PDF pro Canva: exporte antes"}
            abrir = canva.mostrar_na_pasta if o_que == "pdf" else canva.abrir_no_canva
            return 200, {"ok": True, "aberto": bool(abrir(pdf))}
        return 400, {"erro": "invalido", "msg": 'o que mostrar é "exportados", "pdf" ou "canva"'}

    def dados_do_conferir(self):
        """O que `GET /api/conferir` devolve: o último conferir publicado (de que versão) e se está rodando."""
        if self.conferidor is None:
            return {"versao": None, "achados": [], "analises": {}, "rodando": False, "erro": None}
        return self.conferidor.resultado()

    def arquivo_da_fonte(self, n, nome):
        """O caminho do arquivo de fonte `n` da tabela, se o nome bate; None se não."""
        tabela = self._fontes
        if not tabela:
            try:
                self.dados_do_projeto()
            except (ErroProjeto, ErroMarca):
                return None
            tabela = self._fontes
        if not n.isdigit() or int(n) >= len(tabela):
            return None
        caminho = tabela[int(n)]
        return caminho if os.path.basename(caminho) == nome else None

    def arquivo_do_projeto(self, resto):
        """O caminho real de /p/<resto>, ou None se não é imagem do projeto que a página pode ver."""
        partes = _segmentos(resto)
        if not partes:
            return None
        if not _imagem_que_se_mostra(partes):
            return None
        caminho = os.path.realpath(os.path.join(self.pasta, *partes))
        if _QUADRO.match("/".join(partes)) and not os.path.lexists(caminho):
            caminho = self._quadro_na_hora(partes[-1])
        if caminho is None or not dentro(caminho, self.pasta) or not os.path.isfile(caminho):
            return None
        # um atalho dentro do projeto pode apontar pra outro arquivo dele (o projeto.json, uma análise):
        # as mesmas regras valem pro arquivo de verdade, não só pro nome do atalho
        if not _imagem_que_se_mostra(os.path.relpath(caminho, self.pasta).split(os.sep)):
            return None
        return caminho

    def _quadro_na_hora(self, nome):
        """Tira o quadro parado de um vídeo de fotos/ que a página pediu (`x.mp4.quadro-1500.jpg`); None se não
        é de um vídeo do projeto ou não deu (sem ffmpeg, vídeo quebrado)."""
        achado = video.do_quadro(nome)
        if achado is None:
            return None
        arquivo = "fotos/" + achado[0]
        try:
            with self._quadros:
                info = self._info_agora(arquivo)
                if not info or (info.get("duracao") is not None and achado[1] > info["duracao"] + 0.001):
                    return None    # depois do fim do vídeo não tem quadro (e o nome não vira arquivo novo)
                caminho = os.path.realpath(video.garantir_quadro(self.pasta, arquivo, achado[1]))
                video.limpar_quadros(self.pasta, arquivo, ficam=self._quadros_em_uso(arquivo) + [achado[1]])
                return caminho
        except (ErroFoto, OSError, ErroProjeto):
            return None

    def _quadros_em_uso(self, arquivo):
        """Os segundos dos quadros parados que o projeto usa pra esse vídeo (esses não são apagados)."""
        dados = projeto.ler(self.pasta)
        return [video.segundo_do_quadro(v) for c in dados["cards"] for v in video.videos_do_card(c)
                if v.get("arquivo") == arquivo]

    def _info_agora(self, arquivo):
        """O info do vídeo (lido agora se não está guardado), ou None."""
        caminho = os.path.join(self.pasta, *arquivo.split("/"))
        if not dentro(caminho, self.pasta) or not os.path.isfile(caminho):
            return None
        st = os.stat(caminho)
        marca_ = (st.st_mtime_ns, st.st_size)
        guardado = self._videos.get(arquivo)
        if guardado is None or guardado[0] != marca_:
            try:
                guardado = (marca_, video.info(caminho))
            except ErroFoto:
                guardado = (marca_, None)
            self._videos[arquivo] = guardado
        return guardado[1]

    # ------------------------------------------------------------ fotos que a página manda

    def pasta_das_fotos(self):
        """A pasta fotos/ do projeto (criada se falta). ErroFoto se ela é um atalho ou não é pasta: a foto que
        chega só entra em fotos/ de verdade, dentro do projeto."""
        pasta = os.path.join(self.pasta, "fotos")
        if os.path.islink(pasta) or (os.path.lexists(pasta) and not os.path.isdir(pasta)):
            raise ErroFoto("a pasta fotos/ do projeto é um atalho ou não é uma pasta: a tela só grava foto "
                           "numa pasta fotos/ de verdade dentro do projeto")
        os.makedirs(pasta, exist_ok=True)
        if not dentro(pasta, self.pasta):
            raise ErroFoto("a pasta fotos/ sai do projeto")
        return pasta

    def guardar_foto(self, entrada, tamanho, nome):
        """(status, resposta) do `POST /api/fotos`: lê `tamanho` bytes de `entrada`, confere pelo conteúdo que é
        foto e a importa em fotos/ com um nome que o servidor escolhe (o `nome` da página é só sugestão).
        O temporário fica numa pasta escondida dentro de fotos/ e sai sempre."""
        try:
            primeiros = entrada.read(min(tamanho, 16))
        except socket.timeout:
            return 408, {"erro": "demorou", "msg": MSG_DEMOROU}
        ext = tipo_da_imagem(primeiros)
        e_video = ext is None and video.tipo_do_video(primeiros) is not None
        if e_video:
            ext = video.tipo_do_video(primeiros)
        if ext is None:
            return 415, {"erro": "nao_e_foto", "msg": "isso não é uma foto nem um vídeo: mande um JPG, PNG, WEBP, "
                                                      "HEIC, MP4, MOV ou WEBM"}
        if not e_video and tamanho > LIMITE_FOTO:
            return 413, {"erro": "grande", "msg": "a foto passa de %d MB: reduza e mande de novo"
                         % (LIMITE_FOTO // (1024 * 1024))}
        try:
            pasta = self.pasta_das_fotos()
        except (ErroFoto, OSError) as e:
            return 400, {"erro": "arquivo", "msg": str(e)}
        temporaria = tempfile.mkdtemp(prefix=".envio-", dir=pasta)
        try:
            caminho = os.path.join(temporaria, nome_limpo(nome) + ext)
            with open(caminho, "wb") as f:
                f.write(primeiros)
                falta = tamanho - len(primeiros)
                while falta > 0:
                    bloco = entrada.read(min(falta, BLOCO_ENVIO))
                    if not bloco:
                        return 400, {"erro": "incompleto", "msg": "a foto não chegou inteira: tente de novo"}
                    f.write(bloco)
                    falta -= len(bloco)
            if not e_video and ext != ".heic" and _grande_demais(caminho):
                return 413, {"erro": "grande", "msg": "a foto tem pixels demais: reduza e mande de novo"}
            with self._importando:
                arquivo = (video.importar(caminho, self.pasta, mover=True) if e_video
                           else foto.importar(caminho, self.pasta))
        except ErroFoto as e:
            return 415, {"erro": "nao_e_foto", "msg": str(e)}
        except socket.timeout:
            return 408, {"erro": "demorou", "msg": MSG_DEMOROU}
        except OSError as e:
            return 500, {"erro": "arquivo", "msg": "não consegui gravar a foto (%s)" % (e.strerror or e)}
        finally:
            shutil.rmtree(temporaria, ignore_errors=True)
        final = os.path.join(self.pasta, arquivo)
        if not dentro(final, pasta) or not os.path.isfile(final):
            return 500, {"erro": "arquivo", "msg": "a foto não ficou em fotos/"}
        resposta = {"arquivo": arquivo}
        if e_video:
            resposta["video"] = True
            try:
                resposta["info"] = video.info(final)
            except ErroFoto:
                resposta["info"] = None
        return 200, resposta

    def foto_do_projeto(self, arquivo):
        """`arquivo` é uma foto que está em fotos/ (não atalho pra fora, não escondida)? Como no PUT."""
        if not isinstance(arquivo, str) or not re.match(r"\Afotos/[^/\\]+\Z", arquivo):
            return False
        if not projeto._arquivo_ok(arquivo) or not foto.eh_foto(os.path.basename(arquivo)):
            return False
        real = os.path.realpath(os.path.join(self.pasta, arquivo))
        return os.path.isfile(real) and os.path.dirname(real) == os.path.realpath(os.path.join(self.pasta, "fotos"))

    def recortar(self, arquivo):
        """(status, resposta) do `POST /api/recorte`: o recorte da pessoa de uma foto de fotos/."""
        if not self.foto_do_projeto(arquivo):
            return 400, {"erro": "arquivo", "msg": "não achei essa foto em fotos/ do projeto"}
        try:
            with self._recortando:
                rel = foto.recorte(self.pasta, arquivo)
        except ErroFoto as e:
            return 400, {"erro": "foto", "msg": str(e)}
        return 200, {"arquivo": arquivo, "recorte": rel, "tem_pessoa": rel is not None}

    def arquivo_do_app(self, resto):
        partes = _segmentos(resto)
        if not partes or any(p.startswith(".") for p in partes):
            return None
        if not partes[-1].lower().endswith(EXTENSOES_APP):
            return None
        caminho = os.path.realpath(os.path.join(APP, *partes))
        if not dentro(caminho, APP) or not os.path.isfile(caminho):
            return None
        return caminho

    # ------------------------------------------------------------ atendimento

    def _atendente(self):
        srv = self

        class Atende(BaseHTTPRequestHandler):
            server_version = "carrossel-maravi"
            sys_version = ""
            timeout = TEMPO_LEITURA    # vale pra leitura do pedido e do corpo; parado demais, a conexão fecha

            def log_message(self, *a):
                pass

            def _cabecalhos_fixos(self):
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")

            def _json(self, status, obj):
                corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.send_header("Cache-Control", "no-store")
                self._cabecalhos_fixos()
                self.end_headers()
                self.wfile.write(corpo)

            def _erro(self, status, codigo, msg):
                self._json(status, {"erro": codigo, "msg": msg})

            def _nao_achei(self):
                self._erro(404, "nao_achei", "isso não existe na tela")

            def _host_ok(self):
                if self.headers.get("Host") != srv.host:
                    self._erro(403, "host", "este endereço não é o da tela")
                    return False
                return True

            def _arquivo(self, caminho, extras=None, etag=False):
                st = os.stat(caminho)
                marca_ = '"%d-%d"' % (st.st_mtime_ns, st.st_size)
                if etag and self.headers.get("If-None-Match") == marca_:
                    self.send_response(304)
                    self.send_header("ETag", marca_)
                    self.send_header("Cache-Control", "no-cache")
                    self._cabecalhos_fixos()
                    self.end_headers()
                    return
                ext = os.path.splitext(caminho)[1].lower()
                faixa = self._faixa(st.st_size) if ext in video.EXTENSOES else None
                if faixa == "fora":
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % st.st_size)
                    self.send_header("Content-Length", "0")
                    self._cabecalhos_fixos()
                    self.end_headers()
                    return
                self.send_response(206 if faixa else 200)
                self.send_header("Content-Type", TIPOS.get(ext) or mimetypes.guess_type(caminho)[0]
                                 or "application/octet-stream")
                if ext in video.EXTENSOES:
                    self.send_header("Accept-Ranges", "bytes")
                if faixa:
                    self.send_header("Content-Range", "bytes %d-%d/%d" % (faixa[0], faixa[1], st.st_size))
                self.send_header("Content-Length", str(faixa[1] - faixa[0] + 1 if faixa else st.st_size))
                self.send_header("Last-Modified", email.utils.formatdate(st.st_mtime, usegmt=True))
                if etag:
                    self.send_header("ETag", marca_)
                    self.send_header("Cache-Control", "no-cache")
                else:
                    self.send_header("Cache-Control", "no-store")
                for k, v in (extras or {}).items():
                    self.send_header(k, v)
                self._cabecalhos_fixos()
                self.end_headers()
                with open(caminho, "rb") as f:
                    if not faixa:
                        shutil.copyfileobj(f, self.wfile)
                        return
                    f.seek(faixa[0])
                    falta = faixa[1] - faixa[0] + 1
                    while falta > 0:
                        bloco = f.read(min(falta, BLOCO_ENVIO))
                        if not bloco:
                            break
                        self.wfile.write(bloco)
                        falta -= len(bloco)

            def _faixa(self, tamanho):
                """(primeiro, último) byte do cabeçalho Range (o vídeo da tela pede pedaços), None sem Range ou
                com um que não se entende (vai o arquivo inteiro), "fora" se a faixa não cabe no arquivo."""
                m = _FAIXA.match((self.headers.get("Range") or "").strip())
                if not m or (not m.group(1) and not m.group(2)):
                    return None
                if not m.group(1):
                    n = int(m.group(2))
                    return (max(0, tamanho - n), tamanho - 1) if n > 0 and tamanho else "fora"
                ini = int(m.group(1))
                fim_ = min(int(m.group(2)), tamanho - 1) if m.group(2) else tamanho - 1
                return (ini, fim_) if ini <= fim_ else "fora"

            def do_GET(self):
                if not self._host_ok():
                    return
                rota = urlsplit(self.path).path
                if rota == "/":
                    self._arquivo(PAGINA, {"Content-Security-Policy": CSP, "X-Frame-Options": "DENY"})
                elif rota == "/api/projeto":
                    try:
                        self._json(200, srv.dados_do_projeto())
                    except (ErroProjeto, ErroMarca) as e:
                        self._erro(500, "projeto", str(e))
                elif rota == "/api/versao":
                    self._json(200, srv.dados_da_versao())
                elif rota == "/api/conferir":
                    self._json(200, srv.dados_do_conferir())
                elif rota == "/api/gosto":
                    self._json(200, {"gosto": srv._gosto_do_projeto()})
                elif rota == "/api/tarefa":
                    self._json(200, srv.dados_da_tarefa())
                elif rota.startswith("/app/"):
                    caminho = srv.arquivo_do_app(rota[len("/app/"):])
                    if caminho is None:
                        return self._nao_achei()
                    extras = {"Content-Security-Policy": CSP_SVG} if caminho.lower().endswith(".svg") else None
                    self._arquivo(caminho, extras)
                elif rota.startswith("/p/"):
                    caminho = srv.arquivo_do_projeto(rota[len("/p/"):])
                    if caminho is None:
                        return self._nao_achei()
                    extras = {"Content-Security-Policy": CSP_SVG} if caminho.lower().endswith(".svg") else None
                    self._arquivo(caminho, extras, etag=True)
                elif rota.startswith("/fontes/"):
                    partes = _segmentos(rota[len("/fontes/"):])
                    caminho = srv.arquivo_da_fonte(*partes) if partes and len(partes) == 2 else None
                    if caminho is None or not os.path.isfile(caminho):
                        return self._nao_achei()
                    self._arquivo(caminho, etag=True)
                else:
                    self._nao_achei()

            def _sem_metodo(self):
                if not self._host_ok():
                    return
                self._erro(405, "metodo", "a tela não aceita esse pedido")

            do_DELETE = do_PATCH = do_OPTIONS = do_HEAD = _sem_metodo

            # ------------------------------------------------ escrita

            def _recusar(self, status, codigo, msg):
                """Erro de um pedido cujo corpo não foi lido: a conexão fecha (o resto do corpo não serve)."""
                self.close_connection = True
                self._erro(status, codigo, msg)

            def _escrita_ok(self):
                """Host, segredo e origem de toda escrita (PUT e POST)."""
                if not self._host_ok():
                    self.close_connection = True
                    return False
                dado = self.headers.get(CABECALHO_SEGREDO) or ""
                if not hmac.compare_digest(dado.encode("utf-8"), srv.segredo.encode("utf-8")):
                    self._recusar(403, "segredo", "esse pedido não veio da tela")
                    return False
                origem = self.headers.get("Origin")
                if origem is not None and origem != "http://" + srv.host:
                    self._recusar(403, "origem", "esse pedido não veio da tela")
                    return False
                return True

            def _tamanho(self):
                """O Content-Length (número), ou None (e o 411 já respondido)."""
                tamanho = self.headers.get("Content-Length")
                if tamanho is None or not tamanho.isdigit():
                    self._recusar(411, "tamanho", "o pedido veio sem dizer o tamanho")
                    return None
                return int(tamanho)

            def _corpo_json(self):
                """O corpo JSON do pedido, ou None (e o erro já respondido)."""
                tamanho = self._tamanho()
                if tamanho is None:
                    return None
                tipo = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if tipo != "application/json":
                    self._recusar(415, "tipo", "a tela só manda JSON aqui")
                    return None
                if tamanho > LIMITE_JSON:
                    self._recusar(413, "grande", "o pedido é grande demais")
                    return None
                try:
                    bruto = self.rfile.read(tamanho)
                except socket.timeout:
                    self.close_connection = True
                    self._erro(408, "demorou", MSG_DEMOROU)
                    return None
                try:
                    return json.loads(bruto.decode("utf-8"), parse_constant=_sem_constante)
                except (ValueError, RecursionError):
                    # inclui NaN e Infinity (o JSON de verdade não tem) e lista aninhada funda demais
                    self._erro(400, "invalido", "o pedido não é um JSON que dê pra ler")
                    return None

            def do_PUT(self):
                if not self._escrita_ok():
                    return
                if urlsplit(self.path).path != "/api/projeto":
                    return self._recusar(404, "nao_achei", "isso não existe na tela")
                corpo = self._corpo_json()
                if corpo is None:
                    return
                if not isinstance(corpo, dict) or not isinstance(corpo.get("cards"), list) \
                        or not isinstance(corpo.get("base"), str):
                    return self._erro(400, "invalido", 'o pedido precisa de "cards" (lista) e "base" (a versão)')
                self._json(*srv.gravar_cards(corpo["cards"], corpo["base"]))

            def do_POST(self):
                if not self._escrita_ok():
                    return
                partes = urlsplit(self.path)
                if partes.path == "/api/fotos":
                    return self._receber_foto(parse_qs(partes.query).get("nome", [""])[0])
                if partes.path == "/api/recorte":
                    corpo = self._corpo_json()
                    if corpo is None:
                        return
                    if not isinstance(corpo, dict):
                        return self._erro(400, "invalido", 'o pedido precisa de "arquivo"')
                    return self._json(*srv.recortar(corpo.get("arquivo")))
                if partes.path in ("/api/caminho", "/api/gosto"):
                    corpo = self._corpo_json()
                    if corpo is None:
                        return
                    if not isinstance(corpo, dict):
                        return self._erro(400, "invalido", "o pedido precisa ser um objeto JSON")
                    if partes.path == "/api/caminho":
                        return self._json(*srv.escolher_caminho(corpo.get("nome"), corpo.get("base")))
                    return self._json(*srv.marcar_gosto(corpo.get("card"), corpo.get("voto"), corpo.get("nota")))
                if partes.path in ("/api/exportar", "/api/mostrar"):
                    corpo = self._corpo_json()
                    if corpo is None:
                        return
                    if not isinstance(corpo, dict):
                        return self._erro(400, "invalido", "o pedido precisa ser um objeto JSON")
                    if partes.path == "/api/exportar":
                        return self._json(*srv.exportar(corpo.get("formato")))
                    return self._json(*srv.mostrar(corpo.get("o_que")))
                self._recusar(404, "nao_achei", "isso não existe na tela")

            def _receber_foto(self, nome):
                """Os bytes de uma foto: tamanho conferido antes de ler, tipo pelo conteúdo, nome do servidor."""
                tamanho = self._tamanho()
                if tamanho is None:
                    return
                tipo = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if tipo != "application/octet-stream":
                    return self._recusar(415, "tipo", "a foto vem como application/octet-stream")
                if tamanho > LIMITE_VIDEO:
                    return self._recusar(413, "grande", "o arquivo passa de %d MB: reduza e mande de novo"
                                         % (LIMITE_VIDEO // (1024 * 1024)))
                if tamanho == 0:
                    return self._recusar(415, "nao_e_foto", "o arquivo veio vazio")
                status, resposta = srv.guardar_foto(self.rfile, tamanho, nome)
                if status != 200:
                    self.close_connection = True   # o resto do corpo pode não ter sido lido
                self._json(status, resposta)

        return Atende


# ---------------------------------------------------------------- linha de comando

def abrir_no_navegador(alvo):
    """Abre `alvo` (um arquivo ou um endereço) num navegador de verdade: no Mac, o primeiro destes que existir;
    no Windows, o arquivo com o programa padrão dele (o navegador padrão, pra um .html); senão o padrão do
    sistema."""
    if sistema.mac():
        for app in NAVEGADORES_MAC:
            try:
                r = subprocess.run(["open", "-a", app, alvo], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                break
            if r.returncode == 0:
                return True
    if os.path.isfile(alvo):
        if sistema.windows() and sistema.abrir_com_o_padrao(alvo):
            return True
        alvo = Path(os.path.abspath(alvo)).as_uri()
    return webbrowser.open(alvo)


def pagina_de_entrada(endereco):
    """(caminho, pasta) de um HTML que leva o navegador ao `endereco` (com o segredo), numa pasta temporária só
    da pessoa (0700) e com permissão 0600. É ele que se abre, não o endereço: assim o segredo nunca vai na linha
    de comando do `open` nem na do navegador, que outros usuários da máquina veem no `ps`."""
    pasta = tempfile.mkdtemp(prefix="carrossel-maravi-")    # já nasce 0700
    caminho = os.path.join(pasta, "abrir-tela.html")
    conteudo = ('<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
                '<meta http-equiv="refresh" content="0;url=%s"><title>carrossel maravi</title>'
                '<script>location.replace(%s)</script>' % (html.escape(endereco, quote=True), json.dumps(endereco)))
    fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(conteudo)
    return caminho, pasta


ARQUIVO_TELA = ".tela.json"    # na pasta do projeto, enquanto a tela está aberta: {"porta", "segredo", "pid"}


def _vivo(pid):
    """O processo `pid` ainda existe? Fora do Unix não dá pra perguntar sem risco (lá o `kill` mata): diz que sim
    e quem decide é a porta responder."""
    if os.name != "posix":
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _responde(porta):
    """A tela responde naquela porta (GET /api/versao com o Host dela)?"""
    import http.client
    con = http.client.HTTPConnection("127.0.0.1", porta, timeout=2)
    try:
        con.request("GET", "/api/versao", headers={"Host": "127.0.0.1:%d" % porta})
        r = con.getresponse()
        dados = json.loads(r.read().decode("utf-8"))
        return r.status == 200 and isinstance(dados, dict) and "versao" in dados
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        con.close()


def tela_aberta(pasta_prj):
    """O endereço (com o segredo) da tela que já está aberta pra esse projeto, ou None. Vale só se o `.tela.json`
    se lê, o processo dele está vivo e a porta responde como a tela; senão o arquivo é ignorado (e trocado)."""
    try:
        with open(os.path.join(pasta_prj, ARQUIVO_TELA), encoding="utf-8") as f:
            dados = json.load(f)
        porta, segredo, pid = dados["porta"], dados["segredo"], dados["pid"]
    except (OSError, ValueError, TypeError, KeyError):
        return None
    if not (isinstance(porta, int) and 0 < porta < 65536 and isinstance(pid, int) and pid > 0
            and isinstance(segredo, str) and re.match(r"\A[A-Za-z0-9_-]+\Z", segredo)):
        return None
    if not _vivo(pid) or not _responde(porta):
        return None
    return "http://127.0.0.1:%d/#s=%s" % (porta, segredo)


def _gravar_tela_json(srv):
    """Grava o `.tela.json` da tela que acabou de subir: só a dona lê (0600) e entra por troca."""
    fd, tmp = tempfile.mkstemp(prefix=".tela-", suffix=".json", dir=srv.pasta)   # o mkstemp já cria 0600
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"porta": srv.porta, "segredo": srv.segredo, "pid": os.getpid()}, f)
        trocar(tmp, os.path.join(srv.pasta, ARQUIVO_TELA))
    except BaseException:
        if os.path.lexists(tmp):
            os.remove(tmp)
        raise


def _apagar_tela_json(srv):
    """Tira o `.tela.json`, se ele ainda é o desta tela (outra pode ter subido no lugar)."""
    caminho = os.path.join(srv.pasta, ARQUIVO_TELA)
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        if dados.get("pid") == os.getpid() and dados.get("porta") == srv.porta:
            os.remove(caminho)
    except (OSError, ValueError, AttributeError):
        pass


def _esperar():
    """Fica parado até Ctrl+C. Acorda de meio em meio segundo: no Windows uma espera sem prazo não deixa o
    Ctrl+C nem o Ctrl+Break chegarem."""
    parado = threading.Event()
    while not parado.wait(0.5):
        pass


def _sigterm_vira_ctrl_c(*_):
    raise KeyboardInterrupt


def servir(pasta_prj, porta=0, abrir=True):
    """Liga a tela do projeto e fica rodando até Ctrl+C (ou SIGTERM, ou Ctrl+Break no Windows, que fecham do
    mesmo jeito: a pasta da página de entrada, que tem o segredo, sai sempre).

    Se a tela desse projeto já está aberta (o `.tela.json` dela, de um processo vivo que responde), só repete o
    endereço e volta, sem subir outra."""
    endereco = tela_aberta(os.path.realpath(pasta_prj))
    if endereco:
        print("tela aberta em %s" % endereco)
        print("a tela deste projeto já estava aberta: é a mesma, não subi outra", flush=True)
        return
    srv = Servidor(pasta_prj, porta=porta).iniciar()
    antes = {}
    if threading.current_thread() is threading.main_thread():
        # o SIGBREAK é o Ctrl+Break do Windows (lá o SIGTERM mata na hora, sem passar por aqui)
        for nome in ("SIGTERM", "SIGBREAK"):
            if hasattr(signal, nome):
                antes[nome] = signal.signal(getattr(signal, nome), _sigterm_vira_ctrl_c)
    entrada = None
    try:
        _gravar_tela_json(srv)
    except OSError:
        pass   # sem o arquivo a tela funciona; só o `cm servir` de novo não a reaproveita
    print("tela aberta em %s" % srv.endereco)
    print("deixe este comando rodando; Ctrl+C fecha a tela", flush=True)
    try:
        if abrir:
            caminho, entrada = pagina_de_entrada(srv.endereco)
            abrir_no_navegador(caminho)
        _esperar()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            _apagar_tela_json(srv)
            srv.parar()
        finally:
            if entrada:
                shutil.rmtree(entrada, ignore_errors=True)
            for nome, tratador in antes.items():
                signal.signal(getattr(signal, nome), tratador)
