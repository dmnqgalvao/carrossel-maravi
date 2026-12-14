"""Peças prontas da colagem editorial (`cm editorial`), as alças do trecho e os avisos A21 e A22."""

import json
import os

import pytest
from PIL import Image, ImageFilter

from motor import cli, conferir, editorial, projeto

M = {"cores": {"fundo_claro": "#fcfcfc", "fundo_escuro": "#1f1f1f", "texto_claro": "#ffffff",
               "texto_escuro": "#1f1f1f", "acento": "#ff77e5", "acento2": "#ddff50"}}
BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "plugins", "carrossel-maravi", "skills", "desenhar", "base")


def _centro(p):
    return (p["x"] + p["l"] / 2, p["y"] + p["a"] / 2)


@pytest.mark.parametrize("nome,params", [
    ("janela", {"x": 100, "y": 100, "l": 800, "a": 600}),
    ("polaroide", {"x": 100, "y": 100, "l": 300, "a": 260, "arquivo": "fotos/a.jpg"}),
    ("post", {"x": 100, "y": 100, "l": 300, "a": 380, "arquivo": "fotos/a.jpg"}),
    ("teclas", {"x": 100, "y": 900, "texto": "2000"}),
    ("citacao", {"x": 100, "y": 600, "l": 420, "a": 320, "texto": "uma fala", "avatar": "fotos/a.jpg",
                 "nome": "@ALGUEM"}),
])
def test_cada_peca_passa_na_validacao_do_projeto(nome, params):
    pecas = editorial.montar(nome, params, M)
    dados = {"versao": 1, "nome": "x", "formato": {"l": 1080, "a": 1350}, "marca": M,
             "cards": [{"papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": pecas}]}
    assert projeto.validar(dados) == []


def test_polaroide_girada_a_foto_fica_no_centro_da_moldura():
    sombra, foto = editorial.montar("polaroide", {"x": 200, "y": 200, "l": 300, "a": 300, "rot": 8,
                                                  "arquivo": "fotos/a.jpg", "borda": 16, "base": 64}, M)
    assert sombra["rot"] == foto["rot"] == 8
    # sem girar, a foto fica 24 px acima do centro do cartão (base 64, borda 16); girada, a distância é a mesma
    cs, cf = _centro(sombra), _centro(foto)
    assert abs(((cs[0] - cf[0]) ** 2 + (cs[1] - cf[1]) ** 2) ** 0.5 - 24) < 1.5


def test_teclas_uma_tecla_e_uma_letra_por_caractere_e_pula_espaco():
    pecas = editorial.montar("teclas", {"x": 0, "y": 0, "texto": "a b"}, M)
    assert [p["tipo"] for p in pecas] == ["desenho", "texto", "desenho", "texto"]
    assert "#ddff50" in pecas[0]["svg"]


def test_erros_claros():
    with pytest.raises(editorial.ErroEditorial, match="arquivo"):
        editorial.montar("post", {"x": 0, "y": 0, "l": 10, "a": 10}, M)
    with pytest.raises(editorial.ErroEditorial, match="não existe"):
        editorial.montar("balão", {}, M)
    with pytest.raises(editorial.ErroEditorial, match="10 caracteres"):
        editorial.montar("teclas", {"x": 0, "y": 0, "texto": "x" * 11}, M)


def test_alcas_no_trecho_valida_como_booleano():
    card = {"papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"tipo": "texto", "x": 0, "y": 0, "l": 500, "tam": 60, "papel": "titulo",
         "trechos": [{"t": "a", "voz": "grita", "marca_texto": "acento", "alcas": "sim"}]}]}
    dados = {"versao": 1, "nome": "x", "formato": {"l": 1080, "a": 1350}, "marca": M, "cards": [card]}
    assert any("alcas" in e for e in projeto.validar(dados))
    card["pecas"][0]["trechos"][0]["alcas"] = True
    assert projeto.validar(dados) == []


def test_o_exemplo_dos_tres_layouts_e_valido():
    with open(os.path.join(BASE, "exemplos", "colagem-editorial.cards.json"), encoding="utf-8") as f:
        cards = json.load(f)
    assert [c["tipo"] for c in cards] == ["fila-de-3", "colagem-no-topo", "citacao"]
    dados = {"versao": 1, "nome": "x", "formato": {"l": 1080, "a": 1350}, "marca": M, "cards": cards}
    assert projeto.validar(dados) == []


def test_cli_imprime_as_pecas(capsys):
    cli.main(["editorial", "janela", "--json", '{"x": 10, "y": 10, "l": 400, "a": 300}'])
    assert json.loads(capsys.readouterr().out)[0]["tipo"] == "desenho"


# ---------------------------------------------------------------- A21 e A22

def _objeto(caminho, borda_branca):
    im = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    miolo = Image.new("RGBA", (200, 200), (200, 40, 90, 255))
    if borda_branca:
        alfa = Image.new("L", (400, 400), 0)
        alfa.paste(255, (100, 100, 300, 300))
        alfa = alfa.filter(ImageFilter.MaxFilter(41))
        im.paste(Image.new("RGBA", (400, 400), (255, 255, 255, 255)), (0, 0), alfa)
    im.paste(miolo, (100, 100))
    im.save(caminho)


def test_borda_de_adesivo_mede(tmp_path):
    limpo, adesivo = str(tmp_path / "l.png"), str(tmp_path / "a.png")
    _objeto(limpo, False)
    _objeto(adesivo, True)
    assert conferir.borda_de_adesivo(limpo) < 0.1
    assert conferir.borda_de_adesivo(adesivo) > conferir.ADESIVO_BRANCO
    Image.new("RGB", (50, 50)).save(str(tmp_path / "j.jpg"))
    assert conferir.borda_de_adesivo(str(tmp_path / "j.jpg")) is None


def _proj(fundo_cor, pecas, obs=("fundo claro com xadrez suave",)):
    return {"marca": dict(M, observacoes=list(obs)), "cards": [{"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": fundo_cor},
                                   "pecas": pecas}]}


CORPO = {"id": "p1", "tipo": "texto", "x": 100, "y": 100, "l": 500, "tam": 36, "papel": "corpo",
         "trechos": [{"t": "um texto", "voz": "conversa"}]}


def test_a21_avisa_o_recorte_com_borda_branca():
    obj = {"id": "p2", "tipo": "desenho", "x": 0, "y": 0, "l": 100, "a": 100, "arquivo": "recortes/a.png"}
    achados = conferir.regras(_proj("fundo_claro", [obj]), [], {}, {}, adesivos={"recortes/a.png": 0.9})
    assert [a["regra"] for a in achados if a["regra"] == "A21"] == ["A21"]
    achados = conferir.regras(_proj("fundo_claro", [obj]), [], {}, {}, adesivos={"recortes/a.png": 0.1})
    assert not [a for a in achados if a["regra"] == "A21"]


def test_a22_card_de_texto_em_fundo_saturado():
    rosa = Image.new("RGB", (1080, 1350), (255, 119, 229))
    papel = Image.new("RGB", (1080, 1350), (252, 252, 252))
    preto = Image.new("RGB", (1080, 1350), (31, 31, 31))
    for imagem, espera in ((rosa, True), (papel, False), (preto, False)):
        achados = conferir.regras(_proj("acento", [CORPO]), [], {}, {"c1": imagem})
        assert any(a["regra"] == "A22" for a in achados) is espera
    # marca sem o recado do papel claro: cor forte no card de texto é escolha dela
    achados = conferir.regras(_proj("acento", [CORPO], obs=()), [], {}, {"c1": rosa})
    assert not [a for a in achados if a["regra"] == "A22"]
    # card com foto do conteúdo não é card de texto
    foto = {"id": "p2", "tipo": "foto", "x": 0, "y": 0, "l": 100, "a": 100, "arquivo": "fotos/a.jpg"}
    achados = conferir.regras(_proj("acento", [CORPO, foto]), [], {}, {"c1": rosa})
    assert not [a for a in achados if a["regra"] == "A22"]
