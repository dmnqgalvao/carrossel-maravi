"""Texto em curva (`curva` na peça texto): arco de −180 a 180 graus, igual na tela, na prévia e no PNG; a caixa
medida segue a curva, o `cm medir` grava a altura real, e o conferir mede contraste e rosto pela caixa real.
No PDF do Canva o texto em curva vai como imagem, com aviso."""

import os

import pytest
from PIL import Image

from motor import canva, conferir, projeto

PRETO = "#000000"


@pytest.fixture(autouse=True)
def _dados(dados):
    return dados


def _prj(tmp_path, cards, nome="prj"):
    pasta = os.path.join(str(tmp_path), nome)
    projeto.gravar(pasta, {"versao": 1, "nome": "curva", "marca": {}, "cards": cards})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    return pasta


def _texto(id, t, curva=None, tam=80, l=700, x=190, y=300, cor=PRETO, **kw):
    p = {"id": id, "tipo": "texto", "x": x, "y": y, "l": l, "tam": tam, "papel": "titulo",
         "trechos": [{"t": t, "voz": "grita", "cor": cor}], "alinhamento": "centro"}
    if curva is not None:
        p["curva"] = curva
    p.update(kw)
    return p


def _card(pecas, id="c1", fundo=None):
    return {"id": id, "papel": "meio", "fundo": fundo or {"tipo": "cor", "cor": "#ffffff"}, "pecas": pecas}


def _tinta(im, caixa=None):
    """A caixa (x0, y0, x1, y1) dos pixels escuros da imagem (ou de um pedaço dela)."""
    cinza = im.convert("L")
    if caixa:
        cinza = cinza.crop(caixa)
    return cinza.point(lambda v: 255 if v < 100 else 0).getbbox()


# ---------------------------------------------------------------- validação (sem navegador)

def test_curva_e_numero_de_menos_180_a_180():
    base = {"versao": 1, "nome": "x", "marca": {}}
    for ok in (0, 30, -180, 180, 12.5):
        assert projeto.validar(dict(base, cards=[_card([_texto("p1", "oi", curva=ok)])])) == []
    for ruim in (181, -200, "muito", True):
        erros = projeto.validar(dict(base, cards=[_card([_texto("p1", "oi", curva=ruim)])]))
        assert any("curva" in e for e in erros), (ruim, erros)


def test_aviso_do_canva_pro_texto_em_curva():
    cards = [_card([_texto("p1", "Em curva", curva=60), _texto("p2", "Reto", y=900)])]
    avisos = canva._avisos_do_projeto({"cards": cards})
    (a,) = [a for a in avisos if "curva" in a]
    assert a.startswith("card 1:") and "Em curva" in a and "imagem" in a
    assert not any("Reto" in a for a in avisos)


# ---------------------------------------------------------------- no navegador

@pytest.mark.navegador
def test_curva_aparece_e_a_caixa_medida_contem_o_texto(tmp_path):
    from motor import render
    t = "PALAVRA EM ARCO"
    cards = [_card([_texto("p1", t, curva=-120)], "c1"),     # franze: o meio sobe
             _card([_texto("p1", t, curva=120)], "c2"),      # sorri: o meio desce
             _card([_texto("p1", t)], "c3")]                 # reta
    pasta = _prj(tmp_path, cards)
    with render.Sessao(pasta) as s:
        med = {(m["card"], m["peca"]): m for m in s.medir()}
        saidas = s.png(str(tmp_path / "png"))
    alturas = {}
    for saida, cid in zip(saidas, ("c1", "c2", "c3")):
        m = med[(cid, "p1")]
        with Image.open(saida) as im:
            x0, y0, x1, y1 = _tinta(im)
            # a caixa medida contém a tinta (com 3 px de folga), e não é muito maior que ela
            assert m["x"] - 3 <= x0 and m["y"] - 3 <= y0 and x1 <= m["x"] + m["l"] + 3 and y1 <= m["y"] + m["a"] + 3, (cid, m, (x0, y0, x1, y1))
            if cid != "c3":   # na reta a caixa é a da linha inteira (a entrelinha), como sempre foi
                assert m["l"] * m["a"] <= 1.6 * (x1 - x0) * (y1 - y0), cid
            # o topo da tinta no terço do meio x nos terços das pontas
            terco = (x1 - x0) // 3
            meio = _tinta(im, (x0 + terco, 0, x1 - terco, 1350))[1]
            ponta = _tinta(im, (x0, 0, x0 + terco // 2, 1350))[1]
            alturas[cid] = (meio, ponta, y1 - y0)
        assert m["estoura"] is False and m["linhas"] == 1
    assert alturas["c1"][0] < alturas["c1"][1] - 40, "franzida: o meio fica mais alto que as pontas"
    assert alturas["c2"][0] > alturas["c2"][1] + 40, "sorrindo: o meio fica mais baixo que as pontas"
    assert abs(alturas["c3"][0] - alturas["c3"][1]) < 20, "reta continua reta"
    assert alturas["c1"][2] > alturas["c3"][2] + 60


@pytest.mark.navegador
def test_medir_grava_a_altura_da_curva(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "UMA CURVA", curva=-90), _texto("p2", "UMA CURVA", y=900)])])
    med = {m["peca"]: m for m in render.medir(pasta)}
    gravado = {p["id"]: p for p in projeto.ler(pasta)["cards"][0]["pecas"]}
    assert gravado["p1"]["a"] == pytest.approx(med["p1"]["altura"], abs=0.5)
    assert gravado["p1"]["a"] > gravado["p2"]["a"] + 40
    assert gravado["p1"]["curva"] == -90


@pytest.mark.navegador
def test_curva_maior_que_o_arco_encolhe_sem_perder_letra(tmp_path):
    from motor import render
    longo = "um texto comprido demais pra caber"
    pasta = _prj(tmp_path, [_card([_texto("p1", longo, curva=60, l=300, tam=60)])])
    m = render.medir(pasta)[0]
    assert m["estoura"] is False and m["tam"] < 60      # encolheu até caber: nenhuma letra cortada
    achados = conferir.rodar(pasta)
    (a20,) = [a for a in achados if a["regra"] == "A20"]
    assert a20["nivel"] == "aviso" and "reduziu a letra de 60" in a20["msg"]
    assert "A18" not in [a["regra"] for a in achados]
    # corpo que encolhe abaixo de 30 é o E2 que barra
    corpo = _prj(tmp_path, [_card([_texto("p1", longo + " e mais um pouco", curva=40, l=200, tam=40,
                                          papel="corpo")])], nome="corpo")
    assert "E2" in [a["regra"] for a in conferir.rodar(corpo) if a["nivel"] == "erro"]


@pytest.mark.navegador
def test_sombra_da_curva_e_das_letras_nao_um_bloco(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "SOMBRA", curva=90, cor="#ffffff", apoio="sombra")])])
    with render.Sessao(pasta) as s:
        caixa = next(c for c in s._pagina(1).evaluate("() => CM.caixas()") if c["peca"] == "p1")
        (png,) = s.png(str(tmp_path / "png"))
    with Image.open(png) as im:
        im = im.convert("RGB")
        x, y, l, a = (int(caixa[k]) for k in ("x", "y", "l", "a"))
        for px, py in ((x + 4, y + 4), (x + l - 5, y + 4)):       # cantos de cima, longe das letras do sorriso
            assert min(im.getpixel((px, py))) > 245, (px, py, im.getpixel((px, py)))
        assert min(min(im.getpixel((xx, yy))) for xx in range(x, x + l, 6) for yy in range(y, y + a, 6)) < 200


@pytest.mark.navegador
def test_curva_com_marca_texto_avisa(tmp_path):
    p = _texto("p1", "MARCADO", curva=-60)
    p["trechos"][0]["marca_texto"] = "acento"
    pasta = _prj(tmp_path, [_card([p])])
    assert "A19" in [a["regra"] for a in conferir.rodar(pasta)]


@pytest.mark.navegador
def test_curva_em_duas_linhas(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "LINHA UM\nLINHA DOIS", curva=-80, tam=70)])])
    m = render.medir(pasta)[0]
    assert m["linhas"] == 2 and m["estoura"] is False


@pytest.mark.navegador
def test_conferir_mede_contraste_e_rosto_pela_caixa_da_curva(tmp_path, monkeypatch):
    # contraste: texto branco em curva sobre fundo branco
    branco = _prj(tmp_path, [_card([_texto("p1", "SUMIU", curva=-90, cor="#ffffff")])], nome="branco")
    assert "E3" in [a["regra"] for a in conferir.rodar(branco)]
    # rosto: a foto cobre o card e o rosto está onde o arco passa; afastado, o arco não acusa
    from motor import foto
    analise = {"l": 1080, "a": 1350, "lum_media": 0.5, "pessoa": None,
               "rosto": {"x": 0.42, "y": 0.22, "l": 0.16, "a": 0.08}, "calma": []}
    monkeypatch.setattr(foto, "analisar", lambda pasta, arquivo, **k: analise)
    fundo = {"tipo": "foto", "arquivo": "fotos/f.jpg"}
    sobre = _prj(tmp_path, [_card([_texto("p1", "EM CIMA", curva=-90, y=280, cor="#ffffff")], fundo=fundo)], "sobre")
    longe = _prj(tmp_path, [_card([_texto("p1", "LONGE", curva=-90, y=900, cor="#ffffff")], fundo=fundo)], "longe")
    for pasta in (sobre, longe):
        Image.new("RGB", (1080, 1350), (20, 20, 20)).save(os.path.join(pasta, "fotos", "f.jpg"))
    assert "E1" in [a["regra"] for a in conferir.rodar(sobre)]
    assert "E1" not in [a["regra"] for a in conferir.rodar(longe)]


@pytest.mark.navegador
def test_canva_leva_a_curva_como_imagem(tmp_path):
    pytest.importorskip("fontTools")
    import pymupdf as fitz
    pasta = _prj(tmp_path, [_card([_texto("p1", "ARCO", curva=-100), _texto("p2", "Reto embaixo", y=900, curva=0)])])
    r = canva.gerar(pasta)
    assert any("card 1" in a and "curva" in a for a in r["avisos"])
    with fitz.open(r["pdf"]) as doc:
        pagina = doc[0]
        texto = " ".join(pagina.get_text().split())
        assert "Reto embaixo" in texto and "ARCO" not in texto
        assert len(pagina.get_images()) >= 2   # o fundo e a curva
