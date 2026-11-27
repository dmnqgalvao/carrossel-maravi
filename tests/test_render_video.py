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


# ---------------------------------------------------------------- MP4

def _sonda(caminho):
    """{l, a, duracao, som, codec, pix} do MP4, lidos pelo ffmpeg do plugin."""
    import re
    _, texto = video.rodar(["-i", caminho], 60)
    dados = video.ler_info(texto)
    v = re.search(r"Video: (\w+)[^,]*, (\w+)", texto)
    dados.update({"codec": v.group(1), "pix": v.group(2), "fps": re.search(r"(\d+(?:\.\d+)?) fps", texto).group(1)})
    return dados


def _quadro_do_mp4(caminho, segundo, destino):
    codigo, texto = video.rodar(["-y", "-ss", "%.3f" % segundo, "-i", caminho, "-frames:v", "1", destino], 60)
    assert codigo == 0, texto
    return Image.open(destino).convert("RGB")


def test_exportar_card_com_video_sai_mp4_e_os_outros_png(prj, tmp_path):
    cards = projeto.ler(prj)["cards"]
    cards.append({"id": "c3", "papel": "fecho", "pecas": [_texto("t1", 500, "só texto")]})
    cards[1]["pecas"][0].update({"inicio": 0.4, "fim": 1.6, "som": True})
    projeto.gravar(prj, dict(projeto.ler(prj), cards=cards))
    os.makedirs(os.path.join(prj, "exportados"))
    open(os.path.join(prj, "exportados", "02.png"), "wb").write(b"velho")     # o antigo sai
    saidas = render.exportar(prj)
    assert [os.path.basename(s) for s in saidas] == ["01.mp4", "02.mp4", "03.png"]
    assert sorted(os.listdir(os.path.join(prj, "exportados"))) == ["01.mp4", "02.mp4", "03.png"]
    capa, meio = _sonda(saidas[0]), _sonda(saidas[1])
    assert (meio["l"], meio["a"], meio["codec"], meio["pix"], meio["fps"]) == (1080, 1350, "h264", "yuv420p", "30")
    assert abs(meio["duracao"] - 1.2) < 0.1 and meio["som"] is True
    assert abs(capa["duracao"] - 1.5) < 0.1 and capa["som"] is False     # sem `som`, o MP4 sai mudo
    # o texto por cima do vídeo é o mesmo da prévia (o PNG do card, com o quadro parado)
    png = str(tmp_path / "previa")
    previa = render.png(prj, png)[1]
    q = _quadro_do_mp4(saidas[1], 0.3, str(tmp_path / "q.png"))
    with Image.open(previa) as p:
        regiao = (100, 140, 980, 260)
        assert _diferenca(p.convert("RGB").crop(regiao), q.crop(regiao)) < 3
        # e o vídeo anda: o quadro do MP4 a 0,3 s (0,7 s do vídeo) não é o quadro parado de 1 s
        caixa = (108 + 100, 400 + 100, 108 + 700, 400 + 380)
        assert _diferenca(p.convert("RGB").crop(caixa), q.crop(caixa)) > 2


def test_mp4_com_ajustes_girado_e_redondo(prj, tmp_path):
    cards = projeto.ler(prj)["cards"]
    v = cards[1]["pecas"][0]
    v.update({"rot": 8, "raio": 60, "trat": {"saturacao": 0, "escurecer": 0.4}})
    projeto.gravar(prj, dict(projeto.ler(prj), cards=cards))
    saida = render.exportar(prj)[1]
    q = _quadro_do_mp4(saida, 0.5, str(tmp_path / "q.png"))
    centro = q.crop((400, 550, 680, 750))
    # sem saturação: cinza; escurecido
    assert max(max(px) - min(px) for px in centro.getdata()) < 24
    # o canto da caixa girada e redonda fica com o fundo do card (claro), não com o vídeo
    assert min(q.getpixel((112, 404))) > 200


def test_dois_videos_o_curto_volta_ao_comeco(prj, tmp_path):
    criar_video(os.path.join(prj, "fotos", "curto.mp4"), segundos=1)
    cards = projeto.ler(prj)["cards"]
    cards[1]["pecas"].insert(1, {"id": "v2", "tipo": "video", "arquivo": "fotos/curto.mp4", "x": 108, "y": 950,
                                 "l": 300, "a": 300})
    projeto.gravar(prj, dict(projeto.ler(prj), cards=cards))
    saida = render.exportar(prj)[1]
    assert abs(_sonda(saida)["duracao"] - 2) < 0.1       # a do maior


def test_cli_exportar_png_sem_ffmpeg_pede_o_instalador(prj, monkeypatch, capsys):
    from motor import cli
    monkeypatch.setattr(video, "ffmpeg", lambda: None)
    assert cli.main(["exportar", prj, "png"]) == 2
    assert "instalador" in capsys.readouterr().err


# ---------------------------------------------------------------- Canva

def test_pdf_do_canva_leva_o_quadro_parado_e_avisa(prj):
    pytest.importorskip("fontTools", reason="o PDF do Canva precisa do fontTools (rode o instalador)")
    import pymupdf
    from motor import canva
    r = canva.gerar(prj)
    assert r["paginas"] == 2
    assert "o card 2 tem vídeo: no Canva ele chega como imagem; troque pelo vídeo exportado (02.mp4) ou suba o " \
           "vídeo no Canva" in r["avisos"]
    assert any(a.startswith("o card 1 tem vídeo") for a in r["avisos"])
    with pymupdf.open(r["pdf"]) as doc:
        caixas = [b for b in doc[1].get_image_info() if b["width"] < 1000]   # a imagem do vídeo, menor que a página
        assert caixas, "o quadro parado do vídeo não foi pro PDF como imagem"


def test_exportar_que_falha_deixa_o_anterior(prj, monkeypatch):
    from motor import mp4
    exportados = os.path.join(prj, "exportados")
    os.makedirs(exportados)
    for n in ("01.mp4", "02.mp4"):
        open(os.path.join(exportados, n), "wb").write(b"antigo " + n.encode())

    def falha(sessao, card, destino):
        raise video.ErroVideo("o ffmpeg falhou de mentira")
    monkeypatch.setattr(mp4, "montar", falha)
    with pytest.raises(render.ErroRender, match="card 1: o ffmpeg falhou de mentira"):
        render.exportar(prj)
    assert sorted(os.listdir(exportados)) == ["01.mp4", "02.mp4"]       # nada sobra da tentativa
    assert open(os.path.join(exportados, "02.mp4"), "rb").read() == b"antigo 02.mp4"
