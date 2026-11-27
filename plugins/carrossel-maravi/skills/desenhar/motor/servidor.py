"""A tela de ajuste: um servidor só em 127.0.0.1 que entrega a página, os arquivos do projeto e uma API JSON.

Quem desenha é o mesmo `app/card.js` da prévia e do PNG; aqui só se entrega o que a página pede, sem sair da
pasta do projeto (fotos), da pasta `app/` (a página) e da tabela de fontes da marca (as fontes).

Segurança (o protocolo inteiro está no plano da etapa 2): o `Host` de todo pedido é conferido (DNS rebinding),
a página vai com uma CSP que não deixa nada da internet entrar, e nenhuma resposta tem cabeçalho de CORS.
"""

import email.utils
import json
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlsplit

from motor import dentro, fontes, marca, projeto
from motor.marca import ErroMarca
from motor.projeto import ErroProjeto

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(SKILL, "app")
PAGINA = os.path.join(APP, "tela.html")

LIMITE_JSON = 2 * 1024 * 1024
LIMITE_FOTO = 40 * 1024 * 1024
CABECALHO_SEGREDO = "X-Maravi-Segredo"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
CSP_SVG = "default-src 'none'; style-src 'unsafe-inline'; sandbox"

EXTENSOES_APP = (".js", ".css", ".ttf", ".txt", ".svg")
EXTENSOES_PROJETO = (".jpg", ".jpeg", ".png", ".webp", ".svg")
TIPOS = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".ttf": "font/ttf",
         ".otf": "font/otf", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml",
         ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
         ".html": "text/html; charset=utf-8"}
# o único arquivo de pasta escondida que a página pode ler: o PNG do recorte de uma foto de fotos/
_RECORTE = re.compile(r"\Afotos/\.analise/[^/.][^/]*\.recorte\.png\Z", re.I)
NAVEGADORES_MAC = ("Google Chrome", "Chromium", "Brave Browser", "Microsoft Edge", "Arc")


def _segmentos(caminho):
    """Os pedaços de um caminho de URL já decodificados, ou None se algum sai do lugar
    (vazio, `.`, `..`, barra ou contrabarra escondida em %2f, byte nulo)."""
    partes = []
    for bruto in caminho.split("/"):
        parte = unquote(bruto)
        if parte in ("", ".", "..") or "/" in parte or "\\" in parte or "\x00" in parte:
            return None
        partes.append(parte)
    return partes


class _Http(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, *a):
        pass   # a página fechou a conexão no meio: nada a fazer


class Servidor:
    """O servidor da tela de um projeto, numa thread.

        srv = Servidor(pasta).iniciar()   # srv.endereco é o que se abre no navegador
        srv.parar()
    """

    def __init__(self, pasta_prj, porta=0, segredo=None, conferir=True):
        self.pasta = os.path.realpath(pasta_prj)
        self.segredo = segredo or secrets.token_urlsafe(32)
        self.conferir = conferir
        self._fontes = []   # caminhos dos arquivos de fonte que /fontes/<n>/<nome> serve (refeita a cada projeto)
        self._linha = None
        self.http = _Http(("127.0.0.1", porta), self._atendente())
        self.porta = self.http.server_address[1]
        self.host = "127.0.0.1:%d" % self.porta
        self.url = "http://%s/" % self.host
        self.endereco = self.url + "#s=" + self.segredo

    def iniciar(self):
        self._linha = threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self._linha.start()
        return self

    def parar(self):
        if self._linha is not None:
            self.http.shutdown()
            self._linha.join()
            self._linha = None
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
        return {"projeto": dados, "versao": antes, "css_fontes": css, "fontes": {},
                "falta_fonte": fontes.faltando(m), "guias": {}}

    def dados_da_versao(self):
        try:
            v = projeto.versao(self.pasta)
        except ErroProjeto:
            v = None
        return {"versao": v, "conferir": None, "tarefa": None}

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
        relativo = "/".join(partes)
        if any(p.startswith(".") for p in partes) and not _RECORTE.match(relativo):
            return None
        if not relativo.lower().endswith(EXTENSOES_PROJETO):
            return None
        caminho = os.path.realpath(os.path.join(self.pasta, *partes))
        if not dentro(caminho, self.pasta) or not os.path.isfile(caminho):
            return None
        return caminho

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
                self.send_response(200)
                self.send_header("Content-Type", TIPOS.get(ext) or mimetypes.guess_type(caminho)[0]
                                 or "application/octet-stream")
                self.send_header("Content-Length", str(st.st_size))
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
                    shutil.copyfileobj(f, self.wfile)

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

            do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_HEAD = _sem_metodo

        return Atende


# ---------------------------------------------------------------- linha de comando

def abrir_no_navegador(url):
    """Abre a tela num navegador de verdade: no Mac, o primeiro destes que existir; senão o padrão do sistema."""
    if sys.platform == "darwin":
        for app in NAVEGADORES_MAC:
            try:
                r = subprocess.run(["open", "-a", app, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                break
            if r.returncode == 0:
                return True
    return webbrowser.open(url)


def servir(pasta_prj, porta=0, abrir=True):
    """Liga a tela do projeto e fica rodando até Ctrl+C."""
    srv = Servidor(pasta_prj, porta=porta).iniciar()
    print("tela aberta em %s" % srv.endereco)
    print("deixe este comando rodando; Ctrl+C fecha a tela", flush=True)
    if abrir:
        abrir_no_navegador(srv.endereco)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        srv.parar()
