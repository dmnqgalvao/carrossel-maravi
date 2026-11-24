import json
import os
import urllib.error

import numpy as np
import pytest
from PIL import Image

from motor import buscar, cli, foto
from motor.foto import ErroFoto


# ---------- ajudantes ----------

def _jpg(caminho, tam=(400, 200), cor=(120, 80, 40)):
    Image.new("RGB", tam, cor).save(caminho, "JPEG")
    return str(caminho)


@pytest.fixture
def prj(tmp_path):
    p = tmp_path / "prj"
    p.mkdir()
    return str(p)


class ModeloFalso:
    """Imita a sessão do onnxruntime: devolve uma máscara fixa (retângulo em frações) e conta as chamadas."""

    def __init__(self, retangulo=None):
        self.retangulo = retangulo
        self.chamadas = 0

    def run(self, _saidas, entradas):
        self.chamadas += 1
        x = entradas["input"]
        h, w = x.shape[2], x.shape[3]
        m = np.zeros((1, 1, h, w), np.float32)
        if self.retangulo:
            x0, y0, x1, y1 = self.retangulo
            m[0, 0, int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1.0
        return [m]


def _usar_modelo(monkeypatch, retangulo=None):
    falso = ModeloFalso(retangulo)
    monkeypatch.setattr(foto, "_modelo", lambda: falso)
    return falso


def _silhueta(larg=400, alt=500):
    """Cabeça (elipse 80x100) no topo + trapézio de ombros."""
    m = np.zeros((alt, larg), bool)
    yy, xx = np.mgrid[0:alt, 0:larg]
    cx, cy = larg // 2, 70
    m |= ((xx - cx) / 40.0) ** 2 + ((yy - cy) / 50.0) ** 2 <= 1
    for y in range(125, 300):
        meia = 50 + (y - 125) * 0.6
        m[y, int(cx - meia):int(cx + meia)] = True
    return m


# ---------- importar ----------

def test_importar_reduz_e_converte(tmp_path, prj):
    origem = tmp_path / "grande.png"
    Image.new("RGB", (6000, 4000), (200, 10, 10)).save(origem)
    rel = foto.importar(str(origem), prj)
    assert rel == "fotos/grande.jpg"
    img = Image.open(os.path.join(prj, rel))
    assert img.format == "JPEG"
    assert img.size == (2400, 1600)


def test_importar_respeita_exif(tmp_path, prj):
    origem = tmp_path / "girada.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6
    Image.new("RGB", (400, 200), (10, 200, 10)).save(origem, "JPEG", exif=exif)
    rel = foto.importar(str(origem), prj)
    assert Image.open(os.path.join(prj, rel)).size == (200, 400)


def test_importar_heic_sem_suporte_da_erro_claro(tmp_path, prj, monkeypatch):
    origem = tmp_path / "Foto Nova.heic"
    origem.write_bytes(b"isto nao e uma imagem de verdade")
    monkeypatch.setattr(foto.shutil, "which", lambda nome: None)
    with pytest.raises(ErroFoto) as e:
        foto.importar(str(origem), prj)
    assert "JPG" in str(e.value)
    assert "Foto Nova.heic" in str(e.value)


def test_importar_nao_sobrescreve_nome_igual(tmp_path, prj):
    origem = _jpg(tmp_path / "Praia Bonita.jpg")
    a = foto.importar(origem, prj)
    b = foto.importar(origem, prj)
    c = foto.importar(origem, prj)
    assert (a, b, c) == ("fotos/praia bonita.jpg", "fotos/praia bonita-2.jpg", "fotos/praia bonita-3.jpg")


def test_importar_png_com_transparencia_continua_png(tmp_path, prj):
    origem = tmp_path / "logo.png"
    img = Image.new("RGBA", (100, 100), (255, 0, 0, 255))
    img.putpixel((0, 0), (0, 0, 0, 0))
    img.save(origem)
    rel = foto.importar(str(origem), prj)
    assert rel == "fotos/logo.png"
    assert Image.open(os.path.join(prj, rel)).mode == "RGBA"


def test_importar_png_opaco_vira_jpg(tmp_path, prj):
    origem = tmp_path / "opaco.png"
    Image.new("RGBA", (100, 100), (255, 0, 0, 255)).save(origem)
    assert foto.importar(str(origem), prj) == "fotos/opaco.jpg"


def test_importar_arquivo_que_nao_existe(tmp_path, prj):
    with pytest.raises(ErroFoto):
        foto.importar(str(tmp_path / "nada.jpg"), prj)


# ---------- rosto ----------

def test_rosto_da_mascara():
    m = _silhueta()
    r = foto.rosto_da_mascara(m)
    assert r is not None
    centro_x = r["x"] + r["l"] / 2
    assert abs(centro_x - 200 / 400) < 0.05
    assert 70 <= r["l"] * 400 <= 100
    assert abs(r["y"] - 20 / 500) < 0.02            # começa no topo da cabeça
    assert abs(r["a"] * 500 - 1.3 * r["l"] * 400) < 2


def test_rosto_sem_pessoa():
    assert foto.rosto_da_mascara(np.zeros((300, 200), bool)) is None


# ---------- área calma e luminosidade ----------

def test_area_calma_prefere_lado_liso():
    rng = np.random.RandomState(1)
    arr = np.full((500, 400), 128, np.uint8)
    arr[:, 200:] = rng.randint(0, 256, (500, 200))
    areas = foto.areas_calmas(Image.fromarray(arr).convert("RGB"), None)
    assert areas
    a = areas[0]
    assert a["x"] + a["l"] <= 0.5 + 1e-6
    assert a["nota"] > 0.8


def test_area_calma_evita_pessoa():
    img = Image.new("RGB", (400, 500), (90, 90, 90))
    for ini, fim in ((133, 267), (180, 220)):          # terço central e um miolo mais estreito
        m = np.zeros((500, 400), bool)
        m[:, ini:fim] = True
        areas = foto.areas_calmas(img, m)
        for a in areas:
            x0, x1 = int(round(a["x"] * 400)), int(round((a["x"] + a["l"]) * 400))
            y0, y1 = int(round(a["y"] * 500)), int(round((a["y"] + a["a"]) * 500))
            assert not m[y0:y1, x0:x1].any()
    assert areas                                        # o miolo estreito deixa espaço dos lados


def _cruza(a, m):
    h, w = m.shape
    x0, x1 = int(round(a["x"] * w)), int(round((a["x"] + a["l"]) * w))
    y0, y1 = int(round(a["y"] * h)), int(round((a["y"] + a["a"]) * h))
    return m[y0:y1, x0:x1].any()


def _cobertura(a, m):
    h, w = m.shape
    x0, x1 = int(round(a["x"] * w)), int(round((a["x"] + a["l"]) * w))
    y0, y1 = int(round(a["y"] * h)), int(round((a["y"] + a["a"]) * h))
    return m[y0:y1, x0:x1].mean()


def test_area_calma_pessoa_no_meio_deixa_um_lado_de_cada_vez():
    img = Image.new("RGB", (400, 500), (90, 90, 90))
    m = np.zeros((500, 400), bool)
    m[:, 133:267] = True
    areas = foto.areas_calmas(img, m)
    assert any(a["x"] + a["l"] <= 0.5 for a in areas)
    assert any(a["x"] >= 0.5 for a in areas)
    for a in areas:
        assert a["l"] >= 1 / 3.0 - 1e-3
        assert not _cruza(a, m)


def test_area_calma_ao_lado_da_cabeca_e_por_celula_nao_por_caixa():
    img = Image.new("RGB", (400, 500), (90, 90, 90))
    m = _silhueta()          # cabeça estreita no topo, corpo largo embaixo
    m[300:, :] = True        # o corpo ocupa a largura toda até o pé do quadro: só sobra o espaço ao lado da cabeça
    areas = foto.areas_calmas(img, m)
    # existe área que começa no alto, ao lado da cabeça, e que um teste por caixa da pessoa recusaria
    assert any(a["y"] < 0.1 and (a["x"] + a["l"]) * 400 <= 170 for a in areas)
    for a in areas:
        assert _cobertura(a, m) < 0.2


def test_area_calma_limites_e_sem_duplicatas():
    img = Image.new("RGB", (400, 500), (200, 200, 200))
    areas = foto.areas_calmas(img, None)
    assert 1 <= len(areas) <= 5
    notas = [a["nota"] for a in areas]
    for a in areas:
        assert a["l"] >= 1 / 3.0 - 1e-3 and a["a"] >= 0.15 - 1e-9
        assert 0 <= a["nota"] <= 1 and 0.7 < a["lum"] < 0.85
    for i, a in enumerate(areas):
        for b in areas[i + 1:]:
            assert foto._iou(a, b) <= 0.5
    assert foto.areas_calmas(img, np.ones((500, 400), bool)) == []


def test_lum():
    assert foto.lum_media(Image.new("RGB", (50, 50), (0, 0, 0))) < 0.05
    assert foto.lum_media(Image.new("RGB", (50, 50), (255, 255, 255))) > 0.95


# ---------- analisar, cache, recorte ----------

def test_analisar_usa_cache(tmp_path, prj, monkeypatch):
    falso = _usar_modelo(monkeypatch, (0.6, 0.1, 0.9, 0.9))
    rel = foto.importar(_jpg(tmp_path / "a.jpg", (400, 500)), prj)
    primeira = foto.analisar(prj, rel)
    assert falso.chamadas == 1
    segunda = foto.analisar(prj, rel)
    assert falso.chamadas == 1
    assert primeira == segunda
    assert os.path.exists(os.path.join(prj, "fotos", ".analise", "a.jpg.json"))
    foto.analisar(prj, rel, refazer=True)
    assert falso.chamadas == 2


def test_analisar_acha_pessoa_rosto_e_area_calma(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, (0.6, 0.1, 0.9, 0.9))
    rel = foto.importar(_jpg(tmp_path / "b.jpg", (400, 500), (30, 30, 30)), prj)
    r = foto.analisar(prj, "b.jpg")
    assert (r["l"], r["a"]) == (400, 500)
    assert r["lum_media"] < 0.2
    assert r["pessoa"]["x"] == pytest.approx(0.6, abs=0.03)
    assert r["pessoa"]["l"] == pytest.approx(0.3, abs=0.03)
    assert r["rosto"] is not None
    assert r["calma"]
    for a in r["calma"]:
        assert a["x"] + a["l"] <= r["pessoa"]["x"] + 0.03 or a["x"] >= r["pessoa"]["x"] + r["pessoa"]["l"] - 0.03 or \
            a["y"] + a["a"] <= r["pessoa"]["y"] + 0.03


def test_analisar_sem_pessoa(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, (0.4, 0.4, 0.42, 0.42))      # menos de 5% da imagem
    foto.importar(_jpg(tmp_path / "c.jpg", (400, 500)), prj)
    r = foto.analisar(prj, "c.jpg")
    assert r["pessoa"] is None and r["rosto"] is None
    assert r["calma"]


def test_recorte_tem_o_tamanho_da_foto_e_transparencia(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, (0.3, 0.2, 0.7, 0.9))
    foto.importar(_jpg(tmp_path / "d.jpg", (400, 500), (200, 100, 50)), prj)
    rel = foto.recorte(prj, "d.jpg")
    assert rel == "fotos/.analise/d.jpg.recorte.png"
    img = Image.open(os.path.join(prj, rel))
    assert img.size == (400, 500) and img.mode == "RGBA"
    alfa = np.array(img)[:, :, 3]
    assert alfa[250, 200] > 240 and alfa[250, 20] < 10


def test_recorte_sem_pessoa_devolve_none(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, None)
    foto.importar(_jpg(tmp_path / "e.jpg"), prj)
    assert foto.recorte(prj, "e.jpg") is None


# ---------- modelo: download ----------

def test_modelo_sem_rede_da_erro_claro(dados, monkeypatch):
    def falha(*a, **k):
        raise urllib.error.URLError("sem rede")
    monkeypatch.setattr(foto, "_sessao", None)
    monkeypatch.setattr(foto.urllib.request, "urlopen", falha)
    with pytest.raises(ErroFoto) as e:
        foto._modelo()
    assert "internet" in str(e.value)
    pasta = os.path.join(dados, "modelos")
    assert not os.path.exists(os.path.join(pasta, "modnet.onnx"))
    assert not [f for f in os.listdir(pasta)]       # sem arquivo temporário sobrando


class RespostaFalsa:
    """Imita a resposta do urlopen: corpo `dados`, mas anuncia `anunciado` bytes em Content-Length."""

    def __init__(self, dados, anunciado=None):
        self._dados = dados
        self._pos = 0
        self.headers = {"Content-Length": str(len(dados) if anunciado is None else anunciado)}

    def read(self, n=-1):
        fim = len(self._dados) if n is None or n < 0 else self._pos + n
        pedaco = self._dados[self._pos:fim]
        self._pos += len(pedaco)
        return pedaco

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_modelo_download_cortado_nao_deixa_arquivo(dados, monkeypatch):
    monkeypatch.setattr(foto, "_sessao", None)
    monkeypatch.setattr(foto.urllib.request, "urlopen", lambda *a, **k: RespostaFalsa(b"x" * 100, anunciado=1000))
    with pytest.raises(ErroFoto) as e:
        foto._modelo()
    assert "internet" in str(e.value)
    assert os.listdir(os.path.join(dados, "modelos")) == []


def test_modelo_download_completo_fica_no_lugar(dados, monkeypatch):
    monkeypatch.setattr(foto, "_sessao", None)
    monkeypatch.setattr(foto.urllib.request, "urlopen", lambda *a, **k: RespostaFalsa(b"y" * 5000))
    os.makedirs(os.path.join(dados, "modelos"))
    caminho = os.path.join(dados, "modelos", "modnet.onnx")
    foto._baixar_modelo(caminho)
    assert os.path.getsize(caminho) == 5000
    assert os.listdir(os.path.join(dados, "modelos")) == ["modnet.onnx"]


def test_modelo_arquivo_estragado_manda_apagar(dados, monkeypatch):
    monkeypatch.setattr(foto, "_sessao", None)
    pasta = os.path.join(dados, "modelos")
    os.makedirs(pasta)
    caminho = os.path.join(pasta, "modnet.onnx")
    with open(caminho, "wb") as f:
        f.write(b"lixo")
    with pytest.raises(ErroFoto) as e:
        foto._modelo()
    assert caminho in str(e.value)
    assert "apague" in str(e.value).lower()


@pytest.mark.modelo
def test_modelo_de_verdade(tmp_path, prj):
    from motor import dados_dir
    if not os.path.exists(os.path.join(dados_dir(), "modelos", "modnet.onnx")):
        pytest.skip("modelo de recorte ainda não foi baixado")
    foto.importar(_jpg(tmp_path / "liso.jpg", (640, 800), (128, 128, 128)), prj)
    assert foto.analisar(prj, "liso.jpg")["pessoa"] is None


# ---------- buscar ----------

def test_trazer_arquivo_pasta_e_drive(tmp_path, prj, monkeypatch):
    uma = _jpg(tmp_path / "solta.jpg")
    assert buscar.trazer(uma, prj) == ["fotos/solta.jpg"]

    pasta = tmp_path / "pasta"
    pasta.mkdir()
    _jpg(pasta / "b.JPG")
    _jpg(pasta / "a.jpg")
    (pasta / "nota.txt").write_text("x")
    (pasta / ".oculta.jpg").write_bytes(b"")
    sub = pasta / "sub"
    sub.mkdir()
    _jpg(sub / "funda.jpg")
    assert buscar.trazer(str(pasta), prj) == ["fotos/a.jpg", "fotos/b.jpg"]

    def baixador(url, destino):
        assert url.startswith("https://drive.google.com/")
        _jpg(os.path.join(destino, "nuvem.jpg"))
    monkeypatch.setattr(buscar, "_baixar_drive", baixador)
    assert buscar.trazer("https://drive.google.com/drive/folders/abc", prj) == ["fotos/nuvem.jpg"]


def test_trazer_origem_invalida(tmp_path, prj):
    with pytest.raises(ErroFoto):
        buscar.trazer(str(tmp_path / "nao-existe"), prj)
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    with pytest.raises(ErroFoto):
        buscar.trazer(str(vazia), prj)


# ---------- texto legível e CLI ----------

def test_descrever():
    analise = {"l": 400, "a": 500, "lum_media": 0.5,
               "pessoa": {"x": 0.6, "y": 0.1, "l": 0.3, "a": 0.8},
               "rosto": {"x": 0.7, "y": 0.1, "l": 0.1, "a": 0.13},
               "calma": [{"x": 0.0, "y": 0.7, "l": 0.5, "a": 0.3, "nota": 0.9, "lum": 0.2}]}
    assert foto.descrever("foto1.jpg", analise) == \
        "foto1.jpg · pessoa à direita · rosto no alto · melhor área calma: esquerda embaixo, escura"
    sem = {"l": 4, "a": 5, "lum_media": 0.5, "pessoa": None, "rosto": None,
           "calma": [{"x": 0.3, "y": 0.4, "l": 0.4, "a": 0.2, "nota": 0.9, "lum": 0.8}]}
    assert foto.descrever("x.jpg", sem) == "x.jpg · sem pessoa · melhor área calma: centro, clara"
    assert foto.descrever("y.jpg", dict(sem, calma=[])).endswith("sem área calma")


def test_cli_fotos(tmp_path, prj, monkeypatch, capsys):
    _usar_modelo(monkeypatch, (0.6, 0.1, 0.9, 0.9))
    origem = _jpg(tmp_path / "foto1.jpg", (400, 500), (20, 20, 20))
    assert cli.main(["fotos", prj, "--trazer", origem]) == 0
    linha = capsys.readouterr().out.strip()
    assert linha.startswith("foto1.jpg · pessoa à direita")
    assert cli.main(["fotos", prj, "--json"]) == 0
    dados_json = json.loads(capsys.readouterr().out)
    assert dados_json[0]["arquivo"] == "fotos/foto1.jpg"
    assert dados_json[0]["pessoa"] is not None


def test_cli_fotos_erro_sai_com_2(tmp_path, prj, capsys):
    assert cli.main(["fotos", prj, "--trazer", str(tmp_path / "nada.jpg")]) == 2
    assert "nada.jpg" in capsys.readouterr().err
