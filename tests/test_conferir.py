import os

import pytest
from PIL import Image

from motor import cli, conferir, geometria, projeto

FOTO = {"tipo": "foto", "arquivo": "fotos/x.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}}
# foto 1000x1000 cobrindo o card: o rosto cai em x 405..675, y 135..405
ANALISE = {"l": 1000, "a": 1000, "lum_media": 0.5, "pessoa": {"x": 0.3, "y": 0.1, "l": 0.4, "a": 0.9},
           "rosto": {"x": 0.4, "y": 0.1, "l": 0.2, "a": 0.2},
           "calma": [{"x": 0.0, "y": 0.5, "l": 0.3, "a": 0.4, "lum": 0.2}]}


def txt(id="p1", t="olá mundo", tam=60, papel="corpo", x=108, y=108, l=400, cor="texto_escuro", **kw):
    tr = {"t": t, "voz": kw.pop("voz", "conversa"), "cor": cor}
    tr.update(kw.pop("trecho", {}))
    p = {"id": id, "tipo": "texto", "x": x, "y": y, "l": l, "a": 100, "tam": tam, "papel": papel, "trechos": [tr]}
    p.update(kw)
    return p


def med(peca, x=108, y=108, l=400, a=100, card="c1", **kw):
    m = {"card": card, "peca": peca, "x": x, "y": y, "l": l, "a": a, "largura": l, "altura": a, "linhas": 1, "estoura": False}
    m.update(kw)
    return m


def card(pecas, id="c1", papel="meio", fundo=None, tipo="lista"):
    return {"id": id, "papel": papel, "tipo": tipo, "fundo": fundo or {"tipo": "cor", "cor": "fundo_claro"}, "pecas": pecas}


def prj(cards, marca=None):
    return {"versao": 1, "nome": "t", "marca": marca or {}, "cards": cards}


def regras_de(cards, medidas=(), analises=None, fundos=None, marca=None):
    return conferir.regras(prj(cards, marca), list(medidas), analises or {}, fundos or {})


def ids(achados):
    return [a["regra"] for a in achados]


def liso(cor):
    return Image.new("RGB", (1080, 1350), cor)


# ---------------------------------------------------------------- geometria

def test_contraste_e_intersecao():
    assert geometria.contraste("#ffffff", "#000000") == pytest.approx(21)
    assert geometria.contraste("#ffffff", "#fb76b2") == pytest.approx(2.5, abs=0.15)
    assert geometria.intersecao((0, 0, 10, 10), (5, 5, 10, 10)) == 25
    assert geometria.intersecao((0, 0, 10, 10), (10, 0, 5, 5)) == 0


# ---------------------------------------------------------------- E1

def test_e1_texto_sobre_rosto():
    c = card([txt(x=420, y=200)], fundo=FOTO)
    r = regras_de([c], [med("p1", x=420, y=200)], {"fotos/x.jpg": ANALISE})
    (a,) = [a for a in r if a["regra"] == "E1"]
    assert a["nivel"] == "erro" and a["card"] == "c1" and a["peca"] == "p1"
    assert "card 1 (meio)" in a["msg"] and "esquerda" in a["msg"] and "olá mundo" in a["msg"]


def test_e1_foto_como_peca_abaixo_do_texto():
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 1080, "a": 1350}
    c = card([foto, txt(x=420, y=200)])
    assert "E1" in ids(regras_de([c], [med("p1", x=420, y=200)], {"fotos/x.jpg": ANALISE}))


def test_e1_ignora_texto_atras_do_recorte():
    rec = {"id": "r", "tipo": "recorte", "arquivo": "fotos/x.jpg"}
    c = card([txt(x=420, y=200), rec], fundo=FOTO)
    assert "E1" not in ids(regras_de([c], [med("p1", x=420, y=200)], {"fotos/x.jpg": ANALISE}))


def test_e1_texto_ao_lado_do_rosto_passa():
    c = card([txt(x=20, y=200, l=200)], fundo=FOTO)
    assert "E1" not in ids(regras_de([c], [med("p1", x=20, y=200, l=200)], {"fotos/x.jpg": ANALISE}))


def test_e1_sem_analise_pula():
    c = card([txt(x=420, y=200)], fundo=FOTO)
    assert "E1" not in ids(regras_de([c], [med("p1", x=420, y=200)], {}))


# ---------------------------------------------------------------- E2

def test_e2_corpo_miudo():
    r = regras_de([card([txt(tam=28)])], [med("p1")])
    assert "E2" in ids(r)


def test_e2_corpo_ok_e_titulo_pequeno_nao_conta():
    assert "E2" not in ids(regras_de([card([txt(tam=30), txt(id="p2", tam=20, papel="detalhe")])], [med("p1"), med("p2")]))


# ---------------------------------------------------------------- E3

def test_e3_contraste_baixo_dispara():
    c = card([txt(tam=40, cor="#ffffff")])
    r = regras_de([c], [med("p1")], fundos={"c1": liso("#fb76b2")})
    (a,) = [a for a in r if a["regra"] == "E3"]
    assert a["nivel"] == "erro" and "contraste" in a["msg"]


def test_e3_contraste_bom_passa():
    c = card([txt(tam=40, cor="#ffffff")])
    assert "E3" not in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#2b2b2b")}))


def test_e3_limite_depende_do_tamanho():
    # razão ~2,5 em tam 60: o limite é 3,0, dispara; em #767676 sobre branco (4,5) com tam 40 passa
    c = card([txt(tam=60, cor="#ffffff")])
    assert "E3" in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#fb76b2")}))
    c = card([txt(tam=40, cor="#767676")])
    assert "E3" not in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#ffffff")}))
    c = card([txt(tam=40, cor="#999999")])
    assert "E3" in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#ffffff")}))


def test_e3_mede_contra_o_apoio_da_imagem():
    # fundo do card escuro mas a tarja atrás do texto é clara: texto branco estoura
    im = liso("#2b2b2b")
    im.paste((255, 255, 255), (100, 100, 520, 220))
    c = card([txt(tam=60, cor="#ffffff")])
    assert "E3" in ids(regras_de([c], [med("p1")], fundos={"c1": im}))


def test_e3_sem_fundo_pula():
    assert "E3" not in ids(regras_de([card([txt(cor="#ffffff")])], [med("p1")]))


# ---------------------------------------------------------------- E4

MARCA3 = {"fontes": {"grita": {"familia": "A", "peso": 800}, "conversa": {"familia": "B", "peso": 400},
                     "extra": {"familia": "C", "peso": 400}}}


def test_e4_tres_familias():
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), txt(id="p3", voz="extra")])
    assert "E4" in ids(regras_de([c], marca=MARCA3))


def test_e4_extra_dentro_de_tarja_nao_conta():
    tarja = {"id": "t", "tipo": "tarja", "x": 0, "y": 0, "l": 0, "a": 0, "cor": "acento",
             "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "oi", "voz": "extra"}]}}
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), tarja])
    assert "E4" not in ids(regras_de([c], marca=MARCA3))


def test_e4_extra_sem_marca_extra_vira_conversa():
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), txt(id="p3", voz="extra")])
    assert "E4" not in ids(regras_de([c]))


# ---------------------------------------------------------------- E5, E6

def test_e5_fora_do_card():
    c = card([txt()])
    assert "E5" in ids(regras_de([c], [med("p1", x=900, l=400)]))


def test_e5_sangra_e_dentro_passam():
    assert "E5" not in ids(regras_de([card([txt(sangra=True)])], [med("p1", x=-20, l=400)]))
    assert "E5" not in ids(regras_de([card([txt()])], [med("p1", x=108, l=400)]))


def test_e6_palavra_estoura():
    r = regras_de([card([txt()])], [med("p1", estoura=True)])
    (a,) = [a for a in r if a["regra"] == "E6"]
    assert a["nivel"] == "erro"
    assert "E6" not in ids(regras_de([card([txt()])], [med("p1")]))


# ---------------------------------------------------------------- A1..A7

def test_a1_tamanhos():
    pecas = [txt(id="p%d" % i, tam=t) for i, t in enumerate((40, 50, 60, 70))]
    ms = [med("p%d" % i) for i in range(4)]
    assert "A1" in ids(regras_de([card(pecas)], ms))
    assert "A1" not in ids(regras_de([card(pecas[:3])], ms[:3]))
    assinatura = txt(id="s", tam=24, papel="assinatura")
    assert "A1" not in ids(regras_de([card(pecas[:3] + [assinatura])], ms[:3] + [med("s")]))


def test_a2_destaques():
    dois = txt(trecho={"sublinhado": True})
    dois["trechos"].append({"t": " e ", "voz": "conversa", "cor": "texto_escuro"})
    dois["trechos"].append({"t": "marcado", "voz": "conversa", "cor": "texto_escuro", "marca_texto": "#ffee00"})
    assert "A2" in ids(regras_de([card([dois])], [med("p1")]))
    assert "A2" not in ids(regras_de([card([txt(trecho={"sublinhado": True})])], [med("p1")]))


def test_a2_tarja_e_cor_diferente():
    tarja = {"id": "t", "tipo": "tarja", "x": 0, "y": 0, "l": 0, "a": 0, "cor": "acento",
             "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "oi", "voz": "conversa"}]}}
    p = txt(t="um texto comprido normal")
    p["trechos"].append({"t": "destaque", "voz": "conversa", "cor": "#ff0000"})
    assert "A2" in ids(regras_de([card([tarja, p])], [med("p1")]))


def test_a3_margem():
    assert "A3" in ids(regras_de([card([txt()])], [med("p1", x=40)]))
    assert "A3" in ids(regras_de([card([txt()])], [med("p1", x=108, l=900)]))
    assert "A3" not in ids(regras_de([card([txt()])], [med("p1", x=108, l=864)]))
    assert "A3" not in ids(regras_de([card([txt(papel="assinatura")])], [med("p1", x=40)]))
    assert "A3" not in ids(regras_de([card([txt(sangra=True)])], [med("p1", x=40)]))


def test_a4_palavras():
    def com(n):
        return regras_de([card([txt(t=" ".join(["a"] * n))])], [med("p1")])
    assert "A4" in ids(com(51))
    assert "A4" not in ids(com(50))


def test_a5_fundo_repetido():
    a = card([], id="c1")
    b = card([], id="c2")
    assert "A5" in ids(regras_de([a, b]))
    c = card([], id="c2", fundo={"tipo": "cor", "cor": "#ffffff"})
    assert "A5" not in ids(regras_de([a, c]))
    assert "A5" in ids(regras_de([card([], id="c1", fundo={"tipo": "cor", "cor": "#F7F7F7"}), b]))


def test_a6_capa_sem_foto():
    assert "A6" in ids(regras_de([card([], papel="capa")]))
    assert "A6" not in ids(regras_de([card([], papel="capa", fundo=FOTO)]))
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 100, "a": 100}
    assert "A6" not in ids(regras_de([card([foto], papel="capa")]))
    assert "A6" not in ids(regras_de([card([], papel="meio")]))


def _meios(n, tipo):
    return [card([txt(x=108, y=300)], id="c%d" % i, tipo=tipo, fundo={"tipo": "cor", "cor": "#%06x" % (i * 1000)})
            for i in range(n)]


def test_a7_layout_repetido():
    assert "A7" in ids(regras_de(_meios(4, "dica")))
    assert "A7" not in ids(regras_de(_meios(3, "dica")))


def test_a7_quatro_listas_iguais_nao_dispara():
    assert "A7" not in ids(regras_de(_meios(4, "lista")))


# ---------------------------------------------------------------- ordem e mensagens

def test_ordem_por_card_com_erros_primeiro():
    c1 = card([txt(tam=28, x=40)], id="c1")
    c2 = card([txt(tam=28)], id="c2", fundo={"tipo": "cor", "cor": "#ffffff"})
    r = regras_de([c1, c2], [med("p1", x=40), med("p1", card="c2")])
    assert [a["card"] for a in r] == ["c1", "c1", "c2"]
    assert [a["nivel"] for a in r][:2] == ["erro", "aviso"]


def test_formatar():
    assert "tudo certo" in conferir.formatar([])
    t = conferir.formatar(regras_de([card([txt(tam=28)])], [med("p1")]))
    assert "card c1" in t and "E2" in t


# ---------------------------------------------------------------- CLI

def _fake(monkeypatch, achados):
    monkeypatch.setattr(conferir, "rodar", lambda pasta: achados)


def test_cli_sai_1_com_erro(monkeypatch, capsys):
    _fake(monkeypatch, [{"nivel": "erro", "regra": "E2", "card": "c1", "peca": "p1", "msg": "corpo miúdo"}])
    assert cli.main(["conferir", "x"]) == 1
    assert "corpo miúdo" in capsys.readouterr().out


def test_cli_sai_0_so_com_aviso(monkeypatch, capsys):
    _fake(monkeypatch, [{"nivel": "aviso", "regra": "A4", "card": "c1", "peca": None, "msg": "muitas palavras"}])
    assert cli.main(["conferir", "x"]) == 0
    _fake(monkeypatch, [])
    assert cli.main(["conferir", "x"]) == 0
    assert "tudo certo" in capsys.readouterr().out


def test_cli_json(monkeypatch, capsys):
    import json
    _fake(monkeypatch, [{"nivel": "aviso", "regra": "A4", "card": "c1", "peca": None, "msg": "m"}])
    assert cli.main(["conferir", "x", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["regra"] == "A4"


# ---------------------------------------------------------------- rodar

def test_rodar_sem_modelo_avisa_e_segue(monkeypatch, tmp_path):
    from motor import foto
    pasta = os.path.join(str(tmp_path), "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "t", "marca": {}, "cards": [card([], papel="capa", fundo=FOTO)]})
    def sem_modelo(p, a):
        raise foto.ErroFoto("sem rede")
    monkeypatch.setattr(foto, "analisar", sem_modelo)
    class S:
        def __init__(s, p): s.projeto = projeto.ler(p)
        def __enter__(s): return s
        def __exit__(s, *a): return False
        def medir(s): return []
        def fundo_sem_texto(s, i): return liso("#ffffff")
    import motor.render
    monkeypatch.setattr(motor.render, "Sessao", S)
    r = conferir.rodar(pasta)
    (a,) = [a for a in r if a["regra"] == "A0"]
    assert a["nivel"] == "aviso" and a["card"] is None and "rosto" in a["msg"]


@pytest.mark.navegador
def test_rodar_projeto_real(tmp_path):
    pasta = os.path.join(str(tmp_path), "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "t", "marca": {}, "cards": [
        card([txt(tam=24, x=108, y=108, l=800)], papel="meio", fundo={"tipo": "cor", "cor": "#ffffff"})]})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    achados = conferir.rodar(pasta)
    assert "E2" in ids(achados)
    assert all(set(a) == {"nivel", "regra", "card", "peca", "msg"} for a in achados)
