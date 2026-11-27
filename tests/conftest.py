import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar"))


def pytest_configure(config):
    config.addinivalue_line("markers", "navegador: teste que abre o Chromium (Playwright)")
    config.addinivalue_line("markers", "modelo: teste que usa o modelo de recorte (onnxruntime)")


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
