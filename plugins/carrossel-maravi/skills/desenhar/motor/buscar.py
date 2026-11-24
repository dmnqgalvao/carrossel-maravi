"""Traz fotos de um arquivo, de uma pasta ou de um link do Google Drive para o projeto."""

import os
import tempfile

from . import foto
from .foto import ErroFoto


def _baixar_drive(url, destino):
    """Baixa o arquivo ou a pasta compartilhada do Drive para `destino` (só links públicos)."""
    try:
        import gdown
    except ImportError:
        raise ErroFoto("falta o gdown: rode o instalar.py da skill de novo")
    try:
        if "/folders/" in url:
            gdown.download_folder(url=url, output=destino, quiet=True, use_cookies=False)
        else:
            gdown.download(url=url, output=destino + os.sep, quiet=True, fuzzy=True)
    except Exception as e:
        raise ErroFoto("não consegui baixar do Google Drive (%s). Confira se o link está aberto para "
                       "qualquer pessoa com o link." % e)


def _do_drive(url, pasta_prj):
    with tempfile.TemporaryDirectory() as tmp:
        _baixar_drive(url, tmp)
        achadas = sorted(os.path.join(raiz, n) for raiz, _, nomes in os.walk(tmp) for n in nomes if foto.eh_foto(n))
        if not achadas:
            raise ErroFoto("o link do Drive não trouxe nenhuma foto")
        return [foto.importar(a, pasta_prj) for a in achadas]


def trazer(origem, pasta_prj):
    """Importa um arquivo, as fotos de uma pasta (sem entrar nas subpastas) ou as de um link do Drive."""
    if origem.startswith(("http://", "https://")):
        if "drive.google.com" not in origem and "docs.google.com" not in origem:
            raise ErroFoto("só consigo baixar links do Google Drive: %s" % origem)
        return _do_drive(origem, pasta_prj)
    if os.path.isdir(origem):
        nomes = sorted(n for n in os.listdir(origem) if foto.eh_foto(n) and os.path.isfile(os.path.join(origem, n)))
        if not nomes:
            raise ErroFoto("não achei fotos (jpg, png, webp, heic) em %s" % origem)
        return [foto.importar(os.path.join(origem, n), pasta_prj) for n in nomes]
    if os.path.isfile(origem):
        return [foto.importar(origem, pasta_prj)]
    raise ErroFoto("não achei %s" % origem)
