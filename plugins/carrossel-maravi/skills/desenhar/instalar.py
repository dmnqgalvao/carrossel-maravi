"""Prepara o computador pra usar o carrossel maravi.

Roda com o python3 do sistema (só biblioteca padrão). Cria um ambiente Python
isolado em ~/.carrossel-maravi/venv, instala as bibliotecas do motor e baixa o
navegador invisível que desenha os cards. No fim imprime uma linha JSON com o
caminho do Python que o Claude deve usar.

  python3 instalar.py          confere e instala o que faltar
  python3 instalar.py --dev    instala também o pytest
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import venv

PACOTES = [
    "playwright>=1.45",
    "onnxruntime>=1.17",
    "numpy",
    "pillow>=10",
    "pymupdf>=1.24",
    "gdown>=5",
]
PACOTES_DEV = ["pytest>=8"]
IMPORTS = "playwright, onnxruntime, numpy, PIL, fitz, gdown"


# Rodado com o Python do venv: imprime o caminho que prova que o navegador está instalado. O desenho
# usa o Chromium sem janela (headless shell); a pasta dele só vale com a marca INSTALLATION_COMPLETE
# que o próprio Playwright grava. Sem ela na conta, vale o executável do Chromium inteiro.
CONSULTA_NAVEGADOR = r"""
import os, subprocess, sys
r = subprocess.run([sys.executable, "-m", "playwright", "install", "--dry-run", "--only-shell", "chromium"],
                   capture_output=True, text=True)
for linha in r.stdout.splitlines():
    if "Install location:" in linha and "headless" in linha.lower():
        print(os.path.join(linha.split("Install location:", 1)[1].strip(), "INSTALLATION_COMPLETE"))
        break
else:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        print(p.chromium.executable_path)
"""


def dados():
    d = os.environ.get("CARROSSEL_MARAVI_DADOS") or os.path.join(os.path.expanduser("~"), ".carrossel-maravi")
    os.makedirs(d, exist_ok=True)
    return d


def python_do_venv(pasta):
    if platform.system() == "Windows":
        return os.path.join(pasta, "Scripts", "python.exe")
    return os.path.join(pasta, "bin", "python")


def falhar(erro, codigo):
    print(json.dumps({"ok": False, "erro": erro}, ensure_ascii=False))
    sys.exit(codigo)


def criar_venv(pasta):
    print("criando o ambiente Python em " + pasta, file=sys.stderr)
    venv.create(pasta, with_pip=True)


def bibliotecas_ok(py, dev):
    imports = IMPORTS + (", pytest" if dev else "")
    return subprocess.run([py, "-c", "import " + imports], capture_output=True).returncode == 0


def instalar_bibliotecas(py, dev):
    print("instalando as bibliotecas do motor (uns 2 minutos na primeira vez)", file=sys.stderr)
    subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", "pip"], check=False)
    r = subprocess.run([py, "-m", "pip", "install", "-q"] + PACOTES + (PACOTES_DEV if dev else []))
    return r.returncode == 0


def navegador_instalado(py):
    """Pergunta ao Playwright do venv onde o navegador deveria estar e confere se está lá."""
    try:
        r = subprocess.run([py, "-c", CONSULTA_NAVEGADOR], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return False
    caminhos = [l.strip() for l in (r.stdout or "").splitlines() if l.strip()]
    return r.returncode == 0 and bool(caminhos) and all(os.path.exists(c) for c in caminhos)


def baixar_navegador(py):
    print("baixando o navegador invisível que desenha os cards (cerca de 100 MB, só na primeira vez)", file=sys.stderr)
    r = subprocess.run([py, "-m", "playwright", "install", "chromium", "--only-shell"])
    if r.returncode != 0:
        r = subprocess.run([py, "-m", "playwright", "install", "chromium"])
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true", help="instala também o pytest")
    a = ap.parse_args()

    if sys.version_info < (3, 9):
        falhar("precisa de Python 3.9 ou mais novo", 1)

    pasta_dados = dados()
    pasta_venv = os.path.join(pasta_dados, "venv")
    py = python_do_venv(pasta_venv)
    if not os.path.exists(py):
        try:
            criar_venv(pasta_venv)
        except Exception as e:
            falhar("não consegui criar o ambiente Python em %s (%s)" % (pasta_venv, e), 2)
        if not os.path.exists(py):
            falhar("não consegui criar o ambiente Python em %s" % pasta_venv, 2)

    if not bibliotecas_ok(py, a.dev) and not instalar_bibliotecas(py, a.dev):
        falhar("a instalação das bibliotecas falhou", 3)

    # o marcador antigo não basta: o navegador pode ter sido apagado (cache limpo, Playwright atualizado)
    if not os.environ.get("CARROSSEL_MARAVI_CHROMIUM") and not navegador_instalado(py):
        if not baixar_navegador(py) or not navegador_instalado(py):
            falhar("não consegui baixar o navegador invisível (playwright install chromium)", 4)
        open(os.path.join(pasta_dados, "navegador-ok"), "w").close()

    print(json.dumps({"ok": True, "python": py}, ensure_ascii=False))


if __name__ == "__main__":
    main()
