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
    assert "enquadramento" in a["msg"] and "bloco chapado" in a["msg"]     # a primeira saída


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


# ---------------------------------------------------------------- oito erros; A16, A17, A18 (antigos E4, E5, E6); E7 (antigo A3)

def test_so_oito_regras_sao_erro():
    """Barram o texto em cima do rosto, a letra de corpo pequena demais, o pouco contraste, a margem, o quase
    alinhado, a folga torta, as peças sobrepostas com giros diferentes e a assinatura que muda: o resto é aviso."""
    codigos = [f.__name__.lstrip("_").upper() for f in conferir.REGRAS]
    assert [c for c in codigos if c.startswith("E")] == ["E1", "E2", "E3", "E7", "E8", "E9", "E10", "E11"]
    assert conferir.ANTIGOS == {"E4": "A16", "E5": "A17", "E6": "A18", "A3": "E7"}
    assert not set(conferir.ANTIGOS.values()) - set(codigos)
    assert not set(conferir.ANTIGOS) & set(codigos), "código antigo de volta na lista"


MARCA3 = {"fontes": {"grita": {"familia": "A", "peso": 800}, "conversa": {"familia": "B", "peso": 400},
                     "extra": {"familia": "C", "peso": 400}}}


def test_a16_tres_familias_e_aviso():
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), txt(id="p3", voz="extra")])
    (a,) = [a for a in regras_de([c], marca=MARCA3) if a["regra"] == "A16"]
    assert a["nivel"] == "aviso"


def test_a16_extra_dentro_de_tarja_nao_conta():
    tarja = {"id": "t", "tipo": "tarja", "x": 0, "y": 0, "l": 0, "a": 0, "cor": "acento",
             "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "oi", "voz": "extra"}]}}
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), tarja])
    assert "A16" not in ids(regras_de([c], marca=MARCA3))


def test_a16_extra_sem_marca_extra_vira_conversa():
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), txt(id="p3", voz="extra")])
    assert "A16" not in ids(regras_de([c]))


def test_a17_fora_do_card_e_aviso():
    c = card([txt()])
    (a,) = [a for a in regras_de([c], [med("p1", x=900, l=400)]) if a["regra"] == "A17"]
    assert a["nivel"] == "aviso"


def test_a17_sangra_e_dentro_passam():
    assert "A17" not in ids(regras_de([card([txt(sangra=True)])], [med("p1", x=-20, l=400)]))
    assert "A17" not in ids(regras_de([card([txt()])], [med("p1", x=108, l=400)]))


def test_a18_palavra_estoura_e_aviso():
    r = regras_de([card([txt()])], [med("p1", estoura=True)])
    (a,) = [a for a in r if a["regra"] == "A18"]
    assert a["nivel"] == "aviso"
    assert "A18" not in ids(regras_de([card([txt()])], [med("p1")]))


def test_rebaixados_nao_barram_o_conferir():
    """Um card só com avisos rebaixados sai sem erro: o `cm conferir` devolve 0 e a exportação passa."""
    c = card([txt(voz="grita"), txt(id="p2", voz="conversa"), txt(id="p3", voz="extra")])
    r = regras_de([c], [med("p1", x=900, l=400, estoura=True)], marca=MARCA3)
    assert {"A16", "A17", "A18"} <= set(ids(r))
    assert [a["regra"] for a in r if a["nivel"] == "erro"] == ["E7"]      # só a margem (o texto passa da direita)
    r = regras_de([c], [med("p1", x=108, l=400, estoura=True)], marca=MARCA3)
    assert {"A16", "A18"} <= set(ids(r)) and not [a for a in r if a["nivel"] == "erro"]


# ---------------------------------------------------------------- A1..A7

def test_a1_tamanhos():
    pecas = [txt(id="p%d" % i, tam=t) for i, t in enumerate((40, 50, 60, 70))]
    ms = [med("p%d" % i) for i in range(4)]
    assert "A1" in ids(regras_de([card(pecas)], ms))
    assert "A1" not in ids(regras_de([card(pecas[:3])], ms[:3]))
    assinatura = txt(id="s", tam=24, papel="assinatura")
    assert "A1" not in ids(regras_de([card(pecas[:3] + [assinatura])], ms[:3] + [med("s")]))


def test_a2_destaques():
    """Mais de um destaque pode: um manda e os outros apoiam. Só a partir de quatro no mesmo card é ruído."""
    tres = txt(trecho={"sublinhado": True})
    tres["trechos"].append({"t": " e ", "voz": "conversa", "cor": "texto_escuro"})
    tres["trechos"].append({"t": "marcado", "voz": "conversa", "cor": "texto_escuro", "marca_texto": "#ffee00"})
    tres["trechos"].append({"t": " e ", "voz": "conversa", "cor": "texto_escuro"})
    tres["trechos"].append({"t": "outro", "voz": "conversa", "cor": "texto_escuro", "sublinhado": True})
    assert "A2" not in ids(regras_de([card([tres])], [med("p1")]))
    quatro = dict(tres, trechos=tres["trechos"] + [{"t": " e ", "voz": "conversa", "cor": "texto_escuro"},
                                                    {"t": "mais", "voz": "conversa", "cor": "texto_escuro", "marca_texto": "#ffee00"}])
    (a,) = [a for a in regras_de([card([quatro])], [med("p1")]) if a["regra"] == "A2"]
    assert "4 destaques" in a["msg"] and "ruído" in a["msg"] and "fique com um só" not in a["msg"]
    assert "A2" not in ids(regras_de([card([txt(trecho={"sublinhado": True})])], [med("p1")]))


def _tarja(id):
    return {"id": id, "tipo": "tarja", "x": 0, "y": 0, "l": 0, "a": 0, "cor": "acento",
            "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "oi", "voz": "conversa"}]}}


def test_a2_tarja_e_cor_diferente():
    p = txt(t="um texto comprido normal")
    p["trechos"].append({"t": "destaque", "voz": "conversa", "cor": "#ff0000"})
    assert "A2" not in ids(regras_de([card([_tarja("t1"), p])], [med("p1")]))           # dois: pode
    assert "A2" not in ids(regras_de([card([_tarja("t1"), _tarja("t2"), p])], [med("p1")]))   # três: pode
    assert "A2" in ids(regras_de([card([_tarja("t1"), _tarja("t2"), _tarja("t3"), p])], [med("p1")]))


def _e7(pecas, medidas=(), marca=None, **kw):
    return [a for a in regras_de([card(pecas, **kw)], medidas, marca=marca) if a["regra"] == "E7"]


def test_e7_margem():
    assert "E7" in ids(regras_de([card([txt()])], [med("p1", x=40)]))
    assert "E7" in ids(regras_de([card([txt()])], [med("p1", x=108, l=900)]))
    assert "E7" not in ids(regras_de([card([txt()])], [med("p1", x=108, l=864)]))
    # a assinatura respeita a margem dos lados (o cabeçalho em x 40 é pego); sangrando de verdade, passa
    assert "E7" in ids(regras_de([card([txt(papel="assinatura", x=40)])], [med("p1", x=40)]))
    assert "E7" not in ids(regras_de([card([txt(sangra=True, x=-20)])], [med("p1", x=-20)]))
    # `sangra` no meio do card não vale: é o E7 dele
    (a,) = _e7([txt(sangra=True, x=40)], [med("p1", x=40)])
    assert "marcou `sangra` mas não encosta na borda" in a["msg"] and "o x pra 0" in a["msg"]


@pytest.mark.parametrize("y, a, lado", [
    (108, 100, None), (107.6, 100, None),            # no limite de cima (com a tolerância de meio px)
    (107, 100, "em cima"), (50, 100, "em cima"),
    (1142, 100, None), (1142.4, 100, None),          # termina em 1242: no limite de baixo
    (1143, 100, "embaixo"), (1200, 100, "embaixo"),
    (60, 1250, "em cima e embaixo"),
])
def test_e7_a_margem_vale_em_cima_e_embaixo(y, a, lado):
    achados = _e7([txt()], [med("p1", y=y, a=a)])
    if lado is None:
        assert achados == []
    else:
        (achado,) = achados
        assert achado["nivel"] == "erro" and achado["peca"] == "p1" and "margem de 108 px" in achado["msg"]
        assert lado in achado["msg"] and "olá mundo" in achado["msg"]
    # o que sangra de propósito (encostando na borda) não conta; o `sangra` solto é o E7 dele
    assert _e7([txt(sangra=True)], [med("p1", y=0, a=a)]) == []
    assert all("marcou `sangra`" in a["msg"] for a in _e7([txt(sangra=True)], [med("p1", y=y, a=a)]))
    assert _e7([txt(papel="assinatura")], [med("p1", y=y, a=a)]) == []   # nem a assinatura, em cima e embaixo


def test_e7_a_margem_e_a_da_marca():
    estreita = {"margem": 60}
    assert _e7([txt()], [med("p1", x=60, l=960, y=60, a=1230)], marca=estreita) == []
    (a,) = _e7([txt()], [med("p1", x=60, l=960, y=59, a=100)], marca=estreita)
    assert "margem de 60 px" in a["msg"] and "em cima" in a["msg"]


def _tarja(id="t1", x=108, y=400, rot=0, **kw):
    t = {"id": id, "tipo": "tarja", "x": x, "y": y, "cor": "acento", "rot": rot,
         "texto": {"tam": 60, "papel": "titulo", "trechos": [{"t": "etiqueta", "voz": "grita", "cor": "texto_escuro"}]}}
    t.update(kw)
    return t


def test_e7_tarja_tambem_respeita_a_margem():
    assert _e7([_tarja()], [med("t1", x=108, y=108, l=300, a=90)]) == []
    for x, y, lado in ((84, 400, "à esquerda"), (108, 48, "em cima"), (700, 400, "à direita"), (108, 1160, "embaixo")):
        (a,) = _e7([_tarja()], [med("t1", x=x, y=y, l=300, a=90)])
        assert lado in a["msg"] and "tarja" in a["msg"]
    assert _e7([_tarja(sangra=True)], [med("t1", x=-10, y=48, l=300, a=90)]) == []


def test_e7_tarja_levemente_torta_conta_pela_caixa_sem_a_rotacao():
    """A ponta que a inclinação leve empurra pra fora não é invasão; torta de verdade conta pela caixa que ocupa."""
    # tarja de 300 x 90 girada: a caixa reta que a contém é maior, e o `medir` devolve as duas
    girada = med("t1", x=100, y=95, l=316, a=116, largura=300, altura=90)
    assert _e7([_tarja(rot=-4)], [girada]) == []                      # sem a rotação: x 108, y 108
    (a,) = _e7([_tarja(rot=-4)], [med("t1", x=92, y=95, l=316, a=116, largura=300, altura=90)])     # x 100
    assert "à esquerda" in a["msg"] and "em cima" not in a["msg"]
    assert _e7([_tarja(rot=30)], [girada])                            # 30 graus já não é leve


ASSINATURA = {"id": "as", "tipo": "texto", "x": 108, "y": 1245, "l": 400, "a": 27, "tam": 22, "papel": "assinatura",
              "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_escuro"}]}


@pytest.mark.parametrize("fim, colado", [(1100, False), (1181, False), (1181.4, False), (1182, True), (1230, True)])
def test_e7_texto_fica_a_64_px_da_assinatura_do_pe(fim, colado):
    medidas = [med("p1", y=fim - 200, a=200), med("as", x=108, y=1245, l=180, a=27)]
    achados = _e7([txt(), ASSINATURA], medidas)
    if not colado:
        assert achados == []
        return
    (a,) = achados                                   # um aviso só: o da assinatura já diz que o pé está apertado
    assert a["peca"] == "p1" and "colado na assinatura" in a["msg"] and "64" in a["msg"]
    assert "suba o bloco (o y pra %d ou menos) ou encurte" % (1181 - 200) in a["msg"] and "margem de" not in a["msg"]
    assert "%d px" % (1245 - fim) in a["msg"]


def test_e7_zona_da_assinatura_so_existe_com_assinatura_no_pe():
    em_cima = dict(ASSINATURA, y=85)
    medidas = [med("p1", y=1000, a=230), med("as", x=108, y=85, l=180, a=27)]
    assert _e7([txt(), em_cima], medidas) == []                       # termina em 1230: dentro da margem de baixo
    assert _e7([txt()], [med("p1", y=1000, a=230)]) == []             # sem assinatura nenhuma
    # duas assinaturas no pé, tarja colada nelas, e texto ao lado da assinatura também conta
    duas = [ASSINATURA, dict(ASSINATURA, id="as2", x=572)]
    medidas = [med("t1", x=108, y=1100, l=300, a=90), med("as", y=1245, a=27), med("as2", x=572, y=1245, a=27)]
    (a,) = _e7([_tarja()] + duas, medidas)
    assert a["peca"] == "t1" and "colad" in a["msg"]
    # texto que desce além do topo da assinatura (ao lado dela): a mensagem não inventa distância negativa
    (a,) = _e7([txt(), ASSINATURA], [med("p1", x=600, y=1100, l=300, a=160), med("as", x=108, y=1245, l=180, a=27)])
    assert "desce até a altura da assinatura" in a["msg"] and "-" not in a["msg"] and "embaixo" not in a["msg"]
    # sem a medida da assinatura, vale o y da peça
    (a,) = _e7([txt(), ASSINATURA], [med("p1", y=1000, a=200)])
    assert "colado na assinatura" in a["msg"]


def test_e7_assinatura_de_logo_no_pe_tambem_tem_zona_e_nao_e_elemento_encostando():
    marca = {"assinatura": {"tipo": "logo", "posicao": "inf_dir", "arquivo": "marca/logo.png"}}
    logo = {"id": "lg", "tipo": "desenho", "x": 812, "y": 1220, "l": 160, "a": 60, "arquivo": "marca/logo.png"}
    assert _e7([txt(), logo], [med("p1", y=900, a=256)], marca=marca) == []       # termina em 1156: 64 acima do logo
    (a,) = _e7([txt(), logo], [med("p1", y=900, a=257)], marca=marca)
    assert "colado na assinatura" in a["msg"] and a["peca"] == "p1"
    no_alto = dict(logo, y=70)
    assert _e7([txt(), no_alto], [med("p1", y=900, a=300)], marca=marca) == []


def _moldura(esp=24, x=0, y=0, l=1080, a=1350, **kw):
    f = {"id": "mo", "tipo": "forma", "forma": "ret", "x": x, "y": y, "l": l, "a": a, "contorno": {"cor": "acento", "esp": esp}}
    f.update(kw)
    return f


def test_e7_em_card_com_moldura_a_margem_conta_de_dentro_do_traco():
    # traço de 24: 24 + 72 = 96, menor que a margem da marca. Vale a da marca
    assert _e7([_moldura(24), txt()], [med("p1", x=108, y=108, l=864, a=1134)]) == []
    assert _e7([_moldura(24), txt()], [med("p1", x=100, y=108, l=864, a=100)])
    # traço de 60: 60 + 72 = 132 nos quatro lados
    assert _e7([_moldura(60), txt()], [med("p1", x=132, y=132, l=816, a=1086)]) == []
    for caixa, lado in ((dict(x=131, y=132, l=300, a=100), "à esquerda"), (dict(x=132, y=131, l=300, a=100), "em cima"),
                        (dict(x=132, y=132, l=817, a=100), "à direita"), (dict(x=132, y=132, l=300, a=1087), "embaixo")):
        (a,) = _e7([_moldura(60), txt()], [med("p1", **caixa)])
        assert lado in a["msg"] and "132 px" in a["msg"] and "moldura" in a["msg"]
    # a moldura recuada 6 px da borda ainda é moldura (6 + 60 + 72 = 138); a 8 px ou mais, é só uma forma
    recuada = _moldura(60, x=6, y=6, l=1068, a=1338)
    assert _e7([recuada, txt()], [med("p1", x=137, y=138, l=300, a=100)])
    assert _e7([recuada, txt()], [med("p1", x=138, y=138, l=300, a=100)]) == []
    solta = _moldura(60, x=8, y=8, l=1064, a=1334)
    assert _e7([solta, txt()], [med("p1", x=108, y=108, l=300, a=100)]) == []
    # forma com preenchimento não é moldura, e a moldura mesma nunca é "quase encostando"
    assert _e7([_moldura(60, cor="fundo_claro"), txt()], [med("p1", x=108, y=108, l=300, a=100)]) == []
    assert _e7([recuada], []) == []


# ---------------------------------------------------------------- guias da tela (a mesma conta do E7)

def test_guias_margem_da_marca():
    g = conferir.guias(prj([card([txt()], id="c1"), card([], id="c2")], marca={"margem": 80}))
    assert g == {"c1": {"margens": [80, 80, 80, 80], "assinatura": None},
                 "c2": {"margens": [80, 80, 80, 80], "assinatura": None}}
    assert conferir.guias(prj([card([txt()])]))["c1"]["margens"] == [108] * 4


def test_guias_com_moldura():
    # as mesmas do E7: traço de 60 dá 132 nos quatro lados; recuada 6 px dá 138; traço de 24 fica com a da marca
    assert conferir.guias(prj([card([_moldura(60), txt()])]))["c1"]["margens"] == [132] * 4
    recuada = _moldura(60, x=6, y=6, l=1068, a=1338)
    assert conferir.guias(prj([card([recuada])]))["c1"]["margens"] == [138] * 4
    assert conferir.guias(prj([card([_moldura(24)])]))["c1"]["margens"] == [108] * 4
    assert conferir.guias(prj([card([_moldura(60, x=8, y=8, l=1064, a=1334)])]))["c1"]["margens"] == [108] * 4


def test_guias_assinatura_64_acima():
    assinatura = txt("p2", t="@suamarca", papel="assinatura", y=1200, tam=32)
    assert conferir.guias(prj([card([txt(), assinatura])]))["c1"]["assinatura"] == 1136
    # a medida, quando vem, manda (como no E7)
    assert conferir.guias(prj([card([txt(), assinatura])]), [med("p2", y=1190)])["c1"]["assinatura"] == 1126
    no_alto = dict(assinatura, y=300)
    assert conferir.guias(prj([card([txt(), no_alto])]))["c1"]["assinatura"] is None
    assert conferir.guias(prj([card([txt()])]))["c1"]["assinatura"] is None


def _foto(id="f1", x=108, y=108, l=400, a=500, **kw):
    f = {"id": id, "tipo": "foto", "arquivo": "fotos/x.jpg", "x": x, "y": y, "l": l, "a": a}
    f.update(kw)
    return f


def _painel(id="pn", x=0, y=0, l=540, a=1350, **kw):
    f = {"id": id, "tipo": "forma", "forma": "ret", "cor": "fundo_claro", "x": x, "y": y, "l": l, "a": a}
    f.update(kw)
    return f


def _elemento(id="el", x=600, y=700, l=300, a=400, **kw):
    f = {"id": id, "tipo": "desenho", "arquivo": "marca/elementos/mascote-1.png", "x": x, "y": y, "l": l, "a": a}
    f.update(kw)
    return f


@pytest.mark.parametrize("x, avisa", [
    (-40, False), (0, False), (2, False),            # passa da borda (sangra), toca, ou está a 2 px dela
    (3, True), (22, True), (62, True), (84, True), (105, True),
    (106, False), (108, False), (300, False),        # recuou pra margem (com 2 px de tolerância)
])
def test_e7_ou_sangra_ou_respeita_a_margem(x, avisa):
    """A borda esquerda de uma foto, de um painel e de um elemento, de fora do card até bem dentro dele."""
    for peca, nome in ((_foto(x=x), "A foto"), (_painel(x=x, y=200, l=400, a=500), "O painel"), (_elemento(x=x, l=300), "O elemento")):
        achados = _e7([peca])
        if not avisa:
            assert achados == [], (peca["tipo"], x)
            continue
        (a,) = achados
        assert a["peca"] == peca["id"] and a["msg"].startswith(nome) and "quase encostando na borda" in a["msg"]
        assert a["nivel"] == "erro" and "à esquerda" in a["msg"] and "%d px" % x in a["msg"] and "margem" in a["msg"]
        assert "recue pra margem de 108 px (o x pra 108) ou sangre até a borda (o x pra 0)" in a["msg"]


def test_e7_quase_encostando_olha_os_quatro_lados():
    (a,) = _e7([_elemento(x=785, y=821, l=226, a=441)])              # a 69 px da direita e a 88 do pé
    assert "à direita" in a["msg"] and "embaixo" in a["msg"] and "69 px" in a["msg"] and "88 px" in a["msg"]
    (a,) = _e7([_foto(x=108, y=40, l=864, a=500)])
    assert "em cima" in a["msg"] and "à esquerda" not in a["msg"]
    # painel de card partido, faixa, janela na margem e elemento que sangra: nada
    assert _e7([_foto(x=540, y=0, l=540, a=1350), _painel()]) == []
    assert _e7([_foto(x=0, y=600, l=1080, a=750), _painel(l=1080, a=600)]) == []
    assert _e7([_foto(x=108, y=267, l=459, a=816)]) == []
    assert _e7([_elemento(x=-90, y=-70, l=400, a=520), _elemento(id="e2", x=770, y=900, l=400, a=520)]) == []


def test_e7_quase_encostando_tem_as_suas_excecoes():
    moldura_com_furo = _elemento(id="mf", x=0, y=0, l=1080, a=1350, arquivo="marca/elementos/moldura.png")
    # a foto escondida atrás da moldura com furo não conta; a que vem depois dela, conta
    assert _e7([_foto(x=54, y=54, l=972, a=880), moldura_com_furo]) == []
    (a,) = _e7([moldura_com_furo, _foto(x=54, y=54, l=972, a=880)])
    assert a["peca"] == "f1"
    # um desenho em svg cobrindo o card não esconde nada: é traço
    svg = {"id": "sv", "tipo": "desenho", "x": 0, "y": 0, "l": 1080, "a": 1350, "svg": "<svg></svg>"}
    assert _e7([_foto(x=54, y=54, l=972, a=880), svg])
    # forma só de contorno e fio não são painel; forma que cobre o card inteiro é fundo
    contorno = {"id": "ct", "tipo": "forma", "forma": "ret", "x": 60, "y": 60, "l": 300, "a": 200, "contorno": {"cor": "acento", "esp": 4}}
    fio = {"id": "fi", "tipo": "forma", "forma": "linha", "x": 40, "y": 700, "l": 1000, "a": 0, "cor": "acento"}
    assert _e7([contorno, fio, _painel(l=1080)]) == []
    # o logo da assinatura mora na zona da margem de propósito
    marca = {"assinatura": {"tipo": "logo", "posicao": "inf_dir", "arquivo": "marca/logo.png"}}
    logo = {"id": "lg", "tipo": "desenho", "x": 812, "y": 1220, "l": 160, "a": 60, "arquivo": "marca/logo.png"}
    assert _e7([logo], marca=marca) == []
    assert _e7([dict(logo, arquivo="marca/elementos/selo.png")], marca=marca)
    # janela levemente torta: conta a caixa dela sem a rotação
    assert _e7([_foto(x=108, y=267, l=459, a=816, rot=3)]) == []
    assert _e7([_foto(x=150, y=300, l=400, a=400, rot=3)]) == []
    (a,) = _e7([_foto(x=150, y=300, l=400, a=400, rot=30)])            # girada assim, a ponta fica a 76 px da borda
    assert "à esquerda" in a["msg"] and "76 px" in a["msg"] and "x.jpg" in a["msg"]
    # peça sem caixa (dado quebrado) não derruba o conferir
    assert _e7([{"id": "q", "tipo": "foto", "arquivo": "fotos/x.jpg"}]) == []


def test_e7_a_mensagem_da_o_numero_que_resolve():
    """Não basta "recue": a mensagem diz o x, o y ou a largura que põe a peça dentro da área segura."""
    marca = {"margem": 90}
    (a,) = _e7([txt(x=60, l=600)], [med("p1", x=60, l=600)], marca=marca)        # o cabeçalho em x 60 com margem 90
    assert a["nivel"] == "erro" and "margem de 90 px à esquerda" in a["msg"] and "o x pra 90" in a["msg"]
    (a,) = _e7([txt(x=108, l=900)], [med("p1", x=108, l=900)])
    assert "à direita" in a["msg"] and "a largura pra 864" in a["msg"]
    # texto alinhado à direita: a medida é só a tinta, mas a largura que resolve é a da coluna
    (a,) = _e7([txt(x=540, l=480, alinhamento="dir")], [med("p1", x=820, l=200)], marca=marca)
    assert "a largura pra 450" in a["msg"], a["msg"]
    (a,) = _e7([txt(y=60)], [med("p1", y=60)])
    assert "em cima" in a["msg"] and "o y pra 108 ou mais" in a["msg"]
    (a,) = _e7([txt(y=1200)], [med("p1", y=1200, a=100)])
    assert "embaixo" in a["msg"] and "o y pra 1142 ou menos" in a["msg"]
    # a tarja tem a largura do texto dela: anda inteira
    (a,) = _e7([_tarja(x=700)], [med("t1", x=700, y=400, l=300, a=90)])
    assert "o x pra 672" in a["msg"] and "largura" not in a["msg"]
    # painel a 50 px da borda: o número que recua e o que encosta
    (a,) = _e7([_painel(x=50, y=200, l=400, a=500)])
    assert "o x pra 108" in a["msg"] and "o x pra 0" in a["msg"]
    (a,) = _e7([_painel(x=600, y=200, l=430, a=500)])                            # a 50 px da direita: anda
    assert "(o x pra 542)" in a["msg"] and "(o x pra 650)" in a["msg"]


def test_e7_sangra_vale_em_foto_desenho_forma_video_e_tarja():
    """`sangra: true` diz que a peça vai na borda de propósito (barra de progresso, cabeçalho de série)."""
    video = {"id": "v1", "tipo": "video", "arquivo": "fotos/x.mp4", "x": 50, "y": 200, "l": 400, "a": 500}
    for peca in (_foto(x=50), _elemento(x=50), _painel(x=50, y=200, l=400, a=500), video):
        assert _e7([peca]), peca["tipo"]
        assert _e7([dict(peca, x=0, sangra=True)]) == [], peca["tipo"]
        (a,) = _e7([dict(peca, sangra=True)])           # marcou, mas está a 50 px: não sangra
        assert "marcou `sangra` mas não encosta na borda (está a 50 px à esquerda)" in a["msg"], peca["tipo"]
    assert _e7([_tarja(x=40, y=30)], [med("t1", x=40, y=30, l=300, a=60)])
    assert _e7([_tarja(x=0, y=30, sangra=True)], [med("t1", x=0, y=30, l=300, a=60)]) == []


def test_sangra_valida_nas_pecas_sem_texto():
    base = {"versao": 1, "nome": "x", "formato": {"l": 1080, "a": 1350}, "marca": {}}
    for peca in (_foto(), _elemento(), _painel(), _tarja(), {"tipo": "video", "arquivo": "fotos/x.mp4", "x": 0, "y": 0,
                                                             "l": 100, "a": 100}):
        peca = {k: v for k, v in peca.items() if k != "id"}
        ok = dict(base, cards=[{"papel": "meio", "pecas": [dict(peca, sangra=True)]}])
        assert projeto.validar(ok) == [], (peca["tipo"], projeto.validar(ok))
        ruim = dict(base, cards=[{"papel": "meio", "pecas": [dict(peca, sangra="sim")]}])
        assert any("sangra" in e for e in projeto.validar(ruim)), peca["tipo"]


def test_a3_antigo_vira_e7():
    """Quem cita o A3 acha o E7: a margem agora barra."""
    assert conferir.ANTIGOS["A3"] == "E7"
    assert "A3" not in ids(regras_de([card([txt()])], [med("p1", x=40)]))
    (a,) = [a for a in regras_de([card([txt()])], [med("p1", x=40)]) if a["regra"] == "E7"]
    assert a["nivel"] == "erro"


# ---------------------------------------------------------------- E8 quase alinhado

def _e8(pecas, medidas=(), marca=None, **kw):
    return [a for a in regras_de([card(pecas, **kw)], medidas, marca=marca) if a["regra"] == "E8"]


@pytest.mark.parametrize("dx, barra", [(0, False), (2, False), (3, True), (10, True), (20, True), (23, True),
                                       (24, False), (40, False)])
def test_e8_esquerdas_quase_alinhadas(dx, barra):
    pecas = [txt(x=108, y=200), _tarja(x=108 + dx, y=600)]
    medidas = [med("p1", x=108, y=200), med("t1", x=108 + dx, y=600, l=300, a=90)]
    achados = _e8(pecas, medidas)
    if not barra:
        assert achados == []
        return
    (a,) = achados
    assert a["nivel"] == "erro" and a["peca"] == "t1"       # o texto está na margem: quem anda é a tarja
    assert "começa em x %d" % (108 + dx) in a["msg"] and "em x 108" in a["msg"]
    assert "encoste a tarja “etiqueta” em x 108" in a["msg"] and "24 px ou mais" in a["msg"]


def test_e8_exemplo_da_tarja_e_do_texto():
    marca = {"margem": 96}
    pecas = [txt(x=96, y=300, t="Se o seu estoque parado"), _tarja(x=110, y=700)]
    (a,) = _e8(pecas, [med("p1", x=96, y=300), med("t1", x=110, y=700, l=300, a=90)], marca=marca)
    assert a["msg"].startswith("A tarja “etiqueta” do card 1 (meio) começa em x 110 e o texto “Se o seu estoque parado” em x 96")
    assert "encoste a tarja “etiqueta” em x 96 (ou desencontre de vez, 24 px ou mais)" in a["msg"]


def test_e8_girada_e_uma_dentro_da_outra_nao_contam():
    medidas = [med("p1", x=108, y=200), med("t1", x=118, y=600, l=300, a=90)]
    assert _e8([txt(x=108, y=200), _tarja(x=118, y=600, rot=15)], medidas) == []
    assert _e8([txt(x=108, y=200), _tarja(x=118, y=600, rot=4)], medidas)            # inclinação leve conta
    # o texto dentro do painel: é folga (E9), não alinhamento
    assert _e8([_painel(x=108, y=500, l=600, a=300), txt(x=130, y=520, l=500)], [med("p1", x=130, y=520, l=500)]) == []
    # sangra e colagem ficam de fora
    assert _e8([txt(x=108, y=200), _foto(x=-20, y=600, l=600, sangra=True)], [med("p1", x=108, y=200)]) == []
    # `sangra` que não encosta na borda não vale: a foto conta
    assert _e8([txt(x=108, y=200), _foto(x=118, y=600, sangra=True)], [med("p1", x=108, y=200)])
    assert _e8([txt(x=108, y=200), _foto(x=118, y=600, colagem=True)], [med("p1", x=108, y=200)]) == []


def test_e8_centro_com_centro_e_texto_pela_coluna():
    # título centralizado no eixo 540 e foto centrada em 552: a foto anda
    pecas = [txt(x=140, y=150, l=800, alinhamento="centro"), _foto(x=332, y=500, l=440, a=500)]
    (a,) = _e8(pecas, [med("p1", x=140, y=150, l=800)])
    assert a["peca"] == "f1" and "centralize a foto x.jpg em x 540" in a["msg"]
    # texto à esquerda não tem lado direito: a direita da coluna não conta
    pecas = [txt(x=108, y=150, l=500), _foto(x=300, y=500, l=310, a=500)]                # colunas terminam em 608 e 610
    assert _e8(pecas, [med("p1", x=108, y=150, l=500)]) == []
    # texto à direita compara a direita
    pecas = [txt(x=372, y=150, l=600, alinhamento="dir"), _foto(x=500, y=500, l=462, a=500)]   # 972 e 962
    (a,) = _e8(pecas, [med("p1", x=372, y=150, l=600)])
    assert "terminar em x 972" in a["msg"]


def test_e8_topo_lado_a_lado_e_um_aviso_por_par():
    # duas fotos lado a lado com o topo a 12 px: a menor anda
    pecas = [_foto(x=108, y=400, l=420, a=500), _foto(id="f2", x=552, y=412, l=420, a=400)]
    (a,) = _e8(pecas)
    assert a["peca"] == "f2" and "pro y 400" in a["msg"]
    # empilhadas com a esquerda a 10 e a direita a 10: um erro só pelo par
    pecas = [_foto(x=108, y=200, l=800, a=300), _foto(id="f2", x=118, y=600, l=800, a=300)]
    assert len(_e8(pecas)) == 1
    # alinhadas por uma linha (a esquerda), o resto pode variar
    pecas = [_foto(x=108, y=200, l=800, a=300), _foto(id="f2", x=108, y=600, l=790, a=300)]
    assert _e8(pecas) == []


# ---------------------------------------------------------------- E9 folga torta

def _e9(pecas, medidas=(), **kw):
    return [a for a in regras_de([card(pecas, **kw)], medidas) if a["regra"] == "E9"]


def test_e9_folga_torta_dos_lados():
    # painel 600 de largura, texto de 500 com 24 de folga à esquerda e 76 à direita
    pecas = [_painel(x=200, y=300, l=600, a=300), txt(x=224, y=340, l=500, entrelinha=1)]
    (a,) = _e9(pecas, [med("p1", x=224, y=340, l=500, a=220)])
    assert a["nivel"] == "erro" and a["peca"] == "pn" and "24 px à esquerda e 76 à direita" in a["msg"]
    assert "x 200, y 300, l 548, a 300 (folga de 24 dos lados e 40 em cima e embaixo)" in a["msg"]


def test_e9_folga_torta_em_cima_e_embaixo():
    pecas = [_painel(x=200, y=300, l=600, a=433), txt(x=240, y=340, l=520, entrelinha=1)]
    (a,) = _e9(pecas, [med("p1", x=240, y=340, l=520, a=200)])                 # 40 em cima, 193 embaixo
    assert "40 px em cima e 193 embaixo" in a["msg"] and "a 280" in a["msg"] and "folga de 40 nos quatro lados" in a["msg"]


def test_e9_conteudo_quase_encostando_na_caixa():
    pecas = [_painel(x=200, y=300, l=600, a=300), txt(x=210, y=340, l=580)]
    (a,) = _e9(pecas, [med("p1", x=210, y=340, l=580, a=220)])
    assert "quase encosta na borda da caixa" in a["msg"] and "folga de 10 px" in a["msg"]


def test_e9_folgas_iguais_passam_e_painel_vazio_e_ignorado():
    pecas = [_painel(x=200, y=300, l=600, a=300), txt(x=244, y=344, l=512)]
    assert _e9(pecas, [med("p1", x=244, y=344, l=512, a=212)]) == []
    assert _e9([_painel(x=200, y=300, l=600, a=300)]) == []
    # o texto que vem antes do painel está atrás dele, não dentro
    assert _e9([txt(x=210, y=340, l=580), _painel(x=200, y=300, l=600, a=300)], [med("p1", x=210, y=340, l=580, a=220)]) == []
    # painel que encosta na borda do card é parte do card (o painel do card partido)
    assert _e9([_painel(), txt(x=108, y=500, l=324)], [med("p1", x=108, y=500, l=324, a=200)]) == []
    # e o da colagem fica de fora
    assert _e9([_painel(x=200, y=300, l=600, a=300, colagem=True), txt(x=210, y=340, l=580)],
               [med("p1", x=210, y=340, l=580, a=220)]) == []


def test_e9_varias_pecas_dentro_valem_pela_uniao():
    pecas = [_painel(x=200, y=300, l=600, a=500), txt(x=244, y=344, l=512), _foto(x=244, y=600, l=512, a=156)]
    assert _e9(pecas, [med("p1", x=244, y=344, l=512, a=200)]) == []


# ---------------------------------------------------------------- A23 série desalinhada

def test_a23_titulo_que_muda_de_x_na_serie():
    def com_titulo(id, x):
        return card([txt(id="t", papel="titulo", x=x, y=200)], id=id)
    cards = [com_titulo("c1", 90), com_titulo("c2", 90), com_titulo("c3", 80), com_titulo("c4", 300)]
    r = [a for a in regras_de(cards) if a["regra"] == "A23"]
    assert [a["card"] for a in r] == ["c3"]          # o de 300 é desencontro de vez; o de 80 é descuido
    assert r[0]["nivel"] == "aviso" and "x 80" in r[0]["msg"] and "x 90" in r[0]["msg"]
    # centralizado e sangra não contam
    cards = [com_titulo("c1", 90), com_titulo("c2", 90),
             card([txt(id="t", papel="titulo", x=80, alinhamento="centro")], id="c3"),
             card([txt(id="t", papel="titulo", x=80, sangra=True)], id="c4")]
    assert "A23" not in ids(regras_de(cards))


def test_a23_nao_fala_da_assinatura():
    cards = [card([dict(ASSINATURA)], id="c1"), card([dict(ASSINATURA)], id="c2"), card([dict(ASSINATURA, x=112)], id="c3")]
    assert "A23" not in ids(regras_de(cards))


# ---------------------------------------------------------------- E11 assinatura fixa

def _e11(cards, medidas=(), marca=None):
    return [a for a in regras_de(cards, medidas, marca=marca) if a["regra"] == "E11"]


def test_e11_assinatura_que_muda_de_lugar():
    def com_assinatura(id, x, y):
        return card([dict(ASSINATURA, x=x, y=y)], id=id)
    cards = [com_assinatura("c1", 108, 1245), com_assinatura("c2", 108, 1245), com_assinatura("c3", 112, 1245),
             com_assinatura("c4", 108, 1200), com_assinatura("c5", 109, 1246)]
    r = _e11(cards)
    assert [a["card"] for a in r] == ["c3", "c4"] and all(a["nivel"] == "erro" for a in r)
    assert "o x 112 (nos outros, 108)" in r[0]["msg"] and "o y 1200 (nos outros, 1245)" in r[1]["msg"]
    assert "escureça a foto" in r[0]["msg"] and "nunca mude a assinatura" in r[0]["msg"]


def test_e11_canto_estilo_e_caixa():
    base = [card([dict(ASSINATURA)], id="c1"), card([dict(ASSINATURA)], id="c2")]
    # no canto direito, alinhada à direita: muda o x de onde ela encosta
    (a,) = _e11(base + [card([dict(ASSINATURA, x=572, alinhamento="dir")], id="c3")])
    assert a["card"] == "c3" and "o x 972" in a["msg"]
    # outro tamanho
    (a,) = _e11(base + [card([dict(ASSINATURA, tam=30)], id="c3")])
    assert "estilo" in a["msg"]
    # dentro de um cartão num card só
    cartao = _painel(x=90, y=1220, l=300, a=80)
    (a,) = _e11(base + [card([cartao, dict(ASSINATURA)], id="c3")])
    assert "dentro de um cartão" in a["msg"]
    # numa tarja num card só
    tarja = {"id": "as", "tipo": "tarja", "x": 108, "y": 1245, "cor": "acento",
             "texto": {"tam": 22, "papel": "assinatura", "trechos": [{"t": "@suamarca", "voz": "conversa"}]}}
    (a,) = _e11(base + [card([tarja], id="c3")], [med("as", card="c3", x=108, y=1245, l=200, a=40)])
    assert a["card"] == "c3" and "estilo" in a["msg"]
    # a cor pode trocar com o fundo, pro contraste
    claro = dict(ASSINATURA, trechos=[{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}])
    assert _e11(base + [card([claro], id="c3")]) == []
    # uma assinatura só, ou nenhuma: nada a comparar
    assert _e11(base[:1]) == [] and _e11([card([txt()])]) == []


# ---------------------------------------------------------------- E10 e A24 rotação

def test_e10_sobrepostas_com_giros_diferentes():
    medidas = [med("t1", x=250, y=280, l=300, a=90)]
    (a,) = [a for a in regras_de([card([_painel(x=200, y=300, l=600, a=300, rot=3), _tarja(x=250, y=280, rot=-2)])],
                                 medidas) if a["regra"] == "E10"]
    assert a["nivel"] == "erro" and a["peca"] == "t1" and "mesmo `rot`" in a["msg"] and "pra 3" in a["msg"]
    # o mesmo giro, as duas retas, ou sem se tocar: passa
    for rots, y in (((3, 3), 280), ((0, 0), 280), ((3, -2), 700)):
        pecas = [_painel(x=200, y=300, l=600, a=300, rot=rots[0]), _tarja(x=250, y=y, rot=rots[1])]
        assert "E10" not in ids(regras_de([card(pecas)], [med("t1", x=250, y=y, l=300, a=90)])), rots
    # reta sobre girada também barra
    assert "E10" in ids(regras_de([card([_painel(x=200, y=300, l=600, a=300, rot=3), _tarja(x=250, y=280)])], medidas))
    # colagem, objeto recortado (desenho de arquivo) e giro em quarto de volta ficam de fora
    assert "E10" not in ids(regras_de([card([_painel(x=200, y=300, l=600, a=300, rot=3, colagem=True),
                                             _tarja(x=250, y=280, rot=-2)])], medidas))
    assert "E10" not in ids(regras_de([card([_painel(x=200, y=300, l=600, a=300), _elemento(x=250, y=280, l=150, a=150, rot=-8)])]))
    assert "E10" not in ids(regras_de([card([_painel(x=200, y=300, l=600, a=300), _foto(x=250, y=280, rot=90)])]))


def test_a24_rotacao_demais():
    duas = card([_foto(x=108, y=200, l=300, a=300, rot=3), _foto(id="f2", x=600, y=200, l=300, a=300, rot=-3)])
    (a,) = [a for a in regras_de([duas]) if a["regra"] == "A24"]
    assert a["nivel"] == "aviso" and "gire só com pedido ou quando a marca tem isso; orgânico não é girar" in a["msg"]
    uma = card([_foto(x=108, y=200, l=300, a=300, rot=3)])
    assert "A24" not in ids(regras_de([uma]))
    tres = [dict(uma, id="c%d" % i) for i in (1, 2, 3)]
    (a,) = [a for a in regras_de(tres) if a["regra"] == "A24"]
    assert "1, 2 e 3" in a["msg"]
    assert "A24" not in ids(regras_de(tres[:2]))
    # a marca que pede peça torta, e a colagem
    assert "A24" not in ids(regras_de([duas], marca={"enfeite": "enfeitado"}))
    assert "A24" not in ids(regras_de([duas], marca={"observacoes": ["etiquetas tortas"]}))
    colada = card([_foto(x=108, y=200, l=300, a=300, rot=3, colagem=True), _foto(id="f2", x=600, y=200, l=300, a=300, rot=-3, colagem=True)])
    assert "A24" not in ids(regras_de([colada]))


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
    c1 = card([txt(tam=28)], id="c1")
    c2 = card([txt(tam=28)], id="c2", fundo={"tipo": "cor", "cor": "#ffffff"})
    r = regras_de([c1, c2], [med("p1", a=600, estoura=True), med("p1", card="c2", a=600)])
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
    assert any(a["regra"] == "A18" and "do título" in a["msg"] for a in r)
    assert any(a["regra"] == "A18" and "da tarja" in a["msg"] for a in r)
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
    assert "painel liso" in a["msg"] and "enquadramento" in a["msg"]


def test_a14_marca_que_nao_trata_foto():
    """Película ou degradê numa marca que não trata foto: aviso, com a troca por enquadramento ou bloco chapado."""
    tratada = dict(FOTO, trat={"escurecer": 0.3})
    peca = dict(FOTO, id="f1", x=0, y=0, l=1080, a=700, trat={"degrade": 0.8})
    video = dict(VIDEO, id="v1", x=0, y=700, l=1080, a=650, trat={"escurecer": 0.2})
    cards = [card([], fundo=tratada), card([peca, video], id="c2")]
    sem = {"legibilidade": "sombra"}
    achados = [a for a in regras_de(cards, marca=sem) if a["regra"] == "A14"]
    assert [(a["card"], a["peca"]) for a in achados] == [("c1", None), ("c2", "f1"), ("c2", "v1")]
    assert all(a["nivel"] == "aviso" and "enquadramento" in a["msg"] and "bloco chapado" in a["msg"]
               for a in achados)
    assert "película" in achados[0]["msg"] and "degradê" in achados[1]["msg"]
    assert "A14" in ids(regras_de(cards, marca={"observacoes": ["sem degradê nas fotos"]}))
    assert "A14" not in ids(regras_de(cards))                                  # a marca padrão trata
    zerada = card([], fundo=dict(FOTO, trat={"escurecer": 0, "degrade": 0, "saturacao": 0}))
    assert "A14" not in ids(regras_de([zerada], marca=sem))


def test_a10_na_capa_nao_manda_partir():
    """A capa não parte: a saída é o trecho calmo, outro enquadramento ou a película."""
    c = card([txt(papel="titulo")], papel="capa", fundo=FOTO)
    (a,) = _a10([c], [med("p1")], {"fotos/x.jpg": ruido()})
    assert "card 1 (capa)" in a["msg"] and "movimentada" in a["msg"]
    assert "partido" not in a["msg"] and "painel" not in a["msg"]
    for saida in ("trecho calmo", "enquadramento", "bloco chapado"):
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


def test_a6_capa_com_pessoa_recortada_nao_avisa():
    """A capa recortada sobre cor (variação liberada) tem pessoa: o recorte conta como foto."""
    recorte = {"id": "r", "tipo": "recorte", "arquivo": "fotos/x.jpg", "x": 100, "y": 400, "l": 800, "a": 950}
    assert "A6" not in ids(regras_de([card([txt(), recorte], papel="capa")]))


# ---------------------------------------------------------------- vídeo (conta como foto; A13)

VIDEO = {"tipo": "video", "arquivo": "fotos/v.mp4", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}}


def test_e1_e_a10_olham_o_video_como_foto():
    c = card([txt(x=420, y=200, papel="titulo")], fundo=VIDEO)
    analise = dict(ANALISE, video=True, duracao=10.0, som=False)
    assert "E1" in ids(regras_de([c], [med("p1", x=420, y=200)], {"fotos/v.mp4": analise}))
    peca = dict(VIDEO, id="v1", x=0, y=0, l=1080, a=1350)
    movimentada = Image.effect_noise((1080, 1350), 120).convert("RGB")
    achados = conferir.regras(prj([card([peca, txt(papel="titulo")])]), [med("p1")], {}, {},
                              {"fotos/v.mp4": movimentada})
    assert "A10" in ids(achados)


def test_a13_video_acima_de_60_s_depois_do_corte():
    longo = {"fotos/v.mp4": dict(ANALISE, video=True, duracao=75.0, som=True)}
    peca = dict(VIDEO, id="v1", x=0, y=0, l=1080, a=700)
    (a,) = [a for a in regras_de([card([peca])], [], longo) if a["regra"] == "A13"]
    assert a["nivel"] == "aviso" and a["peca"] == "v1" and "75 s" in a["msg"] and "60 s" in a["msg"]
    cortado = dict(peca, inicio=10, fim=65)
    assert "A13" not in ids(regras_de([card([cortado])], [], longo))
    # fundo de vídeo, e fim depois do fim do vídeo vale o fim do vídeo
    assert "A13" in ids(regras_de([card([], fundo=dict(VIDEO, inicio=5, fim=999))], [], longo))
    assert "A13" not in ids(regras_de([card([peca])], [], {}))       # sem análise, sem duração: não diz nada


# ---------------------------------------------------------------- correções da revisão (alinhamento)

def _numeros(trecho):
    """{'x': 108, 'largura': 402, …} dos 'o x pra N', 'a largura pra N' de um trecho de mensagem."""
    nomes = {"x": "x", "y": "y", "largura": "l", "altura": "a"}
    return {nomes[k]: int(v) for k, v in re.findall(r"(?:o|a) (x|y|largura|altura) pra (-?\d+)", trecho)}


def test_e7_os_dois_lados_do_eixo_juntos_e_os_numeros_resolvem():
    """Foto a 90 px em cima, embaixo e à direita (margem 108): a altura sai dos dois lados juntos (1134, não
    1152), e sangrar leva até 1350. Aplicar os números da mensagem e conferir de novo dá zero."""
    foto = _foto(x=570, y=90, l=420, a=1170)
    (a,) = _e7([foto])
    recua = _numeros(a["msg"].split("recue")[1].split("ou sangre")[0])
    sangra = _numeros(a["msg"].split("ou sangre")[1])
    assert recua["y"] == 108 and recua["a"] == 1134, a["msg"]
    assert sangra["y"] == 0 and sangra["a"] == 1350, a["msg"]
    assert _e7([dict(foto, **recua)]) == []
    assert _e7([dict(foto, **sangra)]) == []
    # o desenho editorial com a sombra assada: a folga da sombra vai junto nos números
    for x in (30, 60, 100):
        el = _elemento(x=x, y=300, l=300, a=300)
        (a,) = _e7([el])
        assert _e7([dict(el, **_numeros(a["msg"].split("recue")[1].split("ou sangre")[0]))]) == []
        assert _e7([dict(el, **_numeros(a["msg"].split("ou sangre")[1]))]) == []


def test_e7_tarja_mais_larga_que_a_area_segura():
    (a,) = _e7([_tarja(x=100)], [med("t1", x=100, y=400, l=900, a=90)])
    assert "a largura da tarja (`l` 864" in a["msg"] and "texto mais curto" in a["msg"] and "x pra -" not in a["msg"]
    (a,) = _e7([_tarja(x=-1)], [med("t1", x=-1, y=400, l=950, a=90)])
    assert "x pra -" not in a["msg"] and "`l` 864" in a["msg"]


def test_e7_texto_levemente_girado_conta_sem_a_rotacao():
    """Texto de 3 graus encostado na margem: a ponta girada não invade (como na tarja)."""
    g = geometria.caixa_girada(108, 300, 400, 100, 108 + 200, 300 + 50, 3)
    m = med("p1", x=g[0], y=g[1], l=g[2], a=g[3], largura=400, altura=100)
    assert g[0] < 106 and _e7([txt(x=108, y=300, l=400, rot=3)], [m]) == []
    # torto de verdade conta pela caixa que ocupa
    g = geometria.caixa_girada(108, 300, 400, 100, 308, 350, 20)
    assert _e7([txt(x=108, y=300, l=400, rot=20)], [med("p1", x=g[0], y=g[1], l=g[2], a=g[3], largura=400, altura=100)])


def test_e7_assinatura_respeita_a_margem_dos_lados():
    """O texto da assinatura e o logo: margem da esquerda e da direita (o cabeçalho em x 60 é pego), livres em
    cima e embaixo (o pé e o cabeçalho vivem na faixa da margem); `sangra` é a saída."""
    marca = {"margem": 90}
    (a,) = _e7([txt(papel="assinatura", x=60, y=40, l=300)], [med("p1", x=60, y=40, l=200, a=26)], marca=marca)
    assert "à esquerda" in a["msg"] and "o x pra 90" in a["msg"] and "em cima" not in a["msg"] and "sangra" in a["msg"]
    assert _e7([txt(papel="assinatura", x=90, y=1300, l=300)], [med("p1", x=90, y=1300, l=200, a=26)], marca=marca) == []
    assert _e7([txt(papel="assinatura", x=0, y=40, l=300, sangra=True)], [med("p1", x=0, y=40, l=200, a=26)]) == []
    logo = {"assinatura": {"tipo": "logo", "posicao": "inf_dir", "arquivo": "marca/logo.png"}}
    peca = {"id": "lg", "tipo": "desenho", "arquivo": "marca/logo.png", "x": 960, "y": 1270, "l": 100, "a": 40}
    (a,) = _e7([peca], marca=logo)
    assert "à direita" in a["msg"] and "o x pra 872" in a["msg"]
    assert _e7([dict(peca, x=872)], marca=logo) == []


def test_e8_faixa_de_3_a_23():
    assert conferir.ALINHADO == 2 and conferir.QUASE_ALINHADO == 23 and conferir.DESENCONTRO == 24


def test_e8_topo_de_textos_de_tamanho_diferente_nao_conta():
    numero = txt(id="n", t="1", tam=120, x=108, y=300, l=80)
    item = txt(id="i", t="Primeiro item", tam=40, x=220, y=312, l=600)
    medidas = [med("n", x=108, y=300, l=60, a=140), med("i", x=220, y=312, l=400, a=48)]
    assert _e8([numero, item], medidas) == []
    # do mesmo tamanho, o topo conta
    (a,) = _e8([dict(numero, tam=40), item], medidas)
    assert "começa em y" in a["msg"]


def test_e8_tarja_com_ancora_diz_o_x_dela():
    pecas = [txt(x=108, y=200, l=864), _tarja(x=183, y=500, ancora="centro")]
    (a,) = _e8(pecas, [med("p1", x=108, y=200, l=864), med("t1", x=120, y=500, l=126, a=60)])
    assert "começa em x 120" in a["msg"] and "em x 108" in a["msg"] and "(o x dela pra 171)" in a["msg"]


def test_e8_genero_e_empate():
    # a foto (menor) anda: "a foto … está centrada"
    pecas = [txt(x=330, y=200, l=420, alinhamento="centro"), _foto(x=350, y=700, l=400, a=300)]
    (a,) = _e8(pecas, [med("p1", x=400, y=200, l=280, a=400)])
    assert "A foto x.jpg do card 1 (meio) está centrada em x 550" in a["msg"], a["msg"]
    # esquerda, direita e centro a 10 px: fica a esquerda
    pecas = [_painel(x=300, y=200, l=300, a=200), _foto(x=310, y=600, l=300, a=300)]
    (a,) = _e8(pecas)
    assert "começa em x" in a["msg"]


def test_sombra_dura_de_qualquer_peca_fica_fora_do_e8_e_do_e9():
    placa = _painel(id="pl", x=120, y=320, l=400, a=500)
    foto = _foto(x=108, y=300, l=400, a=500)
    texto = txt(x=108, y=900, l=400)
    assert _e8([placa, foto, texto], [med("p1", x=108, y=900, l=400)]) == []
    # a placa um tiquinho maior, atrás da foto: não é painel com folga
    assert _e9([_painel(id="pl", x=106, y=298, l=404, a=504), _foto(x=108, y=300, l=400, a=500)]) == []


def test_e9_texto_centralizado_usa_a_tinta():
    painel = _painel(x=108, y=300, l=400, a=200)
    centro = txt(x=108, y=370, l=400, alinhamento="centro", t="Sábado")
    assert _e9([painel, centro], [med("p1", x=250, y=370, l=100, a=60)]) == []
    assert _e9([painel, dict(centro, alinhamento="dir")], [med("p1", x=392, y=370, l=100, a=60)])  # torta
    (a,) = _e9([painel, dict(centro, alinhamento="esq")], [med("p1", x=108, y=370, l=100, a=60)])
    assert "folga de 0" in a["msg"]         # à esquerda continua a coluna


def test_e9_a_caixa_que_abraca_nao_sai_da_margem():
    """Painel solto em volta de um texto na margem: alargar o painel pra fora brigaria com o E7; a mensagem traz o
    conteúdo pra dentro, e os números resolvem os dois."""
    painel = _painel(x=60, y=260, l=960, a=300)
    texto = txt(x=108, y=300, l=864)
    (a,) = _e9([painel, texto], [med("p1", x=108, y=300, l=600, a=48)])
    assert "sairia da margem" in a["msg"] and "o texto em x 156, l 768" in a["msg"], a["msg"]
    nums = re.search(r"painel em x (\d+), y (\d+), l (\d+), a (\d+)", a["msg"]).groups()
    novo = dict(painel, x=int(nums[0]), y=int(nums[1]), l=int(nums[2]), a=int(nums[3]))
    pecas, medidas = [novo, dict(texto, x=156, l=768)], [med("p1", x=156, y=300, l=600, a=48)]
    assert [x for x in regras_de([card(pecas)], medidas) if x["regra"] in ("E7", "E9")] == []


def test_e10_assinatura_e_enfeite_ficam_fora():
    girado = _painel(x=108, y=300, l=600, a=400, rot=4)
    assinatura = txt(papel="assinatura", x=150, y=350, l=300)
    assert [a for a in regras_de([card([girado, assinatura])], [med("p1", x=150, y=350)]) if a["regra"] == "E10"] == []
    estrela = {"id": "es", "tipo": "desenho", "svg": "<svg></svg>", "x": 150, "y": 330, "l": 120, "a": 120, "rot": 15}
    pecas = [_painel(x=108, y=300, l=600, a=400), estrela]
    assert [a for a in regras_de([card(pecas)]) if a["regra"] == "E10"] == []
    # o painel girado embaixo do texto reto continua pegando
    r = [a for a in regras_de([card([girado, txt(x=150, y=350, l=300)])], [med("p1", x=150, y=350)]) if a["regra"] == "E10"]
    assert len(r) == 1


def test_e9_a_meia_entrelinha_nao_e_folga():
    """Ladrilho de 100 com uma letra de 44 centralizada: a caixa da linha (53,8) deixa 22 em cima, mas a meia
    entrelinha (4,4) é ar da linha, não tinta: a folga da letra passa de 24."""
    pecas = [_painel(x=108, y=230, l=100, a=100), txt(x=108, y=252, l=100, tam=44, entrelinha=1.2, alinhamento="centro", t="S")]
    assert _e9(pecas, [med("p1", x=145, y=252, l=26, a=53.8)]) == []
    # sem entrelinha, os 22 contam
    pecas[1]["entrelinha"] = 1
    assert _e9(pecas, [med("p1", x=145, y=252, l=26, a=53.8)])


def test_placa_maior_so_pra_um_canto_e_sombra():
    """A placa 24 px maior, saindo só pra direita e pra baixo da foto: é sombra dura, não painel com folga zero.
    Saindo dos dois lados (moldura, passe-partout), continua sendo caixa."""
    assert _e9([_painel(id="pl", x=108, y=108, l=424, a=524), _foto(x=108, y=108, l=400, a=500)]) == []
    assert _e9([_painel(id="pl", x=96, y=96, l=424, a=524), _foto(x=108, y=108, l=400, a=500)])
    (a,) = _e7([{"id": "bo", "tipo": "forma", "forma": "elipse", "cor": "acento", "x": 908, "y": 280, "l": 120, "a": 120}])
    assert a["msg"].startswith("A forma do card 1")


# ---------------------------------------------------------------- A25 foto repetida, A26 foto esticada, A27 vídeo curto

GRANDE = {"l": 2400, "a": 3000}   # foto que aguenta o card inteiro


def test_a25_mesma_foto_nitida_em_dois_cards():
    foto = dict(FOTO, id="f1", x=0, y=0, l=1080, a=700)
    cards = [card([], id="c1", papel="capa", fundo=FOTO), card([txt()], id="c2"), card([foto], id="c3")]
    (a,) = [a for a in regras_de(cards, analises={"fotos/x.jpg": GRANDE}) if a["regra"] == "A25"]
    assert a["nivel"] == "aviso" and a["card"] == "c3" and a["peca"] == "f1"
    assert "x.jpg" in a["msg"] and "cards 1 e 3" in a["msg"]


def test_a25_nao_avisa_fotos_diferentes_nem_duas_vezes_no_mesmo_card():
    outra = dict(FOTO, arquivo="fotos/y.jpg")
    assert "A25" not in ids(regras_de([card([], id="c1", fundo=FOTO), card([], id="c2", fundo=outra)]))
    rec = {"id": "r", "tipo": "recorte", "arquivo": "fotos/x.jpg"}
    janela = dict(FOTO, id="f1", x=108, y=108, l=400, a=400)
    assert "A25" not in ids(regras_de([card([janela, rec], fundo=FOTO)]))


def test_a25_fundo_desfocado_ou_escurecido_repetido_de_proposito():
    fundo = dict(FOTO, trat={"desfoque": 30})
    escuro = dict(FOTO, trat={"escurecer": 0.7})
    cards = [card([], id="c1", papel="capa", fundo=FOTO), card([], id="c2", fundo=fundo), card([], id="c3", fundo=escuro)]
    assert "A25" not in ids(regras_de(cards))
    textura = {"tipo": "foto", "arquivo": "marca/elementos/papel.jpg"}
    assert "A25" not in ids(regras_de([card([], id="c1", fundo=textura), card([], id="c2", fundo=textura)]))


def test_a25_video_conta_pelo_trecho():
    v1 = dict(VIDEO, id="v1", x=0, y=0, l=1080, a=1350, inicio=0, fim=5)
    v2 = dict(v1, inicio=10, fim=15)
    assert "A25" not in ids(regras_de([card([v1], id="c1"), card([v2], id="c2")]))
    assert "A25" in ids(regras_de([card([v1], id="c1"), card([dict(v1)], id="c2")]))


def test_a26_foto_pequena_esticada_no_card():
    (a,) = [a for a in regras_de([card([], fundo=FOTO)], analises={"fotos/x.jpg": {"l": 480, "a": 600}})
            if a["regra"] == "A26"]
    assert a["nivel"] == "aviso" and a["peca"] is None
    assert "480 × 600 px" in a["msg"] and "2,2 vezes" in a["msg"] and "600 × 750 px" in a["msg"]


def test_a26_nao_avisa_foto_que_aguenta_nem_fundo_desfocado():
    assert "A26" not in ids(regras_de([card([], fundo=FOTO)], analises={"fotos/x.jpg": GRANDE}))
    # 1,25 vezes ainda passa
    assert "A26" not in ids(regras_de([card([], fundo=FOTO)], analises={"fotos/x.jpg": {"l": 864, "a": 1080}}))
    pequena = {"fotos/x.jpg": {"l": 480, "a": 600}}
    assert "A26" not in ids(regras_de([card([], fundo=dict(FOTO, trat={"desfoque": 40}))], analises=pequena))
    janela = dict(FOTO, id="f1", x=108, y=108, l=480, a=600)   # a mesma foto pequena numa janela do tamanho dela
    assert "A26" not in ids(regras_de([card([janela])], analises=pequena))
    assert "A26" not in ids(regras_de([card([], fundo=FOTO)]))   # sem tamanho: não diz nada


def test_a26_o_zoom_estica_mais_e_o_tamanho_vem_da_imagem_sem_analise():
    janela = dict(FOTO, id="f1", x=108, y=108, l=480, a=600, enq={"x": 0.5, "y": 0.5, "zoom": 2})
    achados = conferir.regras(prj([card([janela])]), [], {}, {}, {"fotos/x.jpg": Image.new("RGB", (480, 600))})
    (a,) = [a for a in achados if a["regra"] == "A26"]
    assert a["peca"] == "f1" and "2,0 vezes" in a["msg"]


def test_a26_video_e_recorte():
    v = dict(VIDEO, id="v1", x=0, y=0, l=1080, a=1350)
    (a,) = [a for a in regras_de([card([v])], analises={"fotos/v.mp4": {"l": 480, "a": 854, "duracao": 10.0}})
            if a["regra"] == "A26"]
    assert a["msg"].startswith("O vídeo v.mp4") and "esticado" in a["msg"]
    rec = {"id": "r", "tipo": "recorte", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 1080, "a": 1350}
    pequena = {"fotos/x.jpg": {"l": 480, "a": 600}}
    assert ids(regras_de([card([rec])], analises=pequena)).count("A26") == 1
    # com a foto de origem no card, o aviso é um só (o da foto)
    assert ids(regras_de([card([rec], fundo=FOTO)], analises=pequena)).count("A26") == 1


def test_a27_video_curto_depois_do_corte():
    v = dict(VIDEO, id="v1", x=0, y=0, l=1080, a=1350, inicio=4, fim=5.5)
    (a,) = [a for a in regras_de([card([v])]) if a["regra"] == "A27"]
    assert a["nivel"] == "aviso" and a["peca"] == "v1" and "1,5 s" in a["msg"] and "3 s" in a["msg"]
    curto = {"fotos/v.mp4": dict(GRANDE, duracao=2.0)}
    assert "A27" in ids(regras_de([card([], fundo=VIDEO)], analises=curto))


def test_a27_nao_avisa_video_de_3_s_ou_mais_nem_sem_duracao():
    v = dict(VIDEO, id="v1", x=0, y=0, l=1080, a=1350)
    longo = {"fotos/v.mp4": dict(GRANDE, duracao=10.0)}
    assert "A27" not in ids(regras_de([card([v])], analises=longo))
    assert "A27" not in ids(regras_de([card([dict(v, inicio=2, fim=5)])], analises=longo))
    assert "A27" not in ids(regras_de([card([v])]))   # sem análise e sem fim: não sabe a duração


def test_a25_panorama_dividido_entre_cards_nao_avisa():
    # foto 3240 x 1350: cada card mostra um terço dela
    pano = {"fotos/x.jpg": {"l": 3240, "a": 1350}}
    partes = [dict(FOTO, enq={"x": x, "y": 0.5, "zoom": 1}) for x in (1 / 6.0, 0.5, 5 / 6.0)]
    cards = [card([], id="c%d" % k, fundo=f) for k, f in enumerate(partes)]
    assert "A25" not in ids(regras_de(cards, analises=pano))
    # o mesmo terço em dois cards avisa, e a mensagem diz que o panorama pode
    (a,) = [a for a in regras_de(cards + [card([], id="c9", fundo=partes[0])], analises=pano) if a["regra"] == "A25"]
    assert a["card"] == "c9" and "cards 1 e 4" in a["msg"] and "panorama" in a["msg"]


def test_a25_foto_da_colagem_nao_conta():
    col = dict(FOTO, id="f1", x=108, y=108, l=400, a=500, colagem=True)
    assert "A25" not in ids(regras_de([card([], id="c1", fundo=FOTO), card([col], id="c2")],
                                      analises={"fotos/x.jpg": GRANDE}))


def test_a26_recorte_em_caixa_diferente_da_foto_e_conferido_tambem():
    pequena = {"fotos/x.jpg": {"l": 480, "a": 600}}
    janela = dict(FOTO, id="f1", x=108, y=108, l=480, a=600)          # a foto aguenta a janela
    rec = {"id": "r", "tipo": "recorte", "arquivo": "fotos/x.jpg", "x": 0, "y": 0, "l": 1080, "a": 1350}
    (a,) = [a for a in regras_de([card([janela, rec])], analises=pequena) if a["regra"] == "A26"]
    assert a["peca"] == "r"


# ---------------------------------------------------------------- A28 sombra atrás da letra

def test_a28_sombra_atras_do_texto_na_marca_que_nao_pediu():
    tarja = {"id": "t1", "tipo": "tarja", "x": 108, "y": 900, "cor": "acento", "texto": {
        "tam": 40, "papel": "corpo", "apoio": "sombra", "trechos": [{"t": "pão quente", "voz": "conversa"}]}}
    achados = [a for a in regras_de([card([txt(apoio="sombra"), tarja], fundo=FOTO)]) if a["regra"] == "A28"]
    assert [a["peca"] for a in achados] == ["p1", "t1"]
    assert all(a["nivel"] == "aviso" and "enquadramento" in a["msg"] and "bloco chapado" in a["msg"] for a in achados)


def test_a28_nao_avisa_sem_sombra_nem_na_marca_que_escolheu():
    assert "A28" not in ids(regras_de([card([txt()], fundo=FOTO)]))
    assert "A28" not in ids(regras_de([card([txt(apoio="sombra")], fundo=FOTO)], marca={"legibilidade": "sombra"}))
