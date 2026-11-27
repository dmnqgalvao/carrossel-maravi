"""Painel estilo da tela: a identidade da marca (só leitura), o fundo do card pela paleta e a troca de uma cor
da paleta por outra no carrossel inteiro."""

import json

import pytest

from ajuda_tela import cards_de_exemplo, esperar, esperar_salvo

pytestmark = pytest.mark.navegador

MARCA = {"cores": {"acento2": "#3355ff"}, "titulo_caixa": "alta", "cantos": "arredondados",
         "assinatura": {"tipo": "arroba", "texto": "@suamarca", "posicao": "inf_centro"},
         "observacoes": ["nada de degradê roxo"]}


def _abrir(t, card):
    t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).click()
    t.pagina.wait_for_function("(c) => Tela.palco.card === c", arg=card, timeout=3000)


def _estilo(t):
    t.pagina.locator(".aba[data-aba=estilo]").click()
    t.pagina.wait_for_selector("#painel-estilo:not([hidden]) #estilo-cores", timeout=3000)


def _card(t, card):
    return next(c for c in t.cards() if c["id"] == card)


def _peca(t, card, peca):
    return next(p for p in _card(t, card)["pecas"] if p["id"] == peca)


def _cards_coloridos():
    """O acento em todo lugar onde uma cor da paleta pode estar, e um hex escrito à mão igual ao do acento."""
    return [
        {"id": "c1", "papel": "capa", "fundo": {"tipo": "foto", "arquivo": "fotos/azul.jpg",
                                               "trat": {"escurecer": 0.3, "cor": "acento"}},
         "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 160, "l": 864, "tam": 96, "papel": "titulo",
                    "trechos": [{"t": "Capa ", "voz": "grita", "cor": "acento"},
                                {"t": "marcada", "voz": "grita", "cor": "texto_claro", "marca_texto": "acento"}]}]},
        {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "acento"},
         "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 300, "l": 864, "tam": 56, "papel": "corpo",
                    "trechos": [{"t": "Uma frase ", "voz": "conversa", "cor": "texto_escuro"},
                                {"t": "à mão", "voz": "conversa", "cor": "#fb76b2", "marca_texto": "#fb76b2"}]}]},
        {"id": "c3", "papel": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
         "pecas": [{"id": "p1", "tipo": "forma", "forma": "ret", "x": 108, "y": 400, "l": 400, "a": 300,
                    "cor": "acento", "contorno": {"cor": "acento", "esp": 4}},
                   {"id": "p2", "tipo": "tarja", "x": 108, "y": 800, "l": 0, "cor": "acento",
                    "texto": {"tam": 40, "papel": "corpo",
                              "trechos": [{"t": "na tarja", "voz": "conversa", "cor": "acento",
                                           "marca_texto": "acento"}]}},
                   {"id": "p3", "tipo": "foto", "x": 600, "y": 400, "l": 372, "a": 300, "arquivo": "fotos/cinza.jpg",
                    "trat": {"degrade": 0.5, "cor": "acento"}},
                   {"id": "p4", "tipo": "forma", "forma": "ret", "x": 108, "y": 1100, "l": 200, "a": 40,
                    "cor": "#fb76b2"}]},
    ]


def test_estilo_mostra_a_paleta_e_as_fontes(tela):
    t = tela(cards_de_exemplo(), marca=MARCA)
    _estilo(t)
    cores = t.pagina.locator("#estilo-cores .estilo-cor")
    assert cores.count() == 6
    textos = [c.inner_text() for c in cores.all()]
    assert any("fundo claro" in x and "#f7f7f7" in x for x in textos)
    assert any("acento 2" in x and "#3355ff" in x for x in textos)
    fontes = t.pagina.locator("#estilo-fontes .estilo-fonte")
    assert fontes.count() == 2     # sem a extra na marca
    grita = t.pagina.locator("#estilo-fontes .estilo-fonte[data-voz=grita] .estilo-fonte-nome")
    assert "Bricolage Grotesque" in grita.inner_text()
    assert "Bricolage Grotesque" in grita.evaluate("e => getComputedStyle(e).fontFamily")
    conversa = t.pagina.locator("#estilo-fontes .estilo-fonte[data-voz=conversa] .estilo-fonte-nome")
    assert "DM Sans" in conversa.evaluate("e => getComputedStyle(e).fontFamily")
    jeito = t.pagina.locator("#estilo-jeito").inner_text()
    for frase in ("tudo em maiúsculas", "arredondados", "@suamarca", "108", "nada de degradê roxo"):
        assert frase in jeito
    assert "trocar fonte, cor da marca ou o jeito do carrossel é no chat com o Claude" in \
        t.pagina.locator("#painel-estilo").inner_text()


def test_fundo_do_card_pela_paleta(tela):
    t = tela(cards_de_exemplo(), marca=MARCA)
    _abrir(t, "c2")
    _estilo(t)
    amostras = t.pagina.locator("#estilo-fundo .cor-amostra")
    assert [a.get_attribute("data-cor") for a in amostras.all()] == \
        ["fundo_claro", "fundo_escuro", "texto_claro", "texto_escuro", "acento", "acento2"]
    assert t.pagina.locator("#estilo-fundo .cor-amostra[data-cor=fundo_claro]").get_attribute("aria-pressed") == "true"
    t.pagina.locator("#estilo-fundo .cor-amostra[data-cor=acento2]").click()
    esperar(lambda: _card(t, "c2")["fundo"] == {"tipo": "cor", "cor": "acento2"})
    t.pagina.wait_for_selector("#estilo-fundo .cor-amostra[data-cor=acento2][aria-pressed=true]", timeout=3000)
    # a tela mostra o card com o fundo novo
    t.pagina.wait_for_function(
        "() => getComputedStyle(document.querySelector('#palco-card section.card')).backgroundColor"
        " === 'rgb(51, 85, 255)'", timeout=3000)


def test_fundo_de_foto_pergunta_antes(tela):
    t = tela(cards_de_exemplo(), marca=MARCA)
    _estilo(t)                                    # a capa, com fundo de foto, está aberta
    assert _card(t, "c1")["fundo"]["tipo"] == "foto"
    t.pagina.locator("#estilo-fundo .cor-amostra[data-cor=acento]").click()
    pergunta = t.pagina.locator("#estilo-pergunta")
    pergunta.wait_for(state="visible", timeout=3000)
    assert "trocar a foto do fundo por cor?" in pergunta.inner_text()
    # deixar como está: nada muda
    t.pagina.locator("#estilo-pergunta [data-resposta=nao]").click()
    assert pergunta.is_hidden()
    esperar_salvo(t.pagina)
    assert _card(t, "c1")["fundo"]["tipo"] == "foto"
    # agora sim
    t.pagina.locator("#estilo-fundo .cor-amostra[data-cor=acento]").click()
    t.pagina.locator("#estilo-pergunta [data-resposta=sim]").click()
    esperar(lambda: _card(t, "c1")["fundo"] == {"tipo": "cor", "cor": "acento"})


def _trocar(t, de, para):
    t.pagina.locator("#estilo-de").select_option(de)
    t.pagina.locator("#estilo-para").select_option(para)
    t.pagina.locator("#estilo-trocar").click()


def test_trocar_acento_por_acento2_em_tudo(tela):
    t = tela(_cards_coloridos(), marca=MARCA)
    _estilo(t)
    _trocar(t, "acento", "acento2")
    esperar(lambda: _card(t, "c2")["fundo"]["cor"] == "acento2")
    c1 = _card(t, "c1")
    assert c1["fundo"]["trat"]["cor"] == "acento2"                       # a película do fundo de foto
    assert c1["fundo"]["trat"]["escurecer"] == 0.3
    assert [(tr["cor"], tr["marca_texto"]) for tr in c1["pecas"][0]["trechos"]] == \
        [("acento2", None), ("texto_claro", "acento2")]
    c2 = _card(t, "c2")
    assert [(tr["cor"], tr["marca_texto"]) for tr in c2["pecas"][0]["trechos"]] == \
        [("texto_escuro", None), ("#fb76b2", "#fb76b2")]                 # o hex escrito à mão fica
    forma = _peca(t, "c3", "p1")
    assert forma["cor"] == "acento2" and forma["contorno"] == {"cor": "acento2", "esp": 4}
    tarja = _peca(t, "c3", "p2")
    assert tarja["cor"] == "acento2"
    assert (tarja["texto"]["trechos"][0]["cor"], tarja["texto"]["trechos"][0]["marca_texto"]) == ("acento2", "acento2")
    foto = _peca(t, "c3", "p3")
    assert foto["trat"]["cor"] == "acento2" and foto["trat"]["degrade"] == 0.5
    assert _peca(t, "c3", "p4")["cor"] == "#fb76b2"
    assert _card(t, "c3")["fundo"] == {"tipo": "cor", "cor": "fundo_escuro"}
    assert "trocado em 3 cards" in t.pagina.locator("#estilo-troca-situacao").inner_text()


def test_trocar_cor_pura(tela):
    t = tela(_cards_coloridos(), marca=MARCA)
    projeto = t.pagina.evaluate("() => Tela.principal.estado.atual")
    ops = t.pagina.evaluate("(p) => Tela.estilo.trocarCor(p, 'acento', 'acento2')", projeto)
    assert sorted({o["card"] for o in ops}) == ["c1", "c2", "c3"]
    assert t.pagina.evaluate("(p) => Tela.estilo.trocarCor(p, 'acento', 'acento')", projeto) == []
    assert t.pagina.evaluate("(p) => Tela.estilo.trocarCor(p, 'acento2', 'acento')", projeto) == []
    # o projeto que entrou não muda
    assert t.pagina.evaluate("(p) => { const a = JSON.stringify(p); Tela.estilo.trocarCor(p, 'acento', 'acento2');"
                             " return JSON.stringify(p) === a; }", projeto)


def test_trocar_sem_nada_pra_trocar_avisa(tela):
    t = tela(cards_de_exemplo(), marca=MARCA)
    _estilo(t)
    _trocar(t, "acento2", "acento")
    t.pagina.wait_for_function(
        "() => document.querySelector('#estilo-troca-situacao').textContent.includes('nenhum card usa')",
        timeout=3000)
    assert t.pagina.evaluate("() => Tela.principal.estado.passos.length") == 0


def test_troca_desfaz_num_passo(tela):
    t = tela(_cards_coloridos(), marca=MARCA)
    antes = json.dumps(t.cards(), sort_keys=True)
    _estilo(t)
    _trocar(t, "acento", "acento2")
    esperar(lambda: _card(t, "c2")["fundo"]["cor"] == "acento2")
    esperar_salvo(t.pagina)
    assert t.pagina.evaluate("() => Tela.principal.estado.passos.length") == 1
    t.pagina.locator("#desfazer").click()
    esperar(lambda: json.dumps(t.cards(), sort_keys=True) == antes)


def test_estilo_nao_muda_a_marca(tela):
    from motor import projeto
    t = tela(_cards_coloridos(), marca=MARCA)
    marca_antes = projeto.ler(t.pasta)["marca"]
    _estilo(t)
    _trocar(t, "acento", "acento2")
    esperar(lambda: _card(t, "c2")["fundo"]["cor"] == "acento2")
    t.pagina.locator("#estilo-fundo .cor-amostra[data-cor=fundo_claro]").click()
    t.pagina.locator("#estilo-pergunta [data-resposta=sim]").click()
    esperar(lambda: _card(t, "c1")["fundo"] == {"tipo": "cor", "cor": "fundo_claro"})
    esperar_salvo(t.pagina)
    assert projeto.ler(t.pasta)["marca"] == marca_antes
