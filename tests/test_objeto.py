"""Recorte de objeto (`cm recorte objeto`): o objeto da foto num PNG transparente em recortes/, com cache pelo
conteúdo da foto e pela dica, borda suave e sem halo.

O caminho do modelo (U²-Netp no onnxruntime) roda em todo sistema com uma sessão falsa (o download também é
falso, como no MODNet); o do Vision só roda no Mac 14+ com o Swift."""

import os
import subprocess
import sys
import urllib.error

import numpy as np
import pytest
from PIL import Image, ImageDraw

from motor import cli, conferir, objeto, projeto
from motor.foto import ErroFoto

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")
VERMELHO = (200, 30, 40)
AZUL = (30, 60, 200)
FUNDO = (245, 245, 240)


@pytest.fixture
def prj(tmp_path, dados):
    pasta = projeto.novo(str(tmp_path), "objeto")
    return pasta


def _sintetica(pasta, nome="mesa.png", tam=(600, 400)):
    """Fundo liso claro, um disco vermelho à esquerda (centro 160, 200; raio 90) e um quadrado azul à direita."""
    im = Image.new("RGB", tam, FUNDO)
    d = ImageDraw.Draw(im)
    d.ellipse((70, 110, 250, 290), fill=VERMELHO)
    d.rectangle((380, 120, 520, 280), fill=AZUL)
    im.save(os.path.join(pasta, "fotos", nome))
    return "fotos/" + nome


class SessaoFalsa:
    """Imita o onnxruntime com o U²-Netp: o que não é o fundo claro vira primeiro plano (como o modelo faria nessa
    foto). Recebe a entrada normalizada e devolve [1, 1, 320, 320] (o contrário da normalização)."""

    def __init__(self):
        self.chamadas = 0

    def get_inputs(self):
        class Entrada:
            name = "input.1"
        return [Entrada()]

    def run(self, _, entradas):
        self.chamadas += 1
        x = entradas["input.1"][0]
        assert x.shape == (3, 320, 320) and x.dtype == np.float32
        rgb = x.transpose(1, 2, 0) * np.array(objeto.DESVIO) + np.array(objeto.MEDIA)
        objeto_ = (rgb.min(axis=2) < 0.8).astype(np.float32)
        return [objeto_[None, None] * 0.9 + 0.05]


@pytest.fixture
def modelo_falso(monkeypatch):
    falso = SessaoFalsa()
    monkeypatch.setattr(objeto, "_modelo", lambda: falso)
    return falso


def _alfa(pasta, r):
    im = Image.open(os.path.join(pasta, r["arquivo"]))
    assert im.mode == "RGBA"
    return im


# ---------------------------------------------------------------- caminho do modelo (todo sistema)

def test_objeto_sintetico_alfa_zero_no_fundo_e_cheio_no_objeto(prj, modelo_falso):
    foto = _sintetica(prj)
    r = objeto.recortar(prj, foto, motor="onnx")
    assert r["arquivo"].startswith("recortes/mesa-") and r["arquivo"].endswith(".png") and r["motor"] == "onnx"
    im = _alfa(prj, r)
    ox, oy = round(r["na_foto"]["x"] * 600), round(r["na_foto"]["y"] * 400)
    a = np.asarray(im.getchannel("A"))
    # aparado em volta dos dois objetos (o principal e o que tem tamanho parecido)
    assert im.size == (r["l"], r["a"]) and 440 < r["l"] < 480
    assert a[200 - oy, 160 - ox] == 255 and a[200 - oy, 450 - ox] == 255          # meio do disco e do quadrado
    assert a[200 - oy, 315 - ox] == 0                                                # o fundo entre os dois
    assert a[0, 0] == 0 and a[-1, -1] == 0


def test_borda_suave_e_sem_halo(prj, modelo_falso):
    foto = _sintetica(prj)
    im = _alfa(prj, objeto.recortar(prj, foto, motor="onnx", ponto=(0.27, 0.5)))
    rgba = np.asarray(im).astype(int)
    a = rgba[..., 3]
    borda = (a > 0) & (a < 255)
    assert borda.sum() > 100, "a borda é suave (tem alfa no meio do caminho)"
    # sem halo: a borda tem a cor do objeto, não a do fundo claro
    assert rgba[borda][:, 1].max() < 90 and rgba[borda][:, 0].min() > 150
    # e é estreita: a faixa suave em volta do disco (raio 90) tem no máximo uns 6 px
    assert borda.sum() / (2 * np.pi * 90) <= 6


def test_ponto_fica_com_o_objeto_do_ponto(prj, modelo_falso):
    foto = _sintetica(prj)
    disco = objeto.recortar(prj, foto, ponto=(0.27, 0.5), motor="onnx")
    quadrado = objeto.recortar(prj, foto, ponto=(0.75, 0.5), motor="onnx")
    assert disco["arquivo"] != quadrado["arquivo"]
    assert 180 <= disco["l"] <= 200 and 180 <= disco["a"] <= 200          # só o disco (180 px) e a folga
    assert 140 <= quadrado["l"] <= 160 and 160 <= quadrado["a"] <= 175
    assert np.asarray(_alfa(prj, quadrado))[..., :3][np.asarray(_alfa(prj, quadrado))[..., 3] == 255][:, 2].min() > 150
    with pytest.raises(ErroFoto, match="ponto"):
        objeto.recortar(prj, foto, ponto=(0.55, 0.05), motor="onnx")       # longe de tudo


def test_caixa_recorta_so_dentro_dela(prj, modelo_falso):
    foto = _sintetica(prj)
    r = objeto.recortar(prj, foto, caixa=(0.55, 0.1, 0.45, 0.8), motor="onnx")
    assert r["na_foto"]["x"] >= 0.55 and r["l"] < 180                    # só o quadrado azul
    rgba = np.asarray(_alfa(prj, r))
    assert rgba[..., 2][rgba[..., 3] == 255].min() > 150


def test_cache_pelo_conteudo_e_pela_dica(prj, modelo_falso):
    foto = _sintetica(prj)
    r1 = objeto.recortar(prj, foto, motor="onnx")
    r2 = objeto.recortar(prj, foto, motor="onnx")
    assert r1["novo"] and not r2["novo"] and r1["arquivo"] == r2["arquivo"] and modelo_falso.chamadas == 1
    assert objeto.recortar(prj, foto, ponto=(0.27, 0.5), motor="onnx")["arquivo"] != r1["arquivo"]
    _sintetica(prj, tam=(600, 401))                                        # a foto mudou: outro arquivo
    assert objeto.recortar(prj, foto, motor="onnx")["arquivo"] != r1["arquivo"]


def test_dicas_invalidas_dao_frase(prj, modelo_falso):
    foto = _sintetica(prj)
    for ruim in ("1.2,0.5", "0.5", "a,b"):
        with pytest.raises(ErroFoto, match="--ponto"):
            objeto.ler_ponto(ruim)
    with pytest.raises(ErroFoto, match="--caixa"):
        objeto.ler_caixa("0.8,0.1,0.5,0.5")
    with pytest.raises(ErroFoto, match="fora da --caixa"):
        objeto.recortar(prj, foto, ponto=(0.1, 0.1), caixa=(0.5, 0.5, 0.4, 0.4), motor="onnx")
    with pytest.raises(ErroFoto, match="fotos/"):
        objeto.recortar(prj, "fotos/nao-existe.jpg", motor="onnx")


def test_recorte_fica_fora_da_analise_do_conferir():
    assert conferir._sem_analise("recortes/xicara-1a2b3c4d5e.png")
    assert not conferir._sem_analise("fotos/xicara.jpg")


def test_download_do_modelo_e_conferido(dados, monkeypatch):
    def falha(*a, **k):
        raise urllib.error.URLError("sem rede")
    monkeypatch.setattr(objeto, "_sessao", None)
    monkeypatch.setattr(objeto.foto.urllib.request, "urlopen", falha)
    with pytest.raises(ErroFoto, match="o modelo que recorta o objeto da foto.*internet"):
        objeto._modelo()
    pasta = os.path.join(dados, "modelos")
    assert not os.listdir(pasta)
    assert objeto.URL_U2NETP.startswith("https://huggingface.co/") and "/resolve/" in objeto.URL_U2NETP
    assert "/main/" not in objeto.URL_U2NETP and len(objeto.SHA256_U2NETP) == 64


def test_download_que_passa_do_teto_para(dados, monkeypatch):
    class Grande:
        headers = {"Content-Length": str(50 * 1024 * 1024)}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            return b"x" * n
    monkeypatch.setattr(objeto, "_sessao", None)
    monkeypatch.setattr(objeto.foto.urllib.request, "urlopen", lambda *a, **k: Grande())
    with pytest.raises(ErroFoto, match="mais que o esperado"):
        objeto._modelo()
    assert not os.listdir(os.path.join(dados, "modelos"))


def test_cli_nas_duas_ordens(prj, modelo_falso, capsys):
    foto = _sintetica(prj)
    assert cli.main(["recorte", "objeto", prj, "mesa.png", "--ponto", "0.27,0.5", "--motor", "onnx"]) == 0
    saida = capsys.readouterr().out.splitlines()
    assert saida[0].startswith("recortes/mesa-") and "desenho" in saida[1]
    assert cli.main(["recorte", prj, "objeto", foto, "--caixa", "0.55,0.1,0.45,0.8", "--motor", "onnx", "--json"]) == 0
    assert '"motor": "onnx"' in capsys.readouterr().out
    assert cli.main(["recorte", "objeto", prj, "mesa.png", "--ponto", "9,9", "--motor", "onnx"]) == 2


# ---------------------------------------------------------------- caminho do Mac (Vision)

@pytest.mark.skipif(not objeto._tem_vision(), reason="o Vision é só do Mac com macOS 14 ou mais novo")
@pytest.mark.skipif(not objeto._swiftc(), reason="sem o Swift (ferramentas de linha de comando do Xcode)")
def test_vision_recorta_o_objeto_do_ponto(prj):
    foto = _sintetica(prj)
    disco = objeto.recortar(prj, foto, ponto=(0.27, 0.5), motor="vision")
    assert disco["motor"] == "vision"
    rgba = np.asarray(_alfa(prj, disco)).astype(int)
    a = rgba[..., 3]
    assert 170 <= disco["l"] <= 210 and a[a.shape[0] // 2, a.shape[1] // 2] == 255 and a[0, 0] == 0
    borda = (a > 0) & (a < 255)
    assert borda.any() and rgba[borda][:, 1].max() < 110, "sem halo branco na borda"
    assert objeto.recortar(prj, foto, motor="auto")["motor"] == "vision"


def test_foto_grande_de_camera_rapida_e_png_de_ate_3000(prj, modelo_falso):
    import time
    im = Image.new("RGB", (9000, 6000), FUNDO)
    ImageDraw.Draw(im).ellipse((1000, 1500, 4000, 4500), fill=VERMELHO)
    im.save(os.path.join(prj, "fotos", "grande.jpg"), quality=85)
    t0 = time.monotonic()
    r = objeto.recortar(prj, "fotos/grande.jpg", ponto=(0.28, 0.5), motor="onnx")
    assert time.monotonic() - t0 < 15
    assert max(r["l"], r["a"]) <= objeto.LADO_FINAL
    rgba = np.asarray(_alfa(prj, r))
    assert rgba[rgba.shape[0] // 2, rgba.shape[1] // 2, 3] == 255 and rgba[0, 0, 3] == 0
    borda = (rgba[..., 3] > 0) & (rgba[..., 3] < 255)
    assert borda.any() and rgba[borda][:, 1].max() < 90, "sem halo depois de ampliar"


def test_tira_fina_nao_e_objeto(prj, monkeypatch):
    class Tira(SessaoFalsa):
        def run(self, _, entradas):
            m = np.zeros((1, 1, 320, 320), np.float32)
            m[0, 0, :, 150:154] = 1
            return [m]
    monkeypatch.setattr(objeto, "_modelo", lambda: Tira())
    Image.new("RGB", (600, 400), (250, 250, 250)).save(os.path.join(prj, "fotos", "lisa.png"))
    with pytest.raises(ErroFoto, match="não achei objeto nenhum"):
        objeto.recortar(prj, "fotos/lisa.png", motor="onnx")


def test_download_que_cai_no_meio_vira_frase_sem_lixo(dados, monkeypatch):
    import http.client
    from motor import foto

    class Cai:
        headers = {"Content-Length": "1000"}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            raise http.client.IncompleteRead(b"x" * 10, 990)
    monkeypatch.setattr(foto.urllib.request, "urlopen", lambda *a, **k: Cai())
    for modulo in (objeto, foto):
        monkeypatch.setattr(modulo, "_sessao", None)
        with pytest.raises(ErroFoto, match="internet"):
            modulo._modelo()
    assert not os.listdir(os.path.join(dados, "modelos"))


def test_compilar_o_swift_usa_temporario_unico(dados, monkeypatch):
    feitos = []

    def compila(cmd, **k):
        saida = cmd[cmd.index("-o") + 1]
        feitos.append(saida)
        with open(saida, "wb") as f:
            f.write(b"exe")

        class R:
            returncode = 0
        return R()
    monkeypatch.setattr(objeto, "_tem_vision", lambda: True)
    monkeypatch.setattr(objeto, "_swiftc", lambda: "swiftc")
    monkeypatch.setattr(objeto.subprocess, "run", compila)
    exe = objeto._programa()
    assert exe and os.path.isfile(exe) and os.path.basename(feitos[0]).startswith(".recorte-objeto-")
    assert feitos[0] != exe + ".compilando"
    assert [n for n in os.listdir(os.path.dirname(exe)) if n.endswith(".compilando")] == []
    assert objeto._programa() == exe and len(feitos) == 1     # pronto: não compila de novo
