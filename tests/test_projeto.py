import json
import os
import subprocess
import sys

import pytest

from motor import projeto
from motor.projeto import ErroProjeto

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")


def texto(**extra):
    p = {"tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 56, "papel": "titulo",
         "trechos": [{"t": "Olá mundo", "voz": "grita"}]}
    p.update(extra)
    return p


def card(papel="capa", pecas=None, **extra):
    c = {"papel": papel, "pecas": [texto()] if pecas is None else pecas}
    c.update(extra)
    return c


@pytest.fixture
def prj(tmp_path):
    return projeto.novo(str(tmp_path), "Dica 03")


def ids(prj_):
    return [c["id"] for c in projeto.ler(prj_)["cards"]]


def test_novo_cria_pastas(tmp_path):
    pasta = projeto.novo(str(tmp_path), "Dica 03")
    assert pasta.endswith(os.path.join("carrossel-maravi", "dica-03"))
    assert os.path.isfile(os.path.join(pasta, "projeto.json"))
    assert os.path.isdir(os.path.join(pasta, "fotos"))
    assert os.path.isdir(os.path.join(pasta, "exportados"))
    d = projeto.ler(pasta)
    assert d["nome"] == "Dica 03" and d["formato"] == {"l": 1080, "a": 1350} and d["cards"] == []


def test_novo_slug_sem_acento(tmp_path):
    assert projeto.novo(str(tmp_path), "Ação & Reação").endswith("acao-reacao")


def test_novo_pasta_existente(tmp_path):
    projeto.novo(str(tmp_path), "x")
    with pytest.raises(ErroProjeto):
        projeto.novo(str(tmp_path), "X")


def test_validar_aponta_campo():
    p = texto()
    del p["tam"]
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[p])]})
    assert any("cards[0].pecas[0].tam" in e for e in erros)


def test_validar_tam_precisa_ser_numero():
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[texto(tam="grande")])]})
    assert any("cards[0].pecas[0].tam: precisa ser número" in e for e in erros)


def test_validar_rejeita_papel_desconhecido():
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(papel="abertura")]})
    assert any("cards[0].papel" in e for e in erros)


def test_validar_rejeita_tipo_de_peca_desconhecido():
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[{"tipo": "balao", "x": 0, "y": 0}])]})
    assert any("cards[0].pecas[0].tipo" in e for e in erros)


def test_validar_aceita_todos_os_tipos():
    pecas = [
        texto(),
        {"tipo": "foto", "x": 0, "y": 0, "l": 100, "a": 100, "arquivo": "a.jpg"},
        {"tipo": "recorte", "x": 0, "y": 0, "l": 100, "a": 100, "arquivo": "a.png"},
        {"tipo": "forma", "x": 0, "y": 0, "l": 100, "a": 100, "forma": "ret", "cor": "#aabbcc"},
        {"tipo": "tarja", "x": 0, "y": 0, "cor": "acento",
         "texto": {"trechos": [{"t": "oi", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}},
        {"tipo": "desenho", "x": 0, "y": 0, "l": 100, "a": 100, "svg": "<svg/>"},
    ]
    d = {"versao": 1, "nome": "a", "cards": [card(pecas=pecas)]}
    assert projeto.validar(d) == []


def test_validar_cor_invalida_e_fundo_foto():
    c = card(pecas=[{"tipo": "forma", "x": 0, "y": 0, "l": 1, "a": 1, "forma": "ret", "cor": "vermelhão"}],
             fundo={"tipo": "foto"})
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [c]})
    assert any("cards[0].pecas[0].cor" in e for e in erros)
    assert any("cards[0].fundo.arquivo" in e for e in erros)


def test_validar_ids_repetidos():
    c = card(pecas=[texto(id="p1"), texto(id="p1")])
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [dict(c, id="c1"), dict(c, id="c1")]})
    assert any("cards[1].id" in e for e in erros) and any("cards[0].pecas[1].id" in e for e in erros)


def test_compor_preenche_ids_unicos(prj):
    projeto.compor(prj, [card(pecas=[texto(), texto()]), card("fecho", pecas=[texto(), texto()])])
    d = projeto.ler(prj)
    assert [c["id"] for c in d["cards"]] == ["c1", "c2"]
    for c in d["cards"]:
        assert [p["id"] for p in c["pecas"]] == ["p1", "p2"]


def test_compor_nao_reusa_id_existente(prj):
    projeto.compor(prj, [card(pecas=[texto(id="p1"), texto()])])
    assert [p["id"] for p in projeto.ler(prj)["cards"][0]["pecas"]] == ["p1", "p2"]


def test_padroes_sao_preenchidos(prj):
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg"}
    projeto.compor(prj, [card(pecas=[texto(), foto])])
    c = projeto.ler(prj)["cards"][0]
    assert c["pecas"][0]["entrelinha"] == 1.2
    assert c["pecas"][0]["trechos"][0]["cor"] == "texto_escuro"
    assert c["pecas"][1]["enq"] == {"x": 0.5, "y": 0.5, "zoom": 1}
    assert c["fundo"] == {"tipo": "cor", "cor": "fundo_claro"}


def test_texto_e_tarja_aceitam_a_e_l_ausentes(prj):
    tarja = {"tipo": "tarja", "x": 0, "y": 0, "cor": "acento",
             "texto": {"trechos": [{"t": "oi", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}}
    projeto.compor(prj, [card(pecas=[texto(), tarja])])
    p = projeto.ler(prj)["cards"][0]["pecas"]
    assert p[0]["a"] == 0 and p[1]["l"] == 0 and p[1]["a"] == 0 and p[1]["pad"] == {"x": 24, "y": 12}


def test_mudar_peca_mescla(prj):
    projeto.compor(prj, [card()])
    antes = projeto.ler(prj)["cards"][0]["pecas"][0]
    projeto.mudar_peca(prj, "c1", "p1", {"tam": 64})
    depois = projeto.ler(prj)["cards"][0]["pecas"][0]
    assert depois["tam"] == 64
    assert {k: v for k, v in depois.items() if k != "tam"} == {k: v for k, v in antes.items() if k != "tam"}


def test_mudar_peca_invalida_nao_grava(prj):
    projeto.compor(prj, [card()])
    with pytest.raises(ErroProjeto):
        projeto.mudar_peca(prj, "c1", "p1", {"tam": "x"})
    assert projeto.ler(prj)["cards"][0]["pecas"][0]["tam"] == 56
    with pytest.raises(ErroProjeto):
        projeto.mudar_peca(prj, "c1", "p9", {"tam": 1})


def test_mover_card(prj):
    projeto.compor(prj, [card(), card("meio"), card("fecho")])
    projeto.mover_card(prj, "c3", 0)
    assert ids(prj) == ["c3", "c1", "c2"]


def test_adicionar_remover_duplicar(prj):
    projeto.compor(prj, [card(), card("fecho")])
    novo = projeto.adicionar_card(prj, card("meio"), 1)
    assert ids(prj) == ["c1", novo, "c2"]
    dup = projeto.duplicar_card(prj, "c1")
    assert ids(prj) == ["c1", dup, novo, "c2"] and dup not in ("c1", "c2", novo)
    projeto.remover_card(prj, dup)
    assert ids(prj) == ["c1", novo, "c2"]
    pid = projeto.adicionar_peca(prj, "c1", texto())
    assert pid == "p2"
    projeto.remover_peca(prj, "c1", "p1")
    assert [p["id"] for p in projeto.ler(prj)["cards"][0]["pecas"]] == ["p2"]
    with pytest.raises(ErroProjeto):
        projeto.remover_card(prj, "zzz")


def test_gravacao_atomica(prj):
    projeto.compor(prj, [card()])
    arq = os.path.join(prj, "projeto.json")
    antes = open(arq, "rb").read()
    dados = projeto.ler(prj)
    dados["cards"][0]["papel"] = "inexistente"
    with pytest.raises(ErroProjeto):
        projeto.gravar(prj, dados)
    assert open(arq, "rb").read() == antes
    assert sorted(os.listdir(prj)) == ["exportados", "fotos", "projeto.json"]


def test_arquivo_quebrado(prj):
    arq = os.path.join(prj, "projeto.json")
    with open(arq, "w") as f:
        f.write('{"versao": 1, "nome": "x", "cards": [')
    antes = open(arq, "rb").read()
    with pytest.raises(ErroProjeto) as e:
        projeto.ler(prj)
    assert "projeto.json" in str(e.value)
    assert open(arq, "rb").read() == antes


def test_versao_desconhecida(prj):
    arq = os.path.join(prj, "projeto.json")
    with open(arq, "w") as f:
        json.dump({"versao": 99, "nome": "x"}, f)
    with pytest.raises(ErroProjeto) as e:
        projeto.ler(prj)
    assert "99" in str(e.value)


def test_resumo(prj):
    projeto.compor(prj, [card(tipo="dica", pecas=[texto(trechos=[{"t": "um dois\ntrês", "voz": "grita"}])])])
    linha = projeto.resumo(prj)
    assert "c1" in linha and "capa" in linha and "dica" in linha and "3 palavras" in linha and "texto" in linha
    assert len(linha.splitlines()) == 1


def rodar(*args, cwd=None):
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True, cwd=cwd)


def test_cli_fluxo(tmp_path):
    r = rodar("novo", "Teste cli", cwd=str(tmp_path))
    assert r.returncode == 0, r.stderr
    pasta = r.stdout.strip()
    assert pasta.endswith(os.path.join("carrossel-maravi", "teste-cli"))
    arq = tmp_path / "cards.json"
    arq.write_text(json.dumps([card(), card("fecho")]))
    assert rodar("compor", pasta, str(arq)).returncode == 0
    assert rodar("card", "mover", pasta, "c2", "0").returncode == 0
    assert rodar("peca", "mudar", pasta, "c1", "p1", "--json", '{"tam": 70}').returncode == 0
    assert json.loads(rodar("ler", pasta).stdout)["cards"][0]["id"] == "c2"
    assert "c1" in rodar("resumo", pasta).stdout


def test_cli_compor_invalido_sai_com_2(tmp_path):
    pasta = projeto.novo(str(tmp_path), "x")
    arq = tmp_path / "ruim.json"
    arq.write_text(json.dumps([card(papel="abertura")]))
    r = rodar("compor", pasta, str(arq))
    assert r.returncode == 2
    assert "cards[0].papel" in r.stderr


def _escrever_sem_id(prj_, tirar):
    d = {"versao": 1, "nome": "x", "cards": [dict(card(), id="c1")]}
    d["cards"][0]["pecas"][0]["id"] = "p1"
    if tirar == "card":
        del d["cards"][0]["id"]
    else:
        del d["cards"][0]["pecas"][0]["id"]
    return d


@pytest.mark.parametrize("tirar,campo", [("card", "cards[0].id"), ("peca", "cards[0].pecas[0].id")])
def test_ler_exige_id(prj, tirar, campo):
    with open(os.path.join(prj, "projeto.json"), "w") as f:
        json.dump(_escrever_sem_id(prj, tirar), f)
    with pytest.raises(ErroProjeto) as e:
        projeto.ler(prj)
    assert campo in str(e.value)


@pytest.mark.parametrize("tirar", ["card", "peca"])
def test_gravar_exige_id(prj, tirar):
    arq = os.path.join(prj, "projeto.json")
    antes = open(arq, "rb").read()
    with pytest.raises(ErroProjeto):
        projeto.gravar(prj, _escrever_sem_id(prj, tirar))
    assert open(arq, "rb").read() == antes


# ---------------------------------------------------------------- ajustes de cor da foto

AJUSTES_PADRAO = {"saturacao": 1, "contraste": 1, "brilho": 1, "realces": 0, "sombras": 0}


def test_trat_ajustes_tem_padrao(prj):
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg"}
    parcial = dict(foto, trat={"escurecer": 0.3})
    projeto.compor(prj, [card(pecas=[foto, parcial], fundo={"tipo": "foto", "arquivo": "b.jpg"})])
    c = projeto.ler(prj)["cards"][0]
    for trat in (c["pecas"][0]["trat"], c["pecas"][1]["trat"], c["fundo"]["trat"]):
        for k, v in AJUSTES_PADRAO.items():
            assert trat[k] == v, k
    assert c["pecas"][1]["trat"]["escurecer"] == 0.3
    assert c["pecas"][1]["trat"]["degrade"] == 0 and c["pecas"][1]["trat"]["desfoque"] == 0


def test_trat_ajuste_fora_da_faixa():
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg",
            "trat": {"saturacao": 3, "realces": -2, "brilho": "muito", "contraste": True}}
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[foto])]})
    for campo in ("saturacao", "realces", "brilho", "contraste"):
        assert any(e.startswith("cards[0].pecas[0].trat.%s:" % campo) for e in erros), campo
    ok = dict(foto, trat={"saturacao": 0, "contraste": 2, "brilho": 0.5, "realces": -1, "sombras": 1})
    assert projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[ok])]}) == []


def test_fundo_de_foto_aceita_ajustes():
    bom = {"tipo": "foto", "arquivo": "a.jpg", "trat": {"saturacao": 0, "sombras": 0.4}}
    assert projeto.validar({"versao": 1, "nome": "a", "cards": [card(fundo=bom)]}) == []
    ruim = {"tipo": "foto", "arquivo": "a.jpg", "trat": {"sombras": 1.5}}
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(fundo=ruim)]})
    assert any(e.startswith("cards[0].fundo.trat.sombras:") for e in erros)
