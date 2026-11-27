"""Vídeo no projeto: o que é vídeo, ler a duração e o tamanho, trazer pra fotos/, os limites, o quadro parado e a
validação da peça `video` (e do fundo de vídeo)."""

import os

import pytest

from ajuda_tela import criar_video
from motor import buscar, foto, projeto, video
from motor.video import ErroVideo

tem_ffmpeg = pytest.mark.skipif(not video.ffmpeg(), reason="sem ffmpeg nesta máquina")


@pytest.fixture
def prj(tmp_path, dados):
    pasta = str(tmp_path / "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": [
        {"id": "c1", "papel": "capa", "pecas": []}]})
    return pasta


@pytest.fixture(scope="module")
def barras(tmp_path_factory):
    if not video.ffmpeg():
        pytest.skip("sem ffmpeg nesta máquina")
    pasta = tmp_path_factory.mktemp("videos")
    return {"mp4": criar_video(str(pasta / "Barras.mp4"), som=True),
            "webm": criar_video(str(pasta / "barras.webm"), formato="webm"),
            "longo": criar_video(str(pasta / "longo.mp4"), segundos=3)}


# ---------------------------------------------------------------- o que é vídeo

@pytest.mark.parametrize("primeiros, ext", [
    (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00", ".mp4"),
    (b"\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00", ".mov"),
    (b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00", ".mp4"),
    (b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81", ".webm"),
    (b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00", None),     # foto do iPhone
    (b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00", None),
    (b"<!doctype html><s", None),
])
def test_tipo_do_video_pelo_conteudo(primeiros, ext):
    assert video.tipo_do_video(primeiros) == ext


def test_ler_info_com_giro_e_sem_video():
    texto = """Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'x.mov':
  Duration: 00:01:02.50, start: 0.000000, bitrate: 1000 kb/s
  Stream #0:0[0x1](und): Video: hevc (Main) (hvc1 / 0x31637668), yuv420p(tv), 1920x1080, 30 fps
      Side data:
        displaymatrix: rotation of -90.00 degrees
  Stream #0:1[0x2](und): Audio: aac (LC) (mp4a / 0x6134706D), 44100 Hz, stereo"""
    assert video.ler_info(texto) == {"l": 1080, "a": 1920, "duracao": 62.5, "som": True}
    assert video.ler_info("Input #0, png_pipe\n  Stream #0:0: Audio: mp3") is None


def test_arquivo_do_quadro_e_volta():
    assert video.arquivo_do_quadro("fotos/x.mp4", 1.5) == "fotos/.analise/x.mp4.quadro-1500.jpg"
    assert video.arquivo_do_quadro("fotos/x.mp4", 0.0005) == "fotos/.analise/x.mp4.quadro-1.jpg"
    assert video.do_quadro("x.mp4.quadro-1500.jpg") == ("x.mp4", 1.5)
    assert video.do_quadro("x.jpg.quadro-1500.jpg") is None      # não é de vídeo
    assert video.do_quadro(".x.mp4.quadro-1.jpg") is None


# ---------------------------------------------------------------- trazer

@tem_ffmpeg
def test_importar_copia_pra_fotos_sem_sobrescrever(prj, barras):
    assert video.importar(barras["mp4"], prj) == "fotos/barras.mp4"
    assert video.importar(barras["mp4"], prj) == "fotos/barras-2.mp4"
    assert video.importar(barras["webm"], prj) == "fotos/barras.webm"
    info = video.info(os.path.join(prj, "fotos", "barras.mp4"))
    assert info["l"] == 640 and info["a"] == 360 and info["som"] is True
    assert abs(info["duracao"] - 2) < 0.1
    assert os.path.getsize(os.path.join(prj, "fotos", "barras.mp4")) == os.path.getsize(barras["mp4"])
    assert not [n for n in os.listdir(os.path.join(prj, "fotos")) if n.startswith(".cm-")]


@tem_ffmpeg
def test_video_longo_demais_e_grande_demais_recusados(prj, barras, monkeypatch):
    monkeypatch.setattr(video, "LIMITE_SEGUNDOS", 2.5)
    with pytest.raises(ErroVideo, match="3 s, mais que o limite de 2.5 s"):
        video.importar(barras["longo"], prj)
    monkeypatch.setattr(video, "LIMITE_BYTES", 1000)
    with pytest.raises(ErroVideo, match="MB, mais que o limite"):
        video.importar(barras["mp4"], prj)
    assert os.listdir(os.path.join(prj, "fotos")) == []


def test_arquivo_que_nao_e_video_recusado(prj, tmp_path):
    falso = tmp_path / "falso.mp4"
    falso.write_bytes(b"<!doctype html>" + b"x" * 100)
    with pytest.raises(ErroVideo, match="não é um vídeo"):
        video.importar(str(falso), prj)
    assert os.listdir(os.path.join(prj, "fotos")) == []


def test_sem_ffmpeg_o_video_entra_mas_o_quadro_pede_o_instalador(prj, tmp_path, monkeypatch):
    bruto = tmp_path / "clip.mp4"
    bruto.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00" + b"\x00" * 200)
    monkeypatch.setattr(video, "ffmpeg", lambda: None)
    assert video.importar(str(bruto), prj) == "fotos/clip.mp4"
    with pytest.raises(ErroVideo, match="instalador"):
        video.garantir_quadro(prj, "fotos/clip.mp4", 0)


@tem_ffmpeg
def test_trazer_pasta_com_foto_e_video(prj, barras, tmp_path):
    from PIL import Image
    origem = tmp_path / "origem"
    origem.mkdir()
    Image.new("RGB", (40, 50), (200, 0, 0)).save(str(origem / "foto.jpg"))
    with open(barras["webm"], "rb") as f:
        (origem / "clip.webm").write_bytes(f.read())
    (origem / "nota.txt").write_text("nada")
    assert sorted(buscar.trazer(str(origem), prj)) == ["fotos/clip.webm", "fotos/foto.jpg"]


# ---------------------------------------------------------------- quadro parado

@tem_ffmpeg
def test_quadro_parado_no_segundo_pedido(prj, barras):
    from PIL import Image
    arq = video.importar(barras["mp4"], prj)
    um = video.garantir_quadro(prj, arq, 0.5)
    assert um.endswith(os.path.join("fotos", ".analise", "barras.mp4.quadro-500.jpg"))
    with Image.open(um) as img:
        assert img.size == (640, 360)
    outro = video.garantir_quadro(prj, arq, 1.5)
    with Image.open(um) as a, Image.open(outro) as b:
        assert list(a.getdata()) != list(b.getdata())      # o vídeo anda: quadros diferentes
    antes = os.path.getmtime(um)
    assert video.garantir_quadro(prj, arq, 0.5) == um and os.path.getmtime(um) == antes   # guardado
    # depois do fim, vale o último quadro
    assert os.path.isfile(video.garantir_quadro(prj, arq, 99))


@tem_ffmpeg
def test_quadro_so_de_video_de_fotos(prj, barras, tmp_path):
    with pytest.raises(ErroVideo, match="não achei o vídeo"):
        video.garantir_quadro(prj, "fotos/nao-tem.mp4", 0)
    with pytest.raises(ErroVideo, match="não achei o vídeo"):
        video.garantir_quadro(prj, "../" + os.path.basename(barras["mp4"]), 0)


@tem_ffmpeg
def test_analise_do_video_no_quadro_do_meio(prj, barras, monkeypatch):
    import numpy as np
    arq = video.importar(barras["mp4"], prj)
    vistos = []

    def mascara(img):
        vistos.append(img.size)
        return np.zeros((img.height // 4, img.width // 4), np.float32)
    monkeypatch.setattr(foto, "_mascara", mascara)
    r = foto.analisar(prj, arq)
    assert vistos == [(640, 360)]
    assert r["l"] == 640 and r["a"] == 360 and r["video"] is True and r["som"] is True
    assert os.path.isfile(os.path.join(prj, video.arquivo_do_quadro(arq, 1.0)))
    assert "vídeo de 2.0 s com som" in foto.descrever("barras.mp4", r)


# ---------------------------------------------------------------- validação

def _card(pecas=None, fundo=None):
    c = {"id": "c1", "papel": "meio", "pecas": pecas or []}
    if fundo:
        c["fundo"] = fundo
    return {"versao": 1, "nome": "x", "marca": {}, "cards": [c]}


def _video(**campos):
    return dict({"id": "v1", "tipo": "video", "arquivo": "fotos/a.mp4", "x": 0, "y": 0, "l": 500, "a": 400},
                **campos)


def test_peca_video_valida_e_padroes():
    assert projeto.validar(_card([_video(inicio=1, fim=3.5, quadro=2, som=True, raio=12,
                                         enq={"x": 0.4}, trat={"saturacao": 0.5, "escurecer": 0.3})])) == []
    assert projeto.validar(_card(fundo={"tipo": "video", "arquivo": "fotos/a.webm", "fim": None})) == []
    p = projeto._preencher(_card([_video()]))["cards"][0]["pecas"][0]
    assert (p["inicio"], p["fim"], p["quadro"], p["som"], p["raio"]) == (0, None, None, False, 0)
    assert p["enq"] and p["trat"]


@pytest.mark.parametrize("campos, pedaco", [
    ({"arquivo": "fotos/a.jpg"}, "precisa ser um vídeo"),
    ({"arquivo": "../a.mp4"}, "precisa ser um vídeo"),
    ({"inicio": -1}, "inicio: precisa ser número"),
    ({"fim": "3"}, "fim: precisa ser null ou número"),
    ({"inicio": 3, "fim": 2}, "fim: precisa ser depois do inicio"),
    ({"quadro": True}, "quadro: precisa ser null ou número"),
    ({"som": "sim"}, "som: precisa ser verdadeiro ou falso"),
    ({"trat": {"saturacao": 5}}, "saturacao: precisa ser número de 0 a 2"),
])
def test_peca_video_invalida(campos, pedaco):
    erros = projeto.validar(_card([_video(**campos)]))
    assert any(pedaco in e for e in erros), erros


def test_foto_com_arquivo_de_video_recusada():
    erros = projeto.validar(_card([{"id": "f1", "tipo": "foto", "arquivo": "fotos/a.mp4", "x": 0, "y": 0, "l": 9,
                                    "a": 9}], fundo={"tipo": "foto", "arquivo": "fotos/b.mov"}))
    assert sum('use o tipo "video"' in e for e in erros) == 2


def test_arquivo_do_video_precisa_existir(prj):
    problemas = projeto.conferir_arquivos(prj, _card([_video()], fundo={"tipo": "video", "arquivo": "fotos/b.mp4"})
                                          ["cards"])
    assert any("o vídeo do card 1" in p for p in problemas)
    assert any("o vídeo de fundo do card 1" in p for p in problemas)


# ---------------------------------------------------------------- o subprocesso do ffmpeg

@tem_ffmpeg
def test_rodar_estourou_o_tempo_mata_o_ffmpeg(monkeypatch):
    import subprocess
    from motor import sistema
    abertos, mortos = [], []
    original = subprocess.Popen

    def popen(*a, **k):
        p = original(*a, **k)
        if os.path.basename(str(a[0][0])).lower() != "taskkill":    # no Windows, matar a árvore chama o taskkill
            abertos.append(p)
        return p
    matar = sistema.matar_arvore
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(sistema, "matar_arvore", lambda p: mortos.append(p) or matar(p))
    with pytest.raises(ErroVideo, match="demorou demais"):
        video.rodar(["-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30", "-f", "null", "-"], 0.5)
    assert mortos == abertos and abertos[0].poll() is not None


def test_ffmpeg_sem_janela_no_windows_e_no_grupo_de_quem_chamou(monkeypatch):
    import subprocess
    from motor import sistema
    monkeypatch.setattr(sistema, "windows", lambda: True)
    assert sistema.sem_janela() == {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}
    monkeypatch.setattr(sistema, "windows", lambda: False)
    assert sistema.sem_janela() == {}     # sem sessão própria: parar o `cm exportar` leva o ffmpeg junto


def test_o_ffmpeg_do_instalador_vem_antes_do_sistema(monkeypatch):
    imageio_ffmpeg = pytest.importorskip("imageio_ffmpeg", reason="o instalador ainda não pôs o imageio-ffmpeg")
    assert video.ffmpeg() == imageio_ffmpeg.get_ffmpeg_exe()
    import shutil
    monkeypatch.setattr(shutil, "which", lambda nome: "/nao/usa/o/do/sistema")
    assert video.ffmpeg() == imageio_ffmpeg.get_ffmpeg_exe()


# ---------------------------------------------------------------- revisão: o que o ffmpeg -i escreve não engana

FORJADO = "Duration: 00:00:01.50, start: 0 Stream #0:0: Video: h264, yuv420p, 99x99"


def test_ler_info_ignora_metadados_forjados():
    texto = """Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'x.mp4':
  Metadata:
    title           : %s
                    : Stream #0:0: Video: h264, yuv420p, 77x77
    Stream #0:9: Video: h264, 55x55 : x
  Duration: 00:01:40.00, start: 0.000000, bitrate: 100 kb/s
  Stream #0:0[0x1](und): Video: h264 (High) (avc1 / 0x31637661), yuv420p(progressive), 160x120 [SAR 1:1 DAR 4:3], 30 fps
      Metadata:
        handler_name    : rotation of 90 degrees
        displaymatrix: rotation of 90 degrees: x""" % FORJADO
    assert video.ler_info(texto) == {"l": 160, "a": 120, "duracao": 100.0, "som": False}


@tem_ffmpeg
def test_video_forjado_nao_burla_o_limite(prj, tmp_path):
    forjado = str(tmp_path / "forjado.mp4")
    codigo, texto = video.rodar(["-y", "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=5:duration=100",
                                 "-metadata", "title=" + FORJADO, "-c:v", "libx264", "-preset", "ultrafast",
                                 "-pix_fmt", "yuv420p", forjado], 300)
    assert codigo == 0, texto
    info = video.info(forjado)
    assert (info["l"], info["a"]) == (160, 120) and abs(info["duracao"] - 100) < 0.5
    with pytest.raises(ErroVideo, match="100 s, mais que o limite de 90 s"):
        video.importar(forjado, prj)


@tem_ffmpeg
def test_video_grande_demais_de_lado_recusado(prj, barras, monkeypatch):
    monkeypatch.setattr(video, "LADO_MAXIMO", 500)
    with pytest.raises(ErroVideo, match="640 × 360 px, maior que o limite de 500 px"):
        video.importar(barras["mp4"], prj)


@tem_ffmpeg
def test_limpar_quadros_deixa_os_novos_e_os_em_uso(prj, barras):
    import time
    arq = video.importar(barras["mp4"], prj)
    for s in (0.1, 0.2, 0.3, 0.4, 0.5):
        video.garantir_quadro(prj, arq, s)
        time.sleep(0.02)
    video.limpar_quadros(prj, arq, manter=2, ficam=[0.1])
    sobra = sorted(n for n in os.listdir(os.path.join(prj, "fotos", ".analise")) if ".quadro-" in n)
    assert sobra == ["barras.mp4.quadro-100.jpg", "barras.mp4.quadro-400.jpg", "barras.mp4.quadro-500.jpg"]


@tem_ffmpeg
def test_mp4_recusa_video_de_fora_do_projeto(prj, barras):
    from motor import mp4

    class Sessao:
        pasta = prj
    os.symlink(barras["mp4"], os.path.join(prj, "fotos", "atalho.mp4"))
    card = {"id": "c1", "pecas": [_video(arquivo="fotos/atalho.mp4")]}
    destino = os.path.join(prj, "exportados", "01.mp4")
    os.makedirs(os.path.dirname(destino))
    with pytest.raises(ErroVideo, match="atalho pra fora"):
        mp4.montar(Sessao(), card, destino)
    assert not os.path.exists(destino)


@pytest.mark.parametrize("campos, pedaco", [
    ({"l": 0}, "l: precisa ser maior que 0"),
    ({"a": -5}, "a: precisa ser maior que 0"),
    ({"l": 1e7, "a": 1e7}, "até 10000 px"),
    ({"enq": {"zoom": 25}}, "zoom: precisa ser número até 20"),
    ({"trat": {"desfoque": 500}}, "desfoque: precisa ser número de 0 a 200"),
])
def test_caixa_zoom_e_desfoque_com_limite(campos, pedaco):
    for base in (_video(), {"id": "f1", "tipo": "foto", "arquivo": "fotos/a.jpg", "x": 0, "y": 0, "l": 9, "a": 9}):
        erros = projeto.validar(_card([dict(base, **campos)]))
        assert any(pedaco in e for e in erros), erros


def test_linha_continua_com_altura_zero_e_zoom_abaixo_de_1_vale():
    linha = {"id": "l1", "tipo": "forma", "forma": "linha", "x": 0, "y": 0, "l": 500, "a": 0}
    assert projeto.validar(_card([linha, _video(enq={"zoom": 0.8})])) == []
