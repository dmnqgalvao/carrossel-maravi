"""O card.js servindo a tela: estado por alvo, medidas em px do card com o card escalado e as caixas das peças.

Tudo roda na página da tela (Task 1), que já tem o card.js, as fontes da marca e as fotos do projeto."""

import os

import pytest
from PIL import Image

from ajuda_tela import cards_de_exemplo

pytestmark = pytest.mark.navegador

# desenha `projeto` (só a marca e os cards) num alvo novo, com `escala` por CSS, e devolve o id do alvo
_DESENHAR = """async ([cards, id, escala]) => {
  const alvo = document.createElement('div');
  alvo.id = id;
  alvo.style.cssText = 'position:absolute;left:0;top:0;width:1080px;transform-origin:0 0;transform:scale(' + escala + ')';
  document.body.appendChild(alvo);
  const S = Tela.principal.estado;
  await CM.desenhar({marca: S.projeto.marca, cards: cards}, {base: location.origin + '/p/', cssFontes: S.cssFontes, alvo});
  return id;
}"""


def _desenhar(pagina, cards, id, escala=1):
    return pagina.evaluate(_DESENHAR, [cards, id, escala])


def _medidas(pagina, id=None):
    if id is None:
        return pagina.evaluate("() => CM.medidas()")
    return pagina.evaluate("(id) => CM.medidas(document.getElementById(id))", id)


def _caixas(pagina, id):
    return {c["peca"]: c for c in pagina.evaluate("(id) => CM.caixas(document.getElementById(id))", id)}


def _texto(id, t, x=108, y=200, l=600, tam=64, **kw):
    p = {"id": id, "tipo": "texto", "x": x, "y": y, "l": l, "tam": tam, "papel": "corpo",
         "trechos": [{"t": t, "voz": "conversa"}]}
    p.update(kw)
    return p


def _recorte_png(pagina, srv):
    """O PNG do recorte de fotos/azul.jpg: uma silhueta opaca no meio, o resto transparente."""
    pasta = os.path.join(srv.pasta, "fotos", ".analise")
    os.makedirs(pasta, exist_ok=True)
    im = Image.new("RGBA", (1080, 1350), (0, 0, 0, 0))
    im.paste((255, 255, 255, 255), (300, 300, 780, 1350))
    im.save(os.path.join(pasta, "azul.jpg.recorte.png"))


TODOS = [{"id": "t1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
    _texto("tx", "Um texto\nem duas linhas", x=100, y=120, l=500),
    {"id": "ft", "tipo": "foto", "arquivo": "fotos/azul.jpg", "x": 600, "y": 100, "l": 380, "a": 480},
    {"id": "fm", "tipo": "forma", "forma": "ret", "x": 100, "y": 700, "l": 300, "a": 150, "cor": "acento"},
    {"id": "tj", "tipo": "tarja", "x": 540, "y": 1000, "l": 0, "ancora": "centro", "cor": "acento",
     "texto": {"tam": 40, "papel": "detalhe", "trechos": [{"t": "uma tarja", "voz": "conversa"}]}},
    {"id": "ds", "tipo": "desenho", "x": 700, "y": 700, "l": 200, "a": 100,
     "svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 1"><rect width="2" height="1"/></svg>'},
    {"id": "rc", "tipo": "recorte", "arquivo": "fotos/azul.jpg", "x": 600, "y": 100, "l": 380, "a": 480},
]}]


def test_dois_alvos_nao_se_misturam(tela):
    p = tela(cards_de_exemplo()).pagina
    _desenhar(p, [{"id": "a1", "papel": "meio", "pecas": [_texto("pa", "projeto A")]}], "alvo1")
    _desenhar(p, [{"id": "b1", "papel": "meio", "pecas": [_texto("pb", "projeto B"), _texto("pc", "e mais")]}],
              "alvo2")
    assert [(m["card"], m["peca"]) for m in _medidas(p, "alvo1")] == [("a1", "pa")]
    assert [(m["card"], m["peca"]) for m in _medidas(p, "alvo2")] == [("b1", "pb"), ("b1", "pc")]
    assert [c["card"] for c in p.evaluate("() => CM.caixas(document.getElementById('alvo1'))")] == ["a1"]


def test_medidas_iguais_com_o_card_escalado(tela):
    p = tela(cards_de_exemplo()).pagina
    card = {"id": "m1", "papel": "meio", "pecas": [
        _texto("t1", "Um texto comprido que\nquebra em linhas", l=700, tam=72),
        _texto("t2", "girado", x=300, y=700, l=400, rot=12),
        {"id": "t3", "tipo": "tarja", "x": 980, "y": 1000, "l": 0, "ancora": "dir", "cor": "acento",
         "texto": {"tam": 44, "papel": "detalhe", "trechos": [{"t": "tarja à direita", "voz": "conversa"}]}}]}
    _desenhar(p, [card], "inteiro", 1)
    _desenhar(p, [card], "pequeno", 0.4)
    inteiro, pequeno = _medidas(p, "inteiro"), _medidas(p, "pequeno")
    assert len(inteiro) == len(pequeno) == 3
    for a, b in zip(inteiro, pequeno):
        for k in ("x", "y", "l", "a", "largura", "altura"):
            assert b[k] == pytest.approx(a[k], abs=0.5), (a["peca"], k)
        assert (b["linhas"], b["estoura"]) == (a["linhas"], a["estoura"])
    caixas_i, caixas_p = _caixas(p, "inteiro"), _caixas(p, "pequeno")
    for peca in caixas_i:
        for k in ("x", "y", "l", "a"):
            assert caixas_p[peca][k] == pytest.approx(caixas_i[peca][k], abs=0.5), (peca, k)


def test_caixas_de_todos_os_tipos(tela):
    p = tela(cards_de_exemplo(), antes=_recorte_png).pagina
    _desenhar(p, TODOS, "todos")
    c = _caixas(p, "todos")
    assert list(c) == ["tx", "ft", "fm", "tj", "ds", "rc"]          # o fundo não entra
    assert {k: c[k]["tipo"] for k in c} == {"tx": "texto", "ft": "foto", "fm": "forma", "tj": "tarja",
                                            "ds": "desenho", "rc": "recorte"}
    (m_tx,) = [m for m in _medidas(p, "todos") if m["peca"] == "tx"]
    assert (c["tx"]["x"], c["tx"]["y"], c["tx"]["l"]) == (100, 120, 500)
    assert c["tx"]["a"] == pytest.approx(m_tx["altura"], abs=0.01) and m_tx["linhas"] == 2
    for peca, (x, y, l, a) in {"ft": (600, 100, 380, 480), "fm": (100, 700, 300, 150), "ds": (700, 700, 200, 100),
                               "rc": (600, 100, 380, 480)}.items():
        assert (c[peca]["x"], c[peca]["y"], c[peca]["l"], c[peca]["a"]) == (x, y, l, a), peca
    (m_tj,) = [m for m in _medidas(p, "todos") if m["peca"] == "tj"]
    tj = c["tj"]
    assert tj["l"] == pytest.approx(m_tj["largura"], abs=0.01) and tj["a"] == pytest.approx(m_tj["altura"], abs=0.01)
    assert tj["x"] == pytest.approx(540 - tj["l"] / 2, abs=0.5) and tj["y"] == pytest.approx(1000, abs=0.5)
    for peca in c:   # sem rotação, a caixa reta é a própria peça
        assert c[peca]["rot"] == 0
        assert c[peca]["caixa"] == pytest.approx({k: c[peca][k] for k in ("x", "y", "l", "a")}, abs=0.01)


def test_caixa_girada_contem_a_peca(tela):
    p = tela(cards_de_exemplo()).pagina
    card = {"id": "g1", "papel": "meio", "pecas": [
        {"id": "f1", "tipo": "forma", "forma": "ret", "x": 400, "y": 500, "l": 200, "a": 100, "cor": "acento",
         "rot": 90},
        {"id": "f2", "tipo": "forma", "forma": "ret", "x": 100, "y": 100, "l": 200, "a": 100, "cor": "acento",
         "rot": 45}]}
    _desenhar(p, [card], "girado", 0.5)
    c = _caixas(p, "girado")
    f1 = c["f1"]
    assert (f1["x"], f1["y"], f1["l"], f1["a"], f1["rot"]) == (400, 500, 200, 100, 90)
    assert f1["caixa"]["l"] == pytest.approx(100, abs=0.01) and f1["caixa"]["a"] == pytest.approx(200, abs=0.01)
    assert f1["caixa"]["x"] == pytest.approx(450, abs=0.01) and f1["caixa"]["y"] == pytest.approx(450, abs=0.01)
    lado = 300 / 2 ** 0.5   # (200 + 100) · cos 45°
    assert c["f2"]["caixa"]["l"] == pytest.approx(lado, abs=0.01) and c["f2"]["caixa"]["a"] == pytest.approx(lado, abs=0.01)
    # a caixa reta bate com o que o navegador desenhou
    tela_px = p.evaluate("""() => {
      const sec = document.querySelector('#girado section.card'), r0 = sec.getBoundingClientRect();
      const r = sec.querySelector('.peca[data-id=f1]').getBoundingClientRect(), k = r0.width / 1080;
      return {x: (r.left - r0.left) / k, y: (r.top - r0.top) / k, l: r.width / k, a: r.height / k};
    }""")
    assert tela_px == pytest.approx(f1["caixa"], abs=0.5)


def test_medidas_sem_alvo_como_antes(tela):
    p = tela(cards_de_exemplo()).pagina
    card = {"id": "s1", "papel": "meio", "pecas": [_texto("t1", "sem alvo"), _texto("t2", "girado", y=600, rot=-8)]}
    _desenhar(p, [card], "ultimo")
    assert _medidas(p) == _medidas(p, "ultimo")
    assert p.evaluate("() => CM.caixas()") == p.evaluate("() => CM.caixas(document.getElementById('ultimo'))")


def test_medida_na_tela_igual_a_do_cm_medir(tela):
    """A letra do card não herda nada da tela (fonte, tamanho, entrelinha): a altura medida no card aberto é a
    mesma que o `cm medir` grava, que mede no render.html."""
    import json
    import subprocess
    import sys
    cards = [{"id": "m1", "papel": "meio", "pecas": [
        _texto("t1", "Onde a sua\nplanta mora\nhoje?", tam=88, l=500, entrelinha=1),
        _texto("t2", "corpo com entrelinha\nmais solta", y=700, tam=40, entrelinha=1.5)]}]
    t = tela(cards)
    na_tela = t.pagina.evaluate("() => CM.medidas(document.getElementById('palco-card'))")
    cli = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")
    r = subprocess.run([sys.executable, cli, "medir", t.pasta], capture_output=True, encoding="utf-8", env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    for a, b in zip(na_tela, json.loads(r.stdout)):
        for k in ("x", "y", "l", "a", "largura", "altura"):
            assert a[k] == pytest.approx(b[k], abs=0.5), (a["peca"], k)


def test_medidas_de_card_escondido_sem_texto_nao_reclamam(tela):
    """Card sem texto nem tarja não precisa estar à vista pra medir: não há o que medir nele."""
    p = tela(cards_de_exemplo()).pagina
    forma = {"id": "f", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10, "cor": "acento"}
    _desenhar(p, [{"id": "e1", "papel": "meio", "pecas": [forma]}], "escondido")
    p.evaluate("() => { document.getElementById('escondido').style.display = 'none'; }")
    assert _medidas(p, "escondido") == []
    assert [c["peca"] for c in _caixas(p, "escondido").values()] == ["f"]
    _desenhar(p, [{"id": "e2", "papel": "meio", "pecas": [_texto("t", "texto")]}], "escondido2")
    p.evaluate("() => { document.getElementById('escondido2').style.display = 'none'; }")
    with pytest.raises(Exception, match="não está à vista"):
        _medidas(p, "escondido2")


def test_card_que_saiu_do_alvo_da_erro_claro(tela):
    p = tela(cards_de_exemplo()).pagina
    _desenhar(p, [{"id": "s1", "papel": "meio", "pecas": [_texto("t", "texto")]}], "sumiu")
    p.evaluate("() => document.querySelector('#sumiu section.card').remove()")
    with pytest.raises(Exception, match="não está desenhado aqui"):
        _medidas(p, "sumiu")


def test_tela_sem_a_fonte_de_titulo_dela_ainda_desenha_o_card(tela):
    """A fonte da moldura da tela não é fonte da marca: faltar nela não para o desenho do card (o `tela` do
    conftest abre sempre sem a Alte Haas Grotesk, a fonte de título da tela)."""
    p = tela(cards_de_exemplo()).pagina
    p.evaluate("() => document.fonts.load('700 20px \"Tela Titulo\"').catch(() => null)")
    p.wait_for_function("() => [...document.fonts].some(f => f.family.replace(/\"/g, '') === 'Tela Titulo'"
                        " && f.status === 'error')", timeout=10000)
    _desenhar(p, [{"id": "a1", "papel": "meio", "pecas": [_texto("pa", "sem a fonte da tela")]}], "alvo1")
    assert [(m["card"], m["peca"]) for m in _medidas(p, "alvo1")] == [("a1", "pa")]


def test_fonte_da_marca_que_nao_carrega_ainda_da_erro(tela):
    p = tela(cards_de_exemplo()).pagina
    p.evaluate("""() => { const f = new FontFace('Marca Quebrada', 'url(/app/nao-existe.ttf)');
                          document.fonts.add(f); return f.load().catch(() => null); }""")
    card = {"id": "q1", "papel": "meio", "pecas": [_texto("pq", "quebrada", trechos=[{"t": "quebrada", "voz": "conversa"}])]}
    marca = p.evaluate("() => Tela.principal.estado.projeto.marca")
    marca = dict(marca, fontes=dict(marca.get("fontes") or {}, conversa={"familia": "Marca Quebrada", "peso": 400}))
    with pytest.raises(Exception, match="não consegui carregar a fonte Marca Quebrada"):
        p.evaluate("""async ([marca, cards]) => {
          const alvo = document.createElement('div'); alvo.id = 'q'; document.body.appendChild(alvo);
          await CM.desenhar({marca, cards}, {base: location.origin + '/p/', cssFontes: Tela.principal.estado.cssFontes, alvo});
        }""", [marca, [card]])
