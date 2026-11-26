"""`cm furo`: a caixa da parte transparente de um PNG de moldura, em px do card."""

import json
import os

import numpy as np
import pytest
from PIL import Image

from motor import cli, furo, projeto
from motor.foto import ErroFoto

MOLDURA = "marca/elementos/moldura.png"


@pytest.fixture
def prj(tmp_path):
    p = str(tmp_path / "prj")
    projeto.gravar(p, {"versao": 1, "nome": "teste", "cards": []})
    os.makedirs(os.path.join(p, "marca", "elementos"))
    return p


def _gravar(prj, alfa, nome=MOLDURA):
    """Grava um PNG cinza com o canal alfa dado (matriz alto x largo, 0 a 255)."""
    alfa = np.asarray(alfa, dtype="uint8")
    rgba = np.dstack([np.full(alfa.shape, 120, "uint8")] * 3 + [alfa])
    caminho = os.path.join(prj, nome)
    Image.fromarray(rgba).save(caminho)
    return caminho


def _cheia(larg=1080, alt=1350):
    return np.full((alt, larg), 255, "uint8")


def _elipse(alfa, cx, cy, rx, ry, valor=0):
    y, x = np.mgrid[0:alfa.shape[0], 0:alfa.shape[1]]
    alfa[((x - cx) / float(rx)) ** 2 + ((y - cy) / float(ry)) ** 2 <= 1] = valor
    return alfa


def test_furo_retangular_no_tamanho_do_card(prj):
    alfa = _cheia()
    alfa[300:800, 200:800] = 0
    _gravar(prj, alfa)
    r = furo.medir(prj, MOLDURA)
    assert (r["x"], r["y"], r["l"], r["a"]) == (200, 300, 600, 500)
    assert r["arquivo"] == MOLDURA
    assert [(q["em"], q["y"], q["x"], q["l"]) for q in r["larguras"]] == \
        [(0.25, 425, 200, 600), (0.5, 550, 200, 600), (0.75, 675, 200, 600)]


def test_furo_organico_tem_largura_diferente_em_cada_altura(prj):
    """Arquivo com metade do tamanho do card: as medidas saem em px do card. A região maior ganha da menor."""
    alfa = _cheia(540, 675)
    _elipse(alfa, 270, 300, 200, 150)          # o furo
    _elipse(alfa, 60, 620, 30, 30)             # um buraco pequeno no canto, que não é o furo
    _gravar(prj, alfa)
    r = furo.medir(prj, MOLDURA)
    assert abs(r["x"] - 140) <= 2 and abs(r["y"] - 300) <= 2 and abs(r["l"] - 800) <= 4 and abs(r["a"] - 600) <= 4
    quarto, meio, tres_quartos = r["larguras"]
    assert abs(meio["l"] - 800) <= 4 and abs(meio["x"] - 140) <= 2
    assert abs(quarto["l"] - 693) <= 6 and abs(tres_quartos["l"] - 693) <= 6      # corda da elipse a meia altura do raio
    assert quarto["l"] < meio["l"] > tres_quartos["l"]
    assert quarto["x"] > meio["x"] and quarto["y"] < meio["y"] < tres_quartos["y"]


def test_furo_concavo_mede_de_ponta_a_ponta_na_linha(prj):
    """Furo em U: na altura em que ele tem dois braços, a largura vai do começo de um ao fim do outro."""
    alfa = _cheia()
    alfa[200:1000, 200:400] = 0
    alfa[200:1000, 700:900] = 0
    alfa[800:1000, 200:900] = 0
    _gravar(prj, alfa)
    r = furo.medir(prj, MOLDURA)
    assert (r["x"], r["y"], r["l"], r["a"]) == (200, 200, 700, 800)
    assert [(q["x"], q["l"]) for q in r["larguras"]] == [(200, 700)] * 3


def test_o_que_conta_como_furo_e_alfa_abaixo_de_16(prj):
    alfa = _cheia()
    alfa[100:400, 100:400] = 16                # quase transparente, mas ainda desenha: não é furo
    alfa[600:800, 500:900] = 15
    _gravar(prj, alfa)
    r = furo.medir(prj, MOLDURA)
    assert (r["x"], r["y"], r["l"], r["a"]) == (500, 600, 400, 200)


def test_arquivo_fora_da_proporcao_do_card_e_medido_como_e_desenhado(prj):
    """O desenho aparece inteiro e centrado na caixa do card: um quadrado de 540 fica em 1080 x 1080, com y de 135."""
    alfa = _cheia(540, 540)
    alfa[100:200, 50:150] = 0
    _gravar(prj, alfa)
    r = furo.medir(prj, MOLDURA)
    assert (r["x"], r["y"], r["l"], r["a"]) == (100, 335, 200, 200)
    assert "540 x 540" in furo.descrever(r)


@pytest.mark.parametrize("modo", ["opaco", "sem-alfa", "jpg"])
def test_arquivo_sem_transparencia_da_erro_claro(prj, modo):
    nome = "marca/elementos/cheia." + ("jpg" if modo == "jpg" else "png")
    if modo == "opaco":
        _gravar(prj, _cheia(), nome)
    else:
        Image.new("RGB", (1080, 1350), "#808080").save(os.path.join(prj, nome))
    with pytest.raises(ErroFoto) as e:
        furo.medir(prj, nome)
    assert "transparente" in str(e.value) and "cheia" in str(e.value)


def test_png_de_paleta_com_transparencia_tambem_vale(prj):
    im = Image.new("P", (216, 270), 1)
    im.putpalette([0, 0, 0, 120, 120, 120])
    im.paste(0, (40, 60, 140, 160))                        # o índice 0 é o transparente
    im.save(os.path.join(prj, MOLDURA), transparency=0)
    r = furo.medir(prj, MOLDURA)
    assert (r["x"], r["y"], r["l"], r["a"]) == (200, 300, 500, 500)


def test_so_abre_arquivo_de_dentro_do_projeto(prj, tmp_path):
    fora = tmp_path / "fora.png"
    alfa = _cheia(108, 135)
    alfa[20:60, 20:60] = 0
    Image.fromarray(np.dstack([alfa] * 4)).save(fora)
    for caminho in (str(fora), "../fora.png", os.path.join(prj, "..", "fora.png")):
        with pytest.raises(ErroFoto) as e:
            furo.medir(prj, caminho)
        assert "fora" in str(e.value), caminho
    os.symlink(str(fora), os.path.join(prj, "marca", "elementos", "atalho.png"))
    with pytest.raises(ErroFoto) as e:
        furo.medir(prj, "marca/elementos/atalho.png")
    assert "fora" in str(e.value)
    with pytest.raises(ErroFoto) as e:
        furo.medir(prj, "marca/elementos/nao-existe.png")
    assert "não achei" in str(e.value)
    (tmp_path / "prj" / "marca" / "elementos" / "texto.png").write_text("não sou imagem")
    with pytest.raises(ErroFoto) as e:
        furo.medir(prj, "marca/elementos/texto.png")
    assert "texto.png" in str(e.value)


def test_aceita_o_caminho_inteiro_de_um_arquivo_do_projeto(prj, tmp_path, monkeypatch):
    alfa = _cheia()
    alfa[300:800, 200:800] = 0
    caminho = _gravar(prj, alfa)
    assert furo.medir(prj, caminho)["arquivo"] == MOLDURA            # absoluto, dentro do projeto
    monkeypatch.chdir(tmp_path)
    assert furo.medir(prj, os.path.join("prj", MOLDURA))["arquivo"] == MOLDURA      # relativo à pasta atual
    assert furo.medir(prj, "./" + MOLDURA)["l"] == 600


def test_cli_furo(prj, capsys):
    alfa = _cheia()
    alfa[300:800, 200:800] = 0
    _gravar(prj, alfa)
    assert cli.main(["furo", prj, MOLDURA]) == 0
    linhas = capsys.readouterr().out.splitlines()
    assert len(linhas) == 4
    assert all(t in linhas[0] for t in ("x 200", "y 300", "l 600", "a 500", "px do card"))
    assert "um quarto" in linhas[1] and "meio" in linhas[2] and "três quartos" in linhas[3]
    assert all("600" in l for l in linhas[1:])
    assert cli.main(["furo", prj, MOLDURA, "--json"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d == furo.medir(prj, MOLDURA) and set(d) == {"arquivo", "x", "y", "l", "a", "larguras", "imagem"}
    assert d["imagem"] == {"l": 1080, "a": 1350}


def test_cli_furo_erros_saem_com_2(prj, tmp_path, capsys):
    Image.new("RGB", (1080, 1350), "#808080").save(os.path.join(prj, "marca", "elementos", "cheia.png"))
    assert cli.main(["furo", prj, "marca/elementos/cheia.png"]) == 2
    saida = capsys.readouterr()
    assert "transparente" in saida.err and saida.out == ""
    assert cli.main(["furo", prj, "marca/elementos/nao-existe.png"]) == 2
    assert "não achei" in capsys.readouterr().err
    assert cli.main(["furo", str(tmp_path / "nao-e-projeto"), MOLDURA]) == 2
    assert "projeto" in capsys.readouterr().err


@pytest.mark.navegador
@pytest.mark.parametrize("tamanho", [(540, 675), (540, 540)])
def test_a_caixa_medida_e_onde_o_furo_aparece_no_card_desenhado(prj, dados, tamanho):
    """Prova com o desenhador: dentro da caixa que o `furo` devolve aparece o fundo; logo fora dela, a moldura."""
    from motor import render
    larg, alt = tamanho
    alfa = _cheia(larg, alt)
    alfa[120:400, 90:430] = 0
    _gravar(prj, alfa)
    projeto.gravar(prj, {"versao": 1, "nome": "teste", "cards": [{
        "id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "#ff0000"},
        "pecas": [{"id": "p1", "tipo": "desenho", "x": 0, "y": 0, "l": 1080, "a": 1350, "arquivo": MOLDURA}]}]})
    r = furo.medir(prj, MOLDURA)
    (png,) = render.png(prj)
    card = Image.open(png).convert("RGB")
    vermelho, cinza = (255, 0, 0), (120, 120, 120)
    x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["l"], r["y"] + r["a"]
    for ponto in ((x0 + 3, y0 + 3), (x1 - 4, y0 + 3), (x0 + 3, y1 - 4), (x1 - 4, y1 - 4)):
        assert card.getpixel(ponto) == vermelho, ponto        # os quatro cantos de dentro do furo
    for ponto in ((x0 - 4, y0 + 20), (x1 + 3, y0 + 20), (x0 + 20, y0 - 4), (x0 + 20, y1 + 3)):
        assert card.getpixel(ponto) == cinza, ponto           # logo fora dele, a moldura
