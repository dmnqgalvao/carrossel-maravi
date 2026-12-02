"""Três caminhos antes de desenhar: seguro, ousado e fora da caixa, cada um com a capa e o card 2."""

import json
import os

import pytest
from PIL import Image

from motor import caminhos, cli, projeto
from motor.projeto import ErroConflito, ErroProjeto


def _texto(t="Olá mundo", **extra):
    p = {"tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 80, "papel": "titulo",
         "trechos": [{"t": t, "voz": "grita", "cor": "texto_escuro"}]}
    p.update(extra)
    return p


def _dois(cor="fundo_claro", t="capa"):
    return [{"papel": "capa", "fundo": {"tipo": "cor", "cor": cor}, "pecas": [_texto(t, ideia=True)]},
            {"papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
             "pecas": [_texto("card 2", tam=56, papel="corpo")]}]


@pytest.fixture
def prj(tmp_path):
    return projeto.novo(str(tmp_path), "Três caminhos")


def _salvar_os_tres(prj):
    caminhos.salvar(prj, "seguro", "o mais claro", "uma fila", _dois("fundo_claro", "seguro"))
    caminhos.salvar(prj, "ousado", "mais contraste", "um cadeado gigante", _dois("acento", "ousado"))
    caminhos.salvar(prj, "fora", "o inesperado", "uma ampulheta derretendo", _dois("fundo_escuro", "fora"))


# ---------------------------------------------------------------- salvar

def test_salvar_guarda_no_projeto_sem_mexer_nos_cards(prj):
    projeto.compor(prj, [_dois()[0]])
    antes = projeto.ler(prj)["cards"]
    cards = caminhos.salvar(prj, "seguro", "  o mais claro  ", " uma fila ", _dois())
    assert [c["id"] for c in cards] == ["c1", "c2"]
    d = projeto.ler(prj)
    assert d["cards"] == antes, "os rascunhos não entram nos cards"
    c = d["caminhos"]["seguro"]
    assert c["conceito"] == "o mais claro" and c["ideia"] == "uma fila" and len(c["cards"]) == 2
    assert c["cards"][0]["pecas"][0]["entrelinha"] == 1.2, "os cards dos caminhos saem com os padrões, como os outros"
    assert d["caminho"] == ""


def test_salvar_recusa_o_que_nao_serve(prj, tmp_path):
    with pytest.raises(ErroProjeto, match="seguro, ousado ou fora"):
        caminhos.salvar(prj, "meio-termo", "x", "y", _dois())
    with pytest.raises(ErroProjeto, match="conceito"):
        caminhos.salvar(prj, "seguro", "  ", "y", _dois())
    with pytest.raises(ErroProjeto, match="ideia"):
        caminhos.salvar(prj, "seguro", "x", "", _dois())
    with pytest.raises(ErroProjeto, match="2 cards"):
        caminhos.salvar(prj, "seguro", "x", "y", _dois()[:1])
    ruim = _dois()
    ruim[1]["papel"] = "abertura"
    with pytest.raises(ErroProjeto, match=r"cards\[1\]\.papel"):
        caminhos.salvar(prj, "seguro", "x", "y", ruim)
    sem_foto = _dois()
    sem_foto[0]["fundo"] = {"tipo": "foto", "arquivo": "fotos/nao-existe.jpg"}
    with pytest.raises(ErroProjeto, match="nao-existe.jpg"):
        caminhos.salvar(prj, "seguro", "x", "y", sem_foto)
    assert projeto.ler(prj)["caminhos"] == {}


def test_validacao_do_projeto_com_caminhos():
    base = {"versao": 1, "nome": "x", "cards": []}
    um = {"conceito": "a", "ideia": "b", "cards": [dict(c, id="c%d" % i) for i, c in enumerate(_dois(), 1)]}
    for c in um["cards"]:
        for j, p in enumerate(c["pecas"], 1):
            p["id"] = "p%d" % j
    assert projeto.validar(dict(base, caminhos={"seguro": um}, caminho="seguro"), exigir_ids=True) == []
    assert any("caminho" in e for e in projeto.validar(dict(base, caminhos={"seguro": um}, caminho="ousado")))
    assert any("caminhos.qualquer" in e for e in projeto.validar(dict(base, caminhos={"qualquer": um})))
    assert any("caminhos" in e for e in projeto.validar(dict(base, caminhos=[])))


# ---------------------------------------------------------------- escolher e listar

def test_escolher_grava_conceito_ideia_e_devolve_os_dois_cards(prj):
    _salvar_os_tres(prj)
    arquivo = caminhos.escolher(prj, "ousado")
    assert arquivo == os.path.join(prj, caminhos.ARQUIVO_ESCOLHIDO)
    with open(arquivo, encoding="utf-8") as f:
        cards = json.load(f)
    assert len(cards) == 2 and cards[0]["fundo"]["cor"] == "acento"
    d = projeto.ler(prj)
    assert (d["conceito"], d["ideia"], d["sem_ideia"], d["caminho"]) == ("mais contraste", "um cadeado gigante", "", "ousado")
    assert projeto.tem_ideia(d)
    # escolher de novo troca
    caminhos.escolher(prj, "fora")
    d = projeto.ler(prj)
    assert d["caminho"] == "fora" and d["ideia"] == "uma ampulheta derretendo"
    with open(arquivo, encoding="utf-8") as f:
        assert json.load(f)[0]["fundo"]["cor"] == "fundo_escuro"
    with pytest.raises(ErroProjeto, match="não tem o caminho"):
        caminhos.escolher(prj, "seguro-demais")


def test_salvar_de_novo_abre_uma_escolha_nova(prj):
    _salvar_os_tres(prj)
    caminhos.escolher(prj, "seguro")
    caminhos.salvar(prj, "ousado", "outra rodada", "um dado", _dois())
    assert projeto.ler(prj)["caminho"] == ""


def test_escolher_confere_a_versao(prj):
    _salvar_os_tres(prj)
    v = projeto.versao(prj)
    projeto.definir_conceito(prj, "mudou por fora")
    with pytest.raises(ErroConflito):
        caminhos.escolher(prj, "seguro", base=v)
    assert projeto.ler(prj)["caminho"] == ""
    caminhos.escolher(prj, "seguro", base=projeto.versao(prj))
    assert projeto.ler(prj)["caminho"] == "seguro"


def test_listar(prj):
    assert caminhos.listar(prj) == {"escolhido": "", "caminhos": []}
    _salvar_os_tres(prj)
    caminhos.escolher(prj, "fora")
    r = caminhos.listar(prj)
    assert r["escolhido"] == "fora"
    assert [c["nome"] for c in r["caminhos"]] == ["seguro", "ousado", "fora"]
    assert r["caminhos"][1] == {"nome": "ousado", "rotulo": "ousado", "conceito": "mais contraste",
                                "ideia": "um cadeado gigante", "escolhido": False}
    assert r["caminhos"][2]["rotulo"] == "fora da caixa"


# ---------------------------------------------------------------- linha de comando

def test_cli_caminhos(prj, tmp_path, capsys):
    arq = tmp_path / "seguro.json"
    arq.write_text(json.dumps(_dois()), encoding="utf-8")
    assert cli.main(["caminhos", "listar", prj]) == 0
    assert capsys.readouterr().out == "nenhum caminho salvo\n"
    # a ordem dos outros grupos (ação e depois a pasta) e a do brief (pasta e depois a ação) valem as duas
    assert cli.main(["caminhos", "salvar", prj, "seguro", "--conceito", "o claro", "--ideia", "uma fila",
                     "--json", str(arq)]) == 0
    assert capsys.readouterr().out == "seguro: c1 capa: p1 texto\nseguro: c2 meio: p1 texto\n"
    assert cli.main(["caminhos", prj, "listar"]) == 0
    assert capsys.readouterr().out == "seguro: o claro · ideia: uma fila\n"
    assert cli.main(["caminhos", "escolher", prj, "seguro"]) == 0
    assert capsys.readouterr().out.strip() == os.path.join(prj, caminhos.ARQUIVO_ESCOLHIDO)
    assert cli.main(["caminhos", prj, "listar", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["escolhido"] == "seguro"
    assert cli.main(["caminhos", prj, "listar"]) == 0
    assert capsys.readouterr().out == "seguro (escolhido): o claro · ideia: uma fila\n"
    # erro do projeto: código 2 e a frase
    assert cli.main(["caminhos", prj, "escolher", "ousado"]) == 2
    assert "ousado" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        cli.main(["caminhos", prj, "salvar", "qualquer", "--conceito", "x", "--ideia", "y", "--json", str(arq)])


def test_projeto_antigo_abre_sem_caminhos(tmp_path):
    pasta = os.path.join(str(tmp_path), "antigo")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "nome": "antigo", "cards": []}, f)
    d = projeto.ler(pasta)
    assert d["caminhos"] == {} and d["caminho"] == ""


# ---------------------------------------------------------------- a folha

@pytest.mark.navegador
def test_folha_dos_caminhos(prj, dados):
    with pytest.raises(ErroProjeto, match="nenhum caminho"):
        caminhos.folha(prj)
    _salvar_os_tres(prj)
    saida = caminhos.folha(prj)
    assert saida == os.path.join(prj, "previa", "caminhos.jpg")
    with Image.open(saida) as im:
        l, a = im.size
        assert l == 3 * (caminhos.COLUNA_L + caminhos.MARGEM) + caminhos.MARGEM
        assert a > 2 * caminhos.COLUNA_L * 1350 // 1080, "capa em cima e card 2 embaixo"
        im = im.convert("RGB")
        # o fundo de cada capa: claro no seguro, acento no ousado, escuro no fora
        y = a - 2 * caminhos.COLUNA_L * 1350 // 1080 - caminhos.MARGEM + 10
        cores = [im.getpixel((caminhos.MARGEM + i * (caminhos.COLUNA_L + caminhos.MARGEM) + 10, y)) for i in range(3)]
        assert len(set(cores)) == 3, cores
    # o projeto continua sem cards, e a prévia normal não apaga a folha dos caminhos
    assert projeto.ler(prj)["cards"] == []
    projeto.compor(prj, [_dois()[0]])
    from motor import previa
    previa.gerar(prj)
    assert os.path.isfile(saida)


# ---------------------------------------------------------------- misturar: compor sem escolher

def test_compor_sem_escolher_marca_o_caminho_como_misturado(prj):
    _salvar_os_tres(prj)
    projeto.compor(prj, [_dois()[0], _dois("acento")[1]])
    d = projeto.ler(prj)
    assert d["caminho"] == caminhos.MISTURADO
    assert caminhos.listar(prj)["escolhido"] == caminhos.MISTURADO
    assert "misturado" in caminhos.descrever(caminhos.listar(prj))
    caminhos.escolher(prj, "fora")                      # escolher depois ainda vale
    projeto.compor(prj, [_dois()[0]])
    assert projeto.ler(prj)["caminho"] == "fora", "compor não desfaz um caminho escolhido"
    caminhos.salvar(prj, "seguro", "outra rodada", "um dado", _dois())
    assert projeto.ler(prj)["caminho"] == ""


def test_compor_sem_caminhos_nao_inventa_misturado(prj):
    projeto.compor(prj, [_dois()[0]])
    assert projeto.ler(prj)["caminho"] == ""
