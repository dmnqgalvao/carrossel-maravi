"""O PDF que abre editável no Canva (`cm exportar <prj> canva`): uma página por card de 1080 x 1349,3 px,
texto selecionável com acento, fundo como primeira imagem, fotos com o tratamento assado, formas em vetor,
marca-texto e sublinhado como retângulos, nada transparente além do recorte, rotação imperceptível entre
blocos vizinhos, e as fontes embutidas com nome (instâncias estáticas das variáveis).

O import no Canva em si não se testa aqui (é da prova manual): o que se prova é o PDF."""

import json
import math
import os
import shutil
import subprocess
import sys

import pytest
from PIL import Image, ImageDraw

pytest.importorskip("fontTools", reason="o PDF do Canva precisa do fontTools (rode o instalador)")
import pymupdf as fitz  # noqa: E402

from motor import canva, fontes, projeto, render  # noqa: E402

pytestmark = pytest.mark.navegador

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")
BUNDLE = fontes.BUNDLE
PT = 0.75   # pt por px do card
ACENTO = (0xfb / 255, 0x76 / 255, 0xb2 / 255)
TEXTO_ESCURO = (0x2b / 255, 0x2b / 255, 0x2b / 255)


def _foto_colorida(caminho, tam=(1080, 1350)):
    im = Image.new("RGB", tam)
    px = im.load()
    for y in range(tam[1]):
        for x in range(tam[0]):
            px[x, y] = (200 + x * 55 // tam[0], 40 + y * 60 // tam[1], 30)
    im.save(caminho, quality=92)


def _recorte(pasta):
    """fotos/pessoa.jpg e o recorte dela (uma elipse opaca no meio, o resto transparente)."""
    _foto_colorida(os.path.join(pasta, "fotos", "pessoa.jpg"), (800, 1000))
    os.makedirs(os.path.join(pasta, "fotos", ".analise"), exist_ok=True)
    m = Image.new("RGBA", (800, 1000), (0, 0, 0, 0))
    ImageDraw.Draw(m).ellipse((200, 200, 600, 1000), fill=(255, 255, 255, 255))
    m.save(os.path.join(pasta, "fotos", ".analise", "pessoa.jpg.recorte.png"))


CARDS = [
    {"id": "c1", "papel": "capa", "fundo": {"tipo": "foto", "arquivo": "fotos/cor.jpg", "trat": {"escurecer": 0.3}},
     "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 160, "l": 864, "tam": 120, "papel": "titulo",
                "trechos": [{"t": "Ação na capa", "voz": "grita", "cor": "texto_claro"}]}]},
    {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
     "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 120, "l": 864, "tam": 48, "papel": "corpo",
                "trechos": [{"t": "Uma frase com ", "voz": "conversa", "cor": "texto_escuro"},
                            {"t": "destaque", "voz": "conversa", "cor": "acento"},
                            {"t": " e uma palavra ", "voz": "conversa", "cor": "texto_escuro"},
                            {"t": "marcada", "voz": "conversa", "cor": "texto_escuro", "marca_texto": "acento"},
                            {"t": " e outra ", "voz": "conversa", "cor": "texto_escuro"},
                            {"t": "sublinhada", "voz": "conversa", "cor": "texto_escuro", "sublinhado": True}]},
               {"id": "p2", "tipo": "tarja", "x": 108, "y": 420, "l": 0, "cor": "acento",
                "texto": {"tam": 40, "papel": "detalhe",
                          "trechos": [{"t": "na tarja", "voz": "conversa", "cor": "texto_claro"}]}},
               {"id": "p3", "tipo": "forma", "forma": "ret", "x": 108, "y": 560, "l": 300, "a": 200, "cor": "#00ff00"},
               {"id": "p4", "tipo": "foto", "x": 540, "y": 560, "l": 432, "a": 540, "arquivo": "fotos/cor.jpg",
                "trat": {"saturacao": 0}}]},
    {"id": "c3", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
     "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 120, "l": 864, "tam": 140, "papel": "titulo",
                "trechos": [{"t": "Grande", "voz": "grita", "cor": "texto_claro"}]},
               {"id": "p2", "tipo": "texto", "x": 108, "y": 320, "l": 864, "tam": 36, "papel": "corpo",
                "trechos": [{"t": "pequeno logo abaixo", "voz": "conversa", "cor": "texto_claro"}]},
               {"id": "p3", "tipo": "recorte", "x": 240, "y": 450, "l": 600, "a": 750, "arquivo": "fotos/pessoa.jpg"}]},
    {"id": "c4", "papel": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
     "pecas": [{"id": "p1", "tipo": "texto", "x": 108, "y": 1200, "l": 864, "tam": 32, "papel": "assinatura",
                "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}]},
]


def _criar(pasta, cards=None, marca=None):
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    _foto_colorida(os.path.join(pasta, "fotos", "cor.jpg"))
    _recorte(pasta)
    projeto.gravar(pasta, {"versao": 1, "nome": "Teste Canva", "marca": marca or {},
                           "cards": json.loads(json.dumps(cards or CARDS))})
    return pasta


@pytest.fixture(scope="module")
def gerado(tmp_path_factory):
    """O PDF do projeto de teste, gerado uma vez pro arquivo inteiro."""
    raiz = tmp_path_factory.mktemp("canva")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("CARROSSEL_MARAVI_DADOS", str(raiz / "dados"))
        pasta = _criar(str(raiz / "prj"))
        r = canva.gerar(pasta)
        yield {"pasta": pasta, "r": r, "doc": fitz.open(r["pdf"])}


def _texto(pagina):
    return " ".join(pagina.get_text().split())


def _caixa_pt(x, y, l, a):
    return fitz.Rect(x * PT, y * PT, (x + l) * PT, (y + a) * PT)


def _perto(r1, r2, folga=2.0):
    return all(abs(a - b) <= folga for a, b in zip(r1, r2))


def _cor_igual(c1, c2, folga=0.02):
    return c1 is not None and all(abs(a - b) <= folga for a, b in zip(c1, c2))


def _palavra(pagina, palavra):
    return [fitz.Rect(w[:4]) for w in pagina.get_text("words") if w[4].strip(".,") == palavra]


# ---------------------------------------------------------------- o PDF

def test_uma_pagina_por_card(gerado):
    assert len(gerado["doc"]) == 4
    assert gerado["r"]["paginas"] == 4
    pasta = gerado["pasta"]
    assert gerado["r"]["pdf"] == os.path.join(pasta, "exportados", "teste-canva-canva.pdf")


def test_tamanho_da_pagina(gerado):
    for pagina in gerado["doc"]:
        assert abs(pagina.rect.width - 810) <= 0.5
        assert abs(pagina.rect.height - 1011.975) <= 0.5


def test_texto_selecionavel_com_acento(gerado):
    doc = gerado["doc"]
    assert "Ação na capa" in _texto(doc[0])
    assert "Uma frase com destaque e uma palavra marcada e outra sublinhada" in _texto(doc[1])
    assert "na tarja" in _texto(doc[1])
    assert "Grande" in _texto(doc[2]) and "pequeno logo abaixo" in _texto(doc[2])
    assert "@suamarca" in _texto(doc[3])


def test_fontes_embutidas_com_nome(gerado):
    """As variáveis do plugin viram instâncias estáticas: o PDF leva fonte TrueType com nome, nunca Type3
    (que é desenho, e o Canva não reconheceria pelo nome)."""
    nomes = set()
    for pagina in gerado["doc"]:
        for f in pagina.get_fonts():
            assert f[2] != "Type3", f
            nomes.add(f[3].split("+")[-1])
    assert "BricolageGrotesque-ExtraBold" in nomes
    assert "DMSans-Regular" in nomes
    assert set(gerado["r"]["embutidas"]) == nomes


def test_fundo_e_a_primeira_imagem_e_cobre_a_pagina(gerado):
    for pagina in gerado["doc"]:
        imagens = pagina.get_image_info()
        assert imagens, "página sem imagem"
        assert _perto(fitz.Rect(imagens[0]["bbox"]), pagina.rect, 1.0)
        # e nada é desenhado antes dele (nem um retângulo branco de página)
        tipo, caixa = pagina.get_bboxlog()[0]
        assert tipo == "fill-image" and _perto(fitz.Rect(caixa), pagina.rect, 1.0)


def test_foto_vai_com_o_tratamento_assado(gerado):
    doc = gerado["doc"]
    pagina = doc[1]
    caixa = _caixa_pt(540, 560, 432, 540)
    achadas = [i for i in pagina.get_image_info(xrefs=True) if _perto(fitz.Rect(i["bbox"]), caixa)]
    assert len(achadas) == 1
    pix = fitz.Pixmap(doc, achadas[0]["xref"])
    amostras = [pix.pixel(x, y) for x in range(5, pix.width, pix.width // 7) for y in range(5, pix.height, pix.height // 7)]
    assert all(max(p[:3]) - min(p[:3]) <= 3 for p in amostras)   # cinza: saturação 0
    # e o fundo da capa vai escurecido (película de 0,3 assada): mais escuro que a foto original
    fundo = [i for i in doc[0].get_image_info(xrefs=True)][0]
    pf = fitz.Pixmap(doc, fundo["xref"])
    r, g, b = pf.pixel(pf.width // 2, pf.height // 2)[:3]
    assert r < 200 * 0.8


def test_forma_vira_vetor(gerado):
    verdes = [d for d in gerado["doc"][1].get_drawings() if _cor_igual(d.get("fill"), (0, 1, 0))]
    assert len(verdes) == 1
    assert _perto(verdes[0]["rect"], _caixa_pt(108, 560, 300, 200))


def test_marca_texto_e_sublinhado_viram_retangulos(gerado):
    pagina = gerado["doc"][1]
    desenhos = pagina.get_drawings()
    (marcada,) = _palavra(pagina, "marcada")
    fundos = [d["rect"] for d in desenhos if _cor_igual(d.get("fill"), ACENTO) and d["rect"].intersects(marcada)]
    assert fundos, "sem retângulo de marca-texto atrás de 'marcada'"
    r = fundos[0]
    assert r.x0 <= marcada.x0 + 1 and r.x1 >= marcada.x1 - 1          # cobre a palavra
    assert r.height < 48 * 1.6 * PT                                     # uma linha, não o bloco
    (sub,) = _palavra(pagina, "sublinhada")
    tracos = [d["rect"] for d in desenhos if _cor_igual(d.get("fill"), TEXTO_ESCURO)
              and d["rect"].height <= 4 * PT and d["rect"].x0 <= sub.x0 + 2 and d["rect"].x1 >= sub.x1 - 2]
    assert tracos, "sem traço de sublinhado debaixo de 'sublinhada'"
    assert sub.y0 + sub.height * 0.5 < tracos[0].y0 < sub.y1 + 6       # na base da linha
    # a tarja tem o próprio retângulo de cor, logo antes do texto
    (tarja,) = _palavra(pagina, "tarja")
    assert any(_cor_igual(d.get("fill"), ACENTO) and d["rect"].contains(tarja) for d in desenhos)


def test_nada_transparente(gerado):
    doc = gerado["doc"]
    for n, pagina in enumerate(doc):
        for d in pagina.get_drawings():
            assert (d.get("fill_opacity") or 1) >= 1 and (d.get("stroke_opacity") or 1) >= 1, (n, d)
        mascaras = [img for img in pagina.get_images(full=True) if img[1]]
        if n == 2:
            assert len(mascaras) == 1          # só o recorte
            bbox = pagina.get_image_bbox(mascaras[0])
            assert _perto(bbox, _caixa_pt(240, 450, 600, 750), 3)
        else:
            assert mascaras == [], n


def test_rotacao_imperceptivel_e_diferente_da_vizinha(gerado):
    for pagina in gerado["doc"]:
        angulos = []
        for bloco in pagina.get_text("dict")["blocks"]:
            for linha in bloco.get("lines", []):
                c, s = linha["dir"]
                angulos.append(round(math.degrees(math.atan2(s, c)), 4))
                break
        assert all(abs(a) < 0.1 for a in angulos), angulos
        assert all(a != 0 for a in angulos), angulos
        assert all(a != b for a, b in zip(angulos, angulos[1:])), angulos


def test_avisos_de_recorte_marca_texto_sublinhado_e_justificado(gerado):
    avisos = gerado["r"]["avisos"]
    assert any("card 3" in a and "recort" in a for a in avisos)
    assert any("card 2" in a and "marca-texto" in a for a in avisos)
    assert any("card 2" in a and "sublinhado" in a for a in avisos)
    assert canva.AVISO_JUSTIFICADO in avisos


def test_pasta_temporaria_some(gerado):
    exportados = os.path.join(gerado["pasta"], "exportados")
    assert [n for n in os.listdir(exportados) if n.startswith(".canva")] == []


# ---------------------------------------------------------------- casos à parte

def test_fontes_que_o_canva_tem(dados, tmp_path):
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"))
    for rec in f["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = "Fonte Da Pessoa"
        elif rec.nameID == 6:
            rec.string = "FonteDaPessoa-Regular"
    origem = tmp_path / "fonte-da-pessoa.ttf"
    f.save(str(origem))
    fontes.adicionar(str(origem))
    marca = {"fontes": {"grita": {"familia": "Bricolage Grotesque", "peso": 800},
                        "conversa": {"familia": "Fonte Da Pessoa", "peso": 400}}}
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[3:], marca=marca)
    r = canva.gerar(pasta)
    tem = {f["familia"]: f["o_canva_tem"] for f in r["fontes"]}
    assert tem == {"Bricolage Grotesque": True, "Fonte Da Pessoa": False}
    assert any("suba a fonte Fonte Da Pessoa no Canva antes de importar" in a for a in r["avisos"])
    assert not any("Bricolage" in a for a in r["avisos"])
    assert "FonteDaPessoa-Regular" in r["embutidas"]


def test_avisos_de_espaco_entre_letras_e_emoji(dados, tmp_path):
    cards = [{"id": "c1", "papel": "capa", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 80, "papel": "titulo",
         "espaco_letras": 0.1, "trechos": [{"t": "Espaçado", "voz": "grita", "cor": "texto_escuro"}]},
        {"id": "p2", "tipo": "texto", "x": 108, "y": 600, "l": 864, "tam": 40, "papel": "corpo",
         "trechos": [{"t": "com emoji 🌱 no meio", "voz": "conversa", "cor": "texto_escuro"}]}]}]
    r = canva.gerar(_criar(str(tmp_path / "prj"), cards=cards))
    assert any("card 1" in a and "espaço entre as letras" in a and "Espaçado" in a for a in r["avisos"])
    assert any("card 1" in a and "emoji" in a for a in r["avisos"])
    assert not any("marca-texto" in a or "recort" in a for a in r["avisos"])


def test_pasta_temporaria_some_com_erro_no_meio(dados, tmp_path, monkeypatch):
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[3:])

    def quebra(*a, **k):
        raise render.ErroRender("quebrou no meio")
    monkeypatch.setattr(render.Sessao, "imprimir_pdf", quebra)
    with pytest.raises(render.ErroRender):
        canva.gerar(pasta)
    exportados = os.path.join(pasta, "exportados")
    assert [n for n in os.listdir(exportados) if n.startswith(".canva")] == []
    assert not os.path.exists(os.path.join(exportados, "teste-canva-canva.pdf"))


def test_camada_que_estoura_o_tempo_uma_vez_sai_na_segunda(dados, tmp_path, monkeypatch):
    """Máquina carregada: a captura da camada estoura o tempo uma vez e passa na nova tentativa."""
    from playwright.sync_api import TimeoutError as TempoEsgotado
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[:2])
    original = render.Sessao._card
    estouros = []

    def card(self, pagina, card_id):
        loc = original(self, pagina, card_id)
        if card_id != "c2" or estouros:
            return loc

        class Lento:
            def screenshot(self, **opcoes):
                assert opcoes["timeout"] == render.TEMPO_CAPTURA_MS
                estouros.append(card_id)
                raise TempoEsgotado("Locator.screenshot: Timeout 29653ms exceeded.")
        return Lento()
    monkeypatch.setattr(render.Sessao, "_card", card)
    r = canva.gerar(pasta)
    assert estouros == ["c2"]
    assert r["paginas"] == 2 and os.path.isfile(r["pdf"])


def test_aviso_do_canva_contrai_de_o_e_de_a():
    cards = [{"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": [
        {"id": "p1", "tipo": "texto", "x": 108, "y": 200, "l": 864, "tam": 48, "papel": "corpo", "espaco_letras": 0.1,
         "trechos": [{"t": "frase", "voz": "conversa", "cor": "texto_escuro", "marca_texto": "acento",
                      "sublinhado": True}]},
        {"id": "p2", "tipo": "tarja", "x": 108, "y": 420, "l": 0, "cor": "acento",
         "texto": {"tam": 40, "papel": "detalhe", "espaco_letras": 0.1,
                   "trechos": [{"t": "tarja", "voz": "conversa", "cor": "texto_claro", "marca_texto": "acento"}]}}]}]
    avisos = canva._avisos_do_projeto({"cards": cards})
    assert "card 1: o marca-texto do texto “frase” vai como retângulo à parte: se mudar o texto no Canva, " \
           "ajuste o retângulo" in avisos
    assert any("o espaço entre as letras da tarja “tarja”" in a for a in avisos)
    assert any("o sublinhado do texto “frase”" in a for a in avisos)
    assert not any(" de o " in a or " de a " in a for a in avisos), avisos


def _cm(dados, *args):
    env = dict(os.environ, CARROSSEL_MARAVI_DADOS=dados)
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", env=env, timeout=300)


def test_cli_exportar_canva(dados, tmp_path):
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[3:])
    r = _cm(dados, "exportar", pasta, "canva")
    assert r.returncode == 0, r.stderr
    pdf = os.path.join(pasta, "exportados", "teste-canva-canva.pdf")
    assert r.stdout.splitlines()[0] == pdf
    assert "o Canva já tem: Bricolage Grotesque, DM Sans" in r.stdout
    assert canva.AVISO_JUSTIFICADO in r.stdout
    r = _cm(dados, "exportar", pasta, "canva", "--json")
    assert r.returncode == 0, r.stderr
    saida = json.loads(r.stdout)
    assert saida["pdf"] == pdf and saida["paginas"] == 1
    assert {f["familia"] for f in saida["fontes"]} == {"Bricolage Grotesque", "DM Sans"}
    r = _cm(dados, "exportar", pasta, "png", "--json")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [os.path.join(pasta, "exportados", "01.png")]


def test_cli_exportar_canva_sem_fonte_sai_com_3(dados, tmp_path):
    marca = {"fontes": {"grita": {"familia": "Fonte Que Nao Existe", "peso": 800}}}
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[3:], marca=marca)
    r = _cm(dados, "exportar", pasta, "canva")
    assert r.returncode == 3
    assert "Fonte Que Nao Existe" in r.stderr
    assert not os.path.exists(os.path.join(pasta, "exportados", "teste-canva-canva.pdf"))


def test_png_continua_igual(dados, tmp_path):
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[:2])
    antes = str(tmp_path / "antes")
    with render.Sessao(pasta) as s:
        s.png(antes)
    r = _cm(dados, "exportar", pasta, "png")
    assert r.returncode == 0, r.stderr
    for nome in ("01.png", "02.png"):
        with open(os.path.join(antes, nome), "rb") as a, open(os.path.join(pasta, "exportados", nome), "rb") as b:
            assert a.read() == b.read(), nome


def test_camada_so_da_peca_e_transparente_em_volta(dados, tmp_path):
    pasta = _criar(str(tmp_path / "prj"), cards=CARDS[1:2])
    with render.Sessao(pasta) as s:
        im, caixa = s.camada("c2", "p3")
        assert caixa == (108, 560, 300, 200)
        assert im.mode == "RGBA" and im.size == (300, 200)
        assert im.getpixel((150, 100)) == (0, 255, 0, 255)
        fundo, caixa = s.camada("c2")
        assert caixa == (0, 0, 1080, 1350)
        assert fundo.getpixel((540, 1300))[3] == 0          # fundo de cor: a camada fica vazia
        # depois das camadas, o PNG continua com tudo
        s.png(str(tmp_path / "png"))
    with Image.open(str(tmp_path / "png" / "01.png")) as png:
        assert png.convert("RGB").getpixel((250, 660)) == (0, 255, 0)


# ---------------------------------------------------------------- abrir

def test_mostrar_na_pasta_e_abrir_no_canva(monkeypatch, tmp_path):
    chamadas = []

    class Feito:
        returncode = 0

    monkeypatch.setattr(canva.subprocess, "run", lambda cmd, **k: chamadas.append(cmd) or Feito())
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF")
    monkeypatch.setattr(canva.sys, "platform", "darwin")
    assert canva.mostrar_na_pasta(str(pdf)) is True
    assert chamadas[-1] == ["open", "-R", str(pdf)]
    monkeypatch.setattr(canva, "APP_DO_CANVA", str(tmp_path / "nao-tem.app"))
    assert canva.abrir_no_canva(str(pdf)) is False
    (tmp_path / "Canva.app").mkdir()
    monkeypatch.setattr(canva, "APP_DO_CANVA", str(tmp_path / "Canva.app"))
    assert canva.abrir_no_canva(str(pdf)) is True
    assert chamadas[-1] == ["open", "-a", "Canva", str(pdf)]
    monkeypatch.setattr(canva.sys, "platform", "linux")
    assert canva.abrir_no_canva(str(pdf)) is False
    assert canva.mostrar_na_pasta(str(pdf)) is True
    assert chamadas[-1] == ["xdg-open", str(tmp_path)]
    monkeypatch.setattr(canva.sys, "platform", "win32")
    assert canva.mostrar_na_pasta(str(pdf)) is True
    assert chamadas[-1] == ["explorer", "/select,", str(pdf)]


def test_aviso_do_card_com_video():
    from motor import canva as c
    dados = {"cards": [{"id": "a", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": []},
                       {"id": "b", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
                        "pecas": [{"id": "v", "tipo": "video", "arquivo": "fotos/v.mp4"}]},
                       {"id": "c", "fundo": {"tipo": "video", "arquivo": "fotos/v.mp4"}, "pecas": []}]}
    avisos = c._avisos_do_projeto(dados)
    assert avisos == ["o card 2 tem vídeo: no Canva ele chega como imagem; troque pelo vídeo exportado (02.mp4) "
                      "ou suba o vídeo no Canva",
                      "o card 3 tem vídeo: no Canva ele chega como imagem; troque pelo vídeo exportado (03.mp4) "
                      "ou suba o vídeo no Canva"]
