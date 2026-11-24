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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true", help="instala também o pytest")
    a = ap.parse_args()

    if sys.version_info < (3, 9):
        falhar("precisa de Python 3.9 ou mais novo", 1)

    pasta_venv = os.path.join(dados(), "venv")
    py = python_do_venv(pasta_venv)
    if not os.path.exists(py):
        print("criando o ambiente Python em " + pasta_venv, file=sys.stderr)
        venv.create(pasta_venv, with_pip=True)

    imports = IMPORTS + (", pytest" if a.dev else "")
    teste = subprocess.run([py, "-c", "import " + imports], capture_output=True)
    if teste.returncode != 0:
        print("instalando as bibliotecas do motor (uns 2 minutos na primeira vez)", file=sys.stderr)
        subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", "pip"], check=False)
        r = subprocess.run([py, "-m", "pip", "install", "-q"] + PACOTES + (PACOTES_DEV if a.dev else []))
        if r.returncode != 0:
            falhar("a instalação das bibliotecas falhou", 3)

    marca_nav = os.path.join(dados(), "navegador-ok")
    if not os.environ.get("CARROSSEL_MARAVI_CHROMIUM") and not os.path.exists(marca_nav):
        print("baixando o navegador invisível que desenha os cards (cerca de 100 MB, só na primeira vez)", file=sys.stderr)
        r = subprocess.run([py, "-m", "playwright", "install", "chromium", "--only-shell"])
        if r.returncode != 0:
            r = subprocess.run([py, "-m", "playwright", "install", "chromium"])
        if r.returncode != 0:
            falhar("não consegui baixar o navegador invisível (playwright install chromium)", 4)
        open(marca_nav, "w").close()

    print(json.dumps({"ok": True, "python": py}, ensure_ascii=False))


if __name__ == "__main__":
    main()
