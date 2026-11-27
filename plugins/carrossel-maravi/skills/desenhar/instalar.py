"""Prepara o computador pra usar o carrossel maravi.

Roda com o python3 do sistema (só biblioteca padrão). Cria um ambiente Python
isolado em ~/.carrossel-maravi/venv, instala as bibliotecas do motor e baixa o
navegador invisível que desenha os cards. No fim imprime uma linha JSON com o
caminho do Python que o Claude deve usar.

  python3 instalar.py          confere e instala o que faltar
  python3 instalar.py --dev    instala também o pytest

No Windows, em vez de `python3`: `py -3` (ou `python`). Lá o caminho do Python sai com barras normais
(C:/Users/.../Scripts/python.exe), que o Git Bash, o PowerShell e o cmd entendem.
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import venv

# Teto em cada um: abaixo da próxima versão maior depois da que foi testada (uma versão maior nova
# pode mudar a interface). O certifi não tem teto: a versão dele é a data, e ele só traz os certificados.
PACOTES = [
    "playwright>=1.45,<2",
    "onnxruntime>=1.17,<2",
    "numpy<3",
    "pillow>=10,<12",
    "pymupdf>=1.24.3,<2",
    "fonttools>=4.47,<5",
    "gdown>=5,<6",
    "certifi>=2024",
    # o ffmpeg que lê o vídeo e monta o MP4 do card com vídeo (binário estático por sistema, Windows incluso)
    "imageio-ffmpeg>=0.4.9,<1",
]
PACOTES_DEV = ["pytest>=8,<9"]
IMPORTS = "playwright, onnxruntime, numpy, PIL, pymupdf, fontTools, gdown, certifi, imageio_ffmpeg"
# combinações em que a suíte inteira rodou
TESTADO = ("Python 3.9 (playwright 1.60, onnxruntime 1.19, numpy 2.0, pillow 11.3, pymupdf 1.26, fonttools 4.60, gdown 5.2) "
           "e Python 3.12 (playwright 1.65, onnxruntime 1.32, numpy 2.5, pillow 11.3, pymupdf 1.28, gdown 5.2)")

# Rodado com o Python do venv: abre o navegador invisível e fecha. É a prova de que ele funciona.
ABRIR_NAVEGADOR = r"""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    p.chromium.launch().close()
"""


def dados():
    d = os.environ.get("CARROSSEL_MARAVI_DADOS") or os.path.join(os.path.expanduser("~"), ".carrossel-maravi")
    os.makedirs(d, exist_ok=True)
    return d


def python_do_venv(pasta):
    if platform.system() == "Windows":
        return os.path.join(pasta, "Scripts", "python.exe")
    return os.path.join(pasta, "bin", "python")


def caminho_pra_comando(caminho):
    """No Windows, com barras normais: a barra invertida some quando o Git Bash lê o caminho sem aspas."""
    return caminho.replace("\\", "/") if platform.system() == "Windows" else caminho


def saida_em_utf8():
    """A linha JSON em UTF-8 também no Windows (lá a saída viria na página de código do sistema)."""
    if platform.system() != "Windows":
        return
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def falhar(erro, codigo):
    print(json.dumps({"ok": False, "erro": erro}, ensure_ascii=False))
    sys.exit(codigo)


def criar_venv(pasta):
    print("criando o ambiente Python em " + pasta, file=sys.stderr)
    # como o `python3 -m venv`: link pro Python, não cópia. A cópia quebra quando o python3 é um atalho
    # pra outra pasta (uv, Homebrew): o Python copiado não acha a biblioteca padrão dele.
    venv.create(pasta, with_pip=True, symlinks=(os.name != "nt"))


def venv_inteiro(py):
    """O Python do venv existe e tem o pip (um venv criado pela metade não tem)."""
    try:
        return subprocess.run([py, "-m", "pip", "--version"], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def bibliotecas_ok(py, dev):
    imports = IMPORTS + (", pytest" if dev else "")
    try:
        return subprocess.run([py, "-c", "import " + imports], capture_output=True, timeout=300).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def instalar_bibliotecas(py, dev):
    print("instalando as bibliotecas do motor (uns 2 minutos na primeira vez)", file=sys.stderr)
    subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", "pip"], check=False)
    r = subprocess.run([py, "-m", "pip", "install", "-q"] + PACOTES + (PACOTES_DEV if dev else []))
    return r.returncode == 0


def versao_python():
    return "%d.%d.%d" % sys.version_info[:3]


def navegador_abre(py):
    """(True, "") se o navegador do venv abre e fecha de verdade; (False, o que ele disse) se não."""
    try:
        r = subprocess.run([py, "-c", ABRIR_NAVEGADOR], capture_output=True, encoding="utf-8", errors="replace",
                           timeout=180)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    if r.returncode == 0:
        return True, ""
    return False, ((r.stderr or "") + (r.stdout or "")).strip()


def baixar_navegador(py):
    print("baixando o navegador invisível que desenha os cards (cerca de 190 MB, só na primeira vez)",
          file=sys.stderr)
    r = subprocess.run([py, "-m", "playwright", "install", "chromium", "--only-shell"])
    if r.returncode != 0:
        r = subprocess.run([py, "-m", "playwright", "install", "chromium"])
    return r.returncode == 0


def erro_do_navegador(py, motivo):
    """A frase de quando o navegador não abre nem depois de baixado."""
    texto = motivo.lower()
    if platform.system() == "Linux" and ("missing dependencies" in texto or "shared libraries" in texto
                                         or "install-deps" in texto):
        return ("o navegador invisível foi baixado, mas faltam bibliotecas do sistema pra ele abrir. "
                "Rode (pede a senha de administrador): %s -m playwright install-deps chromium" % py)
    linhas = [l for l in motivo.splitlines() if l.strip()]
    return "não consegui abrir o navegador invisível que desenha os cards (%s)" % (
        linhas[-1].strip() if linhas else "sem mensagem")


def main():
    saida_em_utf8()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true", help="instala também o pytest")
    a = ap.parse_args()

    if sys.version_info < (3, 9):
        falhar("precisa de Python 3.9 ou mais novo (este é o %s)" % versao_python(), 1)

    pasta_dados = dados()
    pasta_venv = os.path.join(pasta_dados, "venv")
    py = python_do_venv(pasta_venv)
    if not venv_inteiro(py):
        try:
            if os.path.exists(pasta_venv):
                print("o ambiente Python em %s está pela metade: refazendo" % pasta_venv, file=sys.stderr)
                shutil.rmtree(pasta_venv)
            criar_venv(pasta_venv)
        except Exception as e:
            falhar("não consegui criar o ambiente Python em %s (%s)" % (pasta_venv, e), 2)
        if not venv_inteiro(py):
            falhar("não consegui criar o ambiente Python em %s (ficou sem o pip)" % pasta_venv, 2)

    if not bibliotecas_ok(py, a.dev) and not instalar_bibliotecas(py, a.dev):
        falhar("a instalação das bibliotecas falhou no Python %s. O plugin foi testado com %s; "
               "num Python mais novo pode faltar alguma biblioteca pronta pra ele: instale o Python 3.12 "
               "e rode de novo." % (versao_python(), TESTADO), 3)

    if not os.environ.get("CARROSSEL_MARAVI_CHROMIUM"):
        ok, motivo = navegador_abre(py)
        if not ok:
            if not baixar_navegador(py):
                falhar("não consegui baixar o navegador invisível que desenha os cards: confira a internet "
                       "e rode de novo", 4)
            ok, motivo = navegador_abre(py)
            if not ok:
                falhar(erro_do_navegador(py, motivo), 4)

    print(json.dumps({"ok": True, "python": caminho_pra_comando(py)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
