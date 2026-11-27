"""Uma marca inventada, com a verdade escrita em `ESPEC`, pra testar a medida das referências de imagem.

`carrossel(n)` desenha o carrossel `n` (1 ou 2) em cards de 1080 x 1350: capa de "foto" de ruído com película
escura e palavra grande; miolo alternando card partido, tipografia com moldura e foto em janela; fecho escuro
com tarja. As fotos são ruído desenhado aqui, nenhuma vem de fora. Pra olhar os cards:

    python tools/marca_de_mentira.py <pasta>

grava `<pasta>/carrossel-1/01.png`… e `<pasta>/carrossel-2/01.png`…. Com `--prints`, também cada card dentro de um
print falso de celular (`prints-1/`, interface clara; `prints-2/`, escura); com `--pdf`, o carrossel 1 em
`carrossel-1.pdf`, com o texto de verdade (dá pra medir fonte e tamanho); com `--servir`, sobe em 127.0.0.1 uma
página com `og:image` e as imagens diretas, imprime os endereços e fica no ar até Ctrl+C.
"""

import argparse
import functools
import http.server
import os
import threading

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar", "fontes")
L, A = 1080, 1350
CLARO, ESCURO, ACENTO = "#f4efe6", "#1f2a24", "#d9a441"
MOLDURA = 24
MARGEM = 96

ESPEC = {
    "paleta": {"fundo_claro": CLARO, "fundo_escuro": ESCURO, "acento": ACENTO},
    "moldura": {"cor": ACENTO, "esp": MOLDURA, "onde": "cards claros"},
    "assinatura": {"texto": "@suamarca", "posicao": "inf_esq"},
    "cards": 5,
    # card a card: a forma, o fundo e se tem moldura
    "carrosseis": {
        1: [{"forma": "foto-cheia", "fundo": "foto", "moldura": False},
            {"forma": "card-partido", "fundo": "escuro", "moldura": False},
            {"forma": "tipografia", "fundo": "claro", "moldura": True},
            {"forma": "foto-em-janela", "fundo": "claro", "moldura": True},
            {"forma": "tipografia", "fundo": "escuro", "moldura": False}],
        2: [{"forma": "foto-cheia", "fundo": "foto", "moldura": False},
            {"forma": "foto-em-janela", "fundo": "claro", "moldura": True},
            {"forma": "card-partido", "fundo": "escuro", "moldura": False},
            {"forma": "tipografia", "fundo": "claro", "moldura": True},
            {"forma": "tipografia", "fundo": "escuro", "moldura": False}],
    },
}


def _fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def _grita(tam):
    return _fonte("ArchivoBlack-Regular.ttf", tam)


def _conversa(tam):
    return _fonte("WorkSans[wght].ttf", tam)


def _foto(l, a, semente):
    """Uma "foto" de ruído: degradê de duas cores, manchas, textura graúda e grão, sem nenhuma área lisa."""
    rng = np.random.RandomState(semente)
    pl, pa = l // 4 + 1, a // 4 + 1                 # o que é suave é desenhado pequeno e ampliado
    c1, c2 = rng.randint(40, 200, 3), rng.randint(40, 200, 3)
    t = np.linspace(0, 1, pa)[:, None, None]
    suave = c1 * (1 - t) + c2 * t + np.zeros((pa, pl, 3))
    yy, xx = np.ogrid[:pa, :pl]
    for _ in range(6):
        cx, cy, r = rng.randint(0, pl), rng.randint(0, pa), rng.randint(pl // 8, pl // 3)
        peso = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * r * r))[..., None]
        suave = suave * (1 - 0.5 * peso) + rng.randint(0, 255, 3) * 0.5 * peso
    img = _ampliar(suave, l, a)
    # textura graúda (sobrevive à redução pra 540 px, como o detalhe de uma foto) e grão fino
    img += _ampliar(rng.normal(0, 40, (a // 8 + 1, l // 8 + 1, 3)) + 128, l, a) - 128
    img += rng.normal(0, 20, (a, l, 3))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def _ampliar(m, l, a):
    pequena = Image.fromarray(np.clip(m, 0, 255).astype(np.uint8))
    return np.asarray(pequena.resize((l, a), Image.BICUBIC), dtype=float)


class _Texto:
    """Desenha como o `ImageDraw` e anota cada texto (pra o PDF pôr o texto de verdade no lugar)."""

    def __init__(self, card, anotar):
        self.d = ImageDraw.Draw(card)
        self.anotados = anotar

    def text(self, xy, texto, font, fill, anchor="la"):
        if self.anotados is None:
            self.d.text(xy, texto, font=font, fill=fill, anchor=anchor)
        else:
            self.anotados.append({"xy": xy, "texto": texto, "fonte": font, "cor": fill, "ancora": anchor})

    def rectangle(self, caixa, fill):
        self.d.rectangle(caixa, fill=fill)


def _assinatura(d, cor):
    d.text((MARGEM, A - MARGEM), "@suamarca", font=_conversa(22), fill=cor, anchor="ls")


def _texto(d, x, y, linhas, fonte, cor, entre):
    for i, linha in enumerate(linhas):
        d.text((x, y + i * entre), linha, font=fonte, fill=cor)


def _com_moldura():
    card = Image.new("RGB", (L, A), ACENTO)
    ImageDraw.Draw(card).rectangle((MOLDURA, MOLDURA, L - MOLDURA - 1, A - MOLDURA - 1), fill=CLARO)
    return card


def _capa(n, anotar=None):
    card = Image.blend(_foto(L, A, 10 + n), Image.new("RGB", (L, A), ESCURO), 0.4)
    d = _Texto(card, anotar)
    d.text((MARGEM, 900), "Rotina" if n == 1 else "Pausa", font=_grita(160), fill=CLARO)
    _texto(d, MARGEM, 1110, ["o que muda quando", "você começa cedo"], _conversa(44), CLARO, 56)
    _assinatura(d, CLARO)
    return card


def _partido(n, foto_a_direita, anotar=None):
    card = Image.new("RGB", (L, A), ESCURO)
    x_foto = L // 2 if foto_a_direita else 0
    card.paste(_foto(L // 2, A, 20 + n), (x_foto, 0))
    d = _Texto(card, anotar)
    x = MARGEM if foto_a_direita else L // 2 + 64
    d.text((x, 300), "Passo um", font=_grita(64), fill=CLARO)
    _texto(d, x, 420, ["separe o que", "importa antes", "de começar o dia"], _conversa(38), CLARO, 52)
    _assinatura(d, CLARO if foto_a_direita else ESCURO)
    return card


def _tipografia(numero_gigante, anotar=None):
    card = _com_moldura()
    d = _Texto(card, anotar)
    if numero_gigante:
        d.text((MARGEM, 120), "3", font=_grita(640), fill=ACENTO)
        d.text((MARGEM, 900), "Três hábitos", font=_grita(72), fill=ESCURO)
        _texto(d, MARGEM, 1010, ["que cabem numa manhã", "sem pressa nenhuma"], _conversa(40), ESCURO, 54)
    else:
        d.text((MARGEM, 220), "O que ninguém", font=_grita(72), fill=ESCURO)
        d.text((MARGEM, 310), "te conta", font=_grita(72), fill=ESCURO)
        _texto(d, MARGEM, 480, ["começar devagar também", "é começar. o corpo", "agradece e a cabeça",
                                "acompanha no tempo dela", "sem cobrança"], _conversa(40), ESCURO, 56)
    _assinatura(d, ESCURO)
    return card


def _janela(n, anotar=None):
    card = _com_moldura()
    card.paste(_foto(760, 620, 30 + n), (160, 360))
    d = _Texto(card, anotar)
    d.text((MARGEM, 180), "Antes do café", font=_grita(64), fill=ESCURO)
    _texto(d, MARGEM, 1040, ["um copo de água e", "cinco minutos de luz"], _conversa(38), ESCURO, 52)
    _assinatura(d, ESCURO)
    return card


def _fecho(anotar=None):
    card = Image.new("RGB", (L, A), ESCURO)
    d = _Texto(card, anotar)
    _texto(d, MARGEM, 380, ["Gostou?", "Tem mais amanhã"], _grita(64), CLARO, 90)
    d.rectangle((MARGEM, 640, L - MARGEM, 820), fill=ACENTO)
    d.text((MARGEM + 48, 690), "salve pra depois", font=_grita(56), fill=ESCURO)
    _assinatura(d, CLARO)
    return card


def _cards(n, anotar=None):
    """Os cards do carrossel `n`; com `anotar` (uma lista por card), o texto vai pra lista em vez da imagem."""
    a = anotar or [None] * 5
    if n == 1:
        return [_capa(1, a[0]), _partido(1, True, a[1]), _tipografia(False, a[2]), _janela(1, a[3]), _fecho(a[4])]
    if n == 2:
        return [_capa(2, a[0]), _janela(2, a[1]), _partido(2, False, a[2]), _tipografia(True, a[3]), _fecho(a[4])]
    raise ValueError("só existem os carrosséis 1 e 2")


def carrossel(n):
    """Os cinco cards do carrossel `n` (1 ou 2), imagens PIL de 1080 x 1350, na ordem do `ESPEC`."""
    return _cards(n)


# ---------------------------------------------------------------- prints de celular

TELA = (1170, 2532)
INTERFACES = {1: ("#ffffff", "#262626", "#dbdbdb"), 2: ("#000000", "#f5f5f5", "#363636")}   # fundo, texto, linha
TOPO_DO_POST = 420


def print_de_celular(card, n):
    """O card dentro de um print falso de celular (interface clara no carrossel 1, escura no 2): cabeçalho com
    bolinha e nome, o post na largura da tela, ícones e linhas de legenda embaixo."""
    fundo, texto, linha = INTERFACES[n]
    tela = Image.new("RGB", TELA, fundo)
    d = ImageDraw.Draw(tela)
    d.rectangle((0, 0, TELA[0], 140), fill=fundo)
    d.text((60, 80), "9:41", font=_conversa(44), fill=texto, anchor="lm")
    d.ellipse((40, 250, 140, 350), fill=ACENTO)
    d.rectangle((170, 280, 520, 320), fill=texto)
    a = round(card.height * TELA[0] / card.width)
    tela.paste(card.resize((TELA[0], a), Image.LANCZOS), (0, TOPO_DO_POST))
    y = TOPO_DO_POST + a + 40
    for x in (40, 160, 280):
        d.ellipse((x, y, x + 80, y + 80), outline=texto, width=6)
    for i, largura in enumerate((980, 860, 600)):
        d.rectangle((40, y + 140 + i * 70, 40 + largura, y + 175 + i * 70), fill=linha)
    return tela


# ---------------------------------------------------------------- PDF com texto de verdade

PDF_ESCALA = 0.75          # 1080 x 1350 px viram 810 x 1012,5 pt, como um PDF do Canva


def _cor_pdf(cor):
    return tuple(int(cor[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def pdf(caminho, n=1):
    """O carrossel `n` em PDF: o desenho de cada card como imagem de fundo e o texto por cima, de verdade."""
    import io

    import pymupdf
    anotados = [[] for _ in range(5)]
    cards = _cards(n, anotados)
    doc = pymupdf.open()
    nomes = {}
    for card, textos in zip(cards, anotados):
        pg = doc.new_page(width=L * PDF_ESCALA, height=A * PDF_ESCALA)
        buf = io.BytesIO()
        card.save(buf, "PNG")
        pg.insert_image(pg.rect, stream=buf.getvalue())
        for t in textos:
            fonte = t["fonte"]
            arquivo = fonte.path
            nome = nomes.setdefault(arquivo, "f%d" % len(nomes))
            x, y = t["xy"]
            base = y if t["ancora"] == "ls" else y + fonte.getmetrics()[0]
            pg.insert_text((x * PDF_ESCALA, base * PDF_ESCALA), t["texto"], fontsize=fonte.size * PDF_ESCALA,
                           fontname=nome, fontfile=arquivo, color=_cor_pdf(t["cor"]))
    doc.save(caminho)
    doc.close()
    return caminho


# ---------------------------------------------------------------- servidor de mentira

PAGINA = """<!doctype html><html><head><meta charset="utf-8"><title>marca de mentira</title>
<meta property="og:image" content="/carrossel-1/01.png"></head><body><p>uma página de mentira</p></body></html>"""


class _Quieto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def servir(pasta, porta=0):
    """Serve `pasta` em 127.0.0.1 (numa linha de execução à parte) com `pagina.html`, que aponta o `og:image`
    pro primeiro card. Devolve (servidor, endereços); `servidor.shutdown()` para."""
    with open(os.path.join(pasta, "pagina.html"), "w", encoding="utf-8") as f:
        f.write(PAGINA)
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", porta),
                                               functools.partial(_Quieto, directory=pasta))
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % servidor.server_address[1]
    return servidor, {"pagina": base + "/pagina.html", "imagem": base + "/carrossel-1/02.png"}


# ---------------------------------------------------------------- linha de comando

def main(pasta, prints=False, com_pdf=False):
    for n in (1, 2):
        cards = carrossel(n)
        destino = os.path.join(pasta, "carrossel-%d" % n)
        os.makedirs(destino, exist_ok=True)
        for i, card in enumerate(cards, 1):
            card.save(os.path.join(destino, "%02d.png" % i))
        print(destino)
        if prints:
            destino = os.path.join(pasta, "prints-%d" % n)
            os.makedirs(destino, exist_ok=True)
            for i, card in enumerate(cards, 1):
                print_de_celular(card, n).save(os.path.join(destino, "%02d.png" % i))
            print(destino)
    if com_pdf:
        print(pdf(os.path.join(pasta, "carrossel-1.pdf")))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="a marca de mentira: cards, prints, PDF e servidor local")
    ap.add_argument("pasta")
    ap.add_argument("--prints", action="store_true", help="cada card também dentro de um print de celular")
    ap.add_argument("--pdf", action="store_true", help="o carrossel 1 em PDF, com texto de verdade")
    ap.add_argument("--servir", action="store_true", help="sobe em 127.0.0.1 a página com og:image e as imagens")
    a = ap.parse_args()
    if a.servir:
        if not os.path.isdir(os.path.join(a.pasta, "carrossel-1")):
            main(a.pasta)
        servidor, enderecos = servir(a.pasta)
        for nome, url in enderecos.items():
            print("%s: %s" % (nome, url), flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            servidor.shutdown()
    else:
        main(a.pasta, a.prints, a.pdf)
