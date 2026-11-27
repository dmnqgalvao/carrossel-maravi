"""O servidor da tela com vídeo, sem navegador: o vídeo vai em pedaços (Range), o quadro parado sai na hora, o envio
aceita vídeo (pelo conteúdo, até o limite de vídeo) e o /api/projeto diz a duração de cada vídeo."""

import os

import pytest

from ajuda_tela import cards_de_exemplo, criar_fotos, criar_video, esperar, pedido, resposta
from motor import projeto, video
from motor.servidor import CABECALHO_SEGREDO, LIMITE_FOTO, Servidor

pytestmark = pytest.mark.skipif(not video.ffmpeg(), reason="sem ffmpeg nesta máquina")


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    criar_video(os.path.join(pasta, "fotos", "clip.mp4"), som=True)
    cards = cards_de_exemplo()
    cards[1]["pecas"].append({"id": "v1", "tipo": "video", "arquivo": "fotos/clip.mp4", "x": 100, "y": 500,
                              "l": 800, "a": 450, "quadro": 1})
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


@pytest.fixture
def srv(prj):
    s = Servidor(prj, conferir=False).iniciar()
    yield s
    s.parar()


def _enviar(srv, corpo, nome="clip.mp4", **cab):
    cabecalhos = {"Content-Type": "application/octet-stream", CABECALHO_SEGREDO: srv.segredo}
    cabecalhos.update(cab)
    return pedido(srv, "POST", "/api/fotos?nome=" + nome, corpo, cabecalhos)


def test_video_vai_inteiro_e_em_pedacos(srv, prj):
    inteiro = open(os.path.join(prj, "fotos", "clip.mp4"), "rb").read()
    status, cab, corpo = resposta(srv, "/p/fotos/clip.mp4")
    assert status == 200 and corpo == inteiro
    assert cab["content-type"] == "video/mp4" and cab["accept-ranges"] == "bytes"
    status, cab, corpo = resposta(srv, "/p/fotos/clip.mp4", {"Range": "bytes=10-99"})
    assert status == 206 and corpo == inteiro[10:100]
    assert cab["content-range"] == "bytes 10-99/%d" % len(inteiro)
    status, _, corpo = resposta(srv, "/p/fotos/clip.mp4", {"Range": "bytes=-16"})
    assert status == 206 and corpo == inteiro[-16:]
    status, _, corpo = resposta(srv, "/p/fotos/clip.mp4", {"Range": "bytes=%d-" % (len(inteiro) - 5)})
    assert status == 206 and corpo == inteiro[-5:]
    status, cab, _ = resposta(srv, "/p/fotos/clip.mp4", {"Range": "bytes=%d-" % (len(inteiro) + 5)})
    assert status == 416 and cab["content-range"] == "bytes */%d" % len(inteiro)


def test_quadro_parado_sai_na_hora(srv, prj):
    status, cab, corpo = resposta(srv, "/p/fotos/.analise/clip.mp4.quadro-1000.jpg")
    assert status == 200 and cab["content-type"] == "image/jpeg" and corpo[:3] == b"\xff\xd8\xff"
    assert os.path.isfile(os.path.join(prj, "fotos", ".analise", "clip.mp4.quadro-1000.jpg"))
    # só quadro de vídeo que existe em fotos/, e nada de outro arquivo escondido
    for rota in ("/p/fotos/.analise/nao-tem.mp4.quadro-1000.jpg", "/p/fotos/.analise/clip.mp4.json",
                 "/p/fotos/.analise/azul.jpg.quadro-1000.jpg", "/p/fotos/.analise/..%2Fclip.mp4.quadro-1.jpg"):
        assert resposta(srv, rota)[0] == 404, rota


def test_projeto_diz_a_duracao_dos_videos(srv, monkeypatch):
    import threading
    solta = threading.Event()
    info_de_verdade = video.info
    monkeypatch.setattr(video, "info", lambda c: solta.wait(10) and info_de_verdade(c))
    status, dados = pedido(srv, "GET", "/api/projeto")      # o GET não espera o ffmpeg
    assert status == 200 and dados["tem_ffmpeg"] is True and dados["videos"]["fotos/clip.mp4"] == "lendo"
    solta.set()
    dados = esperar(lambda: (lambda d: d if d["videos"]["fotos/clip.mp4"] != "lendo" else None)(
        pedido(srv, "GET", "/api/projeto")[1]), tempo=60)
    info = dados["videos"]["fotos/clip.mp4"]
    assert info["l"] == 640 and info["a"] == 360 and info["som"] is True and abs(info["duracao"] - 2) < 0.1


def test_envia_video_e_cai_em_fotos(srv, prj, tmp_path):
    bruto = open(criar_video(str(tmp_path / "novo.webm"), formato="webm"), "rb").read()
    status, dados = _enviar(srv, bruto, nome="Meu%20V%C3%ADdeo.webm")
    assert status == 200 and dados["arquivo"] == "fotos/meu-video.webm" and dados["video"] is True
    assert dados["info"]["l"] == 640
    assert open(os.path.join(prj, "fotos", "meu-video.webm"), "rb").read() == bruto
    assert not [n for n in os.listdir(os.path.join(prj, "fotos")) if n.startswith(".")
                and n != ".analise"]


def test_video_maior_que_a_foto_passa_e_maior_que_o_limite_nao(srv, prj, monkeypatch):
    from motor import servidor
    antes = sorted(os.listdir(os.path.join(prj, "fotos")))
    # foto acima do limite de foto: 413 depois de olhar só o começo
    status, dados = _enviar(srv, b"\xff\xd8\xff\xe0" + b"\x00" * 100, nome="f.jpg",
                            **{"Content-Length": str(LIMITE_FOTO + 1)})
    assert status == 413 and dados["erro"] == "grande"
    status, dados = _enviar(srv, b"\x00\x00\x00\x18ftypisom" + b"\x00" * 100,
                            **{"Content-Length": str(servidor.LIMITE_VIDEO + 1)})
    assert status == 413 and dados["erro"] == "grande"
    status, dados = _enviar(srv, b"\x00\x00\x00\x18ftypisom" + b"\x00" * 100)
    assert status == 415 and dados["erro"] == "nao_e_foto"     # começa como vídeo, mas não abre
    assert sorted(os.listdir(os.path.join(prj, "fotos"))) == antes


def test_quadro_depois_do_fim_nao_sai_e_os_velhos_saem(srv, prj):
    assert resposta(srv, "/p/fotos/.analise/clip.mp4.quadro-5000.jpg")[0] == 404     # o vídeo tem 2 s
    analise = os.path.join(prj, "fotos", ".analise")
    for ms in range(100, 1900, 200):
        assert resposta(srv, "/p/fotos/.analise/clip.mp4.quadro-%d.jpg" % ms)[0] == 200
    sobra = [n for n in os.listdir(analise) if ".quadro-" in n]
    assert len(sobra) <= video.QUADROS_GUARDADOS + 1 and "clip.mp4.quadro-1700.jpg" in sobra
    assert "clip.mp4.quadro-1000.jpg" in sobra or len(sobra) <= video.QUADROS_GUARDADOS   # o em uso não sai
