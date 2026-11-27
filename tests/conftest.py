import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar"))


def pytest_configure(config):
    config.addinivalue_line("markers", "navegador: teste que abre o Chromium (Playwright)")
    config.addinivalue_line("markers", "modelo: teste que usa o modelo de recorte (onnxruntime)")


_symlink = os.symlink


def _symlink_ou_pula(origem, destino, target_is_directory=False, **kw):
    """No Windows, o atalho pra uma pasta precisa dizer que é pasta; e criar atalho pede o modo de
    desenvolvedor ou administrador: sem a permissão, o teste que depende dele é pulado (a proteção do motor
    contra atalhos continua no código)."""
    if not target_is_directory:
        target_is_directory = os.path.isdir(origem)
    try:
        _symlink(origem, destino, target_is_directory, **kw)
    except OSError as e:
        if getattr(e, "winerror", None) == 1314:   # ERROR_PRIVILEGE_NOT_HELD
            pytest.skip("criar atalho no Windows pede o modo de desenvolvedor ou administrador")
        raise


@pytest.fixture(autouse=True)
def _atalhos_no_windows(monkeypatch):
    if os.name == "nt":
        monkeypatch.setattr(os, "symlink", _symlink_ou_pula)


@pytest.fixture
def dados(tmp_path, monkeypatch):
    """Pasta de dados temporária; o motor nunca escreve na pasta real do usuário."""
    monkeypatch.setenv("CARROSSEL_MARAVI_DADOS", str(tmp_path))
    return str(tmp_path)


class _Servidor:
    """Servidor de mentira em 127.0.0.1: `rotas[caminho] = (status, cabeçalhos, corpo)`; `pedidos` guarda
    {"caminho", "cabecalhos"} de cada pedido. Cabeçalho com valor None não é mandado (corpo sem
    Content-Length vai até a conexão fechar)."""

    def __init__(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        self.rotas, self.pedidos = {}, []
        servidor = self

        class Atende(BaseHTTPRequestHandler):
            def do_GET(self):
                servidor.pedidos.append({"caminho": self.path, "cabecalhos": dict(self.headers)})
                status, cabecalhos, corpo = servidor.rotas.get(self.path, (404, {}, b"nao achei"))
                try:
                    self.send_response(status)
                    cabecalhos = dict(cabecalhos)
                    cabecalhos.setdefault("Content-Length", str(len(corpo)))
                    for k, v in cabecalhos.items():
                        if v is not None:
                            self.send_header(k, v)
                    self.end_headers()
                    self.wfile.write(corpo)
                except (BrokenPipeError, ConnectionResetError):
                    pass   # o cliente parou de ler no limite: é o esperado

            def log_message(self, *a):
                pass

        class Quieto(ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *a):
                pass

        self.http = Quieto(("127.0.0.1", 0), Atende)

    def url(self, caminho):
        return "http://127.0.0.1:%d%s" % (self.http.server_address[1], caminho)

    def caminhos(self):
        return [p["caminho"] for p in self.pedidos]


@pytest.fixture(scope="module")
def navegador():
    """Um Chromium sem janela (Playwright) por arquivo de teste."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        yield nav
        nav.close()


class _Tela:
    """A tela aberta num projeto de teste: `.pagina` (Playwright), `.pasta`, `.srv` e `.cards()` (do disco)."""

    def __init__(self, pagina, pasta, srv):
        self.pagina, self.pasta, self.srv = pagina, pasta, srv

    def cards(self):
        from motor import projeto
        return projeto.ler(self.pasta)["cards"]


def _tela_css_sem_a_alte_haas(route):
    """A tela sempre como num computador sem a Alte Haas Grotesk (a fonte de título da tela, que só existe
    se estiver instalada): o tela.css pede um nome que não existe. Assim o teste é o mesmo em toda máquina."""
    resposta = route.fetch()
    route.fulfill(response=resposta, body=resposta.text().replace("Alte Haas Grotesk", "Fonte Que Nao Existe"))


@pytest.fixture
def tela(navegador, tmp_path, dados):
    """tela(cards, marca=None, conferir=False): grava o projeto em tmp_path (com fotos chapadas pras que
    faltam), liga o servidor da tela e abre a página, esperando o primeiro desenho.

    `antes(pagina, srv)`, se vier, roda antes de abrir o endereço (pra pôr rotas e ouvintes)."""
    from ajuda_tela import criar_fotos
    from motor import projeto
    from motor.servidor import Servidor
    abertos = []

    def abrir(cards, marca=None, conferir=False, antes=None, **opcoes):
        # `opcoes` vão pro Servidor (rodar_conferir, rodar_exportar: dublês dos subprocessos)
        pasta = os.path.join(str(tmp_path), "prj%d" % len(abertos))
        os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
        criar_fotos(pasta, cards)
        projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": marca or {}, "cards": cards})
        srv = Servidor(pasta, conferir=conferir, **opcoes).iniciar()
        contexto = navegador.new_context(viewport={"width": 1280, "height": 860})
        abertos.append((srv, contexto))
        pagina = contexto.new_page()
        pagina.route("**/app/tela.css", _tela_css_sem_a_alte_haas)
        if antes is not None:
            antes(pagina, srv)
        pagina.goto(srv.endereco)
        pagina.wait_for_function("() => document.documentElement.dataset.pronto === '1'", timeout=15000)
        return _Tela(pagina, pasta, srv)

    yield abrir
    for srv, contexto in abertos:
        contexto.close()
        srv.parar()


@pytest.fixture
def servidor(monkeypatch):
    """Sobe o servidor de mentira, deixa o `rede` falar com 127.0.0.1 e zera o cache de robots.txt."""
    import threading
    from motor import rede
    s = _Servidor()
    linha = threading.Thread(target=s.http.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    linha.start()
    monkeypatch.setattr(rede, "PERMITIR_HOST_INTERNO", True)
    monkeypatch.setattr(rede, "_robots", {})
    yield s
    s.http.shutdown()
    s.http.server_close()
    linha.join()
