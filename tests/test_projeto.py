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
    # no Windows a trava é um arquivo escondido na pasta (no Mac e no Linux, a da própria pasta)
    assert sorted(n for n in os.listdir(prj) if n != projeto.ARQUIVO_TRAVA) == ["exportados", "fotos", "projeto.json"]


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


def test_resumo_nao_conta_assinatura(prj):
    ass = texto(papel="assinatura", trechos=[{"t": "@a b c d", "voz": "conversa"}])
    projeto.compor(prj, [card(tipo="dica", pecas=[texto(trechos=[{"t": "um dois", "voz": "grita"}]), ass])])
    assert "2 palavras" in projeto.resumo(prj)


def test_contar_palavras_so_conta_o_que_tem_letra_ou_numero():
    def n(*ts):
        return projeto.contar_palavras([{"t": t} for t in ts])
    assert n("Três dicas", ", sem enrolar") == 4          # a vírgula que abre o trecho não é palavra
    assert n("antes — depois") == 2 and n("isto → aquilo") == 2
    assert n("2 em 1") == 3 and n("100%") == 1 and n("…") == 0 and n("") == 0
    assert n("in", "crível") == 1                          # palavra partida em dois trechos
    assert n("um dois\ntrês") == 3
    assert n("guarda-chuva", " (sim!)") == 2


def test_resumo_nao_conta_pontuacao_solta(prj):
    partido = texto(trechos=[{"t": "Três dicas", "voz": "grita"}, {"t": ", sem enrolar", "voz": "grita", "peso": 400}])
    tarja = {"tipo": "tarja", "x": 108, "y": 900, "cor": "acento",
             "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "passo 2", "voz": "conversa"}, {"t": " — fim", "voz": "conversa"}]}}
    projeto.compor(prj, [card(tipo="dica", pecas=[partido, tarja])])
    assert "7 palavras" in projeto.resumo(prj)


def rodar(*args, cwd=None):
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", cwd=cwd)


def test_cli_fluxo(tmp_path):
    r = rodar("novo", "Teste cli", cwd=str(tmp_path))
    assert r.returncode == 0, r.stderr
    pasta = r.stdout.strip()
    assert pasta.endswith(os.path.join("carrossel-maravi", "teste-cli"))
    arq = tmp_path / "cards.json"
    arq.write_text(json.dumps([card(), card("fecho")]))
    projeto.definir_conceito(pasta, "um conceito", ideia="uma ideia")
    assert rodar("compor", pasta, str(arq)).returncode == 0
    assert rodar("card", "mover", pasta, "c2", "0").returncode == 0
    assert rodar("peca", "mudar", pasta, "c1", "p1", "--json", '{"tam": 70}').returncode == 0
    assert json.loads(rodar("ler", pasta).stdout)["cards"][0]["id"] == "c2"
    assert "c1" in rodar("resumo", pasta).stdout


def test_cli_compor_invalido_sai_com_2(tmp_path):
    pasta = projeto.novo(str(tmp_path), "x")
    arq = tmp_path / "ruim.json"
    arq.write_text(json.dumps([card(papel="abertura")]))
    projeto.definir_conceito(pasta, "um conceito", ideia="uma ideia")
    r = rodar("compor", pasta, str(arq))
    assert r.returncode == 2
    assert "cards[0].papel" in r.stderr


def test_compor_devolve_os_cards_com_os_ids(prj):
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg"}
    cards = projeto.compor(prj, [card(pecas=[foto, texto()]), card("meio", pecas=[]), card("fecho", pecas=[texto(id="fim")])])
    assert [c["id"] for c in cards] == ["c1", "c2", "c3"]
    assert projeto.ids(cards).splitlines() == ["c1 capa: p1 foto, p2 texto", "c2 meio: sem peças", "c3 fecho: fim texto"]
    assert projeto.ids([]) == ""


def test_cli_compor_imprime_os_ids(tmp_path):
    pasta = projeto.novo(str(tmp_path), "x")
    forma = {"tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10, "cor": "acento"}
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "fotos/a.jpg"}
    arq = tmp_path / "cards.json"
    arq.write_text(json.dumps([card(), card("meio", pecas=[foto, forma, texto()]), card("fecho", pecas=[])]))
    projeto.definir_conceito(pasta, "um conceito", ideia="uma ideia")
    r = rodar("compor", pasta, str(arq))
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["c1 capa: p1 texto", "c2 meio: p1 foto, p2 forma, p3 texto", "c3 fecho: sem peças"]
    # as mesmas linhas valem pro que ficou gravado
    assert [(c["id"], [p["id"] for p in c["pecas"]]) for c in projeto.ler(pasta)["cards"]] == [
        ("c1", ["p1"]), ("c2", ["p1", "p2", "p3"]), ("c3", [])]


def test_cli_compor_lista_vazia_nao_imprime_nada(tmp_path):
    pasta = projeto.novo(str(tmp_path), "x")
    arq = tmp_path / "cards.json"
    arq.write_text("[]")
    projeto.definir_conceito(pasta, "um conceito", ideia="uma ideia")
    r = rodar("compor", pasta, str(arq))
    assert r.returncode == 0 and r.stdout == "" and r.stderr == ""
    assert projeto.ler(pasta)["cards"] == []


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


# ---------------------------------------------------------------- cor da película e lado do degradê

def test_trat_cor_e_lado_do_degrade_tem_padrao(prj):
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg"}
    projeto.compor(prj, [card(pecas=[foto], fundo={"tipo": "foto", "arquivo": "b.jpg", "trat": {"degrade": 0.8}})])
    c = projeto.ler(prj)["cards"][0]
    for trat in (c["pecas"][0]["trat"], c["fundo"]["trat"]):
        assert trat["cor"] == "#000000" and trat["degrade_de"] == "baixo"


@pytest.mark.parametrize("cor", ["fundo_escuro", "acento", "#102a5c"])
@pytest.mark.parametrize("lado", ["baixo", "cima", "esq", "dir"])
def test_trat_aceita_cor_e_lado(cor, lado):
    trat = {"escurecer": 0.4, "degrade": 0.8, "cor": cor, "degrade_de": lado}
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg", "trat": trat}
    fundo = {"tipo": "foto", "arquivo": "b.jpg", "trat": trat}
    assert projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[foto], fundo=fundo)]}) == []


def test_trat_recusa_cor_e_lado_que_nao_existem():
    trat = {"cor": "azul", "degrade_de": "meio"}
    foto = {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "a.jpg", "trat": trat}
    fundo = {"tipo": "foto", "arquivo": "b.jpg", "trat": {"cor": "#12", "degrade_de": 3}}
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[foto], fundo=fundo)]})
    for caminho in ("cards[0].pecas[0].trat.cor:", "cards[0].pecas[0].trat.degrade_de:",
                    "cards[0].fundo.trat.cor:", "cards[0].fundo.trat.degrade_de:"):
        assert any(e.startswith(caminho) for e in erros), caminho
    lado, = [e for e in erros if e.startswith("cards[0].pecas[0].trat.degrade_de:")]
    assert all(v in lado for v in ("baixo", "cima", "esq", "dir"))


# ---------------------------------------------------------------- conceito e mudar sem recompor

def _foto(**extra):
    p = {"tipo": "foto", "x": 0, "y": 0, "l": 100, "a": 100, "arquivo": "fotos/a.jpg"}
    p.update(extra)
    return p


def _tarja(**extra):
    p = {"tipo": "tarja", "x": 972, "y": 100, "cor": "acento",
         "texto": {"trechos": [{"t": "oi", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}}
    p.update(extra)
    return p


def test_conceito_grava_e_le(prj):
    assert projeto.ler(prj)["conceito"] == ""
    assert projeto.resumo(prj) == ""
    projeto.compor(prj, [card()])
    projeto.definir_conceito(prj, "jornal de bairro, manchete em caixa alta")
    assert projeto.ler(prj)["conceito"] == "jornal de bairro, manchete em caixa alta"
    linhas = projeto.resumo(prj).splitlines()
    assert linhas[0] == "conceito: jornal de bairro, manchete em caixa alta"
    assert linhas[1].startswith("1. c1")
    with pytest.raises(ErroProjeto):
        projeto.definir_conceito(prj, 3)


def test_cli_conceito_confirma_o_que_gravou(prj, capsys):
    from motor import cli
    assert cli.main(["conceito", prj, "  jornal de bairro  "]) == 0
    assert capsys.readouterr().out == "conceito gravado: jornal de bairro\n"
    assert cli.main(["conceito", prj]) == 0
    assert capsys.readouterr().out == "jornal de bairro\n"            # sem frase continua só mostrando
    assert cli.main(["conceito", prj, ""]) == 0
    assert capsys.readouterr().out == "conceito apagado\n" and projeto.ler(prj)["conceito"] == ""


def test_mudar_card_troca_fundo_e_mantem_pecas(prj):
    projeto.compor(prj, [card(pecas=[texto(), _foto()])])
    antes = projeto.ler(prj)["cards"][0]["pecas"]
    projeto.mudar_card(prj, "c1", {"fundo": {"tipo": "foto", "arquivo": "fotos/b.jpg"}, "papel": "meio", "tipo": "dica"})
    c = projeto.ler(prj)["cards"][0]
    assert c["pecas"] == antes
    assert c["papel"] == "meio" and c["tipo"] == "dica"
    assert c["fundo"]["tipo"] == "foto" and c["fundo"]["arquivo"] == "fotos/b.jpg"
    assert c["fundo"]["trat"]["escurecer"] == 0 and "cor" not in c["fundo"]
    # mescla dentro do fundo (e um nível abaixo, no trat do fundo)
    projeto.mudar_card(prj, "c1", {"fundo": {"trat": {"escurecer": 0.4}}})
    projeto.mudar_card(prj, "c1", {"fundo": {"trat": {"saturacao": 0}}})
    f = projeto.ler(prj)["cards"][0]["fundo"]
    assert f["arquivo"] == "fotos/b.jpg" and f["trat"]["escurecer"] == 0.4 and f["trat"]["saturacao"] == 0
    # trocar o tipo do fundo substitui o fundo inteiro
    projeto.mudar_card(prj, "c1", {"fundo": {"tipo": "cor", "cor": "acento"}})
    assert projeto.ler(prj)["cards"][0]["fundo"] == {"tipo": "cor", "cor": "acento"}
    with pytest.raises(ErroProjeto):
        projeto.mudar_card(prj, "c1", {"papel": "abertura"})
    assert projeto.ler(prj)["cards"][0]["papel"] == "meio"


def test_mudar_card_recusa_id_e_pecas(prj):
    projeto.compor(prj, [card()])
    for mudanca in ({"id": "c9"}, {"pecas": []}):
        with pytest.raises(ErroProjeto) as e:
            projeto.mudar_card(prj, "c1", mudanca)
        assert list(mudanca)[0] in str(e.value)
    assert ids(prj) == ["c1"] and len(projeto.ler(prj)["cards"][0]["pecas"]) == 1
    with pytest.raises(ErroProjeto):
        projeto.mudar_card(prj, "c9", {"papel": "meio"})


def test_mudar_peca_mescla_trat(prj):
    projeto.compor(prj, [card(pecas=[_foto(trat={"escurecer": 0.4}, enq={"x": 0.2, "y": 0.5, "zoom": 1.5})])])
    projeto.mudar_peca(prj, "c1", "p1", {"trat": {"saturacao": 0}, "enq": {"y": 0.3}})
    p = projeto.ler(prj)["cards"][0]["pecas"][0]
    assert p["trat"]["saturacao"] == 0 and p["trat"]["escurecer"] == 0.4
    assert p["enq"] == {"x": 0.2, "y": 0.3, "zoom": 1.5}


def test_mudar_mescla_a_cor_e_o_lado_do_trat(prj):
    fundo = {"tipo": "foto", "arquivo": "fotos/b.jpg", "trat": {"degrade": 0.8}}
    projeto.compor(prj, [card(pecas=[_foto(trat={"escurecer": 0.4})], fundo=fundo)])
    projeto.mudar_peca(prj, "c1", "p1", {"trat": {"cor": "fundo_escuro"}})
    projeto.mudar_card(prj, "c1", {"fundo": {"trat": {"degrade_de": "cima", "cor": "#102a5c"}}})
    c = projeto.ler(prj)["cards"][0]
    assert c["pecas"][0]["trat"]["cor"] == "fundo_escuro" and c["pecas"][0]["trat"]["escurecer"] == 0.4
    f = c["fundo"]["trat"]
    assert (f["degrade_de"], f["cor"], f["degrade"]) == ("cima", "#102a5c", 0.8) and c["fundo"]["arquivo"] == "fotos/b.jpg"
    # null devolve só aquele campo ao padrão
    projeto.mudar_peca(prj, "c1", "p1", {"trat": {"cor": None}})
    projeto.mudar_card(prj, "c1", {"fundo": {"trat": {"degrade_de": None}}})
    c = projeto.ler(prj)["cards"][0]
    assert c["pecas"][0]["trat"]["cor"] == "#000000" and c["pecas"][0]["trat"]["escurecer"] == 0.4
    assert c["fundo"]["trat"]["degrade_de"] == "baixo" and c["fundo"]["trat"]["cor"] == "#102a5c"
    with pytest.raises(ErroProjeto):
        projeto.mudar_peca(prj, "c1", "p1", {"trat": {"degrade_de": "centro"}})
    assert projeto.ler(prj)["cards"][0]["pecas"][0]["trat"]["degrade_de"] == "baixo"


def test_mudar_peca_null_volta_ao_padrao(prj):
    projeto.compor(prj, [card(pecas=[_foto(trat={"escurecer": 0.4, "saturacao": 0}, enq={"x": 0.2, "y": 0.5, "zoom": 2}),
                                     _tarja(pad={"x": 40, "y": 20})])])
    projeto.mudar_peca(prj, "c1", "p1", {"trat": {"saturacao": None}, "enq": {"zoom": None}})
    projeto.mudar_peca(prj, "c1", "p2", {"pad": {"x": None}, "texto": {"entrelinha": None, "tam": 44}})
    p1, p2 = projeto.ler(prj)["cards"][0]["pecas"]
    assert p1["trat"]["saturacao"] == 1 and p1["trat"]["escurecer"] == 0.4
    assert p1["enq"] == {"x": 0.2, "y": 0.5, "zoom": 1}
    assert p2["pad"] == {"x": 24, "y": 20}
    assert p2["texto"]["entrelinha"] == 1.2 and p2["texto"]["tam"] == 44
    assert p2["texto"]["trechos"][0]["t"] == "oi"
    # null no campo inteiro volta tudo ao padrão
    projeto.mudar_peca(prj, "c1", "p1", {"trat": None})
    assert projeto.ler(prj)["cards"][0]["pecas"][0]["trat"]["escurecer"] == 0


def test_mudar_peca_recusa_id_e_tipo(prj):
    projeto.compor(prj, [card()])
    for mudanca in ({"id": "p9"}, {"tipo": "tarja"}):
        with pytest.raises(ErroProjeto) as e:
            projeto.mudar_peca(prj, "c1", "p1", mudanca)
        assert "remova" in str(e.value) and "adicione" in str(e.value)
    p = projeto.ler(prj)["cards"][0]["pecas"][0]
    assert p["id"] == "p1" and p["tipo"] == "texto"


def test_trechos_sao_substituidos_inteiros(prj):
    trechos = [{"t": "um", "voz": "grita"}, {"t": " dois", "voz": "conversa", "cor": "acento"}]
    projeto.compor(prj, [card(pecas=[texto(trechos=trechos), _tarja()])])
    projeto.mudar_peca(prj, "c1", "p1", {"trechos": [{"t": "só um", "voz": "conversa"}]})
    projeto.mudar_peca(prj, "c1", "p2", {"texto": {"trechos": [{"t": "novo", "voz": "grita"}]}})
    p1, p2 = projeto.ler(prj)["cards"][0]["pecas"]
    assert [t["t"] for t in p1["trechos"]] == ["só um"] and p1["trechos"][0]["cor"] == "texto_escuro"
    assert [t["t"] for t in p2["texto"]["trechos"]] == ["novo"] and p2["texto"]["tam"] == 40


def test_tarja_ancora_padrao_e_invalida(prj):
    projeto.compor(prj, [card(pecas=[_tarja(), _tarja(ancora="dir")])])
    p1, p2 = projeto.ler(prj)["cards"][0]["pecas"]
    assert p1["ancora"] == "esq" and p2["ancora"] == "dir"
    erros = projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[_tarja(ancora="meio")])]})
    assert any(e.startswith("cards[0].pecas[0].ancora:") for e in erros)
    assert projeto.validar({"versao": 1, "nome": "a", "cards": [card(pecas=[_tarja(ancora="centro")])]}) == []


def test_cli_conceito(tmp_path):
    pasta = projeto.novo(str(tmp_path), "x")
    r = rodar("conceito", pasta)
    assert r.returncode == 0 and r.stdout.strip() == ""
    assert rodar("conceito", pasta, "caderno de receitas").returncode == 0
    assert rodar("conceito", pasta).stdout.strip() == "caderno de receitas"
    assert rodar("resumo", pasta).stdout.splitlines()[0] == "conceito: caderno de receitas"


def test_cli_card_mudar(tmp_path):
    pasta = projeto.novo(str(tmp_path), "x")
    projeto.compor(pasta, [card()])
    r = rodar("card", "mudar", pasta, "c1", "--json", '{"fundo": {"tipo": "cor", "cor": "fundo_escuro"}}')
    assert r.returncode == 0, r.stderr
    assert projeto.ler(pasta)["cards"][0]["fundo"]["cor"] == "fundo_escuro"
    r = rodar("card", "mudar", pasta, "c1", "--json", '{"pecas": []}')
    assert r.returncode == 2 and "pecas" in r.stderr


def test_versao_e_o_hash_dos_bytes(prj):
    import hashlib
    with open(os.path.join(prj, projeto.ARQUIVO), "rb") as f:
        esperada = hashlib.sha256(f.read()).hexdigest()[:16]
    assert projeto.versao(prj) == esperada
    assert projeto.versao(prj) == esperada            # do cache, igual
    projeto.definir_conceito(prj, "um conceito")
    assert projeto.versao(prj) != esperada
    with open(os.path.join(prj, projeto.ARQUIVO), "rb") as f:
        assert projeto.versao(prj) == hashlib.sha256(f.read()).hexdigest()[:16]
    with pytest.raises(ErroProjeto):
        projeto.versao(os.path.join(prj, "nao-existe"))


# ---------------------------------------------------------------- trava e gravação condicional (a tela)

def test_trava_faz_esperar(prj):
    import threading
    import time
    projeto.compor(prj, [card()])
    segurou, terminou = threading.Event(), []

    def segurar():
        with projeto.trava(prj):
            segurou.set()
            time.sleep(0.3)
            terminou.append(("segurou", time.monotonic()))

    linha = threading.Thread(target=segurar)
    linha.start()
    segurou.wait(2)
    projeto.mudar_peca(prj, "c1", "p1", {"x": 300})
    terminou.append(("mudou", time.monotonic()))
    linha.join()
    assert [n for n, _ in terminou] == ["segurou", "mudou"]
    assert projeto.ler(prj)["cards"][0]["pecas"][0]["x"] == 300


def test_trava_e_reentrante(prj):
    projeto.compor(prj, [card()])
    with projeto.trava(prj):
        with projeto.trava(prj):
            projeto.mudar_peca(prj, "c1", "p1", {"x": 10})   # a operação trava de novo por dentro
        projeto.mudar_peca(prj, "c1", "p1", {"y": 20})
    p = projeto.ler(prj)["cards"][0]["pecas"][0]
    assert (p["x"], p["y"]) == (10, 20)


def test_trava_de_pasta_que_nao_existe_nao_atrapalha(tmp_path):
    with pytest.raises(ErroProjeto, match="não achei"):
        projeto.mudar_peca(str(tmp_path / "nao-existe"), "c1", "p1", {"x": 1})


def test_gravar_cards_se_grava_com_a_base_certa(prj):
    projeto.compor(prj, [card()])
    base = projeto.versao(prj)
    cards = projeto.ler(prj)["cards"]
    cards[0]["pecas"][0]["x"] = 333
    dados, v = projeto.gravar_cards_se(prj, cards, base)
    assert v == projeto.versao(prj) != base
    assert dados["cards"][0]["pecas"][0]["x"] == 333
    assert dados == projeto.ler(prj)


def test_gravar_cards_se_recusa_base_velha(prj):
    projeto.compor(prj, [card()])
    velha = projeto.versao(prj)
    cards = projeto.ler(prj)["cards"]
    projeto.mudar_peca(prj, "c1", "p1", {"y": 500})
    agora = projeto.versao(prj)
    cards[0]["pecas"][0]["x"] = 333
    with pytest.raises(projeto.ErroConflito) as e:
        projeto.gravar_cards_se(prj, cards, velha)
    assert e.value.versao == agora == projeto.versao(prj)
    assert e.value.dados == projeto.ler(prj)
    assert projeto.ler(prj)["cards"][0]["pecas"][0]["x"] == 108   # nada gravado


def test_gravar_cards_se_nao_muda_marca_nem_conceito(prj):
    projeto.compor(prj, [card()])
    projeto.definir_conceito(prj, "um conceito")
    base = projeto.versao(prj)
    cards = projeto.ler(prj)["cards"]
    projeto.gravar_cards_se(prj, cards + [card(papel="fecho", id="c2", pecas=[])], base)
    d = projeto.ler(prj)
    assert d["conceito"] == "um conceito" and d["nome"] == "Dica 03" and [c["id"] for c in d["cards"]] == ["c1", "c2"]


def test_gravar_cards_se_invalido_diz_os_campos(prj):
    projeto.compor(prj, [card()])
    base = projeto.versao(prj)
    cards = projeto.ler(prj)["cards"]
    cards[0]["pecas"][0]["tam"] = "grande"
    with pytest.raises(ErroProjeto) as e:
        projeto.gravar_cards_se(prj, cards, base)
    assert e.value.campos == ["cards[0].pecas[0].tam: precisa ser número"]
    assert projeto.versao(prj) == base


def test_conferir_arquivos(prj, tmp_path):
    fora = tmp_path / "fora.jpg"
    fora.write_bytes(b"x")
    os.symlink(str(fora), os.path.join(prj, "fotos", "atalho.jpg"))
    open(os.path.join(prj, "fotos", "ok.jpg"), "wb").close()
    cards = [{"id": "c1", "papel": "capa", "fundo": {"tipo": "foto", "arquivo": "fotos/ok.jpg"},
              "pecas": [{"id": "p1", "tipo": "foto", "arquivo": "fotos/falta.jpg"},
                        {"id": "p2", "tipo": "recorte", "arquivo": "fotos/atalho.jpg"}]},
             {"id": "c2", "papel": "meio", "pecas": [{"id": "p1", "tipo": "desenho", "svg": "<svg/>"}]}]
    problemas = projeto.conferir_arquivos(prj, cards)
    assert len(problemas) == 2
    assert "não achei a foto do card 1: fotos/falta.jpg" in problemas
    assert "o recorte do card 1 (fotos/atalho.jpg) é um atalho pra fora da pasta do projeto" in problemas
    assert projeto.conferir_arquivos(prj, cards[:1][:0] + [cards[1]]) == []


@pytest.mark.parametrize("valor", [float("nan"), float("inf"), float("-inf")])
def test_numero_nao_finito_e_invalido(valor):
    from motor.projeto import validar
    dados = {"versao": 1, "nome": "t", "marca": {}, "cards": [
        {"id": "c1", "papel": "meio", "pecas": [{"id": "p1", "tipo": "forma", "forma": "ret", "x": valor, "y": 0,
                                                 "l": 10, "a": 10}]}]}
    assert any("x" in e for e in validar(dados, exigir_ids=True))


def test_gravar_vai_ao_disco_antes_de_trocar(tmp_path, monkeypatch):
    from motor import projeto as prj_
    chamadas = []
    original = prj_.os.fsync
    monkeypatch.setattr(prj_.os, "fsync", lambda fd: chamadas.append(fd) or original(fd))
    prj_.gravar(str(tmp_path), {"versao": 1, "nome": "t", "marca": {}, "cards": []})
    assert chamadas
