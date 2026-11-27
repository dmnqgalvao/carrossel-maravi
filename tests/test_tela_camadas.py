"""A ordem das camadas na tela: avançar, recuar, trazer pra frente e enviar pra trás a peça selecionada
(a ordem da lista `pecas` é a camada: a primeira fica mais ao fundo)."""

import os

import pytest
from PIL import Image

from ajuda_tela import esperar, esperar_salvo

pytestmark = pytest.mark.navegador


def _cards():
    """c1: forma no fundo, foto com o recorte colado logo acima, e um texto por cima de tudo.
    c2: foto, texto atrás da pessoa e o recorte da foto (o recorte separado da foto), mais a assinatura."""
    return [
        {"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
            {"id": "g1", "tipo": "forma", "forma": "ret", "x": 60, "y": 60, "l": 960, "a": 1230, "cor": "acento"},
            {"id": "f1", "tipo": "foto", "arquivo": "fotos/azul.jpg", "x": 108, "y": 108, "l": 600, "a": 700},
            {"id": "r1", "tipo": "recorte", "arquivo": "fotos/azul.jpg", "x": 108, "y": 108, "l": 600, "a": 700},
            {"id": "t1", "tipo": "texto", "x": 108, "y": 950, "l": 864, "tam": 60, "papel": "titulo",
             "trechos": [{"t": "por cima", "voz": "grita", "cor": "texto_escuro"}]}]},
        {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
            {"id": "f1", "tipo": "foto", "arquivo": "fotos/azul.jpg", "x": 108, "y": 108, "l": 600, "a": 700},
            {"id": "t2", "tipo": "texto", "x": 150, "y": 300, "l": 500, "tam": 60, "papel": "titulo",
             "trechos": [{"t": "atrás", "voz": "grita", "cor": "texto_claro"}]},
            {"id": "r1", "tipo": "recorte", "arquivo": "fotos/azul.jpg", "x": 108, "y": 108, "l": 600, "a": 700},
            {"id": "a1", "tipo": "texto", "x": 108, "y": 1200, "l": 864, "tam": 32, "papel": "assinatura",
             "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_escuro"}]}]},
    ]


def _com_recorte(pagina, srv):
    caminho = os.path.join(srv.pasta, "fotos", ".analise", "azul.jpg.recorte.png")
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    im = Image.new("RGBA", (1080, 1350), (0, 0, 0, 0))
    im.paste((250, 250, 250, 255), (300, 300, 780, 1350))
    im.save(caminho)


def _js(t, codigo, arg=None):
    return t.pagina.evaluate(codigo, arg)


def _ordem_no_disco(t, card):
    return [p["id"] for c in t.cards() if c["id"] == card for p in c["pecas"]]


# ---------------------------------------------------------------- a conta (pura)

_ORDEM = "([pecas, id, comando]) => Tela.camadas.ordemNova(pecas, id, comando)"


def _p(id_, tipo="forma", **resto):
    caixa = {"x": 0, "y": 0, "l": 10, "a": 10}
    return dict(caixa, id=id_, tipo=tipo, **resto)


def _foto(id_):
    return _p(id_, "foto", arquivo="fotos/a.jpg")


def _rec(id_):
    return _p(id_, "recorte", arquivo="fotos/a.jpg")


@pytest.mark.parametrize("pecas, id_, comando, esperado", [
    # peça comum: um degrau ou até a ponta
    ([_p("a"), _p("b"), _p("c"), _p("d")], "b", "avancar", ["a", "c", "b", "d"]),
    ([_p("a"), _p("b"), _p("c"), _p("d")], "c", "recuar", ["a", "c", "b", "d"]),
    ([_p("a"), _p("b"), _p("c"), _p("d")], "b", "frente", ["a", "c", "d", "b"]),
    ([_p("a"), _p("b"), _p("c"), _p("d")], "c", "tras", ["c", "a", "b", "d"]),
    # na ponta não dá
    ([_p("a"), _p("b")], "b", "avancar", None),
    ([_p("a"), _p("b")], "b", "frente", None),
    ([_p("a"), _p("b")], "a", "recuar", None),
    ([_p("a"), _p("b")], "a", "tras", None),
    ([_p("a")], "z", "frente", None),
    # foto com o recorte colado logo acima: andam juntos
    ([_p("g"), _foto("f"), _rec("r"), _p("t")], "f", "avancar", ["g", "t", "f", "r"]),
    ([_p("g"), _foto("f"), _rec("r"), _p("t")], "f", "tras", ["f", "r", "g", "t"]),
    ([_p("t"), _p("g"), _foto("f"), _rec("r")], "f", "recuar", ["t", "f", "r", "g"]),
    # texto atrás da pessoa (foto, texto, recorte): o recorte fica onde está enquanto continua acima da foto
    ([_foto("f"), _p("t"), _rec("r")], "f", "avancar", ["t", "f", "r"]),
    ([_foto("f"), _p("t"), _rec("r"), _p("x")], "f", "frente", ["t", "x", "f", "r"]),
    ([_foto("f"), _p("t"), _rec("r")], "f", "tras", None),
    # o recorte da própria foto não é degrau: a foto logo abaixo dele já está no topo
    ([_p("t"), _foto("f"), _p("u"), _rec("r")], "f", "avancar", ["t", "u", "f", "r"]),
    ([_p("t"), _p("u"), _foto("f"), _rec("r")], "f", "frente", None),
    # recorte de outra foto (outro arquivo) é peça como as outras
    ([_foto("f"), _p("r2", "recorte", arquivo="fotos/b.jpg")], "f", "avancar", ["r2", "f"]),
])
def test_ordem_nova(tela, pecas, id_, comando, esperado):
    t = tela(_cards())
    assert _js(t, _ORDEM, [pecas, id_, comando]) == esperado


def test_o_que_da_pra_fazer(tela):
    t = tela(_cards())
    pode = "([pecas, id]) => Tela.camadas.pode(pecas, id)"
    tres = [_p("a"), _p("b"), _p("c")]
    assert _js(t, pode, [tres, "a"]) == {"avancar": True, "recuar": False, "frente": True, "tras": False}
    assert _js(t, pode, [tres, "b"]) == {"avancar": True, "recuar": True, "frente": True, "tras": True}
    assert _js(t, pode, [tres, "c"]) == {"avancar": False, "recuar": True, "frente": False, "tras": True}


def test_operacao_camadas_e_a_inversa(tela):
    t = tela(_cards())
    r = _js(t, """() => {
      const E = Tela.estado, p = Tela.principal.estado.base;
      const op = {op: "camadas", card: "c1", ids: ["t1", "g1", "f1", "r1"]};
      const depois = E.aplicar(p, op);
      const inv = E.inversa(p, op);
      const volta = E.aplicar(depois, inv);
      return {ordem: E.acharCard(depois, "c1").pecas.map(x => x.id), inv,
              volta: E.igual(p, volta), outro: E.igual(E.acharCard(p, "c2"), E.acharCard(depois, "c2"))};
    }""")
    assert r == {"ordem": ["t1", "g1", "f1", "r1"],
                 "inv": {"op": "camadas", "card": "c1", "ids": ["g1", "f1", "r1", "t1"]},
                 "volta": True, "outro": True}


_REBASE = """([deles, pendentes]) => {
  const E = Tela.estado, base = Tela.principal.estado.base;
  const d = E.aplicar(base, deles);
  const r = E.rebase(base, d, pendentes);
  const fim = r.pendentes.reduce(E.aplicar, d);
  return {ordem: E.acharCard(fim, "c1").pecas.map(x => x.id), motivos: r.descartados.map(x => x.motivo),
          x: E.acharPeca(fim, "c1", "g1").x};
}"""


def test_rebase_das_camadas(tela):
    t = tela(_cards())
    minha = {"op": "camadas", "card": "c1", "ids": ["t1", "g1", "f1", "r1"]}
    # o Claude mexeu num campo de uma peça desse card: a ordem da tela vale
    r = _js(t, _REBASE, [{"op": "peca", "card": "c1", "peca": "g1", "campos": {"x": 5}}, [minha]])
    assert r == {"ordem": ["t1", "g1", "f1", "r1"], "motivos": [], "x": 5}
    # o Claude mudou as camadas do mesmo card: fica a dele
    r = _js(t, _REBASE, [{"op": "camadas", "card": "c1", "ids": ["f1", "r1", "g1", "t1"]}, [minha]])
    assert r["ordem"] == ["f1", "r1", "g1", "t1"] and r["motivos"] == ["o Claude mudou as camadas do card"]
    # o Claude tirou uma peça desse card: a ordem da tela não vale mais
    r = _js(t, _REBASE, [{"op": "peca-", "card": "c1", "peca": "t1"}, [minha]])
    assert r["ordem"] == ["g1", "f1", "r1"] and r["motivos"] == ["o Claude mudou as camadas do card"]


def test_rebase_acompanha_a_peca_nova_que_mudou_de_id(tela):
    t = tela(_cards())
    r = _js(t, """() => {
      const E = Tela.estado, base = Tela.principal.estado.base;
      const nova = {id: "p1", tipo: "forma", forma: "ret", x: 0, y: 0, l: 9, a: 9};
      const deles = E.aplicar(base, {op: "peca+", card: "c1", peca: Object.assign({}, nova, {x: 7}), pos: 4});
      const pend = [{op: "peca+", card: "c1", peca: nova, pos: 4},
                    {op: "camadas", card: "c1", ids: ["p1", "g1", "f1", "r1", "t1"]}];
      const r = E.rebase(base, deles, pend);
      return r.descartados.map(x => x.motivo);
    }""")
    # a ordem dele mudou (ganhou uma peça): a da tela é descartada, sem erro com o id renomeado
    assert r == ["o Claude mudou as camadas do card"]


# ---------------------------------------------------------------- na tela, com o servidor

def _abrir(t, card):
    t.pagina.locator("#tira .miniatura[data-id=%s] .miniatura-abrir" % card).click()
    t.pagina.wait_for_function("(c) => Tela.palco.card === c", arg=card, timeout=3000)


def _clicar(t, x, y):
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    t.pagina.mouse.click(r["x"] + x * k, r["y"] + y * k)


def _botao(t, comando):
    return t.pagina.locator("#camadas button[data-camada=%s]" % comando)


def test_barra_so_aparece_com_peca_selecionada(tela):
    t = tela(_cards(), antes=_com_recorte)
    assert t.pagina.locator("#camadas").is_hidden()
    _clicar(t, 200, 1000)      # o título t1
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "t1"
    assert t.pagina.locator("#camadas").is_visible()
    t.pagina.keyboard.press("Escape")
    assert t.pagina.locator("#camadas").is_hidden()
    _clicar(t, 1050, 30)       # fora da forma: o fundo, que não muda de camada
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "fundo"
    assert t.pagina.locator("#camadas").is_hidden()


def test_enviar_a_foto_pra_tras_e_desfazer(tela):
    t = tela(_cards(), antes=_com_recorte)
    _clicar(t, 200, 700)       # a foto (o recorte não recebe clique)
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "f1"
    _botao(t, "tras").click()
    esperar(lambda: _ordem_no_disco(t, "c1") == ["f1", "r1", "g1", "t1"])
    esperar_salvo(t.pagina)
    # o card desenhado segue a ordem nova e a peça continua selecionada
    assert t.pagina.evaluate("() => [...document.querySelectorAll('#palco-card .peca')].map(d => d.dataset.id)") \
        == ["f1", "r1", "g1", "t1"]
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "f1"
    assert _botao(t, "tras").is_disabled() and _botao(t, "recuar").is_disabled()
    assert _botao(t, "frente").is_enabled() and _botao(t, "avancar").is_enabled()
    t.pagina.locator("#desfazer").click()
    esperar(lambda: _ordem_no_disco(t, "c1") == ["g1", "f1", "r1", "t1"])
    esperar_salvo(t.pagina)


def test_trazer_a_foto_pra_frente_leva_o_recorte(tela):
    t = tela(_cards(), antes=_com_recorte)
    _abrir(t, "c2")
    _clicar(t, 200, 700)
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "f1"
    _botao(t, "frente").click()
    esperar(lambda: _ordem_no_disco(t, "c2") == ["t2", "a1", "f1", "r1"])
    esperar_salvo(t.pagina)
    assert _botao(t, "frente").is_disabled() and _botao(t, "avancar").is_disabled()


def test_botoes_desligados_no_topo(tela):
    t = tela(_cards(), antes=_com_recorte)
    _clicar(t, 200, 1000)
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "t1"
    assert _botao(t, "frente").is_disabled() and _botao(t, "avancar").is_disabled()
    assert _botao(t, "tras").is_enabled() and _botao(t, "recuar").is_enabled()
    assert _botao(t, "frente").get_attribute("title").startswith("trazer pra frente")


@pytest.mark.parametrize("mod", ["Meta", "Control"])
def test_atalhos(tela, mod):
    t = tela(_cards(), antes=_com_recorte)
    _clicar(t, 200, 1000)      # t1, no topo
    teclado = t.pagina.keyboard
    teclado.press(mod + "+BracketLeft")              # recua um: fica entre a foto e o recorte (atrás da pessoa)
    esperar(lambda: _ordem_no_disco(t, "c1") == ["g1", "f1", "t1", "r1"])
    esperar_salvo(t.pagina)
    teclado.press(mod + "+Alt+BracketLeft")          # pro fundo
    esperar(lambda: _ordem_no_disco(t, "c1") == ["t1", "g1", "f1", "r1"])
    esperar_salvo(t.pagina)
    teclado.press(mod + "+BracketRight")             # avança um
    esperar(lambda: _ordem_no_disco(t, "c1") == ["g1", "t1", "f1", "r1"])
    esperar_salvo(t.pagina)
    teclado.press(mod + "+Alt+BracketRight")         # pro topo
    esperar(lambda: _ordem_no_disco(t, "c1") == ["g1", "f1", "r1", "t1"])
    esperar_salvo(t.pagina)


def test_atalho_nao_vale_editando_texto(tela):
    t = tela(_cards(), antes=_com_recorte)
    r = t.pagina.locator("#palco-card").bounding_box()
    k = t.pagina.evaluate("() => Tela.palco.escala")
    t.pagina.mouse.dblclick(r["x"] + 200 * k, r["y"] + 1000 * k)
    t.pagina.wait_for_function("() => !!document.querySelector('#palco-card [contenteditable]')", timeout=3000)
    t.pagina.keyboard.press("Meta+Alt+BracketLeft")
    t.pagina.keyboard.press("Meta+BracketLeft")
    t.pagina.wait_for_timeout(600)
    assert _ordem_no_disco(t, "c1") == ["g1", "f1", "r1", "t1"]
    assert t.pagina.evaluate("() => Tela.principal.estado.pendentes.length") == 0


def test_assinatura_muda_de_camada(tela):
    t = tela(_cards(), antes=_com_recorte)
    _abrir(t, "c2")
    # no centro da caixa medida da assinatura: a largura do texto muda com a fonte de cada sistema
    achar = """() => { const c = (CM.caixas(document.getElementById('palco-card')) || []).find(c => c.peca === 'a1');
        return c ? [c.x + c.l / 2, c.y + c.a / 2] : null; }"""
    t.pagina.wait_for_function(achar, timeout=20000)   # o card termina de desenhar (e as fontes carregam) antes de medir
    cx = t.pagina.evaluate(achar)
    _clicar(t, cx[0], cx[1])
    assert t.pagina.evaluate("() => Tela.palco.selecao") == "a1"
    _botao(t, "tras").click()
    esperar(lambda: _ordem_no_disco(t, "c2") == ["a1", "f1", "t2", "r1"])
    esperar_salvo(t.pagina)
