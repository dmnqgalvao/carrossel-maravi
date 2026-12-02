"""A ideia visual: o objeto ou a cena que mostra o conteúdo, gravada junto do conceito e exigida pelo `cm compor`."""

import json
import os

import pytest

from motor import cli, conferir, projeto
from motor.projeto import ErroProjeto


def _texto(**extra):
    p = {"tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 56, "papel": "titulo",
         "trechos": [{"t": "Olá mundo", "voz": "grita"}]}
    p.update(extra)
    return p


def _card(papel="capa", pecas=None, **extra):
    c = {"papel": papel, "pecas": [_texto()] if pecas is None else pecas}
    c.update(extra)
    return c


@pytest.fixture
def prj(tmp_path):
    return projeto.novo(str(tmp_path), "Ideia 01")


def _cards_json(tmp_path, cards):
    arq = tmp_path / "cards.json"
    arq.write_text(json.dumps(cards), encoding="utf-8")
    return str(arq)


# ---------------------------------------------------------------- gravar

def test_projeto_novo_e_antigo_tem_ideia_vazia(prj):
    d = projeto.ler(prj)
    assert d["ideia"] == "" and d["sem_ideia"] == ""


def test_definir_ideia_e_sem_ideia_se_excluem(prj):
    projeto.definir_conceito(prj, "a burocracia cai como dominó", ideia="  peças de dominó em fila  ")
    d = projeto.ler(prj)
    assert d["conceito"] == "a burocracia cai como dominó" and d["ideia"] == "peças de dominó em fila"
    projeto.definir_conceito(prj, "tipográfico seco", sem_ideia="ela pediu só tipografia")
    d = projeto.ler(prj)
    assert d["ideia"] == "" and d["sem_ideia"] == "ela pediu só tipografia"
    projeto.definir_conceito(prj, "outro", ideia="um cadeado")
    d = projeto.ler(prj)
    assert d["ideia"] == "um cadeado" and d["sem_ideia"] == ""
    # sem ideia nem motivo: só o conceito muda
    projeto.definir_conceito(prj, "terceiro")
    assert projeto.ler(prj)["ideia"] == "um cadeado"
    with pytest.raises(ErroProjeto):
        projeto.definir_conceito(prj, "x", ideia=3)
    with pytest.raises(ErroProjeto):
        projeto.definir_conceito(prj, "x", ideia="a", sem_ideia="b")


def test_validacao_dos_campos_novos(prj):
    base = {"versao": 1, "nome": "x", "cards": []}
    assert projeto.validar(dict(base, ideia="um cadeado", sem_ideia="")) == []
    assert any(e.startswith("projeto.ideia") for e in projeto.validar(dict(base, ideia=3)))
    assert any(e.startswith("projeto.sem_ideia") for e in projeto.validar(dict(base, sem_ideia=None)))
    # `ideia: true` marca a peça (ou o fundo) que carrega a ideia
    ok = dict(base, cards=[_card(pecas=[_texto(ideia=True)], fundo={"tipo": "cor", "cor": "acento", "ideia": True})])
    assert projeto.validar(ok) == []
    ruim = dict(base, cards=[_card(pecas=[_texto(ideia="sim")])])
    assert any("pecas[0].ideia" in e for e in projeto.validar(ruim))
    ruim = dict(base, cards=[_card(fundo={"tipo": "cor", "cor": "acento", "ideia": 1})])
    assert any("fundo.ideia" in e for e in projeto.validar(ruim))


def test_resumo_mostra_a_ideia_abaixo_do_conceito(prj):
    projeto.compor(prj, [_card()])
    projeto.definir_conceito(prj, "a burocracia cai", ideia="dominó")
    linhas = projeto.resumo(prj).splitlines()
    assert linhas[:2] == ["conceito: a burocracia cai", "ideia: dominó"]
    projeto.definir_conceito(prj, "a burocracia cai", sem_ideia="faz igual a esse post")
    assert projeto.resumo(prj).splitlines()[1] == "sem ideia: faz igual a esse post"


# ---------------------------------------------------------------- linha de comando

def test_cli_conceito_com_ideia(prj, capsys):
    assert cli.main(["conceito", prj, "a burocracia cai", "--ideia", "dominó"]) == 0
    assert capsys.readouterr().out == "conceito gravado: a burocracia cai\nideia gravada: dominó\n"
    assert cli.main(["conceito", prj]) == 0
    assert capsys.readouterr().out == "a burocracia cai\nideia: dominó\n"
    assert cli.main(["conceito", prj, "seco", "--sem-ideia", "a marca proíbe objeto"]) == 0
    assert capsys.readouterr().out == "conceito gravado: seco\nsem ideia: a marca proíbe objeto\n"
    assert cli.main(["conceito", prj, "--ideia", "um cadeado"]) == 0   # sem frase: o conceito fica
    assert projeto.ler(prj)["conceito"] == "seco" and projeto.ler(prj)["ideia"] == "um cadeado"
    capsys.readouterr()
    with pytest.raises(SystemExit):   # as duas ao mesmo tempo, não
        cli.main(["conceito", prj, "x", "--ideia", "a", "--sem-ideia", "b"])


def test_cli_compor_recusa_sem_ideia(prj, tmp_path, capsys):
    arq = _cards_json(tmp_path, [_card()])
    assert cli.main(["compor", prj, arq]) == 2
    erro = capsys.readouterr().err
    assert "ideia" in erro and "--ideia" in erro and "--sem-ideia" in erro
    assert projeto.ler(prj)["cards"] == []
    projeto.definir_conceito(prj, "x", sem_ideia="faz igual a esse post")
    assert cli.main(["compor", prj, arq]) == 0
    projeto.definir_conceito(prj, "x", ideia="dominó")
    assert cli.main(["compor", prj, arq]) == 0
    assert len(projeto.ler(prj)["cards"]) == 1


def test_projeto_antigo_sem_os_campos_continua_abrindo(tmp_path):
    pasta = os.path.join(str(tmp_path), "antigo")
    projeto.gravar(pasta, {"versao": 1, "nome": "antigo", "conceito": "velho", "cards": [dict(_card(), id="c1",
                                                                                            pecas=[dict(_texto(), id="p1")])]})
    with open(os.path.join(pasta, "projeto.json"), encoding="utf-8") as f:
        bruto = json.load(f)
    bruto.pop("ideia", None)
    bruto.pop("sem_ideia", None)
    with open(os.path.join(pasta, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump(bruto, f)
    d = projeto.ler(pasta)
    assert d["ideia"] == "" and len(d["cards"]) == 1


# ---------------------------------------------------------------- conferir: a ideia na capa

def _regras(proj):
    return [a for a in conferir.regras(proj, [], {}, {}) if a["regra"] == "A15"]


def _proj(ideia, capa_pecas, fundo=None):
    capa = {"id": "c1", "papel": "capa", "pecas": capa_pecas}
    if fundo:
        capa["fundo"] = fundo
    fecho = {"id": "c2", "papel": "fecho", "pecas": [dict(_texto(), id="p1", ideia=True)]}
    return {"nome": "x", "ideia": ideia, "cards": [capa, fecho]}


def test_a15_avisa_quando_a_ideia_nao_esta_na_capa():
    achados = _regras(_proj("dominó", [dict(_texto(), id="p1")]))
    assert len(achados) == 1 and achados[0]["nivel"] == "aviso" and achados[0]["card"] == "c1"
    assert "a ideia visual não aparece na capa" in achados[0]["msg"]


def test_a15_cala_com_a_peca_ou_o_fundo_marcados_e_sem_ideia():
    forma = {"id": "p2", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10, "ideia": True}
    assert _regras(_proj("dominó", [dict(_texto(), id="p1"), forma])) == []
    fundo = {"tipo": "foto", "arquivo": "fotos/a.jpg", "ideia": True}
    assert _regras(_proj("dominó", [dict(_texto(), id="p1")], fundo)) == []
    assert _regras(_proj("", [dict(_texto(), id="p1")])) == []          # sem ideia gravada: nada a conferir
    assert _regras({"nome": "x", "cards": []}) == []


def test_ideia_ou_motivo_vazio_e_erro_e_nao_mexe_em_nada(prj, capsys):
    projeto.definir_conceito(prj, "x", ideia="dominó")
    for campo in ("ideia", "sem_ideia"):
        with pytest.raises(ErroProjeto, match="vazi"):
            projeto.definir_conceito(prj, "outro", **{campo: "   "})
    d = projeto.ler(prj)
    assert (d["conceito"], d["ideia"], d["sem_ideia"]) == ("x", "dominó", "")
    assert cli.main(["conceito", prj, "--sem-ideia", ""]) == 2
    assert "vazi" in capsys.readouterr().err
    assert projeto.ler(prj)["ideia"] == "dominó"
