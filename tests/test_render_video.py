"""O card com vídeo no desenho parado: a prévia e o PNG mostram o quadro parado (`quadro`, ou o começo do corte)."""

import os

import pytest
from PIL import Image

from ajuda_tela import criar_video
from motor import projeto, render, video

pytestmark = [pytest.mark.navegador, pytest.mark.skipif(not video.ffmpeg(), reason="sem ffmpeg nesta máquina")]


def _texto(id_, y, t, cor="texto_escuro"):
    return {"id": id_, "tipo": "texto", "x": 108, "y": y, "l": 864, "tam": 80, "papel": "titulo",
            "trechos": [{"t": t, "voz": "grita", "cor": cor}]}


@pytest.fixture
def prj(tmp_path, dados):
    pasta = str(tmp_path / "prj")
    criar_video(os.path.join(pasta, "fotos", "clip.mp4"), som=True)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": [
        {"id": "c1", "papel": "capa", "fundo": {"tipo": "video", "arquivo": "fotos/clip.mp4", "inicio": 0.5},
         "pecas": [_texto("t1", 160, "fundo de vídeo", "texto_claro")]},
        {"id": "c2", "papel": "meio", "pecas": [
            {"id": "v1", "tipo": "video", "arquivo": "fotos/clip.mp4", "x": 108, "y": 400, "l": 864, "a": 486,
             "quadro": 1},
            _texto("t1", 160, "vídeo com texto")]}]})
    return pasta


def _diferenca(a, b):
    return sum(abs(x - y) for pa, pb in zip(a.getdata(), b.getdata()) for x, y in zip(pa, pb)) / \
        float(a.width * a.height * 3)


def test_png_do_card_com_video_e_o_quadro_parado(prj):
    saidas = render.png(prj)
    meio = video.garantir_quadro(prj, "fotos/clip.mp4", 1)
    with Image.open(saidas[1]) as card, Image.open(meio) as q:
        # o vídeo 640 x 360 numa caixa 864 x 486: escala 1,35, sem sobra
        esperado = q.convert("RGB").resize((864, 486)).crop((200, 100, 600, 380))
        visto = card.convert("RGB").crop((108 + 200, 400 + 100, 108 + 600, 400 + 380))
        assert _diferenca(esperado, visto) < 12
    # o fundo de vídeo sem `quadro` mostra o começo do corte (0,5 s)
    comeco = video.garantir_quadro(prj, "fotos/clip.mp4", 0.5)
    assert os.path.basename(comeco) == "clip.mp4.quadro-500.jpg"
    with Image.open(saidas[0]) as card, Image.open(comeco) as q:
        # 640 x 360 cobrindo 1080 x 1350: escala 3,75, a janela fica no meio
        esperado = q.convert("RGB").resize((2400, 1350)).crop((660 + 100, 600, 660 + 900, 1300))
        visto = card.convert("RGB").crop((100, 600, 900, 1300))
        assert _diferenca(esperado, visto) < 12


def test_sem_ffmpeg_o_png_do_card_com_video_pede_o_instalador(prj, monkeypatch):
    monkeypatch.setattr(video, "ffmpeg", lambda: None)
    with pytest.raises(render.ErroRender, match="card 1: falta o ffmpeg.*instalador"):
        render.png(prj)
