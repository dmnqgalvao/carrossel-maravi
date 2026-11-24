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
