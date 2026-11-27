"""O modelo de estrutura de um post ("faz igual a esse post"): o rascunho que sai das medidas, a validação que
não deixa entrar o texto da referência e o que fica gravado em `referencias/<rótulo>/estruturas/`."""

import copy
import importlib.util
import json
import os

import pymupdf
import pytest

from motor import cli, estrutura, marca, referencia
from motor.referencia import ErroReferencia

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("marca_de_mentira", os.path.join(RAIZ, "tools", "marca_de_mentira.py"))
mentira = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mentira)

MARCA = "Loja Verde"


def guardar_carrossel(tmp_path, n, rotulo):
    pasta = tmp_path / ("carrossel-%d" % n)
    pasta.mkdir()
    for i, card in enumerate(mentira.carrossel(n), 1):
        card.save(str(pasta / ("%02d.png" % i)))
    return referencia.guardar(MARCA, [str(pasta)], rotulo=rotulo)


def guardar_pdf(tmp_path, rotulo="feed"):
    """Capa, dois cards de miolo e fecho, em 810 x 1012,5 (× 4/3 = 1080 x 1350)."""
    doc = pymupdf.open()
    paginas = [
        [("Rotina boa", 81, 700, 90), ("o que muda quando você começa cedo", 81, 800, 30)],
        [("Passo um", 81, 200, 48), ("separe o que importa", 81, 300, 30), ("antes de começar o dia", 81, 340, 30),
         ("@suamarca", 81, 940, 16)],
        [("Passo dois", 405, 200, 48), ("um copo de água", 405, 300, 30)],
        [("Gostou?", 300, 500, 60)],
    ]
    for textos in paginas:
        pg = doc.new_page(width=810, height=1012.5)
        for texto, x, y, tam in textos:
            pg.insert_text((x, y), texto, fontsize=tam, fontname="helv")
    caminho = str(tmp_path / "feed.pdf")
    doc.save(caminho)
    doc.close()
    return referencia.guardar(MARCA, [caminho], rotulo=rotulo)


def _chaves(obj):
    if isinstance(obj, dict):
        return set(obj) | set().union(*[_chaves(v) for v in obj.values()])
    if isinstance(obj, list):
        return set().union(*[_chaves(v) for v in obj]) if obj else set()
    return set()


# ---------------------------------------------------------------- o rascunho

def test_rascunho_de_imagens_traz_forma_e_foto(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    r = estrutura.rascunho(MARCA, "post-1")
    assert r["versao"] == 1 and r["referencia"] == "post-1" and r["paginas"] == [1, 5]
    assert [c["pagina"] for c in r["cards"]] == [1, 2, 3, 4, 5]
    esperado = mentira.ESPEC["carrosseis"][1]
    assert [c["forma"] for c in r["cards"]] == [e["forma"] for e in esperado]
    assert [c["fundo"] for c in r["cards"]] == [e["fundo"] for e in esperado]
    partido = r["cards"][1]
    assert partido["foto"]["x"] == pytest.approx(0.5, abs=0.05) and partido["foto"]["l"] == pytest.approx(0.5, abs=0.05)
    assert r["cards"][2]["foto"] is None                       # tipografia: sem foto
    for c in r["cards"]:
        assert c["textos"] == [] and c["recursos"] == [] and c["obs"] == "" and c["estimado"] is True
    assert estrutura.validar(r) == []


def test_rascunho_de_pdf_traz_as_caixas_de_texto_sem_o_texto(dados, tmp_path):
    guardar_pdf(tmp_path)
    r = estrutura.rascunho(MARCA, "feed")
    assert estrutura.validar(r) == []
    assert not (_chaves(r) & {"t", "texto", "copy", "trechos"})
    em_texto = json.dumps(r, ensure_ascii=False)
    for trecho in ("Rotina", "Passo", "separe", "Gostou", "@suamarca"):
        assert trecho not in em_texto, "o texto da referência vazou pra estrutura: %s" % trecho

    capa = r["cards"][0]["textos"]
    assert [t["papel"] for t in capa] == ["titulo", "corpo"]
    titulo = capa[0]
    assert titulo["tam"] == pytest.approx(120, abs=1) and titulo["palavras"] == 2
    assert titulo["caixa"]["x"] == pytest.approx(0.1, abs=0.01)
    assert titulo["alinhamento"] == "esquerda"
    assert capa[1]["palavras"] == 7 and capa[1]["tam"] == pytest.approx(40, abs=1)

    miolo = r["cards"][1]["textos"]
    assert [t["papel"] for t in miolo] == ["titulo", "corpo", "assinatura"]
    corpo = miolo[1]
    assert corpo["palavras"] == 9                      # as duas linhas viraram um bloco só
    assert corpo["caixa"]["y"] < 0.3 < corpo["caixa"]["y"] + corpo["caixa"]["a"]
    assert r["cards"][2]["textos"][0]["caixa"]["x"] == pytest.approx(0.5, abs=0.01)


def test_primeiro_e_capa_e_ultimo_e_fecho(dados, tmp_path):
    guardar_carrossel(tmp_path, 2, "post-2")
    papeis = [c["papel"] for c in estrutura.rascunho(MARCA, "post-2")["cards"]]
    assert papeis == ["capa", "meio", "meio", "meio", "fecho"]
    assert [c["papel"] for c in estrutura.rascunho(MARCA, "post-2", (4, 5))["cards"]] == ["capa", "fecho"]
    assert [c["papel"] for c in estrutura.rascunho(MARCA, "post-2", (3, 3))["cards"]] == ["capa"]


def test_paginas_escolhem_o_carrossel(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    r = estrutura.rascunho(MARCA, "post-1", (2, 4))
    assert r["paginas"] == [2, 4] and [c["pagina"] for c in r["cards"]] == [2, 3, 4]
    assert r["cards"][0]["forma"] == "card-partido"
    for ruim in ((0, 2), (4, 9), (3, 2)):
        with pytest.raises(ErroReferencia, match="páginas"):
            estrutura.rascunho(MARCA, "post-1", ruim)
    with pytest.raises(ErroReferencia, match="cm referencia listar"):
        estrutura.rascunho(MARCA, "nao-tem")


# ---------------------------------------------------------------- a validação

def _modelo():
    return {"versao": 1, "referencia": "post-1", "paginas": [1, 2], "cards": [
        {"pagina": 1, "papel": "capa", "forma": "foto-cheia", "fundo": "foto",
         "foto": {"x": 0, "y": 0, "l": 1, "a": 1},
         "textos": [{"papel": "titulo", "caixa": {"x": 0.09, "y": 0.66, "l": 0.5, "a": 0.12},
                     "alinhamento": "esquerda", "tam": 160, "palavras": 1}],
         "recursos": ["selo redondo no alto"], "obs": "", "estimado": False},
        {"pagina": 2, "papel": "fecho", "forma": "tipografia", "fundo": "escuro", "foto": None, "textos": [],
         "recursos": [], "obs": "chamada numa tarja em acento", "estimado": True}]}


@pytest.mark.parametrize("mexer,trecho", [
    (lambda d: d["cards"][0].update(forma="foto-gigante"), "forma"),
    (lambda d: d["cards"][0].update(papel="miolo"), "papel"),
    (lambda d: d["cards"][0].update(fundo="verde"), "fundo"),
    (lambda d: d["cards"][0]["foto"].update(x=1.2), "caixa"),
    (lambda d: d["cards"][0]["foto"].update(l=-0.1), "caixa"),
    (lambda d: d["cards"][0]["foto"].update(x=0.6, l=0.6), "caixa"),
    (lambda d: d["cards"][0]["foto"].pop("a"), "caixa"),
    (lambda d: d["cards"][0]["textos"][0]["caixa"].update(y="baixo"), "caixa"),
    (lambda d: d["cards"][0]["textos"][0].update(tam="grande"), "tam"),
    (lambda d: d["cards"][0]["textos"][0].update(palavras=None), "palavras"),
    (lambda d: d["cards"][0]["textos"][0].update(papel="subtitulo"), "papel"),
    (lambda d: d["cards"][0]["textos"][0].update(alinhamento="justificado"), "alinhamento"),
    (lambda d: d["cards"][1].update(obs="x" * 201), "obs"),
    (lambda d: d["cards"][1].update(pagina=9), "página"),
    (lambda d: d.update(cards=[]), "card"),
    (lambda d: d.update(versao=2), "versao"),
])
def test_validar_recusa_forma_e_caixa_ruins(mexer, trecho):
    assert estrutura.validar(_modelo()) == []
    dados = _modelo()
    mexer(dados)
    erros = estrutura.validar(dados)
    assert erros and any(trecho in e for e in erros), erros


def test_validar_aceita_as_formas_do_repertorio():
    dados = _modelo()
    dados["cards"][0]["forma"] = "mosaico"
    dados["cards"][1]["forma"] = "cartao-sobre-foto"
    assert estrutura.validar(dados) == []


@pytest.mark.parametrize("onde", ["card", "texto", "raiz", "recurso"])
@pytest.mark.parametrize("chave", ["t", "texto", "copy", "trechos"])
def test_validar_recusa_chave_de_conteudo(onde, chave):
    dados = _modelo()
    alvo = {"card": dados["cards"][0], "texto": dados["cards"][0]["textos"][0], "raiz": dados}.get(onde)
    if onde == "recurso":
        dados["cards"][0]["recursos"] = [{"nome": "selo", chave: "frase da referência"}]
    else:
        alvo[chave] = "frase da referência"
    erros = estrutura.validar(dados)
    assert any("o que estava escrito" in e for e in erros), erros


def test_validar_nao_e_objeto():
    assert estrutura.validar([]) and estrutura.validar(None)


# ---------------------------------------------------------------- gravar e ler

def test_gravar_e_ler(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    assert estrutura.ler(MARCA, "post-1") is None
    r = estrutura.rascunho(MARCA, "post-1")
    r["cards"][1]["obs"] = "painel da foto do lado oposto ao do título"
    caminho = estrutura.gravar(MARCA, "post-1", r)
    pasta = os.path.join(dados, "marcas", marca.slug(MARCA), "referencias", "post-1", "estruturas")
    assert caminho == os.path.join(pasta, "p1-5.json")
    assert estrutura.ler(MARCA, "post-1") == r == estrutura.ler(MARCA, "post-1", (1, 5))
    assert estrutura.ler(MARCA, "post-1", (2, 4)) is None

    parte = estrutura.rascunho(MARCA, "post-1", (2, 4))
    assert estrutura.gravar(MARCA, "post-1", parte).endswith("p2-4.json")
    assert estrutura.ler(MARCA, "post-1", (2, 4)) == parte

    ruim = copy.deepcopy(r)
    ruim["cards"][0]["textos"] = [{"papel": "titulo", "t": "Rotina", "caixa": {"x": 0, "y": 0, "l": 1, "a": 0.1},
                                   "alinhamento": "esquerda", "tam": 160, "palavras": 1}]
    with pytest.raises(ErroReferencia, match="não foi gravada"):
        estrutura.gravar(MARCA, "post-1", ruim)
    assert estrutura.ler(MARCA, "post-1") == r                  # a que estava continua

    outra = copy.deepcopy(r)
    outra["referencia"] = "post-9"
    with pytest.raises(ErroReferencia, match="post-9"):
        estrutura.gravar(MARCA, "post-1", outra)
    fora = copy.deepcopy(r)
    fora["paginas"] = [1, 9]
    with pytest.raises(ErroReferencia, match="páginas"):
        estrutura.gravar(MARCA, "post-1", fora)
    assert sorted(os.listdir(pasta)) == ["p1-5.json", "p2-4.json"]     # nada de temporário largado


def test_gravar_nao_escreve_atraves_de_atalho(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    fora = tmp_path / "fora"
    fora.mkdir()
    pasta = os.path.join(dados, "marcas", marca.slug(MARCA), "referencias", "post-1", "estruturas")
    os.symlink(str(fora), pasta)
    with pytest.raises(ErroReferencia, match="atalho"):
        estrutura.gravar(MARCA, "post-1", estrutura.rascunho(MARCA, "post-1"))
    assert os.listdir(str(fora)) == []


# ---------------------------------------------------------------- a linha de comando

def test_cli_estrutura(dados, tmp_path, capsys):
    guardar_carrossel(tmp_path, 1, "post-1")
    assert cli.main(["referencia", "estrutura", MARCA, "post-1"]) == 0
    assert "--rascunho" in capsys.readouterr().out             # ainda não tem: diz como fazer, e sai com 0

    assert cli.main(["referencia", "estrutura", MARCA, "post-1", "--rascunho"]) == 0
    rascunho = json.loads(capsys.readouterr().out)
    assert len(rascunho["cards"]) == 5

    arquivo = tmp_path / "estrutura.json"
    arquivo.write_text(json.dumps(rascunho), encoding="utf-8")
    assert cli.main(["referencia", "estrutura", MARCA, "post-1", "--gravar", str(arquivo)]) == 0
    assert capsys.readouterr().out.strip().endswith(os.path.join("estruturas", "p1-5.json"))
    assert cli.main(["referencia", "estrutura", MARCA, "post-1"]) == 0
    assert json.loads(capsys.readouterr().out) == rascunho

    assert cli.main(["referencia", "estrutura", MARCA, "post-1", "--paginas", "2-3", "--rascunho"]) == 0
    assert [c["pagina"] for c in json.loads(capsys.readouterr().out)["cards"]] == [2, 3]

    rascunho["cards"][0]["forma"] = "foto-gigante"
    arquivo.write_text(json.dumps(rascunho), encoding="utf-8")
    assert cli.main(["referencia", "estrutura", MARCA, "post-1", "--gravar", str(arquivo)]) == 2
    assert "forma" in capsys.readouterr().err
    arquivo.write_text("{não é json", encoding="utf-8")
    assert cli.main(["referencia", "estrutura", MARCA, "post-1", "--gravar", str(arquivo)]) == 2
    assert cli.main(["referencia", "estrutura", MARCA, "nao-tem", "--rascunho"]) == 2
    with pytest.raises(SystemExit):     # --rascunho e --gravar não vão juntos
        cli.main(["referencia", "estrutura", MARCA, "post-1", "--rascunho", "--gravar", str(arquivo)])
