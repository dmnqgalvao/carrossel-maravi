"""A revisão de diretora de arte (`cm revisar`): a folha grande dos cards numerados em previa/revisao.jpg, os
números que ajudam a julgar (escala, texto, arranjo repetido, ideia, capa no feed) e o que a revisão achou e mudou
gravado no projeto."""

import json
import os

import pytest
from PIL import Image

from motor import cli, projeto, revisar


def _txt(t, tam, y, papel="corpo", x=108, l=864, a=None, **kw):
    p = {"tipo": "texto", "x": x, "y": y, "l": l, "tam": tam, "papel": papel,
         "trechos": [{"t": t, "voz": "grita" if papel == "titulo" else "conversa", "cor": "texto_escuro"}]}
    if a is not None:
        p["a"] = a
    p.update(kw)
    return p


def _cards():
    return [
        {"id": "c1", "papel": "capa", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
         "pecas": [_txt("Três jeitos", 150, 300, "titulo", ideia=True), _txt("de guardar o pão", 48, 520)]},
        {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
         "pecas": [_txt("um", 60, 200, "titulo"), _txt("texto do miolo com algumas palavras", 52, 400)]},
        {"id": "c3", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
         "pecas": [_txt("dois", 60, 200, "titulo"), _txt("outro texto do miolo", 52, 400)]},
        {"id": "c4", "papel": "fecho", "fundo": {"tipo": "cor", "cor": "acento"},
         "pecas": [_txt("E você, guarda como?", 90, 500, "titulo", ideia=True),
                   _txt("@suamarca", 22, 1245, "assinatura", l=400)]},
    ]


def _medidas(cards):
    """Medidas de mentira: a caixa de cada texto do tamanho da coluna e de uma linha."""
    return [{"card": c["id"], "peca": p["id"], "x": p["x"], "y": p["y"], "l": p["l"], "a": p["tam"] * 1.2}
            for c in cards for p in c["pecas"]]


def _prj(tmp_path, cards=None, ideia="pão"):
    pasta = projeto.novo(str(tmp_path), "revisao")
    projeto.compor(pasta, cards or _cards())
    projeto.definir_conceito(pasta, "um conceito", ideia=ideia)
    return pasta


def test_numeros_escala_texto_ideia_e_capa(tmp_path, dados):
    dados_prj = projeto.ler(_prj(tmp_path))
    n = revisar.numeros(dados_prj, _medidas(dados_prj["cards"]))
    c = {x["card"]: x for x in n["cards"]}
    assert c["c1"]["escala"] == pytest.approx(150 / 48.0, abs=0.01) and c["c2"]["escala"] == pytest.approx(60 / 52.0, abs=0.01)
    assert c["c4"]["escala"] is None and c["c4"]["maior"] == 90   # um tamanho só: a assinatura não conta
    assert 0 < c["c1"]["texto"] < 0.4 and c["c4"]["texto"] < c["c1"]["texto"]
    assert n["capa"] == {"card": "c1", "titulo": 150, "no_feed": 25.0, "le": True}
    assert n["ideia"] == {"ideia": "pão", "capa": True, "miolo": 0, "de_miolo": 2, "fecho": True}
    assert n["repetidos"] == [[2, 3]]                 # o mesmo arranjo nos cards 2 e 3
    alertas = " | ".join(n["alertas"])
    assert "cards 2 e 3 com o mesmo arranjo" in alertas
    assert "não volta em nenhum card do miolo" in alertas
    assert "cards 2 e 3 com a letra quase do mesmo tamanho" in alertas


def test_capa_que_nao_le_no_feed_e_sem_salto(tmp_path, dados):
    cards = _cards()
    cards[0]["pecas"] = [_txt("Um título pequeno demais na capa", 60, 300, "titulo"), _txt("e o resto", 48, 500)]
    dados_prj = projeto.ler(_prj(tmp_path, cards))
    n = revisar.numeros(dados_prj, _medidas(dados_prj["cards"]))
    assert n["capa"]["no_feed"] == 10.0 and not n["capa"]["le"]
    assert any("1/6" in a for a in n["alertas"]) and any("salto de escala" in a for a in n["alertas"])
    assert any("não está marcada na capa" in a for a in n["alertas"])


def test_capa_de_um_tamanho_so_e_sem_ideia_gravada(tmp_path, dados):
    cards = _cards()
    cards[0]["pecas"] = [_txt("Só o título", 150, 300, "titulo")]
    pasta = projeto.novo(str(tmp_path), "sem-ideia")
    projeto.compor(pasta, cards)
    dados_prj = projeto.ler(pasta)
    n = revisar.numeros(dados_prj, _medidas(dados_prj["cards"]))
    assert any("salto de escala (1.0×)" in a for a in n["alertas"])
    assert not any("ideia" in a for a in n["alertas"])
    saida = revisar.formatar(pasta, {"folha": "previa/revisao.jpg", "numeros": n})
    assert "sem ideia visual gravada" in saida and "ideia (" not in saida


def test_sem_ideia_nao_cobra_ideia(tmp_path, dados):
    pasta = _prj(tmp_path)
    projeto.definir_conceito(pasta, None, sem_ideia="ajuste de carrossel existente")
    dados_prj = projeto.ler(pasta)
    n = revisar.numeros(dados_prj, _medidas(dados_prj["cards"]))
    assert n["ideia"] == {"sem_ideia": "ajuste de carrossel existente"}
    assert not any("ideia" in a for a in n["alertas"])


def test_anotar_grava_no_projeto_curto(tmp_path, dados, capsys):
    pasta = _prj(tmp_path)
    assert cli.main(["revisar", pasta, "--achou=o card 3 repetia o 2", "--mudou", "o 3 virou foto cheia",
                     "--mais-fraco", "3"]) == 0
    assert "revisão gravada" in capsys.readouterr().out
    r = projeto.ler(pasta)["revisao"]
    assert r["achou"] == "o card 3 repetia o 2" and r["mudou"] == "o 3 virou foto cheia" and r["mais_fraco"] == "3"
    assert r["quando"]
    assert cli.main(["revisar", pasta, "--mudou", "x" * 500]) == 2
    assert projeto.validar(dict(projeto.ler(pasta), revisao={"outro": "x"}))
    assert projeto.validar(dict(projeto.ler(pasta), revisao="texto"))


@pytest.mark.navegador
def test_revisar_grava_a_folha_e_imprime_os_numeros(tmp_path, dados, capsys):
    pasta = _prj(tmp_path)
    assert cli.main(["revisar", pasta]) == 0
    saida = capsys.readouterr().out
    caminho = saida.splitlines()[0]
    assert caminho == os.path.join(pasta, "previa", "revisao.jpg") and os.path.isfile(caminho)
    with Image.open(caminho) as im:
        assert im.width > 4 * revisar.MINI_L     # os quatro cards lado a lado, e a capa do feed no canto
        assert im.height < 2 * revisar.MINI_L * 1350 / 1080 + 200
    assert "card 1 (capa): escala 3.1×" in saida and "capa no feed" in saida and "direcao-de-arte.md" in saida
    assert cli.main(["revisar", pasta, "--json"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["folha"] == "previa/revisao.jpg" and len(r["numeros"]["cards"]) == 4
    # a prévia não apaga a folha da revisão
    assert cli.main(["previa", pasta]) == 0
    assert os.path.isfile(caminho)
