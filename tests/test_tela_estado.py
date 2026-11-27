"""O estado da tela (Tela.estado, funções puras) e a gravação de ponta a ponta: fila, desfazer e conflito
com o Claude mexendo no mesmo projeto ao mesmo tempo."""

import pytest

from ajuda_tela import cards_de_exemplo, esperar, esperar_salvo
from motor import projeto

pytestmark = pytest.mark.navegador


def _js(t, codigo, arg=None):
    return t.pagina.evaluate(codigo, arg)


def _projeto(t):
    return _js(t, "() => Tela.principal.estado.base")


OPS = {
    "peca": {"op": "peca", "card": "c2", "peca": "p1", "campos": {"x": 300, "rot": 5, "novo_campo": 1}},
    "card": {"op": "card", "card": "c1", "campos": {"fundo": {"tipo": "cor", "cor": "#00ff00"}, "papel": "meio"}},
    "ordem": {"op": "ordem", "ids": ["c3", "c1", "c2"]},
    "card+": {"op": "card+", "card": {"id": "c9", "papel": "meio", "tipo": "", "pecas": [],
                                     "fundo": {"tipo": "cor", "cor": "fundo_claro"}}, "pos": 1},
    "card-": {"op": "card-", "card": "c2"},
    "peca+": {"op": "peca+", "card": "c3", "peca": {"id": "p9", "tipo": "forma", "forma": "elipse", "x": 1, "y": 2,
                                                    "l": 3, "a": 4}, "pos": 0},
    "peca-": {"op": "peca-", "card": "c3", "peca": "p1"},
    "lote": {"op": "lote", "ops": [{"op": "card-", "card": "c1"},
                                   {"op": "peca", "card": "c3", "peca": "p2", "campos": {"y": 9}},
                                   {"op": "ordem", "ids": ["c3", "c2"]}]},
}


@pytest.mark.parametrize("tipo", sorted(OPS))
def test_aplicar_e_inversa_voltam_ao_mesmo(tela, tipo):
    t = tela(cards_de_exemplo())
    r = _js(t, """(op) => {
      const E = Tela.estado, p = Tela.principal.estado.base;
      const antes = JSON.stringify(p);
      const depois = E.aplicar(p, op);
      const volta = E.aplicar(depois, E.inversa(p, op));
      return {mudou: !E.igual(p, depois), volta: E.igual(p, volta), original: JSON.stringify(p) === antes};
    }""", OPS[tipo])
    assert r == {"mudou": True, "volta": True, "original": True}


def test_juntar_gestos_da_mesma_chave(tela):
    t = tela(cards_de_exemplo())
    r = _js(t, """() => {
      const E = Tela.estado, S = E.criar(Tela.principal.estado.base, "v");
      let agora = 1000;
      S.agora = () => agora;
      const x = (v) => ({op: "peca", card: "c2", peca: "p1", campos: {x: v}});
      E.fazer(S, x(200), "arrastar c2 p1");
      agora += 500; E.fazer(S, x(250), "arrastar c2 p1");
      agora += 500; E.fazer(S, x(300), "arrastar c2 p1");
      const juntos = S.passos.length;
      agora += 2000; E.fazer(S, x(400), "arrastar c2 p1");       // passou de 1,5 s: passo novo
      agora += 100; E.fazer(S, x(500), "outra chave");
      const separados = S.passos.length;
      E.desfazer(S);
      const depoisDe1 = E.acharPeca(S.atual, "c2", "p1").x;
      E.desfazer(S);
      const depoisDe2 = E.acharPeca(S.atual, "c2", "p1").x;
      E.desfazer(S);
      const depoisDe3 = E.acharPeca(S.atual, "c2", "p1").x;
      const nada = E.desfazer(S);
      E.refazer(S);
      return {juntos, separados, depoisDe1, depoisDe2, depoisDe3, nada,
              refeito: E.acharPeca(S.atual, "c2", "p1").x, fila: S.pendentes.length};
    }""")
    assert r == {"juntos": 1, "separados": 3, "depoisDe1": 400, "depoisDe2": 300, "depoisDe3": 108,
                 "nada": False, "refeito": 300, "fila": 9}


_REBASE = """([mudancaDeles, pendentes]) => {
  const E = Tela.estado, base = Tela.principal.estado.base;
  const deles = E.aplicar(base, mudancaDeles);
  const r = E.rebase(base, deles, pendentes);
  const fim = r.pendentes.reduce(E.aplicar, deles);
  return {pendentes: r.pendentes, descartados: r.descartados, fim};
}"""


def _rebase(t, deles, pendentes):
    return _js(t, _REBASE, [deles, pendentes])


def _peca(projeto_, card, peca):
    c = [c for c in projeto_["cards"] if c["id"] == card][0]
    return [p for p in c["pecas"] if p["id"] == peca][0]


def test_rebase_campo_diferente_fica_com_os_dois(tela):
    t = tela(cards_de_exemplo())
    r = _rebase(t, {"op": "peca", "card": "c2", "peca": "p1", "campos": {"y": 500}},
                [{"op": "peca", "card": "c2", "peca": "p1", "campos": {"x": 300}}])
    p = _peca(r["fim"], "c2", "p1")
    assert (p["x"], p["y"]) == (300, 500) and r["descartados"] == []


def test_rebase_mesmo_campo_fica_o_do_claude(tela):
    t = tela(cards_de_exemplo())
    r = _rebase(t, {"op": "peca", "card": "c2", "peca": "p1", "campos": {"x": 700}},
                [{"op": "peca", "card": "c2", "peca": "p1", "campos": {"x": 300, "rot": 4}}])
    p = _peca(r["fim"], "c2", "p1")
    assert (p["x"], p["rot"]) == (700, 4)
    assert r["descartados"] == [{"op": {"op": "peca", "card": "c2", "peca": "p1", "campos": {"x": 300}},
                                 "motivo": "o Claude mudou o mesmo campo"}]


def test_rebase_peca_que_sumiu_descarta(tela):
    t = tela(cards_de_exemplo())
    r = _rebase(t, {"op": "peca-", "card": "c3", "peca": "p1"},
                [{"op": "peca", "card": "c3", "peca": "p1", "campos": {"x": 1}},
                 {"op": "peca", "card": "c3", "peca": "p2", "campos": {"x": 2}}])
    assert [d["motivo"] for d in r["descartados"]] == ["a peça sumiu"]
    assert _peca(r["fim"], "c3", "p2")["x"] == 2


def test_rebase_ordem_mudada_por_fora_descarta(tela):
    t = tela(cards_de_exemplo())
    r = _rebase(t, {"op": "ordem", "ids": ["c2", "c1", "c3"]}, [{"op": "ordem", "ids": ["c3", "c1", "c2"]}])
    assert [c["id"] for c in r["fim"]["cards"]] == ["c2", "c1", "c3"]
    assert [d["motivo"] for d in r["descartados"]] == ["o Claude mudou a ordem dos cards"]
    # mudança de fora que não mexe na ordem: a ordem da tela vale
    r = _rebase(t, {"op": "peca", "card": "c2", "peca": "p1", "campos": {"y": 1}},
                [{"op": "ordem", "ids": ["c3", "c1", "c2"]}])
    assert [c["id"] for c in r["fim"]["cards"]] == ["c3", "c1", "c2"] and r["descartados"] == []


def test_rebase_card_novo_com_id_usado_ganha_outro(tela):
    t = tela(cards_de_exemplo())
    meu = {"id": "c4", "papel": "meio", "tipo": "", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
           "pecas": [{"id": "p1", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10}]}
    dele = dict(meu, papel="fecho", pecas=[])
    r = _rebase(t, {"op": "card+", "card": dele, "pos": 3},
                [{"op": "card+", "card": meu, "pos": 1},
                 {"op": "peca", "card": "c4", "peca": "p1", "campos": {"x": 50}}])
    assert [c["id"] for c in r["fim"]["cards"]] == ["c1", "c5", "c2", "c3", "c4"]
    assert _peca(r["fim"], "c5", "p1")["x"] == 50
    assert [c for c in r["fim"]["cards"] if c["id"] == "c4"][0]["pecas"] == []
    assert r["descartados"] == []


def test_rebase_apagar_card_que_o_claude_mudou_descarta(tela):
    t = tela(cards_de_exemplo())
    r = _rebase(t, {"op": "card", "card": "c2", "campos": {"tipo": "lista"}}, [{"op": "card-", "card": "c2"}])
    assert "c2" in [c["id"] for c in r["fim"]["cards"]]
    assert [d["motivo"] for d in r["descartados"]] == ["o Claude mudou o card"]


def test_novo_id_como_o_do_python(tela):
    t = tela(cards_de_exemplo())
    assert _js(t, "() => [Tela.estado.novoId(['c1','c3'], 'c'), Tela.estado.novoId([{id:'p1'}], 'p'),"
                  " Tela.estado.novoId([], 'c')]") == ["c2", "p2", "c1"]


# ---------------------------------------------------------------- de ponta a ponta, com o servidor

def _mudou(t, op, chave=None):
    _js(t, "([op, chave]) => Tela.principal.mudou(op, chave)", [op, chave])


def _x(card="c2", peca="p1", **campos):
    return {"op": "peca", "card": card, "peca": peca, "campos": campos}


def _no_disco(t, card="c2", peca="p1"):
    return _peca({"cards": t.cards()}, card, peca)


def test_mudanca_da_tela_vai_pro_arquivo(tela):
    t = tela(cards_de_exemplo())
    _mudou(t, _x(x=300))
    assert t.pagina.evaluate("document.documentElement.dataset.salvo") == "0"
    esperar_salvo(t.pagina)
    assert _no_disco(t)["x"] == 300
    assert t.pagina.evaluate("document.documentElement.dataset.versao") == projeto.versao(t.pasta)
    assert t.pagina.locator("#indicador").text_content() == "● salvo"


def test_desfazer_e_refazer_gravam(tela):
    t = tela(cards_de_exemplo())
    _mudou(t, _x(x=300))
    esperar_salvo(t.pagina)
    t.pagina.locator("#desfazer").click()
    esperar(lambda: _no_disco(t)["x"] == 108)
    esperar_salvo(t.pagina)
    t.pagina.keyboard.press("Control+Shift+z")
    esperar(lambda: _no_disco(t)["x"] == 300)
    t.pagina.keyboard.press("ControlOrMeta+z")
    esperar(lambda: _no_disco(t)["x"] == 108)
    esperar_salvo(t.pagina)
    assert t.pagina.locator("#refazer").is_enabled() and t.pagina.locator("#desfazer").is_disabled()


def test_conflito_de_verdade(tela):
    t = tela(cards_de_exemplo())
    _js(t, "() => Tela.principal.segurar(true)")
    _mudou(t, _x(x=300))
    projeto.mudar_peca(t.pasta, "c2", "p1", {"y": 500})   # o Claude, ao mesmo tempo
    t.pagina.wait_for_timeout(1300)                       # a vigia viu, mas há o que gravar: não relê
    assert _js(t, "() => Tela.estado.acharPeca(Tela.principal.estado.atual, 'c2', 'p1').x") == 300
    _js(t, "() => Tela.principal.segurar(false)")
    esperar(lambda: (_no_disco(t)["x"], _no_disco(t)["y"]) == (300, 500))
    esperar_salvo(t.pagina)
    assert t.pagina.evaluate("document.documentElement.dataset.versao") == projeto.versao(t.pasta)
    assert "ao mesmo tempo" not in (t.pagina.locator("#aviso").text_content() or "")


def test_conflito_no_mesmo_campo_avisa(tela):
    t = tela(cards_de_exemplo())
    _js(t, "() => Tela.principal.segurar(true)")
    _mudou(t, _x(card="c1", x=300))
    projeto.mudar_peca(t.pasta, "c1", "p1", {"x": 700})
    _js(t, "() => Tela.principal.segurar(false)")
    t.pagina.wait_for_function("() => document.getElementById('aviso').textContent.includes('ao mesmo tempo')",
                               timeout=5000)
    assert t.pagina.locator("#aviso").text_content() == \
        "o Claude mudou o título da capa ao mesmo tempo; ficou o dele"
    esperar_salvo(t.pagina)
    assert _no_disco(t, "c1")["x"] == 700
    assert _js(t, "() => Tela.estado.acharPeca(Tela.principal.estado.atual, 'c1', 'p1').x") == 700
    assert _js(t, "() => Tela.principal.estado.passos.length") == 0   # o histórico zera


# ---------------------------------------------------------------- segredo ao recarregar, e quando não tentar de novo

def _x_do_c2(t):
    return t.cards()[1]["pecas"][0]["x"]


def _mover(t, x):
    _js(t, "(x) => Tela.principal.mudou({op: 'peca', card: 'c2', peca: 'p1', campos: {x: x}})", x)


def test_grava_recarrega_e_grava_de_novo(tela):
    t = tela(cards_de_exemplo())
    _mover(t, 201)
    esperar(lambda: _x_do_c2(t) == 201)
    t.pagina.reload()       # o endereço já não tem #s=: o segredo vem da sessão da aba
    t.pagina.wait_for_function("() => document.documentElement.dataset.pronto === '1'", timeout=15000)
    assert "#s=" not in t.pagina.url
    _mover(t, 202)
    esperar(lambda: _x_do_c2(t) == 202)
    esperar_salvo(t.pagina)


def test_segredo_recusado_para_de_tentar_e_pede_o_link(tela):
    t = tela(cards_de_exemplo())
    t.pagina.evaluate("() => sessionStorage.setItem('carrossel-maravi:segredo', 'errado')")
    t.pagina.goto(t.srv.url)
    t.pagina.wait_for_function("() => document.documentElement.dataset.pronto === '1'", timeout=15000)
    puts = []
    t.pagina.on("request", lambda r: puts.append(r.url) if r.method == "PUT" else None)
    _mover(t, 203)
    t.pagina.wait_for_function("() => document.getElementById('indicador').textContent.includes('reabra a tela')",
                               timeout=5000)
    t.pagina.wait_for_timeout(3500)
    assert len(puts) == 1 and _x_do_c2(t) == 108


def test_erro_da_propria_tela_nao_vira_falta_de_conexao(tela):
    t = tela(cards_de_exemplo())
    _js(t, "() => { Tela.estado.igual = () => { throw new Error('quebrou aqui'); }; }")
    _mover(t, 204)
    esperar(lambda: _x_do_c2(t) == 204)
    t.pagina.wait_for_function("() => document.getElementById('aviso').textContent.includes('quebrou aqui')",
                               timeout=5000)
    assert "perdeu a conexão" not in t.pagina.locator("#aviso").text_content()
    assert "perdeu a conexão" not in t.pagina.locator("#indicador").text_content()
