"""Traz fotos e vídeos de um arquivo, de uma pasta ou de um link do Google Drive para o projeto."""

import os
import tempfile
from urllib.parse import urlsplit

from . import foto, video
from .foto import ErroFoto

HOSTS_DRIVE = ("drive.google.com", "docs.google.com")
MAXIMO_DA_PASTA = 50   # o gdown não lista mais que isso de uma pasta do Drive


FORMATOS = "jpg, png, webp, heic; vídeo em mp4, mov, m4v ou webm"


def _serve(nome):
    return foto.eh_foto(nome) or video.eh_video(nome)


def _importar(caminho, pasta_prj):
    """Vídeo (pelo nome ou pelo conteúdo) vai pelo `video.importar`; o resto, pelo da foto."""
    try:
        with open(caminho, "rb") as f:
            e_video = video.tipo_do_video(f.read(16)) is not None
    except OSError:
        e_video = False
    if e_video or video.eh_video(os.path.basename(caminho)):
        return video.importar(caminho, pasta_prj)
    return foto.importar(caminho, pasta_prj)


def _do_google_drive(url):
    """O link é mesmo do Google Drive (pelo endereço do site, não por um pedaço de texto)?"""
    try:
        partes = urlsplit(url)
        return partes.scheme in ("http", "https") and (partes.hostname or "").lower() in HOSTS_DRIVE
    except ValueError:
        return False


def _gdown():
    try:
        import gdown
        return gdown
    except ImportError:
        raise ErroFoto("falta o gdown: rode o instalar.py da skill de novo")


def _erro_de_download(e):
    return ErroFoto("não consegui baixar do Google Drive (%s). Confira se o link está aberto para "
                    "qualquer pessoa com o link." % e)


def _listar_drive(url):
    """[(id, caminho dentro da pasta)] dos arquivos de uma pasta compartilhada, sem baixar nada."""
    gdown = _gdown()
    from gdown.exceptions import FolderContentsMaximumLimitError
    try:
        itens = gdown.download_folder(url=url, quiet=True, use_cookies=False, skip_download=True)
    except FolderContentsMaximumLimitError:
        raise ErroFoto("a pasta do Drive tem mais de %d arquivos, o máximo que dá pra trazer de uma vez. "
                       "Separe as fotos numa pasta com até %d e mande o link dela, ou mande os arquivos."
                       % (MAXIMO_DA_PASTA, MAXIMO_DA_PASTA))
    except Exception as e:
        raise _erro_de_download(e)
    if itens is None:
        raise _erro_de_download("a pasta não abriu")
    return [(i.id, i.path) for i in itens]


def _baixar_do_drive(id_ou_url, pasta):
    """Baixa um arquivo (pelo id, ou pelo link de um arquivo) para `pasta`; devolve o caminho."""
    gdown = _gdown()
    try:
        if _do_google_drive(id_ou_url):
            caminho = gdown.download(url=id_ou_url, output=pasta + os.sep, quiet=True, fuzzy=True)
        else:
            caminho = gdown.download(id=id_ou_url, output=pasta + os.sep, quiet=True)
    except Exception as e:
        raise _erro_de_download(e)
    if not caminho:
        raise _erro_de_download("o arquivo não veio")
    return caminho


def _do_drive(url, pasta_prj):
    with tempfile.TemporaryDirectory() as tmp:
        if "/folders/" in urlsplit(url).path:
            # lista primeiro e só baixa o que é foto ou vídeo
            fotos = [(i, c) for i, c in _listar_drive(url) if _serve(os.path.basename(c))]
            if not fotos:
                raise ErroFoto("a pasta do Drive não tem nenhuma foto nem vídeo (%s)" % FORMATOS)
            baixadas = []
            for n, (id_, _) in enumerate(fotos):
                destino = os.path.join(tmp, str(n))
                os.makedirs(destino)
                baixadas.append(_baixar_do_drive(id_, destino))
        else:
            baixadas = [_baixar_do_drive(url, tmp)]
        achadas = [b for b in baixadas if _serve(os.path.basename(b))]
        if not achadas:
            raise ErroFoto("o link do Drive não trouxe nenhuma foto nem vídeo (%s)" % FORMATOS)
        return [_importar(a, pasta_prj) for a in achadas]


def trazer(origem, pasta_prj):
    """Importa um arquivo, as fotos e os vídeos de uma pasta (sem entrar nas subpastas) ou os de um link do Drive."""
    if origem.startswith(("http://", "https://")) or "://" in origem:
        if not _do_google_drive(origem):
            raise ErroFoto("só consigo baixar links do Google Drive: %s" % origem)
        return _do_drive(origem, pasta_prj)
    if os.path.isdir(origem):
        nomes = sorted(n for n in os.listdir(origem) if _serve(n) and os.path.isfile(os.path.join(origem, n)))
        if not nomes:
            raise ErroFoto("não achei fotos nem vídeos (%s) em %s" % (FORMATOS, origem))
        return [_importar(os.path.join(origem, n), pasta_prj) for n in nomes]
    if os.path.isfile(origem):
        return [_importar(origem, pasta_prj)]
    raise ErroFoto("não achei %s" % origem)
