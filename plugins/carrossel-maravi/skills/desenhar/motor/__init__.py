"""Motor do carrossel maravi."""

import os
import tempfile
import time

from motor import sistema

TEMPO_TROCA = 3.0   # s que a troca espera, no Windows, quem está lendo o arquivo largar ele


def dados_dir():
    """Pasta de dados do plugin (respeita CARROSSEL_MARAVI_DADOS); é criada se não existir."""
    d = os.environ.get("CARROSSEL_MARAVI_DADOS") or os.path.join(os.path.expanduser("~"), ".carrossel-maravi")
    os.makedirs(d, exist_ok=True)
    return d


def dentro(caminho, pasta):
    """O caminho real (links resolvidos, sem `..`) está dentro da pasta real, ou é ela?

    É a única conferência de contenção do motor: vale pra tudo que grava, apaga ou deixa ler."""
    # normcase: no Windows `C:\Fotos` e `c:\fotos` são a mesma pasta (no Mac e no Linux não muda nada)
    caminho, pasta = os.path.normcase(os.path.realpath(caminho)), os.path.normcase(os.path.realpath(pasta))
    try:
        return os.path.commonpath([caminho, pasta]) == pasta
    except ValueError:  # discos diferentes no Windows
        return False


def trocar(origem, destino):
    """`os.replace`, que no Windows falha enquanto outro processo lê o destino (a tela lendo o projeto.json
    enquanto o `cm` grava): lá tenta de novo por alguns segundos antes de desistir."""
    fim = time.monotonic() + TEMPO_TROCA
    while True:
        try:
            os.replace(origem, destino)
            return
        except PermissionError:
            if not sistema.windows() or time.monotonic() >= fim:
                raise
            time.sleep(0.05)


def ler_bytes(caminho):
    """Os bytes do arquivo. No Windows, abrir falha com PermissionError no instante em que outro processo troca
    o arquivo (o `trocar` de quem grava): lá tenta de novo por alguns segundos antes de desistir.
    Devolve (bytes, os.stat do arquivo lido)."""
    fim = time.monotonic() + TEMPO_TROCA
    while True:
        try:
            with open(caminho, "rb") as f:
                return f.read(), os.fstat(f.fileno())
        except PermissionError:
            if not sistema.windows() or time.monotonic() >= fim:
                raise
            time.sleep(0.05)


def gravar_por_troca(caminho, gravar):
    """Grava num temporário da mesma pasta e troca no lugar: um link no caminho é trocado, nunca seguido.

    `gravar(caminho_temporario)` escreve o arquivo."""
    pasta = os.path.dirname(caminho) or "."
    fd, tmp = tempfile.mkstemp(prefix=".cm-", suffix=os.path.splitext(caminho)[1], dir=pasta)
    os.close(fd)
    try:
        gravar(tmp)
        mascara = os.umask(0)
        os.umask(mascara)
        os.chmod(tmp, 0o666 & ~mascara)  # o mkstemp cria só pra dona; o arquivo final segue o padrão (no
        trocar(tmp, caminho)             # Windows o chmod só mexe no "somente leitura", que fica desligado)
    except BaseException:
        if os.path.lexists(tmp):
            os.remove(tmp)
        raise
