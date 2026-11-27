"""A prova de estilo: a amostra com fotos de mentira no projeto e o lado a lado com a referência. E o material
da marca de mentira que a prova manual usa (prints de celular, PDF com texto, servidor local)."""

import importlib.util
import json
import os
import urllib.request

import numpy as np
import pymupdf
import pytest
from PIL import Image

from motor import cli, marca, projeto, prova, quadro, referencia
from motor.referencia import ErroReferencia

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("marca_de_mentira", os.path.join(RAIZ, "tools", "marca_de_mentira.py"))
mentira = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mentira)

MARCA = "Loja Verde"


def pasta_de_imagens(pasta, cores, tamanho=(80, 100), nomes=None):
    pasta.mkdir()
    nomes = nomes or ["%02d.png" % i for i in range(1, len(cores) + 1)]
    for nome, cor in zip(nomes, cores):
        Image.new("RGB", tamanho, cor).save(str(pasta / nome))
    return str(pasta)


def guardar_carrossel(tmp_path, n, rotulo):
    pasta = tmp_path / ("carrossel-%d" % n)
    pasta.mkdir()
    for i, card in enumerate(mentira.carrossel(n), 1):
        card.save(str(pasta / ("%02d.png" % i)))
    return referencia.guardar(MARCA, [str(pasta)], rotulo=rotulo)


def novo_projeto(tmp_path):
    return projeto.novo(str(tmp_path), "amostra")


# ---------------------------------------------------------------- comparar

def test_comparar_monta_uma_linha_por_pasta(tmp_path):
    a = pasta_de_imagens(tmp_path / "a", ["#ff0000", "#00ff00", "#0000ff"])
    b = pasta_de_imagens(tmp_path / "b", ["#ffff00", "#00ffff"])
    saida = str(tmp_path / "lado.jpg")
    tamanho = prova.comparar(saida, [("referência", prova.imagens_de(a)), ("amostra", prova.imagens_de(b))])
    L, M, R = prova.MINIATURA_L, prova.MARGEM, prova.ROTULO_A
    alt = round(L * 100 / 80)
    assert tamanho == (M + 3 * (L + M), M + 2 * (R + alt + M))
    with Image.open(saida) as im:
        assert im.size == tamanho
        px = im.convert("RGB")
        primeiro = px.getpixel((M + L // 2, M + R + alt // 2))
        segundo_da_b = px.getpixel((M + L + M + L // 2, M + R + alt + M + R + alt // 2))
        assert primeiro[0] > 200 and primeiro[1] < 60 and primeiro[2] < 60
        assert segundo_da_b[0] < 60 and segundo_da_b[1] > 200 and segundo_da_b[2] > 200
        assert px.getpixel((M + 2 * (L + M) + L // 2, M + R + alt + M + R + alt // 2)) == \
            px.getpixel((1, 1))                           # a linha b só tem duas: o lugar da terceira é fundo


def test_comparar_nao_estica_proporcao_diferente(tmp_path):
    a = pasta_de_imagens(tmp_path / "a", ["#ff0000"], tamanho=(100, 100))
    b = pasta_de_imagens(tmp_path / "b", ["#00ff00"], tamanho=(80, 100))
    saida = str(tmp_path / "lado.jpg")
    prova.comparar(saida, [("quadrada", prova.imagens_de(a)), ("retrato", prova.imagens_de(b))])
    L, M, R = prova.MINIATURA_L, prova.MARGEM, prova.ROTULO_A
    with Image.open(saida) as im:
        px = im.convert("RGB")
        abaixo_da_quadrada = px.getpixel((M + L // 2, M + R + L + 20))
        assert abaixo_da_quadrada == px.getpixel((1, 1)), "a quadrada foi esticada até a altura da retrato"
        dentro_da_retrato = px.getpixel((M + L // 2, M + R + L + M + R + round(L * 1.25) - 10))
        assert dentro_da_retrato[1] > 200


def test_comparar_ignora_a_folha_e_ordena_natural(tmp_path):
    pasta = pasta_de_imagens(tmp_path / "a", ["#ff0000", "#00ff00", "#0000ff", "#ffffff", "#000000"],
                             nomes=["p10.jpg", "p2.jpg", "p1.png", "folha_001-020.jpg", ".escondida.png"])
    (tmp_path / "a" / "notas.txt").write_text("x")
    assert [os.path.basename(c) for c in prova.imagens_de(pasta)] == ["p1.png", "p2.jpg", "p10.jpg"]


def test_intervalo_escolhe_as_paginas(tmp_path):
    pasta = pasta_de_imagens(tmp_path / "a", ["#ff0000"] * 6)
    assert [os.path.basename(c) for c in prova.imagens_de(pasta, (2, 4))] == ["02.png", "03.png", "04.png"]
    for ruim in ((0, 2), (5, 7), (4, 2)):
        with pytest.raises(ErroReferencia, match="intervalo"):
            prova.imagens_de(pasta, ruim)


def test_comparar_com_pasta_vazia_e_erro(tmp_path):
    (tmp_path / "vazia").mkdir()
    with pytest.raises(ErroReferencia, match="não tem imagem"):
        prova.imagens_de(str(tmp_path / "vazia"))
    with pytest.raises(ErroReferencia, match="não achei"):
        prova.imagens_de(str(tmp_path / "nao-existe"))
    a = pasta_de_imagens(tmp_path / "a", ["#ff0000"])
    with pytest.raises(ErroReferencia, match="duas linhas"):
        prova.comparar(str(tmp_path / "x.jpg"), [("só uma", prova.imagens_de(a))])
    with pytest.raises(ErroReferencia, match="sem imagem"):
        prova.comparar(str(tmp_path / "x.jpg"), [("a", prova.imagens_de(a)), ("b", [])])
    with pytest.raises(ErroReferencia, match=".jpg"):
        prova.comparar(str(tmp_path / "x.png"), [("a", prova.imagens_de(a)), ("b", prova.imagens_de(a))])
    assert not os.path.exists(str(tmp_path / "x.jpg"))


def test_comparar_nao_escreve_atraves_de_atalho(tmp_path):
    a = pasta_de_imagens(tmp_path / "a", ["#ff0000"])
    alvo = tmp_path / "importante.jpg"
    alvo.write_bytes(b"nao mexa")
    saida = tmp_path / "lado.jpg"
    os.symlink(str(alvo), str(saida))
    prova.comparar(str(saida), [("a", prova.imagens_de(a)), ("b", prova.imagens_de(a))])
    assert alvo.read_bytes() == b"nao mexa"
    assert not os.path.islink(str(saida)) and Image.open(str(saida)).format == "JPEG"


# ---------------------------------------------------------------- amostra

def test_amostra_grava_fotos_de_mentira_no_projeto(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    prj = novo_projeto(tmp_path)
    paginas = prova.amostra(MARCA, "post-1", prj)
    assert [p["pagina"] for p in paginas] == [1, 2, 3, 4, 5]
    assert [p["forma"] for p in paginas] == [c["forma"] for c in mentira.ESPEC["carrosseis"][1]]
    assert [p["foto"] for p in paginas] == ["fotos/amostra-01.jpg", "fotos/amostra-02.jpg", None,
                                            "fotos/amostra-04.jpg", None]
    medidas = referencia.medidas(MARCA, "post-1")
    for p, m in zip(paginas, medidas):
        assert p["texto"] is None                               # referência de imagem: o texto se lê na página
        assert os.path.isfile(p["imagem"]) and p["imagem"].endswith("p%03d.jpg" % p["pagina"])
        if p["foto"] is None:
            continue
        caixa = m["imagem"]["foto"]["caixa"]
        with Image.open(os.path.join(prj, p["foto"])) as im:
            assert im.width / im.height == pytest.approx(caixa["l"] * 1080 / (caixa["a"] * 1350), rel=0.03)
            lum = np.asarray(im.convert("L"), dtype=float).mean() / 255
        assert lum == pytest.approx(m["imagem"]["foto"]["lum"], abs=0.06)
    # de novo: substitui, não acumula amostra-01-2.jpg
    prova.amostra(MARCA, "post-1", prj, (1, 2))
    assert sorted(os.listdir(os.path.join(prj, "fotos"))) == ["amostra-01.jpg", "amostra-02.jpg", "amostra-04.jpg"]


def test_amostra_nao_copia_pixel_da_referencia(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    prj = novo_projeto(tmp_path)
    prova.amostra(MARCA, "post-1", prj, (2, 2))
    with Image.open(os.path.join(prj, "fotos", "amostra-02.jpg")) as im:
        falsa = np.asarray(im.convert("RGB"), dtype=int)
    referencia_ = np.asarray(Image.open(os.path.join(dados, "marcas", marca.slug(MARCA), "referencias", "post-1",
                                                     "paginas", "p002.jpg")).convert("RGB"), dtype=int)
    viva = referencia_[:, referencia_.shape[1] // 2 + 10:]       # a foto do card partido, à direita
    saturacao = lambda a: (a.max(axis=2) - a.min(axis=2)).mean()   # noqa: E731
    assert saturacao(viva) > 40
    assert saturacao(falsa) < 6, "a foto de mentira tem cor: veio pixel da referência?"


def test_amostra_traz_o_texto_do_pdf(dados, tmp_path):
    caminho = mentira.pdf(str(tmp_path / "carrossel-1.pdf"))
    referencia.guardar(MARCA, [caminho], rotulo="feed")
    prj = novo_projeto(tmp_path)
    paginas = prova.amostra(MARCA, "feed", prj)
    assert paginas[0]["texto"] == ["Rotina", "o que muda quando", "você começa cedo", "@suamarca"]
    assert paginas[4]["texto"][:2] == ["Gostou?", "Tem mais amanhã"]
    assert paginas[0]["foto"] == "fotos/amostra-01.jpg"


def test_amostra_em_pasta_que_nao_e_projeto_e_erro(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    with pytest.raises(ErroReferencia, match="cm novo"):
        prova.amostra(MARCA, "post-1", str(tmp_path))
    assert not os.path.exists(str(tmp_path / "fotos"))
    with pytest.raises(ErroReferencia, match="cm referencia listar"):
        prova.amostra(MARCA, "nao-tem", novo_projeto(tmp_path))


# ---------------------------------------------------------------- a linha de comando

def test_cli_amostra_e_comparar(dados, tmp_path, capsys):
    guardar_carrossel(tmp_path, 1, "post-1")
    prj = novo_projeto(tmp_path)
    assert cli.main(["referencia", "amostra", MARCA, "post-1", prj, "--paginas", "2-3"]) == 0
    linhas = capsys.readouterr().out.splitlines()
    assert len(linhas) == 2
    assert linhas[0].startswith("p2 card-partido: foto fotos/amostra-02.jpg") and "leia o texto em" in linhas[0]
    assert linhas[1].startswith("p3 tipografia: sem foto")

    paginas = os.path.join(dados, "marcas", marca.slug(MARCA), "referencias", "post-1", "paginas")
    amostras = pasta_de_imagens(tmp_path / "exportados", ["#ff0000"] * 3)
    saida = str(tmp_path / "lado-a-lado.jpg")
    assert cli.main(["referencia", "comparar", saida, "referência=%s#2-4" % paginas, "amostra=%s" % amostras]) == 0
    assert capsys.readouterr().out.strip() == saida
    with Image.open(saida) as im:
        assert im.size[0] == prova.MARGEM + 3 * (prova.MINIATURA_L + prova.MARGEM)

    assert cli.main(["referencia", "comparar", saida, "referência=%s" % paginas]) == 2          # uma linha só
    assert "duas" in capsys.readouterr().err
    assert cli.main(["referencia", "comparar", saida, "sem-igual", "amostra=%s" % amostras]) == 2
    assert "nome=pasta" in capsys.readouterr().err
    assert cli.main(["referencia", "comparar", saida, "a=%s#9-12" % paginas, "b=%s" % amostras]) == 2
    assert cli.main(["referencia", "amostra", MARCA, "post-1", str(tmp_path)]) == 2


# ---------------------------------------------------------------- o material da marca de mentira

def test_prints_de_celular_sao_recortados_no_quadro(tmp_path):
    mentira.main(str(tmp_path), prints=True)
    for n in (1, 2):
        nomes = sorted(os.listdir(str(tmp_path / ("prints-%d" % n))))
        assert nomes == ["01.png", "02.png", "03.png", "04.png", "05.png"]
        for nome in nomes:
            with Image.open(str(tmp_path / ("prints-%d" % n) / nome)) as im:
                achado = quadro.achar(im.convert("RGB"))
            x, y, l, a = achado["caixa"]
            assert achado["proporcao"] == "4:5", (n, nome, achado)
            # no tamanho real, não na imagem reduzida da análise: erro de poucos px
            assert abs(y - mentira.TOPO_DO_POST) <= 3 and x <= 3 and l >= mentira.TELA[0] - 6, achado


def test_moldura_medida_no_print_recortado_bate_com_a_marca(dados, tmp_path):
    """A prova manual mostrou a moldura de 24 px medida com 20 nos prints: o recorte comia a borda do post."""
    mentira.main(str(tmp_path), prints=True)
    r = referencia.guardar(MARCA, [str(p) for p in quadro_recortado(tmp_path / "prints-1")], rotulo="post-1")
    mold = r["resumo"]["imagem"]["moldura"]
    assert mold["paginas"] == [3, 4] and abs(mold["esp"] - mentira.MOLDURA) <= 3, mold


def quadro_recortado(pasta):
    destino = pasta.parent / (pasta.name + "-recortado")
    destino.mkdir()
    feitos = quadro.recortar(sorted(str(p) for p in pasta.iterdir()), str(destino))
    return [f["arquivo"] for f in feitos]


def test_pdf_tem_o_texto_de_verdade(tmp_path):
    caminho = mentira.pdf(str(tmp_path / "c.pdf"))
    doc = pymupdf.open(caminho)
    try:
        assert doc.page_count == 5
        spans = [s for b in doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]]
    finally:
        doc.close()
    rotina = next(s for s in spans if s["text"] == "Rotina")
    assert "ArchivoBlack" in rotina["font"] and rotina["size"] == pytest.approx(160 * 0.75)


def test_servir_entrega_a_pagina_com_og_image_e_as_imagens(tmp_path):
    mentira.main(str(tmp_path))
    servidor, enderecos = mentira.servir(str(tmp_path))
    try:
        with urllib.request.urlopen(enderecos["pagina"], timeout=5) as r:
            assert 'property="og:image"' in r.read().decode("utf-8")
        with urllib.request.urlopen(enderecos["imagem"], timeout=5) as r:
            assert r.read(8) == b"\x89PNG\r\n\x1a\n"
    finally:
        servidor.shutdown()
        servidor.server_close()
    assert enderecos["pagina"].startswith("http://127.0.0.1:")
