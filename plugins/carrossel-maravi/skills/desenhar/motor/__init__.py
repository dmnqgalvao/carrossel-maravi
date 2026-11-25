"""Motor do carrossel maravi."""

import os
import tempfile


def dados_dir():
    """Pasta de dados do plugin (respeita CARROSSEL_MARAVI_DADOS); é criada se não existir."""
    d = os.environ.get("CARROSSEL_MARAVI_DADOS") or os.path.join(os.path.expanduser("~"), ".carrossel-maravi")
    os.makedirs(d, exist_ok=True)
    return d


def dentro(caminho, pasta):
    """O caminho real (links resolvidos, sem `..`) está dentro da pasta real, ou é ela?

    É a única conferência de contenção do motor: vale pra tudo que grava, apaga ou deixa ler."""
    caminho, pasta = os.path.realpath(caminho), os.path.realpath(pasta)
    try:
        return os.path.commonpath([caminho, pasta]) == pasta
    except ValueError:  # discos diferentes no Windows
        return False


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
        os.chmod(tmp, 0o666 & ~mascara)  # o mkstemp cria só pra dona; o arquivo final segue o padrão
        os.replace(tmp, caminho)
    except BaseException:
        if os.path.lexists(tmp):
            os.remove(tmp)
        raise
