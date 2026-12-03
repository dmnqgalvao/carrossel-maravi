"""Texto na tela: editar no lugar (dois cliques), os trechos guardando o estilo, e o painel texto."""

import json
import os
import subprocess
import sys

import pytest

from ajuda_tela import cards_de_exemplo, esperar, esperar_salvo

pytestmark = pytest.mark.navegador

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")

A = {"voz": "conversa", "cor": "texto_escuro"}
B = {"voz": "conversa", "cor": "acento"}


def _tr(estilo, t):
    return dict(estilo, t=t)


def _com_tarja():
    cards = cards_de_exemplo()
    cards.append({"id": "c4", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "tarja", "x": 108, "y": 500, "l": 0, "cor": "acento",
         "texto": {"tam": 48, "papel": "corpo", "trechos": [{"t": "na tarja", "voz": "conversa",
                                                                "cor": "texto_claro"}]}}]})
    return cards


def _abrir(t, card):
    t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).click()
    t.pagina.wait_for_function("(c) => Tela.palco.card === c", arg=card, timeout=3000)


def _na_tela(t, x, y):
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    return r["x"] + x * k, r["y"] + y * k


def _peca(t, card, peca):
    return next(p for c in t.cards() if c["id"] == card for p in c["pecas"] if p["id"] == peca)


def _editar(t, x, y):
    t.pagina.mouse.dblclick(*_na_tela(t, x, y))
    t.pagina.wait_for_selector('#palco-card .texto[contenteditable="plaintext-only"]', timeout=3000)


def _clicar_fora(t):
    t.pagina.mouse.click(*_na_tela(t, 540, 1000))


def _selecionar_palavra(t, peca, n_trecho, palavra):
    """Seleciona `palavra` dentro do trecho `n_trecho` da peça no card aberto (o texto em edição)."""
    t.pagina.evaluate("""([peca, n, palavra]) => {
      const g = document.querySelectorAll('#palco-card .peca[data-id="' + peca + '"] .trecho .glifos')[n];
      const no = g.firstChild, i = no.data.indexOf(palavra);
      const r = document.createRange();
      r.setStart(no, i); r.setEnd(no, i + palavra.length);
      const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    }""", [peca, n_trecho, palavra])


def _sem_padroes(trechos):
    return [{k: v for k, v in tr.items() if k in ("t", "voz", "cor", "marca_texto", "peso", "sublinhado")
             and v not in (None, False)} for tr in trechos]


# ---------------------------------------------------------------- funções puras

GLIFOS = '<span class="trecho"><span class="glifos">%s</span></span>'


@pytest.mark.parametrize("html, antes, depois", [
    # texto digitado fora dos spans vai pro trecho de antes
    (GLIFOS % "Uma " + "X" + GLIFOS % "frase", [_tr(A, "Uma "), _tr(B, "frase")], [_tr(A, "Uma X"), _tr(B, "frase")]),
    # antes de qualquer trecho, vai pro primeiro
    ("Y" + GLIFOS % "abc", [_tr(A, "abc")], [_tr(A, "Yabc")]),
    # <br> e quebra viram \n; a sombra não é texto
    ('<div class="sombra"></div>' + GLIFOS % "um<br>dois", [_tr(A, "um dois")], [_tr(A, "um\ndois")]),
    (GLIFOS % "um" + "<br>" + GLIFOS % "dois", [_tr(A, "um"), _tr(B, "dois")], [_tr(A, "um\n"), _tr(B, "dois")]),
    # trecho que ficou vazio sai; sobra pelo menos um
    (GLIFOS % "" + GLIFOS % "b", [_tr(A, "a"), _tr(B, "b")], [_tr(B, "b")]),
    (GLIFOS % "" + GLIFOS % "", [_tr(A, "a"), _tr(B, "b")], [_tr(A, "")]),
    # colado com formatação: só o texto entra, nunca HTML
    (GLIFOS % "a<b>negrito</b> <i>x</i>", [_tr(A, "a")], [_tr(A, "anegrito x")]),
    # espaço duro vira espaço
    (GLIFOS % "a&nbsp;b", [_tr(A, "a b")], [_tr(A, "a b")]),
])
def test_ler_trechos_casos(tela, html, antes, depois):
    t = tela(cards_de_exemplo())
    r = t.pagina.evaluate("""([html, antes]) => {
      const b = document.createElement('div'); b.className = 'texto'; b.innerHTML = html;
      return Tela.texto.lerTrechos(b, antes);
    }""", [html, antes])
    assert r == depois
    assert all("<" not in tr["t"] for tr in r)


@pytest.mark.parametrize("trechos, ini, fim, divididos, de, ate", [
    ([_tr(A, "abcdef")], 2, 4, [_tr(A, "ab"), _tr(A, "cd"), _tr(A, "ef")], 1, 2),
    ([_tr(A, "abc"), _tr(B, "def")], 1, 5, [_tr(A, "a"), _tr(A, "bc"), _tr(B, "de"), _tr(B, "f")], 1, 3),
    ([_tr(A, "abc"), _tr(B, "def")], 3, 6, [_tr(A, "abc"), _tr(B, "def")], 1, 2),
    ([_tr(A, "abc")], 0, 3, [_tr(A, "abc")], 0, 1),
])
def test_dividir_e_juntar(tela, trechos, ini, fim, divididos, de, ate):
    t = tela(cards_de_exemplo())
    r = t.pagina.evaluate("([tr, i, f]) => Tela.texto.dividir(tr, i, f)", [trechos, ini, fim])
    assert r == {"trechos": divididos, "de": de, "ate": ate}
    assert t.pagina.evaluate("(tr) => Tela.texto.juntar(tr)", divididos) == trechos
    assert t.pagina.evaluate("(tr) => Tela.texto.juntar(tr)", [_tr(A, "x"), _tr(A, "y"), _tr(B, "z")]) == \
        [_tr(A, "xy"), _tr(B, "z")]


# ---------------------------------------------------------------- editar no lugar

def test_dois_cliques_edita_e_grava(tela):
    t = tela(cards_de_exemplo())
    _editar(t, 300, 200)
    t.pagina.keyboard.press("ControlOrMeta+a")
    t.pagina.keyboard.type("Outro título")
    _clicar_fora(t)
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0]["t"] == "Outro título")
    p = _peca(t, "c1", "p1")
    assert len(p["trechos"]) == 1 and p["trechos"][0]["voz"] == "grita"
    assert p["a"] > 0
    assert t.pagina.locator("#palco-card [contenteditable]").count() == 0
    esperar_salvo(t.pagina)
    r = subprocess.run([sys.executable, CLI, "medir", t.pasta], capture_output=True, encoding="utf-8", env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    medida = next(m for m in json.loads(r.stdout) if (m["card"], m["peca"]) == ("c1", "p1"))
    assert abs(p["a"] - medida["altura"]) <= 1


def test_esc_cancela(tela):
    t = tela(cards_de_exemplo())
    antes = t.cards()
    _editar(t, 300, 200)
    t.pagina.keyboard.type("zzz")
    t.pagina.keyboard.press("Escape")
    t.pagina.wait_for_function("() => !document.querySelector('#palco-card [contenteditable]')", timeout=3000)
    t.pagina.wait_for_timeout(600)
    assert t.cards() == antes
    assert "zzz" not in t.pagina.locator("#palco-card").text_content()


def test_enter_vira_quebra_de_linha(tela):
    t = tela(cards_de_exemplo())
    _editar(t, 300, 200)
    t.pagina.keyboard.press("ControlOrMeta+a")
    t.pagina.keyboard.type("linha um")
    t.pagina.keyboard.press("Enter")
    t.pagina.keyboard.type("linha dois")
    t.pagina.keyboard.press("ControlOrMeta+Enter")
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0]["t"] == "linha um\nlinha dois")


def test_editar_mantem_o_estilo_dos_trechos(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    _editar(t, 200, 320)
    _selecionar_palavra(t, "p1", 1, "destaque")
    t.pagina.keyboard.type("cuidado")
    _clicar_fora(t)
    esperar(lambda: "cuidado" in "".join(tr["t"] for tr in _peca(t, "c2", "p1")["trechos"]))
    assert _sem_padroes(_peca(t, "c2", "p1")["trechos"]) == [_tr(A, "Uma frase "), _tr(B, "com cuidado")]


def test_destaque_na_selecao_divide_o_trecho(tela):
    t = tela(cards_de_exemplo())
    _editar(t, 300, 200)
    _selecionar_palavra(t, "p1", 0, "título")
    t.pagina.locator("#texto-marca .cor-amostra[data-cor=acento]").click()
    esperar(lambda: len(_peca(t, "c1", "p1")["trechos"]) == 3)
    trechos = _peca(t, "c1", "p1")["trechos"]
    assert [tr["t"] for tr in trechos] == ["Um ", "título", "\nde capa"]
    assert [tr["marca_texto"] for tr in trechos] == [None, "acento", None]


def test_tamanho_muda_e_grava_a_altura(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))
    t.pagina.locator("#texto-tam").fill("80")
    t.pagina.locator("#texto-tam").press("Enter")
    esperar(lambda: _peca(t, "c2", "p1")["tam"] == 80)
    esperar_salvo(t.pagina)
    gravada = _peca(t, "c2", "p1")["a"]
    r = subprocess.run([sys.executable, CLI, "medir", t.pasta], capture_output=True, encoding="utf-8", env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    medida = next(m for m in json.loads(r.stdout) if (m["card"], m["peca"]) == ("c2", "p1"))
    assert gravada > 0 and abs(gravada - medida["altura"]) <= 1


def test_cor_so_da_paleta_e_pelo_nome(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))
    cores = [e.get_attribute("data-cor") for e in t.pagina.locator("#texto-cor .cor-amostra").all()]
    assert cores == ["fundo_claro", "fundo_escuro", "texto_claro", "texto_escuro", "acento"]   # sem acento2 na marca
    t.pagina.locator("#texto-cor .cor-amostra[data-cor=fundo_escuro]").click()
    esperar(lambda: all(tr["cor"] == "fundo_escuro" for tr in _peca(t, "c2", "p1")["trechos"]))
    # uma ficha escolhe um trecho só
    t.pagina.locator("#texto-fichas .ficha[data-trecho='1']").click()
    t.pagina.locator("#texto-cor .cor-amostra[data-cor=acento]").click()
    esperar(lambda: [tr["cor"] for tr in _peca(t, "c2", "p1")["trechos"]] == ["fundo_escuro", "acento"])


def test_voz_troca_a_fonte(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))
    assert t.pagina.locator("#texto-voz [data-voz=extra]").count() == 0   # só em tarja, e só se a marca tem
    t.pagina.locator("#texto-voz [data-voz=grita]").click()
    esperar(lambda: all(tr["voz"] == "grita" for tr in _peca(t, "c2", "p1")["trechos"]))
    t.pagina.wait_for_function(
        "() => getComputedStyle(document.querySelector('#palco-card .peca[data-id=p1] .trecho')).fontFamily"
        ".includes('Bricolage')", timeout=3000)


def test_peso_fica_na_faixa_da_fonte(tela):
    t = tela(cards_de_exemplo())
    t.pagina.mouse.click(*_na_tela(t, 300, 200))       # o título da capa, em Bricolage Grotesque (200 a 800)
    pesos = t.pagina.locator("#texto-peso option").evaluate_all("os => os.map(o => +o.value)")
    assert pesos == [200, 300, 400, 500, 600, 700, 800]
    t.pagina.locator("#texto-peso").select_option("300")
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0]["peso"] == 300)
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))       # DM Sans: 100 a 1000
    pesos = t.pagina.locator("#texto-peso option").evaluate_all("os => os.map(o => +o.value)")
    assert pesos[0] == 100 and pesos[-1] == 1000


def test_negrito_nunca_afina_a_letra(tela):
    t = tela(cards_de_exemplo())
    t.pagina.mouse.click(*_na_tela(t, 300, 200))       # o título da capa: grita, peso padrão 800
    t.pagina.locator("#texto-peso").select_option("300")
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0]["peso"] == 300)
    t.pagina.locator("#texto-destaque [data-destaque=negrito]").click()
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0]["peso"] == 800)   # não 700, que é mais fino que o padrão
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))       # conversa, peso padrão 400
    t.pagina.locator("#texto-destaque [data-destaque=negrito]").click()
    esperar(lambda: all(tr["peso"] == 700 for tr in _peca(t, "c2", "p1")["trechos"]))


def test_negrito_nao_passa_do_maior_peso_da_fonte(tela):
    marca = {"fontes": {"grita": {"familia": "Bricolage Grotesque", "peso": 900}}}   # a família vai até 800
    t = tela(cards_de_exemplo(), marca=marca)
    t.pagina.mouse.click(*_na_tela(t, 300, 200))
    t.pagina.locator("#texto-destaque [data-destaque=negrito]").click()
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0].get("peso") == 800)


def test_editar_texto_da_tarja(tela):
    t = tela(_com_tarja())
    _abrir(t, "c4")
    _editar(t, 150, 525)
    assert t.pagina.locator("#texto-voz [data-voz=grita]").count() == 1   # o painel texto vale pra tarja
    t.pagina.keyboard.press("ControlOrMeta+a")
    t.pagina.keyboard.type("outra tarja")
    _clicar_fora(t)
    esperar(lambda: _peca(t, "c4", "p1")["texto"]["trechos"][0]["t"] == "outra tarja")
    p = _peca(t, "c4", "p1")
    assert p["texto"]["tam"] == 48 and p["texto"]["papel"] == "corpo" and p["l"] == 0


def test_editar_e_desfazer_volta_o_texto(tela):
    t = tela(cards_de_exemplo())
    antes = _peca(t, "c1", "p1")
    _editar(t, 300, 200)
    t.pagina.keyboard.press("ControlOrMeta+a")
    t.pagina.keyboard.type("Mudou")
    _clicar_fora(t)
    esperar(lambda: _peca(t, "c1", "p1")["trechos"][0]["t"] == "Mudou")
    esperar_salvo(t.pagina)
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: _peca(t, "c1", "p1")["trechos"] == antes["trechos"])
    assert _peca(t, "c1", "p1").get("a", 0) == antes.get("a", 0)


def _deslizar(t, id_, valor):
    """Move o deslizante como a mão: o valor e um evento input."""
    t.pagina.evaluate("""([id, v]) => {
      const f = document.getElementById(id);
      f.focus(); f.value = v; f.dispatchEvent(new Event('input', {bubbles: true}));
    }""", [id_, valor])


def _medida(t, card, peca):
    r = subprocess.run([sys.executable, CLI, "medir", t.pasta], capture_output=True, encoding="utf-8", env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    return next(m for m in json.loads(r.stdout) if (m["card"], m["peca"]) == (card, peca))


def test_espaco_entre_letras_e_entre_linhas_gravam_remedem_e_desfazem(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    antes = _peca(t, "c2", "p1")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))
    letras = t.pagina.locator("#texto-letras")
    linhas = t.pagina.locator("#texto-entrelinha")
    assert [letras.get_attribute(k) for k in ("min", "max", "step")] == ["-0.05", "0.3", "0.01"]
    assert [linhas.get_attribute(k) for k in ("min", "max", "step")] == ["0.8", "2", "0.05"]
    assert t.pagina.locator("#texto-entrelinha-valor").text_content() == "1,20"
    _deslizar(t, "texto-letras", "0.07")
    assert t.pagina.locator("#texto-letras-valor").text_content() == "0,07"
    # ao vivo no card
    t.pagina.wait_for_function(
        "() => getComputedStyle(document.querySelector('#palco-card .peca[data-id=p1] .texto')).letterSpacing"
        " !== 'normal'", timeout=3000)
    esperar(lambda: _peca(t, "c2", "p1").get("espaco_letras") == 0.07)
    _deslizar(t, "texto-entrelinha", "1.6")
    esperar(lambda: _peca(t, "c2", "p1").get("entrelinha") == 1.6)
    esperar_salvo(t.pagina)
    p = _peca(t, "c2", "p1")
    assert p["tam"] == antes["tam"] and p["trechos"] == antes["trechos"]
    assert p["a"] > antes["a"]
    # cada controle é uma volta do desfazer (Cmd+Z vale com o deslizante ainda em foco)
    assert t.pagina.evaluate("() => document.activeElement.id") == "texto-entrelinha"
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: _peca(t, "c2", "p1")["entrelinha"] == 1.2)
    assert _peca(t, "c2", "p1")["espaco_letras"] == 0.07
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: _peca(t, "c2", "p1")["espaco_letras"] == 0)
    esperar_salvo(t.pagina)
    assert _peca(t, "c2", "p1")["a"] == antes["a"]
    # refaz os dois e a altura gravada é a que o `cm medir` mede (ele grava o projeto: fica pro fim)
    t.pagina.keyboard.press("ControlOrMeta+Shift+z")
    t.pagina.keyboard.press("ControlOrMeta+Shift+z")
    esperar(lambda: (_peca(t, "c2", "p1")["espaco_letras"], _peca(t, "c2", "p1")["entrelinha"]) == (0.07, 1.6))
    esperar_salvo(t.pagina)
    assert abs(_peca(t, "c2", "p1")["a"] - _medida(t, "c2", "p1")["altura"]) <= 1


def test_espacos_valem_pro_texto_da_tarja(tela):
    t = tela(_com_tarja())
    _abrir(t, "c4")
    t.pagina.mouse.click(*_na_tela(t, 150, 525))
    _deslizar(t, "texto-letras", "0.3")
    esperar(lambda: _peca(t, "c4", "p1")["texto"].get("espaco_letras") == 0.3)
    _deslizar(t, "texto-entrelinha", "0.8")
    esperar(lambda: _peca(t, "c4", "p1")["texto"].get("entrelinha") == 0.8)
    p = _peca(t, "c4", "p1")
    assert "espaco_letras" not in p and "entrelinha" not in p
    assert p["texto"]["tam"] == 48 and p["texto"]["trechos"][0]["t"] == "na tarja" and p["l"] == 0


def test_espaco_fora_da_faixa_fica_no_limite(tela):
    t = tela(cards_de_exemplo())
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))
    _deslizar(t, "texto-letras", "0.9")        # o navegador já prende o range; o painel prende de novo
    esperar(lambda: _peca(t, "c2", "p1").get("espaco_letras") == 0.3)
    assert t.pagina.locator("#texto-letras-valor").text_content() == "0,30"


def test_curva_no_painel_desenha_o_arco_e_edita_reto(tela):
    t = tela(_com_tarja())
    _abrir(t, "c2")
    t.pagina.mouse.click(*_na_tela(t, 200, 320))
    curva = t.pagina.locator("#texto-curva")
    assert [curva.get_attribute(k) for k in ("min", "max", "step")] == ["-180", "180", "1"]
    assert t.pagina.locator("#texto-curva-valor").text_content() == "0°"
    _deslizar(t, "texto-curva", "-60")
    assert t.pagina.locator("#texto-curva-valor").text_content() == "−60°"
    esperar(lambda: _peca(t, "c2", "p1").get("curva") == -60)
    t.pagina.wait_for_selector("#palco-card .peca[data-id=p1] svg.curva text", state="attached", timeout=3000)
    esperar_salvo(t.pagina)
    p = _peca(t, "c2", "p1")
    assert abs(p["a"] - _medida(t, "c2", "p1")["altura"]) <= 1
    # dois cliques: escreve no bloco reto, que aparece no lugar do arco
    caixa = t.pagina.locator("#palco-card .peca[data-id=p1]").bounding_box()
    t.pagina.mouse.dblclick(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
    t.pagina.wait_for_selector('#palco-card .peca-curva.editando .texto[contenteditable="plaintext-only"]', timeout=3000)
    # editando, o arco não aparece: escondido ou já fora (um redesenho no meio pode tirar o svg; no Linux do CI tirou)
    t.pagina.wait_for_function("() => { const s = document.querySelector('#palco-card .peca-curva.editando svg.curva');"
                               " return !s || getComputedStyle(s).visibility === 'hidden'; }", timeout=3000)
    t.pagina.keyboard.press("Escape")
    t.pagina.wait_for_selector("#palco-card .peca-curva.editando", state="detached", timeout=3000)
    # a tarja não tem curva
    _abrir(t, "c4")
    t.pagina.mouse.click(*_na_tela(t, 150, 525))
    t.pagina.wait_for_selector("#texto-letras", timeout=3000)
    assert t.pagina.locator("#texto-curva").count() == 0


def test_girar_curva_pela_alca_bate_com_o_desenho(tela):
    import math
    cards = [{"id": "c1", "papel": "capa", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "texto", "x": 340, "y": 10, "l": 400, "tam": 70, "papel": "titulo", "curva": 150,
         "alinhamento": "centro", "trechos": [{"t": "EM CURVA E MAIS", "voz": "grita", "cor": "texto_escuro"}]}]}]
    t = tela(cards)
    _abrir(t, "c1")
    t.pagina.evaluate("() => Tela.palco.selecionar('p1')")
    girar = t.pagina.locator("#palco-camada .alca-girar")
    assert "alca-girar-baixo" in girar.get_attribute("class"), "colada no topo, a alça fica embaixo"
    peca = t.pagina.locator("#palco-card .peca[data-id=p1]")
    d0 = peca.bounding_box()
    cx, cy = d0["x"] + d0["width"] / 2, d0["y"] + d0["height"] / 2
    sel = t.pagina.locator("#palco-camada .selecao").bounding_box()
    assert abs(sel["x"] + sel["width"] / 2 - cx) <= 2 and abs(sel["y"] + sel["height"] / 2 - cy) <= 2
    g = girar.bounding_box()
    gx, gy = g["x"] + g["width"] / 2, g["y"] + g["height"] / 2
    raio = math.hypot(gx - cx, gy - cy)
    a0 = math.atan2(gy - cy, gx - cx)
    t.pagina.mouse.move(gx, gy)
    t.pagina.mouse.down()
    for i in range(1, 9):
        a = a0 + math.radians(90 * i / 8.0)
        t.pagina.mouse.move(cx + raio * math.cos(a), cy + raio * math.sin(a))
    t.pagina.mouse.up()
    esperar(lambda: abs((_peca(t, "c1", "p1").get("rot") or 0) - 90) <= 2)
    esperar_salvo(t.pagina)
    t.pagina.wait_for_function("() => (document.querySelector('#palco-card .peca[data-id=p1]').style.transform || '')"
                               ".indexOf('rotate') >= 0", timeout=5000)
    d1 = peca.bounding_box()
    assert abs(d1["x"] + d1["width"] / 2 - cx) <= 2 and abs(d1["y"] + d1["height"] / 2 - cy) <= 2
    assert abs(d1["width"] - d0["height"]) <= 3 and abs(d1["height"] - d0["width"]) <= 3
