import os

import pytest
from PIL import Image

from motor import previa, projeto
from motor.projeto import ErroProjeto
from motor.render import ErroRender


@pytest.fixture(autouse=True)
def _dados(dados):
    return dados


def _prj(tmp_path, ids_papeis):
    pasta = os.path.join(str(tmp_path), "prj")
    cards = [{"id": i, "papel": p, "pecas": [], "fundo": {"tipo": "cor", "cor": "#336699"}} for i, p in ids_papeis]
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


@pytest.mark.navegador
def test_previa_gera_folha_e_cards(tmp_path):
    pasta = _prj(tmp_path, [("c1", "capa"), ("c2", "meio"), ("c3", "fecho")])
    r = previa.gerar(pasta)
    assert r["cards"] == ["previa/c1.jpg", "previa/c2.jpg", "previa/c3.jpg"]
    assert r["folha"] == "previa/folha.jpg"
    for rel in r["cards"]:
        im = Image.open(os.path.join(pasta, rel))
        assert im.size == (540, 675)
    folha = Image.open(os.path.join(pasta, r["folha"]))
    assert folha.size[0] == 5 * (320 + 8) + 8
    assert folha.size[1] > 400  # uma fileira: rótulo + miniatura de 320 x 400
    # fundo escuro nas margens; amarelo do rótulo aparece em algum ponto
    assert all(abs(a - b) <= 6 for a, b in zip(folha.convert("RGB").getpixel((2, 2)), (0x1b, 0x1b, 0x1b)))
    amarelos = [p for p in folha.convert("RGB").crop((8, 8, 328, 40)).getdata()
                if p[0] > 200 and p[1] > 170 and p[2] < 90]
    assert amarelos
    # o card (azul) aparece na miniatura
    px = folha.convert("RGB").getpixel((8 + 160, folha.size[1] - 8 - 200))
    assert abs(px[2] - 0x99) <= 12


@pytest.mark.navegador
def test_previa_sobrescreve_e_limpa_cards_removidos(tmp_path):
    pasta = _prj(tmp_path, [("c1", "capa"), ("c2", "meio"), ("c3", "fecho")])
    previa.gerar(pasta)
    projeto.remover_card(pasta, "c2")
    previa.gerar(pasta)
    assert sorted(os.listdir(os.path.join(pasta, "previa"))) == ["c1.jpg", "c3.jpg", "folha.jpg"]
    assert not os.path.exists(os.path.join(pasta, "exportados"))


@pytest.mark.navegador
def test_previa_seis_cards_quebra_fileira(tmp_path):
    pasta = _prj(tmp_path, [("c%d" % i, "meio") for i in range(1, 7)])
    folha = Image.open(os.path.join(pasta, previa.gerar(pasta)["folha"]))
    assert folha.size[1] > 2 * 400


def test_previa_sem_cards_da_erro_claro(tmp_path):
    pasta = _prj(tmp_path, [])
    with pytest.raises((ErroProjeto, ErroRender)) as e:
        previa.gerar(pasta)
    assert "nenhum card" in str(e.value)
    assert not os.path.exists(os.path.join(pasta, "previa"))
