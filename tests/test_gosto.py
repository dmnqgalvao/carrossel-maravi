"""Gostei / não gostei: a gaveta do gosto, fora do projeto, uma pasta por marca (só dados inventados)."""

import json
import os

import pytest
from PIL import Image

from motor import cli, gosto, projeto
from motor.gosto import ErroGosto


def _card(papel, cor, t):
    return {"papel": papel, "fundo": {"tipo": "cor", "cor": cor},
            "pecas": [{"tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 80, "papel": "titulo",
                       "trechos": [{"t": t, "voz": "grita", "cor": "texto_claro"}]}]}


@pytest.fixture
def prj(tmp_path, dados):
    pasta = projeto.novo(str(tmp_path), "Gosto")
    dados_prj = projeto.ler(pasta)
    dados_prj["marca"] = {"nome": "Loja Inventada"}
    projeto.gravar(pasta, dados_prj)
    projeto.compor(pasta, [_card("capa", "acento", "capa"), _card("meio", "fundo_escuro", "meio"),
                           _card("fecho", "fundo_escuro", "fecho")])
    projeto.definir_conceito(pasta, "a fila anda", ideia="uma fila de cadeiras")
    return pasta


def test_marcar_grava_na_gaveta_fora_do_projeto(prj, dados):
    r = gosto.marcar(prj, "c2", "gostei", nota="  o  contraste\n  forte ", imagem=False)
    assert r["voto"] == "gostei" and r["nota"] == "o contraste forte"
    assert r["marca"] == "Loja Inventada" and r["conceito"] == "a fila anda" and r["ideia"] == "uma fila de cadeiras"
    assert r["card_json"]["id"] == "c2" and r["posicao"] == 2 and r["data"]
    base = os.path.join(dados, "gosto", "loja-inventada")
    arquivos = os.listdir(base)
    assert len(arquivos) == 1 and arquivos[0].endswith("-c2.json")
    assert not any("gosto" in n for n in os.listdir(prj)), "nada do gosto vai pro projeto"
    assert gosto.do_projeto(prj) == {"c2": {"voto": "gostei", "nota": "o contraste forte"}}


def test_marcar_de_novo_troca_e_desmarcar_tira(prj, dados):
    gosto.marcar(prj, "c2", "gostei", imagem=False)
    gosto.marcar(prj, "2", "nao", nota="escuro demais", imagem=False)   # pela posição, como ela fala
    assert gosto.do_projeto(prj) == {"c2": {"voto": "nao", "nota": "escuro demais"}}
    assert len(gosto.listar()) == 1
    gosto.marcar(prj, "c1", "gostei", imagem=False)
    assert set(gosto.do_projeto(prj)) == {"c1", "c2"}
    assert gosto.desmarcar(prj, "c2") is True
    assert gosto.desmarcar(prj, "c2") is False
    assert set(gosto.do_projeto(prj)) == {"c1"}


def test_o_mesmo_card_de_outro_projeto_e_outra_marcacao(prj, tmp_path):
    outro = projeto.novo(str(tmp_path), "Outro")
    projeto.compor(outro, [_card("capa", "acento", "x")])
    gosto.marcar(prj, "c1", "gostei", imagem=False)
    gosto.marcar(outro, "c1", "nao", imagem=False)
    assert gosto.do_projeto(prj)["c1"]["voto"] == "gostei" and gosto.do_projeto(outro)["c1"]["voto"] == "nao"
    assert {r["marca"] for r in gosto.listar()} == {"Loja Inventada", "sem marca"}
    assert [r["marca"] for r in gosto.listar("Loja Inventada")] == ["Loja Inventada"]
    assert [r["marca"] for r in gosto.listar("loja inventada")] == ["Loja Inventada"], "o nome em outra caixa é a mesma"


def test_marca_que_muda_leva_a_marcacao_junto(prj, dados):
    gosto.marcar(prj, "c1", "gostei", imagem=False)
    d = projeto.ler(prj)
    d["marca"] = {"nome": "Loja Nova"}
    projeto.gravar(prj, d)
    gosto.marcar(prj, "c1", "gostei", imagem=False)
    assert [r["marca"] for r in gosto.listar()] == ["Loja Nova"]


def test_recusa(prj):
    with pytest.raises(ErroGosto, match="gostei"):
        gosto.marcar(prj, "c1", "amei", imagem=False)
    with pytest.raises(ErroGosto, match="não tem o card"):
        gosto.marcar(prj, "c9", "gostei", imagem=False)
    with pytest.raises(ErroGosto, match="não tem o card"):
        gosto.marcar(prj, "4", "gostei", imagem=False)


def test_gaveta_que_e_atalho_e_recusada(prj, dados, tmp_path):
    fora = tmp_path / "fora"
    fora.mkdir()
    os.symlink(str(fora), os.path.join(dados, "gosto"))
    with pytest.raises(ErroGosto, match="atalho"):
        gosto.marcar(prj, "c1", "gostei", imagem=False)
    assert os.listdir(str(fora)) == []


def test_uma_marcacao_quebrada_nao_derruba_as_outras(prj, dados):
    gosto.marcar(prj, "c1", "gostei", imagem=False)
    with open(os.path.join(dados, "gosto", "loja-inventada", "quebrada.json"), "w") as f:
        f.write("{nao e json")
    assert len(gosto.listar()) == 1


def test_cli(prj, capsys):
    assert cli.main(["gosto", "listar"]) == 0
    assert capsys.readouterr().out == "nada marcado ainda\n"
    assert cli.main(["gosto", "ver"]) == 0
    assert capsys.readouterr().out == "nada marcado ainda\n"
    assert cli.main(["gosto", "marcar", prj, "3", "nao", "--nota", "fecho sem graça", "--sem-imagem"]) == 0
    assert "não gostei" in capsys.readouterr().out
    assert cli.main(["gosto", "listar", "Loja Inventada"]) == 0
    assert capsys.readouterr().out == "Loja Inventada · Gosto · card 3 · não gostei: fecho sem graça\n"
    assert cli.main(["gosto", "listar", "--json"]) == 0
    lista = json.loads(capsys.readouterr().out)
    assert lista[0]["card"] == "c3" and "card_json" not in lista[0]
    assert cli.main(["gosto", "desmarcar", prj, "c3"]) == 0
    assert capsys.readouterr().out == "desmarcado: card c3\n"
    assert cli.main(["gosto", "desmarcar", prj, "c3"]) == 0
    assert capsys.readouterr().out == "o card c3 não estava marcado\n"
    with pytest.raises(SystemExit):
        cli.main(["gosto", "marcar", prj, "c1", "amei"])


@pytest.mark.navegador
def test_marcar_desenha_o_png_e_ver_monta_a_folha(prj, dados):
    gosto.marcar(prj, "c1", "gostei", nota="a cor da capa")
    gosto.marcar(prj, "c2", "nao", nota="uma nota bem comprida pra ver a quebra de linha embaixo da miniatura do card")
    gosto.marcar(prj, "c3", "gostei", imagem=False)   # sem imagem ainda: a folha mostra o lugar vazio
    base = os.path.join(dados, "gosto", "loja-inventada")
    pngs = sorted(n for n in os.listdir(base) if n.endswith(".png"))
    assert len(pngs) == 2
    with Image.open(os.path.join(base, pngs[0])) as im:
        assert im.size == (540, 675)
    folha = gosto.ver("Loja Inventada")
    assert folha == os.path.join(base, "folha.jpg")
    with Image.open(folha) as im:
        assert im.size[0] == gosto.COLUNAS * (gosto.MINI_L + gosto.MARGEM) + gosto.MARGEM
        assert im.size[1] > 2 * gosto.MINI_L, "duas seções: gostei e não gostei"
    assert gosto.ver() == os.path.join(dados, "gosto", "folha.jpg")
    # desenhar de novo, a partir do card guardado, mesmo depois que o projeto mudou
    projeto.compor(prj, [_card("capa", "fundo_claro", "mudou")])
    assert gosto.desenhar(prj, "c3").endswith("-c3.png")
