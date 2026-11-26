import os
import re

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
    # branco no acento dá 2,5: em tam 56 o mínimo é 3,0 e dispara; em #767676 sobre branco (4,5) com tam 40 passa
    c = card([txt(tam=56, cor="#ffffff")])
    assert "E3" in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#fb76b2")}))
    c = card([txt(tam=40, cor="#767676")])
    assert "E3" not in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#ffffff")}))
    c = card([txt(tam=40, cor="#999999")])
    assert "E3" in ids(regras_de([c], [med("p1")], fundos={"c1": liso("#ffffff")}))


def _e3(tam, cor, fundo):
    c = card([txt(tam=tam, cor=cor, papel="titulo")])
    return [a for a in regras_de([c], [med("p1")], fundos={"c1": liso(fundo)}) if a["regra"] == "E3"]


def test_e3_titulo_de_60_pra_cima_aceita_o_acento_claro():
    """Acento claro da marca padrão no fundo claro dela: contraste 2,35. Em letra de 60 pra cima é identidade."""
    assert geometria.contraste("#fb76b2", "#f7f7f7") == pytest.approx(2.35, abs=0.02)
    assert not _e3(60, "acento", "#f7f7f7")
    assert not _e3(120, "acento", "#f7f7f7")
    (a,) = _e3(59, "acento", "#f7f7f7")              # um ponto abaixo, vale o mínimo de texto grande
    assert "(2.4, o mínimo é 3.0)" in a["msg"]


def test_e3_titulo_grande_ainda_tem_minimo():
    (a,) = _e3(90, "#cccccc", "#ffffff")              # 1,6: nem letra gigante se lê
    assert "o mínimo é 2.0" in a["msg"]
    (a,) = _e3(40, "#999999", "#ffffff")
    assert "o mínimo é 4.5" in a["msg"]


def test_e3_mede_contra_o_apoio_da_imagem():
    # fundo do card escuro mas a tarja atrás do texto é clara: texto branco estoura
    im = liso("#2b2b2b")
    im.paste((255, 255, 255), (100, 100, 520, 220))
    c = card([txt(tam=60, cor="#ffffff")])
    assert "E3" in ids(regras_de([c], [med("p1")], fundos={"c1": im}))


@pytest.mark.navegador
def test_e3_segue_a_cor_da_pelicula_e_o_lado_do_degrade(tmp_path, dados):
    """O E3 mede o fundo desenhado de verdade: película azul e degradê vindo de cima entram na conta sozinhos."""
    from motor import render
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    liso("#ffffff").save(os.path.join(pasta, "fotos", "branca.png"))
    azul = {"tipo": "foto", "arquivo": "fotos/branca.png", "trat": {"escurecer": 0.85, "cor": "#102a5c"}}
    de_cima = {"tipo": "foto", "arquivo": "fotos/branca.png", "trat": {"degrade": 1, "degrade_de": "cima", "cor": "#102a5c"}}
    cards = [card([txt("claro", cor="texto_claro", y=600), txt("escuro", cor="texto_escuro", y=800)], id="c1", fundo=azul),
             card([txt("no_alto", cor="texto_claro", y=40), txt("no_pe", cor="texto_claro", y=1150)], id="c2", fundo=de_cima)]
    projeto.gravar(pasta, prj(cards))
    with render.Sessao(pasta) as s:
        medidas = s.medir()
        fundos = {c["id"]: s.fundo_sem_texto(c["id"]) for c in cards}
        achados = conferir.regras(s.projeto, medidas, {}, fundos)
    assert sorted((a["card"], a["peca"]) for a in achados if a["regra"] == "E3") == [("c1", "escuro"), ("c2", "no_pe")]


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


def test_a4_pontuacao_solta_nao_e_palavra():
    """Um trecho que começa por vírgula, um travessão, uma seta: só conta o que tem letra ou número."""
    cheio = " ".join(["a"] * 50)
    for resto in (", e só", " — fim", " → 1"):
        c = card([dict(txt(t=cheio), trechos=[{"t": cheio, "voz": "conversa"}, {"t": resto, "voz": "conversa"}])])
        (a,) = [a for a in regras_de([c], [med("p1")]) if a["regra"] == "A4"]
        assert "51 palavras" in a["msg"] or "52 palavras" in a["msg"], a["msg"]
    c = card([dict(txt(t=cheio), trechos=[{"t": cheio, "voz": "conversa"}, {"t": " — … !", "voz": "conversa"}])])
    assert "A4" not in ids(regras_de([c], [med("p1")]))
    # palavra partida em dois trechos (meia palavra em negrito) é uma só
    c = card([dict(txt(), trechos=[{"t": " ".join(["a"] * 49) + " in", "voz": "conversa"},
                                   {"t": "crível", "voz": "conversa", "peso": 700}])])
    assert "A4" not in ids(regras_de([c], [med("p1")]))


def test_a5_fundo_repetido():
    a = card([], id="c1")
    b = card([], id="c2")
    assert "A5" in ids(regras_de([a, b]))
    c = card([], id="c2", fundo={"tipo": "cor", "cor": "#ffffff"})
    assert "A5" not in ids(regras_de([a, c]))
    assert "A5" in ids(regras_de([card([], id="c1", fundo={"tipo": "cor", "cor": "#F7F7F7"}), b]))


def test_a5_so_vale_pra_card_sem_foto():
    """Foto em janela sobre o mesmo fundo liso, card atrás de card, é layout de propósito: o A5 não fala."""
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 108, "y": 200, "l": 400, "a": 700}
    recorte = dict(foto, tipo="recorte")
    liso_ = card([txt()], id="c1")
    assert "A5" in ids(regras_de([liso_, card([txt()], id="c2")]))
    for com_imagem in (card([foto, txt()], id="c2"), card([txt(), recorte], id="c2")):
        assert "A5" not in ids(regras_de([liso_, com_imagem]))
        assert "A5" not in ids(regras_de([dict(com_imagem, id="c0"), liso_]))
        assert "A5" not in ids(regras_de([dict(com_imagem, id="c0"), com_imagem]))
    # forma, tarja e desenho não são foto: dois cards assim com o mesmo fundo continuam avisando
    forma = {"id": "f", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 540, "a": 1350, "cor": "acento"}
    assert "A5" in ids(regras_de([card([forma, txt()], id="c1"), card([forma, txt()], id="c2")]))


def test_a6_capa_sem_foto():
    assert "A6" in ids(regras_de([card([], papel="capa")]))
    assert "A6" not in ids(regras_de([card([], papel="capa", fundo=FOTO)]))
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 100, "a": 100}
    assert "A6" not in ids(regras_de([card([foto], papel="capa")]))
    assert "A6" not in ids(regras_de([card([], papel="meio")]))


def test_a6_capa_com_elemento_da_marca_nao_avisa():
    """Capa tipográfica com a ilustração ou o elemento da marca (desenho de arquivo) é capa pensada."""
    elemento = {"id": "d", "tipo": "desenho", "arquivo": "marca/elementos/selo.png", "x": 600, "y": 800, "l": 300, "a": 300}
    assert "A6" not in ids(regras_de([card([txt(), elemento], papel="capa")]))
    # desenho escrito ali mesmo em svg (um traço, uma seta) não é elemento da marca: continua avisando
    traco = {"id": "d", "tipo": "desenho", "svg": "<svg viewBox='0 0 10 10'/>", "x": 600, "y": 800, "l": 300, "a": 300}
    forma = {"id": "f", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 540, "a": 1350, "cor": "acento"}
    assert "A6" in ids(regras_de([card([txt(), traco, forma], papel="capa")]))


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
    r = regras_de([c1, c2], [med("p1", x=40, a=600), med("p1", card="c2", a=600)])
    assert [a["card"] for a in r] == ["c1", "c1", "c2"]
    assert [a["nivel"] for a in r][:2] == ["erro", "aviso"]


def test_formatar():
    assert "tudo certo" in conferir.formatar([])
    t = conferir.formatar(regras_de([card([txt(tam=28)])], [med("p1")]))
    assert "card c1" in t and "E2" in t


def test_cabecalho_usa_posicao():
    cards = [card([txt()], id="c1", papel="capa", fundo=FOTO), card([txt(tam=28)], id="c7")]
    t = conferir.formatar(regras_de(cards, [med("p1"), med("p1", card="c7")]), cards)
    assert "\ncard 2 (meio)\n" in "\n" + t + "\n" and "card c7" not in t
    # card que não está na lista continua aparecendo pelo id
    assert "card c7" in conferir.formatar(regras_de(cards, [med("p1"), med("p1", card="c7")]), cards[:1])


def test_mensagens_sem_de_o_nem_pra_a():
    titulo = txt(papel="titulo", x=420, y=200)
    tarja = {"id": "t", "tipo": "tarja", "x": 420, "y": 200, "l": 0, "a": 0, "cor": "acento",
             "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "oi", "voz": "conversa"}]}}
    r = regras_de([card([titulo, tarja], fundo=FOTO, papel="capa"), card([], id="c2", papel="capa")],
                  [med("p1", x=420, y=200, estoura=True), med("t", x=420, y=200, estoura=True)],
                  {"fotos/x.jpg": ANALISE})
    msgs = [a["msg"] for a in r]
    assert any(a["regra"] == "E6" and "do título" in a["msg"] for a in r)
    assert any(a["regra"] == "E6" and "da tarja" in a["msg"] for a in r)
    assert any(a["regra"] == "E1" and "pra área calma" in a["msg"] for a in r)
    for m in msgs:
        assert " de o " not in m and " de a " not in m and "pra a " not in m, m
    (a6,) = [a["msg"] for a in r if a["regra"] == "A6"]
    assert "card 2 (capa)" in a6 and "((" not in a6 and not re.search(r"\([^)]*\(", a6)


# ---------------------------------------------------------------- A8

def _lado(id, x, l=400, tipo="dica", papel="titulo"):
    """Card com um texto medido em x..x+l (o centro decide o lado)."""
    return card([txt(papel=papel)], id=id, tipo=tipo, fundo={"tipo": "cor", "cor": "#%06x" % (int(id[1:]) * 999)}), \
        med("p1", x=x, l=l, card=id)


def _ritmo(*lados):
    cards, medidas = [], []
    for i, (x, tipo) in enumerate(lados, 1):
        c, m = _lado("c%d" % i, x, tipo=tipo)
        cards.append(c)
        medidas.append(m)
    return regras_de(cards, medidas)


def test_a8_tres_cards_do_mesmo_lado():
    r = _ritmo((108, "dica"), (108, "dica"), (150, "dica"), (572, "dica"))
    (a,) = [a for a in r if a["regra"] == "A8"]
    assert a["nivel"] == "aviso" and a["card"] == "c1"
    assert "1, 2 e 3" in a["msg"] and "esquerda" in a["msg"] and "espelh" in a["msg"]
    r = _ritmo((572, "dica"), (600, "dica"), (572, "dica"))
    (a,) = [a for a in r if a["regra"] == "A8"]
    assert "direita" in a["msg"]


def test_a8_dois_nao_dispara():
    assert "A8" not in ids(_ritmo((108, "dica"), (108, "dica"), (572, "dica"), (108, "dica"), (108, "dica")))


def test_a8_lista_nao_conta():
    assert "A8" not in ids(_ritmo((108, "dica"), (108, "lista"), (108, "dica")))


def test_a8_centro_quebra_a_sequencia():
    # centro em 540: nem esquerda nem direita
    assert "A8" not in ids(_ritmo((108, "dica"), (108, "dica"), (340, "dica"), (108, "dica")))


def test_a8_usa_a_uniao_de_titulo_e_corpo():
    # título à esquerda e corpo à direita: a união fica no centro
    cards, medidas = [], []
    for i in range(1, 4):
        cid = "c%d" % i
        cards.append(card([txt(id="t", papel="titulo"), txt(id="b", papel="corpo"), txt(id="s", papel="assinatura")],
                          id=cid, tipo="dica", fundo={"tipo": "cor", "cor": "#%06x" % (i * 999)}))
        medidas += [med("t", x=108, l=300, card=cid), med("b", x=672, l=300, card=cid), med("s", x=0, l=50, card=cid)]
    assert "A8" not in ids(regras_de(cards, medidas))


# ---------------------------------------------------------------- A9

def _a9(cards, medidas):
    return [a for a in regras_de(cards, medidas) if a["regra"] == "A9"]


def test_a9_bloco_pequeno_em_fundo_de_cor():
    (a,) = _a9([card([txt()], tipo="dica")], [med("p1", y=500, a=300)])
    assert a["nivel"] == "aviso" and a["card"] == "c1"
    assert "22%" in a["msg"] and "card 1 (meio)" in a["msg"]
    # a assinatura não entra na altura
    assinatura = txt(id="s", papel="assinatura")
    assert _a9([card([txt(), assinatura], tipo="dica")], [med("p1", y=500, a=300), med("s", y=1250, a=40)])


def test_a9_bloco_grande_nao_dispara():
    assert not _a9([card([txt()], tipo="dica")], [med("p1", y=300, a=700)])
    # dois blocos longe um do outro também ocupam o card
    pecas = [txt(), txt(id="p2")]
    assert not _a9([card(pecas, tipo="dica")], [med("p1", y=108, a=200), med("p2", y=900, a=200)])


def test_a9_card_com_foto_nao_conta():
    assert not _a9([card([txt()], tipo="dica", fundo=FOTO)], [med("p1", y=500, a=300)])
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 300, "a": 300}
    assert not _a9([card([foto, txt()], tipo="dica")], [med("p1", y=500, a=300)])


def test_a9_texto_literario_isento():
    assert not _a9([card([txt()], tipo="texto-literario")], [med("p1", y=500, a=300)])
    # card sem texto também não conta
    forma = {"id": "f", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 100, "a": 100}
    assert not _a9([card([forma], tipo="dica")], [])


def test_a9_forma_conta_na_altura():
    forma = {"id": "f", "tipo": "forma", "forma": "ret", "x": 108, "y": 200, "l": 20, "a": 900}
    assert not _a9([card([forma, txt()], tipo="dica")], [med("p1", y=500, a=300)])
    # forma que sai do card é cortada nele
    fora = dict(forma, y=1300, a=900)
    assert _a9([card([fora, txt()], tipo="dica")], [med("p1", y=1000, a=200)])


def test_a9_nao_mede_o_fecho():
    """O fecho só com a chamada, centrada e com ar em volta, é quieto de propósito."""
    assert not _a9([card([txt()], tipo="fecho", papel="fecho")], [med("p1", y=600, a=170)])
    assert _a9([card([txt()], tipo="fecho", papel="meio")], [med("p1", y=600, a=170)])
    assert _a9([card([txt()], tipo="dica", papel="capa")], [med("p1", y=600, a=170)])


# ---------------------------------------------------------------- A12

def _foto_em(x, y, l, a, id="f"):
    return {"id": id, "tipo": "foto", "arquivo": "fotos/x.jpg", "x": x, "y": y, "l": l, "a": a}


# os quatro arranjos de card partido: painel à esquerda, à direita, foto em cima, foto embaixo
ARRANJOS = [(540, 0, 540, 1350), (0, 0, 540, 1350), (0, 0, 1080, 740), (0, 600, 1080, 750)]


def _partidos(n, tipo="dica"):
    return [card([_foto_em(*ARRANJOS[i % 4]), txt()], id="c%d" % (i + 1), tipo=tipo,
                 fundo={"tipo": "cor", "cor": "#%06x" % ((i + 1) * 4000)}) for i in range(n)]


def _a12(cards):
    return [a for a in regras_de(cards) if a["regra"] == "A12"]


def test_a12_quatro_cards_partidos_seguidos():
    (a,) = _a12(_partidos(4))
    assert a["nivel"] == "aviso" and a["card"] == "c1" and a["peca"] is None
    assert "cards 1, 2, 3 e 4" in a["msg"]
    assert "foto cheia" in a["msg"] and "área calma" in a["msg"] and "foto em janela" in a["msg"]
    assert not _a12(_partidos(3))
    # seis seguidos dão um aviso só, com os seis
    (a,) = _a12(_partidos(6))
    assert "cards 1, 2, 3, 4, 5 e 6" in a["msg"]


def test_a12_nao_isenta_serie():
    assert _a12(_partidos(4, tipo="lista"))


def test_a12_a_sequencia_quebra_em_card_que_nao_e_partido():
    cheia = card([txt()], id="x", fundo=FOTO)
    de_cor = card([txt()], id="x", fundo={"tipo": "cor", "cor": "#123456"})
    janela = card([_foto_em(108, 261, 466, 828), txt()], id="x", fundo={"tipo": "cor", "cor": "#123456"})
    for outro in (cheia, de_cor, janela):
        p = _partidos(6)
        assert not _a12(p[:3] + [outro] + p[3:]), outro
    # capa de foto cheia, quatro partidos e fecho de foto cheia: os quatro do meio avisam
    p = _partidos(4)
    (a,) = _a12([dict(cheia, id="capa", papel="capa")] + p + [dict(cheia, id="fim", papel="fecho")])
    assert a["card"] == "c1" and "cards 2, 3, 4 e 5" in a["msg"]


def _so(foto, fundo=None):
    """Quatro cards com a mesma peça foto: avisa se ela faz do card um card partido."""
    return bool(_a12([card([dict(foto), txt()], id="c%d" % i, fundo=fundo or {"tipo": "cor", "cor": "#%06x" % (i * 4000)})
                      for i in range(1, 5)]))


def test_a12_o_que_e_card_partido():
    assert _so(_foto_em(540, 0, 540, 1350))            # metade, três bordas
    assert _so(_foto_em(0, 0, 540, 675))               # um quarto num canto: 25%, duas bordas
    assert _so(_foto_em(0, 0, 1080, 1080))             # 80%
    assert not _so(_foto_em(0, 0, 1080, 1100))         # mais de 80%: é foto quase cheia
    assert not _so(_foto_em(0, 0, 500, 600))           # menos de 25%
    assert not _so(_foto_em(108, 0, 600, 900))         # 37%, mas só encosta numa borda
    assert not _so(_foto_em(108, 261, 466, 828))       # janela: não encosta em nenhuma
    assert not _so(_foto_em(0, 0, 1080, 1350))         # a foto cobre o card
    assert not _so(_foto_em(540, 0, 540, 1350), fundo=FOTO)   # fundo de foto não é card partido


def test_a12_tolerancia_de_2px_na_borda():
    assert _so(_foto_em(542, 2, 536, 1346))            # a 2 px de três bordas
    assert not _so(_foto_em(543, 3, 534, 1344))        # a 3 px: não encosta
    # o que sai do card é cortado nele antes da conta
    assert _so(_foto_em(540, -40, 600, 1500))


# ---------------------------------------------------------------- A10

def ruido(forca=100, semente=0):
    """Manchas de luz e sombra de 16 px (detalhe de foto, não granulado)."""
    import numpy as np
    r = np.random.RandomState(semente)
    base = r.randint(128 - forca, 128 + forca + 1, size=(85, 68)).astype("uint8")
    return Image.fromarray(base).resize((1088, 1360), Image.NEAREST).crop((0, 0, 1080, 1350)).convert("RGB")


def degrade(a=40, b=90):
    import numpy as np
    linha = np.linspace(a, b, 1080).astype("uint8")
    img = np.tile(linha[None, :, None], (1350, 1, 3))
    return Image.fromarray(img)


def _a10(cards, medidas, fotos):
    return [a for a in conferir.regras(prj(cards), list(medidas), {}, {}, fotos) if a["regra"] == "A10"]


def test_a10_texto_sobre_ruido():
    c = card([txt(papel="titulo")], fundo=FOTO)
    (a,) = _a10([c], [med("p1")], {"fotos/x.jpg": ruido()})
    assert a["nivel"] == "aviso" and a["card"] == "c1" and a["peca"] == "p1"
    assert "card 1 (meio)" in a["msg"] and "olá mundo" in a["msg"] and "movimentada" in a["msg"]
    assert "painel liso" in a["msg"]


def test_a10_na_capa_nao_manda_partir():
    """A capa não parte: a saída é o trecho calmo, outro enquadramento ou a película."""
    c = card([txt(papel="titulo")], papel="capa", fundo=FOTO)
    (a,) = _a10([c], [med("p1")], {"fotos/x.jpg": ruido()})
    assert "card 1 (capa)" in a["msg"] and "movimentada" in a["msg"]
    assert "partido" not in a["msg"] and "painel" not in a["msg"]
    for saida in ("trecho calmo", "enquadramento", "película"):
        assert saida in a["msg"], a["msg"]
    fecho = card([txt(papel="titulo")], papel="fecho", fundo=FOTO)
    (b,) = _a10([fecho], [med("p1")], {"fotos/x.jpg": ruido()})
    assert "card partido" in b["msg"]          # o fecho parte, como o miolo


def test_a10_ruido_dispara_mesmo_com_escurecer_forte():
    fundo = dict(FOTO, trat={"escurecer": 0.9, "degrade": 0.8})
    assert _a10([card([txt()], fundo=fundo)], [med("p1")], {"fotos/x.jpg": ruido()})


def test_a10_texto_com_sombra_e_medido_igual():
    c = card([txt(apoio="sombra")], fundo=FOTO)
    assert _a10([c], [med("p1")], {"fotos/x.jpg": ruido()})


def test_a10_foto_chapada_nao_dispara():
    c = card([txt()], fundo=FOTO)
    assert not _a10([c], [med("p1")], {"fotos/x.jpg": liso("#c8c8c8")})


def test_a10_degrade_suave_nao_dispara():
    c = card([txt()], fundo=FOTO)
    assert not _a10([c], [med("p1")], {"fotos/x.jpg": degrade()})


def manchas(media, desvio, bloco=100):
    """Xadrez de dois tons (media - desvio e media + desvio): sob o texto, a luminância tem essa média e esse desvio."""
    import numpy as np
    y, x = np.mgrid[0:1350, 0:1080]
    tons = np.where(((x // bloco) + (y // bloco)) % 2 == 0, media - desvio, media + desvio)
    return Image.fromarray(np.clip(np.rint(tons), 0, 255).astype("uint8")).convert("RGB")


def test_a10_o_limite_do_desvio_segue_a_media():
    assert conferir._limite_de_movimento(0) == conferir._limite_de_movimento(75) == 58
    assert conferir._limite_de_movimento(110) == conferir._limite_de_movimento(255) == 33
    assert conferir._limite_de_movimento(92.5) == pytest.approx(45.5)
    assert conferir._limite_de_movimento(100) == pytest.approx(58 - 25 * 25 / 35.0)


# (média, desvio) medidos em fotos de verdade sob um texto que a designer pôs ali, e num padrão claro que não aguenta
@pytest.mark.parametrize("media, desvio, avisa", [
    (53, 26.2, False),      # massa escura no meio de uma foto subaquática
    (71, 54.5, False),      # alto de uma cena escura com luzes
    (45, 37.2, False),      # piso escuro
    (55, 45.7, False),      # roupa escura
    (117, 37.4, True),      # padrão claro de caixas
    (70, 64.0, True),       # escura, mas com textura além do que a massa escura aguenta
    (128, 45.7, True),      # a mesma textura da roupa escura numa foto de luz média
])
def test_a10_massa_escura_aguenta_mais_textura(media, desvio, avisa):
    c = card([txt(papel="titulo")], fundo=FOTO)
    assert bool(_a10([c], [med("p1")], {"fotos/x.jpg": manchas(media, desvio)})) is avisa


def test_a10_a_media_e_a_da_foto_sem_tratamento():
    """Película forte não transforma foto clara e movimentada em massa escura: a conta é na foto como veio."""
    fundo = dict(FOTO, trat={"escurecer": 0.8})
    assert _a10([card([txt()], fundo=fundo)], [med("p1")], {"fotos/x.jpg": manchas(128, 45.7)})
    # e é a média do pedaço sob o texto, não a da foto inteira
    img = manchas(55, 45.7)
    img.paste(liso("#ffffff").crop((0, 0, 1080, 900)), (0, 450))
    assert not _a10([card([txt()], fundo=FOTO)], [med("p1")], {"fotos/x.jpg": img})


def test_a10_so_olha_o_pedaco_sob_o_texto():
    img = liso("#c8c8c8")
    img.paste(ruido(), (0, 700))   # ruído longe do texto
    c = card([txt()], fundo=FOTO)
    assert not _a10([c], [med("p1")], {"fotos/x.jpg": img})


def test_a10_respeita_o_enquadramento():
    # foto 2160x1350: a metade esquerda é lisa e a direita é ruído; o enquadramento mostra só a direita
    img = Image.new("RGB", (2160, 1350), "#c8c8c8")
    img.paste(ruido(), (1080, 0))
    direita = dict(FOTO, enq={"x": 1.0, "y": 0.5, "zoom": 1})
    esquerda = dict(FOTO, enq={"x": 0.0, "y": 0.5, "zoom": 1})
    assert _a10([card([txt()], fundo=direita)], [med("p1")], {"fotos/x.jpg": img})
    assert not _a10([card([txt()], fundo=esquerda)], [med("p1")], {"fotos/x.jpg": img})


def test_a10_sem_a_imagem_pula():
    assert not _a10([card([txt()], fundo=FOTO)], [med("p1")], {})


def test_a10_card_sem_foto_nao_conta():
    c = card([txt()])
    assert not _a10([c], [med("p1")], {"fotos/x.jpg": ruido()})
    # foto que não cruza a caixa do texto também não conta
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 600, "y": 600, "l": 300, "a": 300}
    assert not _a10([card([foto, txt()])], [med("p1")], {"fotos/x.jpg": ruido()})


def test_a10_foto_como_peca_cruzando_o_texto():
    foto = {"id": "f", "tipo": "foto", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 600, "a": 600}
    assert _a10([card([foto, txt()])], [med("p1")], {"fotos/x.jpg": ruido()})


def test_a10_forma_cheia_sobre_a_foto_esconde_o_ruido():
    painel = {"id": "f", "tipo": "forma", "forma": "ret", "x": 60, "y": 60, "l": 600, "a": 300, "cor": "fundo_escuro"}
    fotos = {"fotos/x.jpg": ruido()}
    assert not _a10([card([painel, txt()], fundo=FOTO)], [med("p1")], fotos)
    # painel que não cobre a caixa inteira do texto, ou forma sem preenchimento, não esconde
    curto = dict(painel, l=200)
    assert _a10([card([curto, txt()], fundo=FOTO)], [med("p1")], fotos)
    vazio = dict(painel, cor=None)
    assert _a10([card([vazio, txt()], fundo=FOTO)], [med("p1")], fotos)
    # painel acima do texto na lista não esconde nada dele
    assert _a10([card([txt(), painel], fundo=FOTO)], [med("p1")], fotos)


def test_a10_texto_em_tarja_nao_conta():
    tarja = {"id": "t", "tipo": "tarja", "x": 108, "y": 108, "cor": "acento",
             "texto": {"trechos": [{"t": "oi", "voz": "conversa"}], "tam": 40, "papel": "titulo"}}
    fotos = {"fotos/x.jpg": ruido()}
    assert not _a10([card([tarja], fundo=FOTO)], [med("t")], fotos)
    # texto solto que fica dentro de uma tarja também não conta
    caixa = {"id": "t", "tipo": "tarja", "x": 80, "y": 80, "l": 460, "a": 160, "cor": "acento",
             "texto": {"trechos": [{"t": "", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}}
    c = card([caixa, txt()], fundo=FOTO)
    assert not _a10([c], [med("t", x=80, y=80, l=460, a=160), med("p1")], fotos)


def test_a10_so_titulo_e_corpo():
    fotos = {"fotos/x.jpg": ruido()}
    assert not _a10([card([txt(papel="detalhe")], fundo=FOTO)], [med("p1")], fotos)
    assert not _a10([card([txt(papel="assinatura")], fundo=FOTO)], [med("p1")], fotos)


# ---------------------------------------------------------------- A11

def _a11(cards, medidas):
    return [a for a in regras_de(cards, medidas) if a["regra"] == "A11"]


def test_a11_caixas_que_se_cruzam():
    c = card([txt(), txt(id="p2", t="outro bloco")])
    (a,) = _a11([c], [med("p1", y=100, a=200), med("p2", y=200, a=200)])
    assert a["nivel"] == "aviso" and a["card"] == "c1"
    assert "olá mundo" in a["msg"] and "outro bloco" in a["msg"] and "card 1 (meio)" in a["msg"]


def test_a11_cruzamento_pequeno_nao_conta():
    # 10% da menor caixa: linhas empilhadas com folga de entrelinha são normais
    c = card([txt(), txt(id="p2")])
    assert not _a11([c], [med("p1", y=100, a=200), med("p2", y=280, a=200)])


def test_a11_linhas_que_se_tocam_ou_a_8px_nao_contam():
    c = card([txt(), txt(id="p2")])
    assert not _a11([c], [med("p1", y=100, a=200), med("p2", y=300, a=200)])
    assert not _a11([c], [med("p1", y=100, a=200), med("p2", y=308, a=200)])


def test_a11_texto_perto_da_assinatura():
    ass = txt(id="s", papel="assinatura", t="@marca")
    c = card([txt(), ass])
    (a,) = _a11([c], [med("p1", y=1000, a=200), med("s", y=1210, a=40)])   # 10 px
    assert "assinatura" in a["msg"] and "10 px" in a["msg"]
    assert not _a11([c], [med("p1", y=1000, a=200), med("s", y=1230, a=40)])   # 30 px: folga boa


def test_a11_tarja_e_seu_texto_nao_contam():
    tarja = {"id": "t", "tipo": "tarja", "x": 80, "y": 80, "l": 460, "a": 160, "cor": "acento",
             "texto": {"trechos": [{"t": "oi", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}}
    c = card([tarja, txt()])
    assert not _a11([c], [med("t", x=80, y=80, l=460, a=160), med("p1", x=108, y=108, a=100)])


def test_a11_recorte_nao_conta():
    rec = {"id": "r", "tipo": "recorte", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 1080, "a": 1350}
    c = card([txt(), rec])
    assert not _a11([c], [med("p1")])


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


TEXTURA = "marca/elementos/textura.png"


def _com_arquivos_da_marca():
    peca = {"id": "t", "tipo": "foto", "arquivo": TEXTURA, "x": 0, "y": 0, "l": 1080, "a": 675}
    recorte = {"id": "r", "tipo": "recorte", "arquivo": "fotos/b.jpg", "x": 0, "y": 0, "l": 1080, "a": 1350}
    return [card([peca, txt()], id="c1", papel="capa", fundo={"tipo": "foto", "arquivo": TEXTURA}),
            card([txt(), recorte], id="c2", fundo={"tipo": "foto", "arquivo": "fotos/a.jpg"})]


def test_so_foto_de_fotos_e_analisada():
    assert conferir._fotos_usadas(prj(_com_arquivos_da_marca())) == ["fotos/a.jpg", "fotos/b.jpg"]


@pytest.mark.parametrize("arquivo, isento", [
    ("marca/elementos/textura.png", True),
    ("./marca/elementos/textura.png", True),
    ("marca//elementos/./textura.png", True),
    ("marca\\elementos\\textura.png", True),
    ("marca/logo.png", True),
    ("fotos/a.jpg", False),
    ("./fotos/a.jpg", False),          # antes ficava sem análise e sem A0, calado
    ("Fotos/a.jpg", False),
    ("a.jpg", False),
    ("outra/a.jpg", False),
    ("marcas/a.jpg", False),           # só a pasta marca/, não o que começa com as mesmas letras
    ("fotos/marca/a.jpg", False),
])
def test_so_o_que_esta_em_marca_fica_fora_da_analise(arquivo, isento):
    c = card([txt()], fundo={"tipo": "foto", "arquivo": arquivo})
    assert conferir._fotos_usadas(prj([c])) == ([] if isento else [arquivo])


def test_rodar_avisa_da_foto_escrita_de_outro_jeito(monkeypatch, tmp_path):
    """`./fotos/x.jpg` e `Fotos/x.jpg` são fotos do material: vão pra análise, e a falha dela sai no A0."""
    from motor import foto
    pasta = os.path.join(str(tmp_path), "prj")
    peca = {"id": "f", "tipo": "foto", "arquivo": "Fotos/b.jpg", "x": 0, "y": 0, "l": 540, "a": 675}
    projeto.gravar(pasta, prj([card([peca], papel="capa", fundo={"tipo": "foto", "arquivo": "./fotos/a.jpg"})]))
    pedidas = []
    def analisar(p, a):
        pedidas.append(a)
        raise foto.ErroFoto("sem rede")
    monkeypatch.setattr(foto, "analisar", analisar)
    class S:
        def __init__(s, p): s.projeto = projeto.ler(p)
        def __enter__(s): return s
        def __exit__(s, *a): return False
        def medir(s): return []
        def fundo_sem_texto(s, i): return liso("#ffffff")
    import motor.render
    monkeypatch.setattr(motor.render, "Sessao", S)
    (a,) = [a for a in conferir.rodar(pasta) if a["regra"] == "A0"]
    assert pedidas == ["./fotos/a.jpg", "Fotos/b.jpg"]
    assert "./fotos/a.jpg" in a["msg"] and "Fotos/b.jpg" in a["msg"]


def test_rodar_nao_analisa_arquivo_da_marca(monkeypatch, tmp_path):
    """Textura ou elemento de marca/ como fundo de foto ou peça foto: sem análise, sem A0, sem E1."""
    from motor import foto
    pasta = os.path.join(str(tmp_path), "prj")
    c1 = _com_arquivos_da_marca()[0]
    projeto.gravar(pasta, prj([c1]))
    pedidas = []
    def analisar(p, a):
        pedidas.append(a)
        raise foto.ErroFoto("não achei a foto")
    monkeypatch.setattr(foto, "analisar", analisar)
    class S:
        def __init__(s, p): s.projeto = projeto.ler(p)
        def __enter__(s): return s
        def __exit__(s, *a): return False
        def medir(s): return [med("p1")]
        def fundo_sem_texto(s, i): return liso("#ffffff")
    import motor.render
    monkeypatch.setattr(motor.render, "Sessao", S)
    achados = conferir.rodar(pasta)
    assert pedidas == [] and not {"A0", "E1", "A10"} & set(ids(achados)), achados


@pytest.mark.navegador
def test_rodar_com_textura_da_marca_de_verdade(monkeypatch, tmp_path, dados):
    """O mesmo, desenhando: a textura de marca/elementos/ aparece no card e o conferir não reclama dela."""
    from motor import foto
    pasta = os.path.join(str(tmp_path), "prj")
    c1 = _com_arquivos_da_marca()[0]
    c1["pecas"][1] = txt(tam=60, cor="texto_claro", papel="titulo", y=800)
    projeto.gravar(pasta, prj([c1]))
    os.makedirs(os.path.join(pasta, "marca", "elementos"))
    ruido(40).point(lambda v: v // 4).save(os.path.join(pasta, TEXTURA))
    def analisar(p, a):
        raise AssertionError("não era pra analisar %s" % a)
    monkeypatch.setattr(foto, "analisar", analisar)
    achados = conferir.rodar(pasta)
    assert ids(achados) == [], achados


@pytest.mark.navegador
def test_rodar_projeto_real(tmp_path):
    pasta = os.path.join(str(tmp_path), "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "t", "marca": {}, "cards": [
        card([txt(tam=24, x=108, y=108, l=800)], papel="meio", fundo={"tipo": "cor", "cor": "#ffffff"})]})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    achados = conferir.rodar(pasta)
    assert "E2" in ids(achados)
    assert all(set(a) == {"nivel", "regra", "card", "peca", "msg"} for a in achados)
