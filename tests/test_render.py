import json
import os
import shutil
import subprocess
import sys

import pytest
from PIL import Image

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
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True, env=env)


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
    r = subprocess.run([sys.executable, CLI, "medir", pasta], capture_output=True, text=True, env=env)
    assert r.returncode == 2
    assert "instalar.py" in r.stderr and "navegador" in r.stderr
