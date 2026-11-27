"""Fotos do Google Drive: só links do Drive de verdade, lista antes de baixar, só baixa foto e vídeo.

Sem rede: o lister e o downloader do Drive são dublês."""

import os

import pytest
from PIL import Image

from motor import buscar, projeto, video
from motor.foto import ErroFoto


@pytest.fixture
def prj(tmp_path, dados):
    p = str(tmp_path / "prj")
    projeto.gravar(p, {"versao": 1, "nome": "teste", "cards": []})
    return p


@pytest.fixture
def drive(monkeypatch):
    """Dublê do Drive: `pasta` é o que a listagem devolve; `baixados` guarda os ids pedidos."""
    estado = {"pasta": [], "baixados": [], "listados": []}

    def listar(url):
        estado["listados"].append(url)
        if isinstance(estado["pasta"], Exception):
            raise estado["pasta"]
        return list(estado["pasta"])

    def baixar(id_ou_url, pasta):
        estado["baixados"].append(id_ou_url)
        nome = dict(estado["pasta"]).get(id_ou_url, "arquivo.jpg") if isinstance(estado["pasta"], list) \
            else "arquivo.jpg"
        caminho = os.path.join(pasta, os.path.basename(nome))
        if video.eh_video(os.path.basename(caminho)):
            with open(caminho, "wb") as f:      # só o começo de um MP4: sem ffmpeg, o vídeo entra pelo conteúdo
                f.write(b"\x00\x00\x00\x18ftypisom" + b"\x00" * 100)
            return caminho
        Image.new("RGB", (30, 40), (200, 10, 10)).save(caminho, "PNG" if caminho.lower().endswith("png") else "JPEG")
        return caminho

    monkeypatch.setattr(video, "ffmpeg", lambda: None)
    monkeypatch.setattr(buscar, "_listar_drive", listar)
    monkeypatch.setattr(buscar, "_baixar_do_drive", baixar)
    return estado


@pytest.mark.parametrize("url", ["https://exemplo.com/?drive.google.com/folders/x",
                                 "https://drive.google.com.exemplo.com/drive/folders/x",
                                 "https://exemplo.com/drive.google.com/file/d/x",
                                 "ftp://drive.google.com/x"])
def test_so_link_do_drive_de_verdade(prj, drive, url):
    with pytest.raises(ErroFoto) as e:
        buscar.trazer(url, prj)
    assert "Google Drive" in str(e.value)
    assert drive["baixados"] == [] and drive["listados"] == []


def test_pasta_lista_antes_e_baixa_so_fotos_e_videos(prj, drive):
    drive["pasta"] = [("a", "a.jpg"), ("v", "video da festa.mp4"), ("n", "sub/nota.txt"), ("b", "sub/b.PNG"),
                      ("z", "projeto.zip")]
    r = buscar.trazer("https://drive.google.com/drive/folders/abc?usp=sharing", prj)
    assert r == ["fotos/a.jpg", "fotos/video da festa.mp4", "fotos/b.jpg"]
    assert drive["baixados"] == ["a", "v", "b"]


def test_pasta_sem_fotos(prj, drive):
    drive["pasta"] = [("z", "projeto.zip"), ("n", "nota.txt")]
    with pytest.raises(ErroFoto) as e:
        buscar.trazer("https://drive.google.com/drive/folders/abc", prj)
    assert "nenhuma foto nem vídeo" in str(e.value) and drive["baixados"] == []


def test_pasta_com_arquivos_demais_tem_mensagem_propria(monkeypatch):
    import gdown
    from gdown.exceptions import FolderContentsMaximumLimitError

    def download_folder(**k):
        raise FolderContentsMaximumLimitError("The gdrive folder with url ... has more than 50 files")
    monkeypatch.setattr(gdown, "download_folder", download_folder)
    with pytest.raises(ErroFoto) as e:
        buscar._listar_drive("https://drive.google.com/drive/folders/abc")
    assert "mais de 50 arquivos" in str(e.value) and "aberto" not in str(e.value)


def test_arquivo_solto_do_drive(prj, drive):
    r = buscar.trazer("https://drive.google.com/file/d/xyz/view?usp=sharing", prj)
    assert r == ["fotos/arquivo.jpg"] and drive["listados"] == []


def test_listar_usa_o_gdown_sem_baixar(monkeypatch):
    import gdown
    pedidos = []

    def download_folder(**k):
        pedidos.append(k)
        Item = type("Item", (), {})
        it = Item()
        it.id, it.path, it.local_path = "a1", "sub/a.jpg", "/nao/usado"
        return [it]
    monkeypatch.setattr(gdown, "download_folder", download_folder)
    assert buscar._listar_drive("https://drive.google.com/drive/folders/abc") == [("a1", "sub/a.jpg")]
    assert pedidos[0]["skip_download"] is True
