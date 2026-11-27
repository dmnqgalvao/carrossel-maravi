import hashlib
import json
import os
import re
import ssl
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
    from motor import projeto
    p = str(tmp_path / "prj")
    projeto.gravar(p, {"versao": 1, "nome": "teste", "cards": []})   # `cm fotos` só roda em projeto
    return p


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
    monkeypatch.setattr(foto, "SHA256_MODELO", hashlib.sha256(b"y" * 5000).hexdigest())
    monkeypatch.setattr(foto.urllib.request, "urlopen", lambda *a, **k: RespostaFalsa(b"y" * 5000))
    os.makedirs(os.path.join(dados, "modelos"))
    caminho = os.path.join(dados, "modelos", "modnet.onnx")
    foto._baixar_modelo(caminho)
    assert os.path.getsize(caminho) == 5000
    assert os.listdir(os.path.join(dados, "modelos")) == ["modnet.onnx"]


def test_modelo_url_fixa_a_revisao():
    assert "/resolve/main/" not in foto.URL_MODELO
    assert re.search(r"/resolve/[0-9a-f]{40}/onnx/model\.onnx$", foto.URL_MODELO)
    assert foto.SHA256_MODELO == "07c308cf0fc7e6e8b2065a12ed7fc07e1de8febb7dc7839d7b7f15dd66584df9"


def test_modelo_com_hash_errado_e_apagado(dados, monkeypatch):
    monkeypatch.setattr(foto, "_sessao", None)
    monkeypatch.setattr(foto.urllib.request, "urlopen", lambda *a, **k: RespostaFalsa(b"z" * 5000))
    with pytest.raises(ErroFoto) as e:
        foto._modelo()
    assert "não é o esperado" in str(e.value)
    assert os.listdir(os.path.join(dados, "modelos")) == []


def test_modelo_baixa_com_os_certificados_do_certifi(dados, monkeypatch):
    import certifi
    vistos = []

    def urlopen(url, timeout=None, context=None):
        vistos.append(context)
        return RespostaFalsa(b"y" * 10)
    monkeypatch.setattr(foto, "_sessao", None)
    monkeypatch.setattr(foto, "SHA256_MODELO", hashlib.sha256(b"y" * 10).hexdigest())
    monkeypatch.setattr(foto.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(foto, "_contexto_ssl", lambda: ("contexto", certifi.where()))
    os.makedirs(os.path.join(dados, "modelos"))
    foto._baixar_modelo(os.path.join(dados, "modelos", "modnet.onnx"))
    assert vistos == [("contexto", certifi.where())]


def test_contexto_ssl_usa_o_certifi(monkeypatch):
    import certifi
    pedidos = []
    original = ssl.create_default_context
    monkeypatch.setattr(foto.ssl, "create_default_context", lambda **k: pedidos.append(k) or original(**k))
    ctx = foto._contexto_ssl()
    assert pedidos == [{"cafile": certifi.where()}]
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname


def test_erro_de_certificado_tem_mensagem_propria(dados, monkeypatch):
    def falha(*a, **k):
        raise urllib.error.URLError(ssl.SSLCertVerificationError(1, "certificate verify failed"))
    monkeypatch.setattr(foto, "_sessao", None)
    monkeypatch.setattr(foto.urllib.request, "urlopen", falha)
    with pytest.raises(ErroFoto) as e:
        foto._modelo()
    assert "certificado" in str(e.value) and "internet" not in str(e.value)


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

    def baixador(id_, destino):
        assert id_ == "n1"
        return _jpg(os.path.join(destino, "nuvem.jpg"))
    monkeypatch.setattr(buscar, "_listar_drive", lambda url: [("n1", "nuvem.jpg"), ("v1", "video.mp4")])
    monkeypatch.setattr(buscar, "_baixar_do_drive", baixador)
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


# ---------- conferir e corrigir a análise ----------

def _foto_lisa(tmp_path, prj, nome="a.jpg", tam=(400, 500)):
    return foto.importar(_jpg(tmp_path / nome, tam, (90, 90, 90)), prj)


def test_corrigir_tira_pessoa_e_rosto(tmp_path, prj, monkeypatch):
    falso = _usar_modelo(monkeypatch, (0.0, 0.1, 0.5, 0.9))      # "pessoa" na metade esquerda
    _foto_lisa(tmp_path, prj)
    antes = foto.analisar(prj, "a.jpg")
    assert antes["pessoa"] is not None and "manual" not in antes
    assert all(a["x"] >= 0.45 for a in antes["calma"])
    r = foto.corrigir(prj, "a.jpg", None, None)
    assert r["pessoa"] is None and r["rosto"] is None and r["manual"] is True
    depois = foto.analisar(prj, "a.jpg")
    assert depois == r
    assert any(a["x"] < 0.3 for a in depois["calma"])      # a zona que era da "pessoa" ficou livre
    assert (depois["l"], depois["a"]) == (400, 500)
    assert falso.chamadas == 1                                # corrigir não roda o modelo de novo
    assert "(corrigida à mão)" in foto.descrever("a.jpg", depois)
    assert "(corrigida à mão)" not in foto.descrever("a.jpg", antes)


def test_corrigir_com_retangulos(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, None)                           # o modelo não achou ninguém
    _foto_lisa(tmp_path, prj)
    pessoa = {"x": 0.5, "y": 0.0, "l": 0.5, "a": 1.0}
    rosto = {"x": 0.6, "y": 0.05, "l": 0.2, "a": 0.15}
    r = foto.corrigir(prj, "fotos/a.jpg", pessoa, rosto)
    assert r["pessoa"] == pessoa and r["rosto"] == rosto and r["manual"] is True
    assert r["calma"] and all(a["x"] + a["l"] <= 0.5 + 1e-6 for a in r["calma"])
    assert foto.analisar(prj, "a.jpg") == r


def test_correcao_sobrevive_ao_refazer(tmp_path, prj, monkeypatch):
    falso = _usar_modelo(monkeypatch, (0.0, 0.1, 0.5, 0.9))
    _foto_lisa(tmp_path, prj)
    foto.corrigir(prj, "a.jpg", None, None)
    r = foto.analisar(prj, "a.jpg", refazer=True)
    assert falso.chamadas == 2
    assert r["pessoa"] is None and r["rosto"] is None and r["manual"] is True
    assert foto.analisar(prj, "a.jpg") == r


def test_analise_guardada_nao_roda_o_modelo(tmp_path, prj, monkeypatch):
    falso = _usar_modelo(monkeypatch, None)
    _foto_lisa(tmp_path, prj)
    assert foto.analise_guardada(prj, "fotos/a.jpg") is None      # ainda não foi analisada
    assert foto.analise_guardada(prj, "fotos/nao.jpg") is None
    assert falso.chamadas == 0
    rosto = {"x": 0.4, "y": 0.1, "l": 0.2, "a": 0.2}
    corrigida = foto.corrigir(prj, "fotos/a.jpg", {"x": 0.3, "y": 0.0, "l": 0.4, "a": 1.0}, rosto)
    chamadas = falso.chamadas
    guardada = foto.analise_guardada(prj, "fotos/a.jpg")
    assert guardada == corrigida and guardada["rosto"] == rosto
    assert falso.chamadas == chamadas                               # só leu o que estava guardado
    # a foto trocada depois da análise: o guardado não vale mais
    t = os.path.getmtime(os.path.join(prj, "fotos", ".analise", "a.jpg.json"))
    os.utime(os.path.join(prj, "fotos", "a.jpg"), (t + 10, t + 10))
    assert foto.analise_guardada(prj, "fotos/a.jpg") is None
    assert falso.chamadas == chamadas


def test_descartar_correcao(tmp_path, prj, monkeypatch):
    falso = _usar_modelo(monkeypatch, (0.0, 0.1, 0.5, 0.9))
    _foto_lisa(tmp_path, prj)
    automatica = foto.analisar(prj, "a.jpg")
    foto.corrigir(prj, "a.jpg", None, None)
    r = foto.descartar_correcao(prj, "a.jpg")
    assert r == automatica and "manual" not in r
    assert foto.analisar(prj, "a.jpg") == automatica
    assert falso.chamadas == 1
    assert foto.descartar_correcao(prj, "a.jpg") == automatica   # sem correção: nada muda


def test_corrigir_retangulo_invalido(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, None)
    _foto_lisa(tmp_path, prj)
    ruins = [{"x": 1.2, "y": 0, "l": 0.1, "a": 0.1}, {"x": 0.5, "y": 0, "l": 0.6, "a": 0.1},
             {"x": 0, "y": 0, "l": 0, "a": 0.1}, {"x": 0, "y": 0, "l": 0.5}, {"x": "a", "y": 0, "l": 0.1, "a": 0.1},
             [0, 0, 1, 1], {"x": -0.1, "y": 0, "l": 0.5, "a": 0.5}, {"x": True, "y": 0, "l": 0.5, "a": 0.5}]
    for ruim in ruins:
        with pytest.raises(ErroFoto):
            foto.corrigir(prj, "a.jpg", ruim, None)
        with pytest.raises(ErroFoto):
            foto.corrigir(prj, "a.jpg", None, ruim)
    assert "manual" not in foto.analisar(prj, "a.jpg")
    # só foto da pasta fotos/ do projeto
    _jpg(tmp_path / "fora.jpg")
    for nome in ("nada.jpg", "../fora.jpg", str(tmp_path / "fora.jpg"), "..", ".analise"):
        with pytest.raises(ErroFoto):
            foto.corrigir(prj, nome, None, None)
        with pytest.raises(ErroFoto):
            foto.descartar_correcao(prj, nome)
    assert not os.path.exists(os.path.join(prj, "fotos", ".analise", "fora.jpg.json"))


def test_recorte_none_quando_corrigida_sem_pessoa(tmp_path, prj, monkeypatch):
    _usar_modelo(monkeypatch, (0.3, 0.2, 0.7, 0.9))
    _foto_lisa(tmp_path, prj)
    rel = foto.recorte(prj, "a.jpg")
    assert rel is not None
    foto.corrigir(prj, "a.jpg", None, None)
    assert foto.recorte(prj, "a.jpg") is None
    assert not os.path.exists(os.path.join(prj, rel))
    foto.descartar_correcao(prj, "a.jpg")
    assert foto.recorte(prj, "a.jpg") == rel


def _analise_escrita(prj, nome, analise):
    caminho = os.path.join(prj, "fotos", ".analise", nome + ".json")
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(analise, f)


def _vermelho(px):
    return px[0] > 180 and px[1] < 90 and px[2] < 90


def test_conferencia_gera_folha(tmp_path, prj, monkeypatch):
    def sem_modelo():
        raise AssertionError("a folha não pode rodar o modelo de novo")
    monkeypatch.setattr(foto, "_modelo", sem_modelo)
    _foto_lisa(tmp_path, prj, "a.jpg", (400, 500))
    _foto_lisa(tmp_path, prj, "b.jpg", (600, 300))
    _analise_escrita(prj, "a.jpg", {"l": 400, "a": 500, "lum_media": 0.35,
                                    "pessoa": {"x": 0.2, "y": 0.05, "l": 0.6, "a": 0.95},
                                    "rosto": {"x": 0.25, "y": 0.1, "l": 0.5, "a": 0.4},
                                    "calma": [{"x": 0.0, "y": 0.0, "l": 0.2, "a": 0.3, "nota": 0.9, "lum": 0.35}]})
    _analise_escrita(prj, "b.jpg", {"l": 600, "a": 300, "lum_media": 0.35, "pessoa": None, "rosto": None,
                                    "calma": [{"x": 0.0, "y": 0.0, "l": 1.0, "a": 1.0, "nota": 1, "lum": 0.35}]})
    rel = foto.conferencia(prj)
    assert rel == "fotos/.analise/conferencia.jpg"
    img = Image.open(os.path.join(prj, rel)).convert("RGB")
    assert img.width == 800 and img.height >= 500
    # borda esquerda da caixa do rosto: x = 0.25 * 400 = 100, y de 50 a 250 (foto em escala 1)
    assert any(_vermelho(img.getpixel((x, y))) for x in range(98, 104) for y in range(120, 180))
    assert not any(_vermelho(img.getpixel((x, 150))) for x in range(10, 60))
    # mais de 4 fotos: 4 por linha
    for nome in ("c.jpg", "d.jpg", "e.jpg"):
        _foto_lisa(tmp_path, prj, nome, (400, 400))
        _analise_escrita(prj, nome, {"l": 400, "a": 400, "lum_media": 0.35, "pessoa": None, "rosto": None, "calma": []})
    img = Image.open(os.path.join(prj, foto.conferencia(prj)))
    assert img.width == 1600 and img.height >= 500 + 400


def test_conferencia_sem_fotos(prj):
    with pytest.raises(ErroFoto):
        foto.conferencia(prj)


def test_cli_fotos_ver_e_corrigir(tmp_path, prj, monkeypatch, capsys):
    _usar_modelo(monkeypatch, (0.0, 0.1, 0.5, 0.9))
    _foto_lisa(tmp_path, prj)
    assert cli.main(["fotos", prj, "--ver"]) == 0
    caminho = capsys.readouterr().out.strip().splitlines()[-1]
    assert caminho.endswith(os.path.join("fotos", ".analise", "conferencia.jpg")) and os.path.isfile(caminho)
    assert cli.main(["fotos", prj, "--corrigir", "a.jpg", "--json", '{"pessoa": null, "rosto": null}']) == 0
    linha = capsys.readouterr().out.strip()
    assert "sem pessoa" in linha and linha.endswith("(corrigida à mão)")
    assert cli.main(["fotos", prj]) == 0
    assert capsys.readouterr().out.strip().endswith("(corrigida à mão)")
    assert cli.main(["fotos", prj, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["manual"] is True
    assert cli.main(["fotos", prj, "--descartar-correcao", "a.jpg"]) == 0
    assert "corrigida" not in capsys.readouterr().out
    # erros: sem o --json da correção, JSON sem as duas chaves, foto de fora
    assert cli.main(["fotos", prj, "--corrigir", "a.jpg"]) == 2
    assert cli.main(["fotos", prj, "--corrigir", "a.jpg", "--json", '{"pessoa": null}']) == 2
    _jpg(tmp_path / "fora.jpg")
    assert cli.main(["fotos", prj, "--corrigir", "../fora.jpg", "--json", '{"pessoa": null, "rosto": null}']) == 2
    assert "fotos/" in capsys.readouterr().err
