"""`quadro`: acha o retângulo do post num print de tela (celular claro e escuro, página larga de computador,
print de uma região com folga) e recorta. Os prints são falsos, desenhados aqui: cabeçalho com bolinha e
barra, o post, ícones e linhas de legenda."""

import os

import numpy as np
import pytest
from PIL import Image, ImageDraw

from motor import quadro
from motor.quadro import ErroQuadro

CLARO = (255, 255, 255)
ESCURO = (0, 0, 0)
ACENTO = (217, 164, 65)


def ruido(l, a, semente=7):
    """Uma "foto": ruído colorido de l × a."""
    return Image.fromarray(np.random.default_rng(semente).integers(0, 256, (a, l, 3), dtype=np.uint8))


def linha(d, x, y, fim, tinta):
    """Uma linha de texto falsa: palavras de larguras diferentes até `fim`."""
    larguras = (60, 110, 45, 90, 130, 70)
    i = 0
    while x < fim:
        p = min(larguras[i % len(larguras)], fim - x)
        d.rectangle([x, y, x + p, y + 26], fill=tinta)
        x, i = x + p + 22, i + 1


def tela(interface, post, tamanho, caixa, foto=False, bloco=None):
    """Um print falso. `interface`: cor da tela; `post`: cor do post (ou base do ruído, com `foto`);
    `tamanho`: (l, a) do print; `caixa`: (x, y, l, a) do post; `bloco`: (x, y, l, a) de um retângulo da cor
    da interface dentro do post, em fração do post."""
    l, a = tamanho
    x, y, pl, pa = caixa
    tinta = (38, 38, 38) if sum(interface) > 380 else (245, 245, 245)
    im = Image.new("RGB", tamanho, interface)
    d = ImageDraw.Draw(im)
    # barra de status do celular, ou o menu de ícones à esquerda na página larga
    if l < a:
        d.rectangle([40, int(a * 0.025), 140, int(a * 0.025) + 24], fill=tinta)
        d.rectangle([l - 160, int(a * 0.025), l - 40, int(a * 0.025) + 24], fill=tinta)
    else:
        for i in range(7):
            d.ellipse([60, 120 + i * 140, 120, 180 + i * 140], outline=tinta, width=6)
    # o post
    if foto:
        im.paste(ruido(pl, pa), (x, y))
    else:
        d.rectangle([x, y, x + pl - 1, y + pa - 1], fill=post)
        d.rectangle([x + pl // 10, y + pa // 3, x + pl // 2, y + pa // 3 + pa // 12], fill=(31, 42, 36))
    if bloco:
        bx, by, bl, ba = bloco
        d.rectangle([x + int(bx * pl), y + int(by * pa), x + int((bx + bl) * pl), y + int((by + ba) * pa)],
                    fill=interface)
    # cabeçalho: em cima do post no celular, à direita na página larga
    if l < a:
        cy = y - 90
        d.ellipse([30, cy - 40, 110, cy + 40], fill=(180, 60, 120))
        d.rectangle([130, cy - 14, 420, cy + 14], fill=tinta)
        d.rectangle([l - 80, cy - 6, l - 40, cy + 6], fill=tinta)
        base = y + pa + 40
        for i in range(4):   # ícones
            d.ellipse([30 + i * 90, base, 90 + i * 90, base + 60], outline=tinta, width=6)
        for i in range(3):   # legenda: palavras com espaço entre elas
            linha(d, 30, base + 110 + i * 50, l - 300 + i * 60, tinta)
    else:
        hx = x + pl + 60
        d.ellipse([hx, y + 20, hx + 70, y + 90], fill=(180, 60, 120))
        d.rectangle([hx + 90, y + 40, hx + 400, y + 66], fill=tinta)
        for i in range(8):
            linha(d, hx, y + 160 + i * 50, hx + 700 - (i % 3) * 120, tinta)
        for i in range(4):
            d.ellipse([hx + i * 90, y + pa - 150, hx + 60 + i * 90, y + pa - 90], outline=tinta, width=6)
    return im


def perto(achada, esperada, im):
    tol = 0.015 * max(im.size)
    assert all(abs(a - b) <= tol for a, b in zip(achada, esperada)), (achada, esperada, tol)


# ---------------------------------------------------------------- achar

def test_print_de_celular_claro():
    caixa = (0, 420, 1170, 1462)
    im = tela(CLARO, ACENTO, (1170, 2532), caixa)
    r = quadro.achar(im)
    assert r["como"] == "achado" and r["proporcao"] == "4:5"
    perto(r["caixa"], caixa, im)


def test_print_de_celular_escuro():
    caixa = (0, 380, 1170, 1462)
    im = tela(ESCURO, (244, 239, 230), (1170, 2532), caixa)
    r = quadro.achar(im)
    assert r["como"] == "achado" and r["proporcao"] == "4:5"
    perto(r["caixa"], caixa, im)


def test_post_que_e_foto():
    caixa = (0, 420, 1170, 1170)
    im = tela(CLARO, None, (1170, 2532), caixa, foto=True)
    r = quadro.achar(im)
    assert r["proporcao"] == "1:1"
    perto(r["caixa"], caixa, im)


@pytest.mark.parametrize("interface", [CLARO, ESCURO])
def test_post_com_bloco_da_cor_da_interface_dentro(interface):
    caixa = (0, 420, 1170, 1462)
    im = tela(interface, ACENTO, (1170, 2532), caixa, bloco=(0.15, 0.45, 0.7, 0.35))
    r = quadro.achar(im)
    assert r["proporcao"] == "4:5"
    perto(r["caixa"], caixa, im)


@pytest.mark.parametrize("interface", [CLARO, (18, 18, 18)])
def test_pagina_larga_de_computador(interface):
    caixa = (700, 300, 936, 1170)
    im = tela(interface, ACENTO, (2880, 1620), caixa)
    r = quadro.achar(im)
    assert r["como"] == "achado" and r["proporcao"] == "4:5"
    perto(r["caixa"], caixa, im)


@pytest.mark.parametrize("folga", [(30, 24, 30, 90), (20, 20, 20, 20)], ids=["desigual", "igual"])
def test_print_de_regiao_com_folga(folga):
    """Print só da região do quadro, com folga em volta. Com folga igual dos quatro lados o print fica quase
    4:5 e mesmo assim a folga sai."""
    e, c, d, b = folga
    caixa = (e, c, 1080, 1350)
    im = Image.new("RGB", (e + 1080 + d, c + 1350 + b), CLARO)
    im.paste(ruido(1080, 1350), (e, c))
    r = quadro.achar(im)
    assert r["como"] == "achado" and r["proporcao"] == "4:5"
    perto(r["caixa"], caixa, im)


def _moldura():
    im = Image.new("RGB", (1080, 1350), ACENTO)
    ImageDraw.Draw(im).rectangle([24, 24, 1055, 1325], fill=(244, 239, 230))
    return im


def _janela():
    """Card branco com uma foto em janela 4:5 no meio: a janela não é o quadro."""
    im = Image.new("RGB", (1080, 1350), CLARO)
    im.paste(ruido(864, 1080, 3), (108, 100))
    return im


@pytest.mark.parametrize("fazer", [
    lambda: ruido(1080, 1350),
    lambda: Image.new("RGB", (1080, 1080), ACENTO),
    lambda: Image.new("RGB", (1080, 1440), (31, 42, 36)),
    _moldura,
    _janela,
], ids=["foto-4:5", "liso-1:1", "liso-3:4", "moldura", "janela-em-fundo-branco"])
def test_imagem_que_ja_e_o_quadro_fica_inteira(fazer):
    im = fazer()
    r = quadro.achar(im)
    assert r["como"] == "inteiro"
    assert r["caixa"] == (0, 0) + im.size
    assert r["proporcao"] == quadro.proporcao_de(*im.size)


@pytest.mark.parametrize("interface", [CLARO, ESCURO])
def test_post_da_cor_da_interface_pede_a_caixa(interface):
    caixa = (0, 420, 1170, 1462)
    im = tela(interface, interface, (1170, 2532), caixa)
    with pytest.raises(ErroQuadro) as e:
        quadro.achar(im)
    assert "--caixa" in str(e.value)


def test_interface_que_nao_e_lisa_pede_a_caixa():
    rnd = np.random.default_rng(5)
    im = Image.fromarray(rnd.integers(0, 256, (1600, 900, 3), dtype=np.uint8))
    with pytest.raises(ErroQuadro) as e:
        quadro.achar(im)
    assert "--caixa" in str(e.value)


def test_proporcao_de():
    assert quadro.proporcao_de(1080, 1350) == "4:5"
    assert quadro.proporcao_de(1080, 1440) == "3:4"
    assert quadro.proporcao_de(1000, 1015) == "1:1"
    assert quadro.proporcao_de(1080, 1920) is None
    assert quadro.proporcao_de(1000, 1300, folga=0.03) == "3:4"


# ---------------------------------------------------------------- caixa à mão e proporção

def test_caixa_em_fracao():
    assert quadro.caixa_de_fracao("0.05,0.12,0.90,0.70", 1000, 2000) == (50, 240, 900, 1400)
    assert quadro.caixa_de_fracao(" 0, 0 , 1, 1 ", 1170, 2532) == (0, 0, 1170, 2532)


@pytest.mark.parametrize("texto", ["1.2,0,0.5,0.5", "-0.1,0,0.5,0.5", "0,0,0.5", "a,b,c,d", "0.6,0,0.5,0.5",
                                   "0,0,0,0.5", "", "0,0,0.5,0.5,0.1", "nan,0,0.5,0.5"])
def test_caixa_invalida(texto):
    with pytest.raises(ErroQuadro) as e:
        quadro.caixa_de_fracao(texto, 1000, 2000)
    assert "--caixa" in str(e.value)


def test_proporcao_ajusta_ate_6_por_cento_e_recusa_alem():
    # post de 1000 × 1300 (0,77): pra 4:5 a altura cai pra 1250, 3,8% a menos, cortados por igual
    im = tela(CLARO, ACENTO, (1170, 2532), (85, 420, 1000, 1300))
    r = quadro.achar(im, proporcao="4:5")
    assert r["proporcao"] == "4:5"
    x, y, l, a = r["caixa"]
    assert abs(l / a - 0.8) < 0.005
    perto(r["caixa"], (85, 445, 1000, 1250), im)
    # post quadrado pra 4:5: 20% a menos na largura, é recusado
    im = tela(CLARO, ACENTO, (1170, 2532), (85, 420, 1000, 1000))
    with pytest.raises(ErroQuadro) as e:
        quadro.achar(im, proporcao="4:5")
    assert "--caixa" in str(e.value) or "--proporcao" in str(e.value)


def _salvar(im, pasta, nome):
    caminho = os.path.join(str(pasta), nome)
    im.save(caminho)
    return caminho


def test_recortar_grava_na_ordem(tmp_path):
    a = _salvar(tela(CLARO, ACENTO, (1170, 2532), (0, 420, 1170, 1462)), tmp_path, "b.png")
    b = _salvar(tela(ESCURO, (244, 239, 230), (1170, 2532), (0, 400, 1170, 1462)), tmp_path, "a.png")
    destino = tmp_path / "saida"
    destino.mkdir()
    r = quadro.recortar([a, b], str(destino))
    assert [x["arquivo"] for x in r] == [str(destino / "001.jpg"), str(destino / "002.jpg")]
    assert [x["origem"] for x in r] == [a, b]
    assert all(x["como"] == "achado" and x["proporcao"] == "4:5" for x in r)
    with Image.open(r[0]["arquivo"]) as im:
        assert abs(im.size[0] / im.size[1] - 0.8) < 0.02
        assert im.format == "JPEG"


def test_recortar_com_caixa_e_proporcao(tmp_path):
    a = _salvar(tela(CLARO, ACENTO, (1000, 2000), (0, 400, 1000, 1250)), tmp_path, "01.png")
    destino = tmp_path / "saida"
    destino.mkdir()
    r = quadro.recortar([a], str(destino), caixa="0,0.2,1,0.625")
    assert r[0]["caixa"] == (0, 400, 1000, 1250) and r[0]["como"] == "caixa" and r[0]["proporcao"] == "4:5"
    r = quadro.recortar([a], str(destino), caixa="0,0.2,1,0.64", proporcao="4:5")
    assert r[0]["caixa"][2:] == (1000, 1250)


def test_caixa_com_prints_de_tamanhos_diferentes_e_erro(tmp_path):
    a = _salvar(Image.new("RGB", (1170, 2532), ACENTO), tmp_path, "01.png")
    b = _salvar(Image.new("RGB", (1080, 2400), ACENTO), tmp_path, "02.png")
    destino = tmp_path / "saida"
    destino.mkdir()
    with pytest.raises(ErroQuadro) as e:
        quadro.recortar([a, b], str(destino), caixa="0,0.2,1,0.5")
    assert "mesmo tamanho" in str(e.value)
    assert os.listdir(str(destino)) == []


def test_erro_cita_o_arquivo(tmp_path):
    a = _salvar(tela(CLARO, CLARO, (1170, 2532), (0, 420, 1170, 1462)), tmp_path, "03.png")
    destino = tmp_path / "saida"
    destino.mkdir()
    with pytest.raises(ErroQuadro) as e:
        quadro.recortar([a], str(destino))
    assert "03.png" in str(e.value) and "--caixa" in str(e.value)


# ---------------------------------------------------------------- recorte duvidoso vira pedido de caixa

def _post_legenda_e_bloco(interface, altura_bloco, foto):
    """O caso da revisão: celular 1170 × 2527, post 739 × 985 em (215, 348), uma barra de legenda curta e,
    no pé, um bloco liso da largura do post (o começo do post seguinte)."""
    x, y, l, a = 215, 348, 739, 985
    im = Image.new("RGB", (1170, 2527), interface)
    d = ImageDraw.Draw(im)
    tinta = (38, 38, 38) if sum(interface) > 380 else (245, 245, 245)
    if foto:
        im.paste(ruido(l, a), (x, y))
    else:
        d.rectangle([x, y, x + l - 1, y + a - 1], fill=ACENTO)
    d.rectangle([x, y + a + 40, x + 300, y + a + 66], fill=tinta)
    d.rectangle([x, 2527 - altura_bloco, x + l - 1, 2526], fill=(120, 140, 160))
    return im


@pytest.mark.parametrize("interface", [CLARO, ESCURO])
@pytest.mark.parametrize("foto", [True, False], ids=["foto", "liso"])
def test_post_com_legenda_e_bloco_no_pe_pede_a_caixa(interface, foto):
    for altura in range(100, 1001, 100):
        with pytest.raises(ErroQuadro) as e:
            quadro.achar(_post_legenda_e_bloco(interface, altura, foto))
        assert "--caixa=" in str(e.value), altura


def test_post_com_legenda_colada_pede_a_caixa():
    """Post 4:5 com a legenda logo embaixo, quase da largura dele: post + vão + legenda dá quase 3:4, e o vão
    da cor da interface atravessando a caixa denuncia."""
    im = Image.new("RGB", (1170, 2527), CLARO)
    d = ImageDraw.Draw(im)
    im.paste(ruido(737, 921), (284, 523))
    d.rectangle([284, 523 + 921 + 40, 284 + 730, 523 + 921 + 66], fill=(38, 38, 38))
    with pytest.raises(ErroQuadro, match="vão"):
        quadro.achar(im)


def test_caixa_achada_alta_demais_e_erro():
    """Print de região (folga lisa) de uma imagem 1:2: mesmo de região, alto demais não é quadro de post."""
    im = Image.new("RGB", (640, 1240), CLARO)
    im.paste(ruido(600, 1200), (20, 20))
    with pytest.raises(ErroQuadro, match="alto demais"):
        quadro.achar(im)


def test_print_de_regiao_de_proporcao_livre_ainda_passa():
    im = Image.new("RGB", (1040, 840), CLARO)       # um post 5:4 deitado, recortado de perto
    im.paste(ruido(1000, 800), (20, 20))
    r = quadro.achar(im)
    assert r["como"] == "achado" and r["proporcao"] == "livre"
    perto(r["caixa"], (20, 20, 1000, 800), im)


def test_recortar_respeita_a_rotacao_do_exif(tmp_path):
    """Print de celular gravado deitado com a etiqueta de girar: o recorte vê a imagem em pé."""
    im = ruido(1350, 1080)                          # deitado; com Orientation 6 é exibido 1080 × 1350
    exif = Image.Exif()
    exif[0x0112] = 6
    arquivo = str(tmp_path / "girado.jpg")
    im.save(arquivo, "JPEG", exif=exif.tobytes())
    (tmp_path / "saida").mkdir()
    r = quadro.recortar([arquivo], str(tmp_path / "saida"))
    assert r[0]["como"] == "inteiro" and r[0]["proporcao"] == "4:5"
    with Image.open(r[0]["arquivo"]) as feito:
        assert feito.size == (1080, 1350)
